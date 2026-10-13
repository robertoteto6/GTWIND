"""Deterministic grid router for the four-layer Q7 candidate; native KiCad DRC is authoritative.

Same engine as Q6 (0.1 mm grid, inner GND and +3V3_LOGICA planes, rip-up and
reroute, pads never crossed). Q7 takes the track width of each net from the
current declared in data/proteccion-potencia-q7.json, routes the two load
paths of the input switch first as direct front-layer links without vias, and
gives the through-hole pads thermal reliefs on the planes. Unroutable
connections are reported and stop the delivery, never accepted.
"""
import heapq,json,math,sys,time
from collections import deque
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt
from electronica_q7_base import EDA,OUT,ROOT,dump,parse,sexpr,Atom,uid
Q=json.loads((ROOT/'data/proteccion-potencia-q7.json').read_text())
COBRE=Q['cobre'];PLANO=Q['planos']
ANCHOS={n:v['ancho_mm'] for n,v in COBRE['redes'].items()}
DIRECTOS=COBRE['enlaces_directos']
FINOS=COBRE['terminales_finos']
TERMICA=Q['termica_entrada']
STEP=.1;W=851;H=301;CELLS=W*H
PLANOS=('GND','+3V3_LOGICA')
CAPA_PLANO={'GND':'In1.Cu','+3V3_LOGICA':'In2.Cu'}
# Short local signals first, as in Q3; the Q6 cutoff nets and the Q7 switch support nets join that group.
LOCALES=('UIN_UVLO','UIN_OVP','UIN_RTN','UIN_MODE','UIN_ILIM','UIN_IMON','UIN_DVDT','OVP5_ILIM','SENSE_3V3','MIST_MANDO','+12V_FAN','FAN_PERMISO','GROVE_FAULT_N','PG_LOGICA','GROVE_REQ','WD_CWD','CUAL_CT','CUAL_MR_N','CLK_REARME','WDO_RAW_N','REARME_FILT','REARME_RAW','REARME_ALIM','REPOSO','WDO_N','VALIDO','PERMISO','CUALIFICADO','REARME','WDI')
TRACK=.17+.075   # target clearance plus raster margin, as in Q3
FANOUT=('SOT-23','SOT-23-5','SOT-23-6','SOIC-8','SM8-DCT','VSON-8-DRB','HTSSOP-16-PWP','WSON-6-DRV')
ESCAPE=.5
VIA=.3+TRACK
GEMELA=.7        # minimum centre distance between two vias of one net (0.25 mm between holes plus raster margin)
PENA=4.          # per-cell cost of crossing routed foreign copper; grows with each rip of that copper
RETIRADAS_MAX=1500

def raster(S,unit):
    """Paint one routed unit; conservative copper, native DRC checks exact."""
    copper=S['copper'];owner=S['owner'];base=S['base'];X=S['X'];Y=S['Y'];net=unit['net'];k=unit['id']
    for a,b,width in unit['tramos']:
        ax,ay,l=a;bx,by,_=b
        minx=max(0,min(ax,bx)-5);maxx=min(W,max(ax,bx)+6);miny=max(0,min(ay,by)-5);maxy=min(H,max(ay,by)+6)
        xs=X[miny:maxy,minx:maxx];ys=Y[miny:maxy,minx:maxx];a2=np.array([ax,ay])*STEP;b2=np.array([bx,by])*STEP;v=b2-a2
        t=np.clip(((xs-a2[0])*v[0]+(ys-a2[1])*v[1])/float(v@v),0,1)
        mask=(xs-a2[0]-t*v[0])**2+(ys-a2[1]-t*v[1])**2<=(width/2+.075)**2
        view=copper[l,miny:maxy,minx:maxx];assert not np.any(mask&(view!=0)&(view!=net)),net;view[mask]=net
        own=owner[l,miny:maxy,minx:maxx];own[mask&(own==0)&(base[l,miny:maxy,minx:maxx]!=net)]=k
    for x,y in unit['vias']:
        mask=(X-x*STEP)**2+(Y-y*STEP)**2<=(.3+.075)**2
        for l in (0,1):
            assert not np.any(mask&(copper[l]!=0)&(copper[l]!=net)),net
            copper[l][mask]=net;owner[l][mask&(owner[l]==0)&(base[l]!=net)]=k

