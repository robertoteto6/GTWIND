"""Deterministic two-layer grid router; native KiCad DRC is authoritative.

Conservative pad rectangles and 0.1 mm grid, no net-check exclusions.
Unroutable connections are reported, never silently accepted.
"""
import heapq,json,math,time
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt
from electronica_q3_base import EDA,OUT,ROOT,dump,parse,sexpr,Atom,uid
STEP=.1;W=851;H=301;CELLS=W*H

def main():
    pads=json.loads((EDA/'pads-redes.json').read_text())
    copper=np.zeros((2,H,W),dtype=np.int16)
    yy,xx=np.indices((H,W));X=xx*STEP;Y=yy*STEP
    copper[:,(X<.3)|(X>84.7)|(Y<.3)|(Y>29.7)]=-1
    for x,y in [(3,3),(3,27),(77,3),(77,27)]:copper[:,(X-x)**2+(Y-y)**2<1.7**2]=-1
    for p in pads:
        x,y=p['xy_mm'];sx,sy=p['size_mm'];mask=(abs(X-x)<=sx/2+.065)&(abs(Y-y)<=sy/2+.065)
        for l in [0,1] if p['through'] else [0]:copper[l,mask]=p['net_id'] or -1
    nets={n:[p for p in pads if p['net_id']==n] for n in sorted({p['net_id'] for p in pads if p['net_id']})}
    # Local signal networks first; wide supply networks last, with substantial
    # empty board area on the back. This ordering is fixed for reproduction.
    order=sorted(nets,key=lambda n:(0 if nets[n][0]['net'] in ('SENSE_3V3','MIST_MANDO','+12V_FAN','FAN_PERMISO','GROVE_FAULT_N','PG_LOGICA','GROVE_REQ') else 1 if nets[n][0]['net'].startswith('+5') or nets[n][0]['net']=='+3V3_LOGICA' else 2 if nets[n][0]['net']=='GND' else 3, nets[n][0]['net'].startswith('+'),len(nets[n]),n))
    pcb=parse((EDA/'gtwind-c3-q3.kicad_pcb').read_text());pcb[:]=[v for v in pcb if not isinstance(v,list) or v[0] not in ('segment','via')]
    segments=[];vias=[];failed=[];summary=[];beg=time.monotonic()
    for net in order:
        ps=nets[net];name=ps[0]['net'];width=.5 if name=='GND' or name.startswith('+12') or False else .18
        if name=='GND':
            ps.sort(key=lambda p:(p['id']!='JPOWER',p['id'] not in ('JFAN','JMIST','QLED','DCDC'),p['id']))
        connected=[ps.pop(0)];pairs=0
        while ps:
            p=ps[0] if name=='GND' else min(ps,key=lambda p:min(math.dist(p['xy_mm'],q['xy_mm']) for q in connected))
            q=min(connected,key=lambda q:math.dist(p['xy_mm'],q['xy_mm']))
            if name=='GND':
                high=('JFAN','JMIST','QLED','DCDC','JPOWER')
                width=.5 if p['id'] in high else .18
                if p['id'] in high:q=min((q for q in connected if q['id'] in high),key=lambda q:math.dist(p['xy_mm'],q['xy_mm']))
            sx,sy=[round(v/STEP) for v in p['xy_mm']];tx,ty=[round(v/STEP) for v in q['xy_mm']]
            other=(copper!=0)&(copper!=net)
            dist=np.stack([distance_transform_edt(~other[l])*STEP for l in (0,1)])
            blocked=dist<(width/2+.17+.075)
            via_blocked=(dist[0]<.3+.17+.075)|(dist[1]<.3+.17+.075)
            starts=[sy*W+sx+l*CELLS for l in ((0,1) if p['through'] else (0,))]
            goals={ty*W+tx+l*CELLS for l in ((0,1) if q['through'] else (0,))}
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
                    ng=score+cost
                    if ng<float(g[v])-1e-4:
                        g[v]=ng;prev[v]=u;heapq.heappush(heap,(ng+heuristic(nx,ny),ng,v))
                if not via_blocked[y,x]:
                    v=(1-l)*CELLS+k;ng=score+14
                    if ng<float(g[v])-1e-4:g[v]=ng;prev[v]=u;heapq.heappush(heap,(ng+heuristic(x,y),ng,v))
            if end is None:
                failed.append(dict(net=name,desde=p['terminal'],hasta=q['terminal'],expansiones=expanded));ps.remove(p);continue
            path=[];u=end
            while u!=-1:
                l=u//CELLS;k=u%CELLS;path.append((k%W,k//W,l));u=int(prev[u])
            path.reverse();line=[path[0]]
            def add_line(a,b):
                if a==b:return
                ax,ay,l=a;bx,by,_=b
                # Raster physical copper conservatively, native DRC checks exact.
                minx=max(0,min(ax,bx)-5);maxx=min(W,max(ax,bx)+6);miny=max(0,min(ay,by)-5);maxy=min(H,max(ay,by)+6)
                xs=X[miny:maxy,minx:maxx];ys=Y[miny:maxy,minx:maxx];a2=np.array([ax,ay])*STEP;b2=np.array([bx,by])*STEP;v=b2-a2
                t=np.clip(((xs-a2[0])*v[0]+(ys-a2[1])*v[1])/float(v@v),0,1)
                mask=(xs-a2[0]-t*v[0])**2+(ys-a2[1]-t*v[1])**2<=(width/2+.075)**2
                view=copper[l,miny:maxy,minx:maxx];assert not np.any(mask&(view!=0)&(view!=net)),name;view[mask]=net
                seg=dict(net=net,a=a2.tolist(),b=b2.tolist(),width=width,layer='F.Cu' if l==0 else 'B.Cu');segments.append(seg)
            for i in range(1,len(path)):
                a=path[i-1];b=path[i]
                if a[2]!=b[2]:
                    add_line(line[0],a);line=[b];x,y,_=b
                    mask=(X-x*STEP)**2+(Y-y*STEP)**2<=(.3+.075)**2
                    assert not np.any(mask&((copper[0]!=0)&(copper[0]!=net)|(copper[1]!=0)&(copper[1]!=net))),name
                    copper[:,mask]=net;vias.append(dict(net=net,xy=[x*STEP,y*STEP]));continue
                if len(line)>1:
                    d1=np.array(a[:2])-np.array(line[-2][:2]);d2=np.array(b[:2])-np.array(a[:2])
                    if d1[0]*d2[1]!=d1[1]*d2[0]:add_line(line[0],a);line=[a]
                line.append(b)
            add_line(line[0],line[-1]);ps.remove(p);connected.append(p);pairs+=1
        summary.append(dict(net=name,enlaces=pairs));print(name,pairs,'fallos',len(failed),flush=True)
    for i,s in enumerate(segments):
        a=s['a'];b=s['b'];pcb.append(parse(f'(segment (start {100+a[0]:.4f} {100+a[1]:.4f}) (end {100+b[0]:.4f} {100+b[1]:.4f}) (width {s["width"]}) (layer "{s["layer"]}") (net {s["net"]}) (tstamp {uid("track:"+str(i))}))'))
    vias=list({(v['net'],tuple(v['xy'])):v for v in vias}.values())
    for i,v in enumerate(vias):
        x,y=v['xy'];pcb.append(parse(f'(via (at {100+x:.4f} {100+y:.4f}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net {v["net"]}) (tstamp {uid("via:"+str(i))}))'))
    (EDA/'gtwind-c3-q3.kicad_pcb').write_text(sexpr(pcb)+'\n')
    dump(OUT/'ruteo.json',dict(segmentos=len(segments),vias=len(vias),enlaces=summary,fallos=failed,grid_mm=STEP,clearance_objetivo_mm=.15,segundos=round(time.monotonic()-beg,2),ruteada=not failed,validacion_nativa_pendiente=True))
    assert not failed,failed
if __name__=='__main__':main()