def unit(S,kind,net,p,q,path,width):
    """Turn a grid path into straight segments and layer-change vias, and register it."""
    tramos=[];vias=[];line=[path[0]]
    def close(a,b):
        if a!=b:tramos.append((a,b,width))
    for i in range(1,len(path)):
        a=path[i-1];b=path[i]
        if a[2]!=b[2]:close(line[0],a);line=[b];vias.append((b[0],b[1]));continue
        if len(line)>1:
            d1=np.array(a[:2])-np.array(line[-2][:2]);d2=np.array(b[:2])-np.array(a[:2])
            if d1[0]*d2[1]!=d1[1]*d2[0]:close(line[0],a);line=[a]
        line.append(b)
    close(line[0],line[-1])
    key=(kind,net,p['terminal'],q['terminal'] if q else None)
    S['n']+=1;u=dict(id=S['n'],kind=kind,net=net,p=p,q=q,width=width,tramos=tramos,vias=vias,cells=[(x,y) for x,y,_ in path],padre=None,key=key)
    S['coste'][u['id']]=PENA*(1+2*S['retiradas'].get(key,0));S['units'][u['id']]=u
    return u

def rip(S,k,out):
    """Remove one routed unit and the plane stubs hanging from it; siblings of the net are repainted."""
    u=S['units'].pop(k,None)
    if u is None:return
    S['retiradas'][u['key']]=S['retiradas'].get(u['key'],0)+1;S['total']+=1;out.append(u)
    for l in (0,1):
        m=S['owner'][l]==k;S['copper'][l][m]=S['base'][l][m];S['owner'][l][m]=0
    for child in [v['id'] for v in S['units'].values() if v['padre']==k]:rip(S,child,out)
    for v in S['units'].values():
        if v['net']==u['net']:raster(S,v)

def clearances(copper,net):
    other=(copper!=0)&(copper!=net)
    return np.stack([distance_transform_edt(~other[l])*STEP for l in (0,1)])

def own_holes(S,net):
    """Cells where a new via would drill too close to a hole the net already has; an identical site is reused."""
    X=S['X'];Y=S['Y'];near=np.zeros((H,W),dtype=bool)
    for x,y in sorted({v for u in S['units'].values() if u['net']==net for v in u['vias']}):
        near|=(X-x*STEP)**2+(Y-y*STEP)**2<GEMELA**2;near[y,x]=False
    for x,y,r in S['pasantes'].get(net,()):near|=(X-x)**2+(Y-y)**2<(r+.15+GEMELA-.15)**2
    return near

def link_mask(S,net):
    """Centre lines and vias of the surviving stubs of a plane net: legal places to join."""
    link=np.zeros((H,W),dtype=bool);X=S['X'];Y=S['Y']
    for u in S['units'].values():
        if u['kind']=='plano' and u['net']==net:
            for x,y in u['cells']:link[y,x]=True
            for x,y in u['vias']:link|=(X-x*STEP)**2+(Y-y*STEP)**2<=(.3+.075)**2
    return link

def stub(S,net,p,room=1.0):
    """Front-only Dijkstra from an SMD pad to the nearest legal via site or existing stub.

    The first attempt keeps the via `room` mm away from foreign copper so that a
    track can still pass between it and a neighbouring pad; the minimum legal
    spacing is the fallback.
    """
    dist=clearances(S['copper'],net);blocked=dist[0]<(.09+TRACK);link=link_mask(S,net)
    goal=((dist[0]>=room)&(dist[1]>=room)&(S['propio'][net]>=.45)&~own_holes(S,net))|link
    sx,sy=[round(v/STEP) for v in p['xy_mm']];start=sy*W+sx
    g={start:0.};prev={start:-1};heap=[(0.,start)];end=None
    while heap:
        score,u=heapq.heappop(heap)
        if score>g[u]+1e-6:continue
        y=u//W;x=u%W
        if goal[y,x]:end=u;break
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            nx=x+dx;ny=y+dy
            if not(0<=nx<W and 0<=ny<H) or abs(nx-sx)>50 or abs(ny-sy)>50 or blocked[ny,nx]:continue
            if dx and dy and (blocked[y,nx] or blocked[ny,x]):continue
            v=ny*W+nx;ng=score+(1.41421356 if dx and dy else 1)
            if ng<g.get(v,math.inf)-1e-6:g[v]=ng;prev[v]=u;heapq.heappush(heap,(ng,v))
    if end is None:return stub(S,net,p,VIA) if room>VIA else False
    path=[];u=end
    while u!=-1:path.append((u%W,u//W,0));u=prev[u]
    path.reverse();x,y,_=path[-1];new=unit(S,'plano',net,p,None,path,.18)
    if link[y,x]:
        # Joined an existing stub: it depends on that stub's via.
        new['padre']=next((v['id'] for v in S['units'].values() if v is not new and v['kind']=='plano' and v['net']==net
            and ((x,y) in v['cells'] or any((X-x)**2+(Y-y)**2<=3.75**2 for X,Y in v['vias']))),None)
    else:new['vias'].append((x,y))
    raster(S,new);return True

def connect(S,net,width,p,q,soft=False,vias=True):
    """Two-layer A* between two pads of one signal net; identical costs to Q3.

    With `soft`, routed foreign copper may be crossed at a penalty (pads, keep-outs
    and reserved pin exits never); the copper in the way is returned for rip-up.
    """
    sx,sy=[round(v/STEP) for v in p['xy_mm']];tx,ty=[round(v/STEP) for v in q['xy_mm']]
    copper=S['copper'];reach=width/2+TRACK;pen=None
    if soft:
        dist=clearances(S['base'],net);loose=(copper!=0)&(copper!=net)&(S['owner']>0)
        pen=np.zeros((2,H,W),dtype=np.float32);penvia=np.zeros((H,W),dtype=np.float32)
        for l in (0,1):
            if not loose[l].any():continue
            d,idx=distance_transform_edt(~loose[l],return_indices=True);cost=S['coste'][S['owner'][l][idx[0],idx[1]]]
            pen[l]=np.where(d*STEP<reach,cost,0);penvia+=np.where(d*STEP<VIA,cost,0)
    else:dist=clearances(copper,net)
    blocked=dist<reach;via_blocked=(dist[0]<VIA)|(dist[1]<VIA)|own_holes(S,net)
    if not vias:via_blocked[:]=True
    starts=[sy*W+sx+l*CELLS for l in p.get('capas',(0,1) if p['through'] else (0,))]
    goals={ty*W+tx+l*CELLS for l in q.get('capas',(0,1) if q['through'] else (0,))}
    g=np.full(CELLS*2,np.inf,dtype=np.float32);prev=np.full(CELLS*2,-1,dtype=np.int32);heap=[]
    def heuristic(x,y):return math.hypot(x-tx,y-ty)
    for start in starts:g[start]=0;heapq.heappush(heap,(heuristic(sx,sy),0.,start))
    end=None;expanded=0
    while heap:
        _,score,u=heapq.heappop(heap)
        if score>float(g[u])+1e-4:continue
        if u in goals:end=u;break
        expanded+=1
        if expanded>750000:break
        l=u//CELLS;k=u%CELLS;y=k//W;x=k%W
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            nx=x+dx;ny=y+dy
            if not(0<=nx<W and 0<=ny<H) or blocked[l,ny,nx]:continue
            if dx and dy and (blocked[l,y,nx] or blocked[l,ny,x]):continue
            v=l*CELLS+ny*W+nx
            # Mild preferred orientation: horizontal front, vertical back.
            cost=(1.41421356 if dx and dy else 1)+(.06 if (l==0 and dy) or (l==1 and dx) else 0)
            if soft:cost+=float(pen[l,ny,nx])+(float(pen[l,y,nx]+pen[l,ny,x]) if dx and dy else 0)
            ng=score+cost
            if ng<float(g[v])-1e-4:g[v]=ng;prev[v]=u;heapq.heappush(heap,(ng+heuristic(nx,ny),ng,v))
        if not via_blocked[y,x]:
            v=(1-l)*CELLS+k;ng=score+14+(float(penvia[y,x]) if soft else 0)
            if ng<float(g[v])-1e-4:g[v]=ng;prev[v]=u;heapq.heappush(heap,(ng+heuristic(x,y),ng,v))
    if end is None:return None,expanded
    path=[];u=end
    while u!=-1:
        l=u//CELLS;k=u%CELLS;path.append((k%W,k//W,l));u=int(prev[u])
    path.reverse();return path,expanded

def obstacles(S,net,width,path):
    """Routed foreign units closer to a path than its clearance: what a soft route must rip."""
    reach=width/2+TRACK;loose=(S['copper']!=0)&(S['copper']!=net)&(S['owner']>0);found=set()
    lane=np.zeros((2,H,W),dtype=bool);hole=np.zeros((H,W),dtype=bool)
    for i,(x,y,l) in enumerate(path):
        lane[l,y,x]=True
        if i and path[i-1][2]!=l:hole[y,x]=True
    for l in (0,1):
        if lane[l].any():found|=set(np.unique(S['owner'][l][(distance_transform_edt(~lane[l])*STEP<reach+.075)&loose[l]]).tolist())
        if hole.any():found|=set(np.unique(S['owner'][l][(distance_transform_edt(~hole)*STEP<VIA+.075)&loose[l]]).tolist())
    return sorted(found)

def around(S,net,p,radius):
    """Routed foreign units within `radius` mm of a pad, on either layer."""
    x,y=p['xy_mm'];near=(S['X']-x)**2+(S['Y']-y)**2<=radius**2;found=set()
    for l in (0,1):found|=set(np.unique(S['owner'][l][near&(S['copper'][l]!=net)&(S['owner'][l]>0)]).tolist())
    return sorted(found)

def reroute(S,item,queue):
    """Route one pending unit, ripping what is in its way; the ripped units go back to the queue."""
    kind,net,p,q,width=item;out=[]
    if kind=='plano':
        if stub(S,net,p):return True
        for radius in (1.2,2.5):
            if S['total']>=RETIRADAS_MAX:break
            for k in around(S,net,p,radius):rip(S,k,out)
            if stub(S,net,p):break
        else:
            queue.extend((u['kind'],u['net'],u['p'],u['q'],u['width']) for u in out);return False
    else:
        path,expanded=connect(S,net,width,p,q)
        if path is None:
            if S['total']>=RETIRADAS_MAX:return expanded
            path,expanded=connect(S,net,width,p,q,soft=True)
            if path is None:return expanded
            # Repainted siblings of a ripped unit can still be in the way: repeat until the lane is clear.
            while True:
                victims=obstacles(S,net,width,path)
                if not victims:break
                for k in victims:rip(S,k,out)
        raster(S,unit(S,'senal',net,p,q,path,width))
    queue.extend((u['kind'],u['net'],u['p'],u['q'],u['width']) for u in out);return True

def route(quiet=True):
    pads=json.loads((EDA/'pads-redes.json').read_text())
    copper=np.zeros((2,H,W),dtype=np.int16)
    yy,xx=np.indices((H,W));X=xx*STEP;Y=yy*STEP
    copper[:,(X<.3)|(X>84.7)|(Y<.3)|(Y>29.7)]=-1
    for x,y in [(3,3),(3,27),(77,3),(77,27)]:copper[:,(X-x)**2+(Y-y)**2<1.7**2]=-1
    for p in pads:
        x,y=p['xy_mm'];sx,sy=p['size_mm'];mask=(abs(X-x)<=sx/2+.065)&(abs(Y-y)<=sy/2+.065)
        for l in [0,1] if p['through'] else [0]:copper[l,mask]=p['net_id'] or -1
    nets={n:[p for p in pads if p['net_id']==n] for n in sorted({p['net_id'] for p in pads if p['net_id']})}
    S=dict(copper=copper,owner=np.zeros((2,H,W),dtype=np.int32),X=X,Y=Y,units={},n=0,retiradas={},total=0,
           coste=np.zeros(20000,dtype=np.float32),propio={},pasantes={})
    for p in pads:
        if p['through'] and p['net_id']:S['pasantes'].setdefault(p['net_id'],[]).append((p['xy_mm'][0],p['xy_mm'][1],.5))
    # Heat path of the input switch: vias in its exposed pad down to a bottom RTN area. Both are fixed
    # copper of that net before anything is routed, so no foreign track or via can enter them.
    pad=next(p for p in pads if p['terminal']==TERMICA['pad']);rtn=pad['net_id'];x0,y0,x1,y1=TERMICA['cobre_inferior_mm']
    area=(X>=x0-.075)&(X<=x1+.075)&(Y>=y0-.075)&(Y<=y1+.075);assert not np.any(area&(copper[1]!=0)),'cobre RTN inferior ocupado'
    copper[1][area]=rtn;thermal=[]
    for dx,dy in TERMICA['vias_mm']:
        x=round(pad['xy_mm'][0]+dx,4);y=round(pad['xy_mm'][1]+dy,4);hole=(X-x)**2+(Y-y)**2<=(.3+.075)**2
        assert not np.any(hole&(copper!=0)&(copper!=rtn)),'vía térmica ocupada'
        copper[:,hole]=rtn;thermal.append(dict(net=rtn,xy=[x,y]));S['pasantes'].setdefault(rtn,[]).append((x,y,.15))
    # Reserve (without drawing copper) a short outward exit for every IC pin, so that
    # neighbouring stubs, vias and tracks cannot fence a pin inside its pad row.
    S['base']=copper
    placed={c['id']:c for c in json.loads((EDA/'colocacion.json').read_text())['componentes']}
    for p in pads:
        c=placed.get(p['id'])
        if not c or p['through'] or not p['net_id'] or c['kind'] not in FANOUT or abs(p['xy_mm'][0]-c['at'][0])<.5:continue
        s=1 if p['xy_mm'][0]>c['at'][0] else -1;x0=round(p['xy_mm'][0]/STEP);y0=round(p['xy_mm'][1]/STEP);end=x0
        for k in range(1,round((p['size_mm'][0]/2+ESCAPE)/STEP)+1):
            x=x0+s*k;view=copper[0,max(0,y0-3):y0+4,max(0,x-3):x+4]
            if not 0<x<W-1 or np.any((view!=0)&(view!=p['net_id'])):break
            end=x
        if end!=x0:raster(S,dict(id=0,net=p['net_id'],tramos=[((x0,y0,0),(end,y0,0),.18)],vias=[]))
    S['base']=copper.copy();S['owner'][:]=0
    label={n:ps[0]['net'] for n,ps in nets.items()}
    def span(n):
        xs=[p['xy_mm'][0] for p in nets[n]];ys=[p['xy_mm'][1] for p in nets[n]];return max(xs)-min(xs)+max(ys)-min(ys)
    # Fixed for reproduction: wide supply tracks, declared local nets, then the rest by bounding-box size.
    order=sorted((n for n in nets if label[n] not in PLANOS),key=lambda n:(0 if label[n] in ANCHOS else 1 if label[n] in LOCALES else 2,round(span(n),1),n))
    queue=deque();failed=[];beg=time.monotonic()
    def signals(group):
        for net in group:
            ps=list(nets[net]);name=label[net]
            connected=[p for p in ps if p['terminal'] in ends]
            ps=[p for p in ps if p['terminal'] not in ends]
            if not connected:connected=[ps.pop(0)]
            while ps:
                # Full-width pads first; a necked pad is a leaf, never the way to a full-width one.
                pool=[p for p in ps if p['terminal'] not in FINOS] or ps
                hosts=[q for q in connected if q['terminal'] not in FINOS] or connected
                p=min(pool,key=lambda p:min(math.dist(p['xy_mm'],q['xy_mm']) for q in hosts))
                q=min(hosts,key=lambda q:math.dist(p['xy_mm'],q['xy_mm']))
                width=min(FINOS.get(t,ANCHOS.get(name,.18)) for t in (p['terminal'],q['terminal']))
                path,_=connect(S,net,width,p,q);ps.remove(p)
                # A pad that does not fit yet still belongs to the net: it is queued for rip-up and later pads may join it.
                if path is None:queue.append(('senal',net,p,q,width))
                else:raster(S,unit(S,'senal',net,p,q,path,width))
                connected.append(p)
            if not quiet:print(name,'pendientes',len(queue),flush=True)
    # Declared links first and never ripped: the two load paths of the input switch are front copper at full width without vias.
    byterm={p['terminal']:p for p in pads};fixed=[];ends=set()
    for link in DIRECTOS:
        a=link['desde'];b=link['hasta'];p=byterm[a];q=byterm[b];net=p['net_id'];assert net==q['net_id'],(a,b)
        width=link.get('ancho_mm',ANCHOS[label[net]]);legs=[(p,q)]
        if 'paso_mm' in link:
            # A declared back-layer waypoint keeps the link out of a channel that other pins need.
            mid=dict(xy_mm=link['paso_mm'],through=True,capas=(1,),terminal='paso:'+a,net_id=net);legs=[(p,mid),(mid,q)]
        for p1,q1 in legs:
            path,_=connect(S,net,width,p1,q1,vias=link['vias'])
            if path is None:failed.append(dict(net=label[net],desde=a,hasta=b,expansiones=None));break
            u=unit(S,'directo',net,p1,q1,path,width);raster(S,u);fixed.append(S['units'].pop(u['id']))
        ends|={a,b}
    S['base']=S['copper'].copy();S['owner'][:]=0
    # Wide supply tracks need whole channels; plane stubs follow so every power pad
    # keeps a via site; the remaining signals then route around those short stubs.
    first=[n for n in order if label[n] in ANCHOS]
    signals(first)
    for net in sorted(n for n in nets if label[n] in PLANOS):
        S['propio'][net]=distance_transform_edt(S['base'][0]!=net)*STEP
        for p in sorted(nets[net],key=lambda p:(p['xy_mm'][0],p['xy_mm'][1],p['terminal'])):
            if not p['through'] and not stub(S,net,p):queue.append(('plano',net,p,None,.18))
    signals([n for n in order if n not in first])
    initial=len(queue)
    while queue:
        item=queue.popleft();done=reroute(S,item,queue)
        if done is not True:failed.append(dict(net=label[item[1]],desde=item[2]['terminal'],hasta=item[3]['terminal'] if item[3] else 'plano interior',expansiones=done or None))
        if not quiet:print('cola',len(queue),'retiradas',S['total'],'fallos',len(failed),flush=True)
    units=fixed+[S['units'][k] for k in sorted(S['units'])]
    segments=[dict(net=u['net'],a=[a[0]*STEP,a[1]*STEP],b=[b[0]*STEP,b[1]*STEP],width=w,layer='F.Cu' if a[2]==0 else 'B.Cu') for u in units for a,b,w in u['tramos']]
    vias=list({(u['net'],v):dict(net=u['net'],xy=[v[0]*STEP,v[1]*STEP]) for u in units for v in u['vias']}.values())
    summary=[dict(net=label[n],plano_interior=True,capa=CAPA_PLANO[label[n]],pads_smd_con_via=sum(u['kind']=='plano' and u['net']==n for u in units),
        vias_al_plano=len({v for u in units if u['kind']=='plano' and u['net']==n for v in u['vias']}),pads_pasantes=sum(p['through'] for p in nets[n])) for n in nets if label[n] in PLANOS]
    summary+=[dict(net=label[n],enlaces=sum(u['kind'] in ('senal','directo') and u['net']==n for u in units),ancho_mm=ANCHOS.get(label[n],.18),
        vias=len({v for u in units if u['net']==n for v in u['vias']})) for n in order]
    detail=[dict(net=label[u['net']],desde=u['p']['terminal'],hasta=u['q']['terminal'],ancho_mm=u['width'],vias=len(u['vias']),
        longitud_mm=round(sum(math.hypot(b[0]-a[0],b[1]-a[1]) for a,b,_ in u['tramos'])*STEP,2)) for u in units if u['kind'] in ('senal','directo') and label[u['net']] in ANCHOS]
    directos=[dict(desde=u['p']['terminal'],hasta=u['q']['terminal'],net=label[u['net']],ancho_mm=u['width'],vias=len(u['vias']),capas=sorted({'F.Cu' if a[2]==0 else 'B.Cu' for a,_,_ in u['tramos']}),
        longitud_mm=round(sum(math.hypot(b[0]-a[0],b[1]-a[1]) for a,b,_ in u['tramos'])*STEP,2)) for u in fixed]
    vias+=thermal
    return dict(segments=segments,vias=vias,failed=failed,termicas=len(thermal),rtn=rtn,summary=summary,directos=directos,detalle=detail,pendientes_primera_pasada=initial,retiradas=S['total'],
        planos={label[n]:n for n in nets if label[n] in PLANOS},segundos=round(time.monotonic()-beg,2))

def write(result):
    pcb=parse((EDA/'gtwind-c3-q7.kicad_pcb').read_text());pcb[:]=[v for v in pcb if not isinstance(v,list) or v[0] not in ('segment','via','zone')]
    for i,s in enumerate(result['segments']):
        a=s['a'];b=s['b'];pcb.append(parse(f'(segment (start {100+a[0]:.4f} {100+a[1]:.4f}) (end {100+b[0]:.4f} {100+b[1]:.4f}) (width {s["width"]}) (layer "{s["layer"]}") (net {s["net"]}) (tstamp {uid("track:"+str(i))}))'))
    for i,v in enumerate(result['vias']):
        x,y=v['xy'];pcb.append(parse(f'(via (at {100+x:.4f} {100+y:.4f}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net {v["net"]}) (tstamp {uid("via:"+str(i))}))'))
    # One plane per inner layer over the whole board; KiCad fills it during the native DRC step, cuts the
    # antipads of foreign holes and joins the through-hole pads by thermal spokes (vias stay solid).
    for name,net in sorted(result['planos'].items()):
        pcb.append(parse(f'(zone (net {net}) (net_name "/{name}") (layer "{CAPA_PLANO[name]}") (tstamp {uid("plano:"+name)}) (name "{name}") (hatch edge 0.5) (connect_pads thru_hole_only (clearance 0.2)) (min_thickness 0.2) (filled_areas_thickness no) (fill yes (thermal_gap {PLANO["separacion_alivio_mm"]}) (thermal_bridge_width {PLANO["ancho_radio_mm"]})) (polygon (pts (xy 100 100) (xy 185 100) (xy 185 130) (xy 100 130))))'))
    x0,y0,x1,y1=[100+v for v in TERMICA['cobre_inferior_mm']]
    pcb.append(parse(f'(zone (net {result["rtn"]}) (net_name "/UIN_RTN") (layer "B.Cu") (tstamp {uid("termica:UIN_RTN")}) (name "UIN_RTN") (hatch edge 0.5) (connect_pads yes (clearance 0.2)) (min_thickness 0.2) (filled_areas_thickness no) (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.4)) (polygon (pts (xy {x0} {y0}) (xy {x1} {y0}) (xy {x1} {y1}) (xy {x0} {y1}))))'))
    (EDA/'gtwind-c3-q7.kicad_pcb').write_text(sexpr(pcb)+'\n')

def main():
    result=route(quiet='--detalle' not in sys.argv);failed=result['failed']
    pads=json.loads((EDA/'pads-redes.json').read_text())
    dump(OUT/'ruteo.json',dict(revision='C3-Q7',capas_cobre=4,planos_interiores=CAPA_PLANO,rejilla_mm=STEP,pista_mm=.18,anchos_por_red_mm=ANCHOS,terminales_finos_mm=FINOS,enlaces_directos=result['directos'],enlaces_de_potencia=result['detalle'],alivio_termico_pasantes=True,vias_termicas=result['termicas'],cobre_rtn_inferior_mm=TERMICA['cobre_inferior_mm'],
        separacion_objetivo_mm=.15,via_mm=[.6,.3],pads=len(pads),segmentos=len(result['segments']),vias=len(result['vias']),
        pendientes_primera_pasada=result['pendientes_primera_pasada'],retiradas_y_reruteos=result['retiradas'],retiradas_max=RETIRADAS_MAX,
        enlaces=result['summary'],fallos=failed,ruteada=not failed,validacion_nativa_pendiente=True))
    if failed:
        print(json.dumps(dict(ruteo='incompleto',sin_resolver=failed),ensure_ascii=False));sys.exit(1)
    write(result)
    print(json.dumps(dict(ruteo='completo',segmentos=len(result['segments']),vias=len(result['vias']),retiradas=result['retiradas'])))
if __name__=='__main__':main()
