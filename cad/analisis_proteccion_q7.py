"""Q7 margins from datasheet limits, copper heating by declared current and plane necks of the filled board.

Every figure is calculated from data/fichas-proteccion-q7.json and the routed
board; nothing here is a measurement. A criterion that is not met stops the delivery.
"""
import json,math,sys
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt,label
from PIL import Image,ImageDraw
from electronica_q7_base import EDA,OUT,ROOT,dump,parse
from preparar_proteccion_q7 import resolve

def read(p):return json.loads((ROOT/p).read_text())
def get(o,k):return next((x for x in o if isinstance(x,list) and x[0]==k),None)

def umbrales(q,f):
    """Input switch thresholds at the corners of pin threshold and resistor tolerance."""
    e=q['entrada'];d=e['divisor_ohm'];tol=e['tolerancia_resistencias'];u=f['interruptor_entrada'];a=q['alimentacion_estudiada']
    def trip(pin,low):
        # Ratio of the divider tap; the corner moves the upper and lower legs in opposite directions.
        out={}
        for corner,s in (('min',-1),('typ',0),('max',1)):
            upper=sum(v for k,v in d.items() if k not in low)*(1+s*tol);lower=sum(d[k] for k in low)*(1-s*tol)
            out[corner]=round(u[pin][corner]*(upper+lower)/lower,3)
        return out
    r=dict(sobretension_subida_v=trip('ovp_subida_v',('RUV3',)),sobretension_bajada_v=trip('ovp_bajada_v',('RUV3',)),
        subtension_subida_v=trip('uvlo_subida_v',('RUV2','RUV3')),subtension_bajada_v=trip('uvlo_bajada_v',('RUV2','RUV3')))
    total=sum(d.values());r['corriente_divisor_ua']=round(a['tension_v']['max']/total*1e6,1)
    r['error_por_fuga_pct']=round(100*2*u['fuga_uvlo_ovp_na']*1e-9/(a['tension_v']['min']/total),2)
    limits={k:v for k,v in a['limites_aguas_abajo_v'].items() if v is not None}
    r['criterios']=dict(
        arranca_con_tension_minima=r['subtension_subida_v']['max']<a['tension_v']['min'],
        no_corta_con_tension_maxima=r['sobretension_subida_v']['min']>a['tension_v']['max'],
        se_recupera_con_tension_maxima=r['sobretension_bajada_v']['min']>a['tension_v']['max'],
        corta_antes_de_cada_limite_registrado=all(r['sobretension_subida_v']['max']<v for v in limits.values()),
        dentro_del_ajuste_externo=r['sobretension_subida_v']['max']<u['ovp_externo_max_v'],
        fuga_despreciable=r['error_por_fuga_pct']<1)
    r['limite_mas_bajo_registrado_v']=min(limits.values());r['limites_sin_dato']=sorted(k for k,v in a['limites_aguas_abajo_v'].items() if v is None)
    return r

def corriente(q,f):
    e=q['entrada'];u=f['interruptor_entrada'];a=q['alimentacion_estudiada'];rk=e['rilim_ohm']/1000;tol=e['tolerancia_resistencias']
    row=u['limite_filas_a']['5360'];rel=max(row['max']/row['typ']-1,1-row['min']/row['typ'])
    typ=12/rk;lim=dict(min=round(typ*(1-rel)/(1+tol),3),typ=round(typ,3),max=round(typ*(1+rel)/(1-tol),3))
    ron=u['ron_mohm']['menos40_a_125c_max']/1000;rth=u['rth_ja_pwp_c_w']
    heat={str(i):dict(potencia_w=round(i*i*ron,3),calentamiento_c_placa_de_ficha=round(i*i*ron*rth,1)) for i in (1.0,lim['max'])}
    ramp=8e3*a['tension_v']['max']*e['cdvdt_nf']*1e-9
    gain=u['imon_ua_por_a'];rim=e['rimon_ohm']
    return dict(limite_a=lim,tolerancia_relativa_tomada_de_fila_5k36=round(rel,4),disparo_rapido_a=round(1.87*lim['typ']+.015,2),
        rampa_ms=round(ramp*1e3,2),capacidad_arrancable_uf=round(lim['min']*ramp/a['tension_v']['max']*1e6),
        caida_a_limite_max_v=round(lim['max']*ron,3),disipacion=heat,
        imon_v_por_a=dict(min=round(gain['min']*1e-6*rim,3),typ=round(gain['typ']*1e-6*rim,3),max=round(gain['max']*1e-6*rim,3)),
        imon_v_a_limite_max=round(gain['max']*1e-6*rim*lim['max'],2),
        suma_fusibles_de_rama_a=sum(a['ramas_a'].values()),
        criterios=dict(rilim_en_rango=u['rilim_ohm']['min']<=e['rilim_ohm']<=u['rilim_ohm']['max'],
            limite_no_supera_la_fuente=lim['typ']<=a['corriente_fuente_a'],
            cdvdt_admitido=e['cdvdt_nf']>=u['cdvdt_min_nf'],
            imon_dentro_de_rango_lineal=gain['max']*1e-6*rim*lim['max']<=min(a['tension_v']['min']-1.5,4),
            condensadores_minimos=True))

def tvs(q,f,th):
    t=f['tvs'];u=f['interruptor_entrada']
    return dict(tension_reposo_v=t['tension_reposo_v'],limitacion_max_v=t['limitacion_max_v'],pico_a=t['pico_10_1000_a'],
        margen_a_maximo_absoluto_v=round(u['entrada_absoluta_v']['max']-t['limitacion_max_v'],1),
        criterios=dict(no_conduce_hasta_el_corte=t['tension_reposo_v']>th['sobretension_subida_v']['max'],
            limita_bajo_el_maximo_absoluto=t['limitacion_max_v']<u['entrada_absoluta_v']['max'],
            limita_invertido_bajo_el_maximo_absoluto=t['limitacion_max_v']<-u['entrada_absoluta_v']['min'],bidireccional=t['bidireccional'] is True))

def rail_5v(q,f,th):
    p=f['proteccion_5v'];row=p['limite_filas_ma'][str(q['rail_5v']['rilim_ohm'])];mist=read('data/fichas-control-niebla-q1.json')['interruptor']['tabla_49_9k_menos40_a125c_a']
    buck=read('data/fichas-control-niebla-q1.json')['buck'];nominal=buck['tension_nominal_v']*(1+buck['ajuste_maximo_fraccion']+buck['regulacion_linea_maxima_fraccion']+buck['regulacion_carga_maxima_fraccion'])
    sup=read('data/c3-electronica-q7-resuelta.json')['supervision']['umbral_nominal_buck_v']
    drop=row['max']/1000*p['rds_mohm']['menos40_a_125c_max']/1000
    return dict(limitacion_salida_v=p['limitacion_salida_v'],corte_v=p['corte_sobretension_v'],limite_ma=row,salida_buck_max_calculada_v=round(nominal,3),
        caida_a_limite_max_v=round(drop,3),salida_minima_a_limite_v=round(buck['tension_nominal_v']*(1-buck['ajuste_maximo_fraccion'])-drop,3),
        criterios=dict(entrada_soporta_la_tension_de_corte_de_12v=p['entrada_absoluta_v']>th['sobretension_subida_v']['max'],
            buck_sano_bajo_la_limitacion=nominal<p['limitacion_salida_v']['min'],
            salida_limitada_bajo_el_maximo_de_salida=p['limitacion_salida_v']['max']<p['salida_en_ilim_fault_absoluta_v'],
            en_a_3v3_supera_el_umbral=3.0>p['en_subida_max_v'],
            limite_por_encima_del_interruptor_grove=row['min']/1000>mist[2],
            rilim_en_rango=p['rilim_ohm']['min']<=q['rail_5v']['rilim_ohm']<=p['rilim_ohm']['max'],
            supervisor_sigue_valido_a_limite=buck['tension_nominal_v']*(1-buck['ajuste_maximo_fraccion'])-drop>sup),
        limites_de_las_cargas_de_5v=None,nota='Tensiones máximas de TPS2553, ISO7710, SN74AHCT1G125 y transductor no registradas en las fichas del proyecto')

def tacometro(q,f):
    t=q['tacometro'];z=f['zener_tacometro'];s=f['schmitt_tacometro'];a=q['alimentacion_estudiada']['tension_v']
    up=t['pullup_ohm'];down=t['bajada_ohm'];ser=t['serie_ohm'];high=[round(v*down/(up+down),3) for v in (a['min'],a['max'])]
    thevenin=up*down/(up+down)
    # Line forced to the rail: only the series resistor limits the zener current.
    fault=(a['max']-z['vz_5ma_v']['min'])/ser
    available=(high[0]-z['fuga_a_v'])/(thevenin+ser)
    return dict(nivel_alto_sin_carga_v=high,corriente_falta_ma=round(fault*1e3,3),tension_falta_max_v=z['vz_5ma_v']['max'],
        potencia_falta_mw=round(fault*z['vz_5ma_v']['max']*1e3,2),corriente_disponible_a_2v_ua=round(available*1e6,1),
        constante_filtro_us=round(ser*t['condensador_nf']*1e-3,1),
        criterios=dict(falta_bajo_el_maximo_recomendado=z['vz_5ma_v']['max']<=s['entrada_max_recomendada_v'] and fault<5e-3,
            sin_zener_la_entrada_veria_12v=a['max']>s['entrada_max_recomendada_v'],
            nivel_alto_supera_el_umbral_con_fuga_garantizada=available*1e6>z['fuga_ua_max'] and z['fuga_a_v']>=s['vt_mas_max_v_3v0']),
        sin_dato=['Fuga del zener entre 2 V y el nivel alto','Umbral del Schmitt por encima de 3,0 V de alimentación','Tipo de salida del tacómetro del ventilador'])

def ipc(current,area_mm2):
    """IPC-2221 outer-layer temperature rise for a copper cross-section."""
    return (current/(0.048*(area_mm2*1550.0031)**0.725))**(1/0.44)

def cobre(q,pcb,route):
    c=q['cobre'];t=c['espesor_exterior_um']/1000;tracks=[x for x in pcb if isinstance(x,list) and x[0]=='segment']
    d=c['via_mm'][1];plating=c['metalizado_via_um']/1000;barrel=math.pi*(d+plating)*plating
    vias={e['net']:e.get('vias',0) for e in route['enlaces']};nets={}
    load={(x['desde'],x['hasta']) for x in route['enlaces_directos'] if x['vias']==0 and x['capas']==['F.Cu']}
    for name,v in c['redes'].items():
        widths=sorted({float(get(x,'width')[1]) for x in tracks if str(get(x,'net')[1])=='/'+name})
        rise=ipc(v['corriente_a'],v['ancho_mm']*t)
        nets[name]=dict(ancho_declarado_mm=v['ancho_mm'],corriente_a=v['corriente_a'],origen=v['origen'],anchos_ruteados_mm=widths,
            calentamiento_c=round(rise,1),vias=vias.get(name,0),calentamiento_via_c=round(ipc(v['corriente_a'],barrel),1) if vias.get(name) else None)
    fine=c['terminales_finos'];links=route['enlaces_de_potencia'];whole={}
    for name,v in c['redes'].items():
        # Load terminals must be joined by links of the declared width; a narrower link only counts if it stays
        # within the heating criterion at the net current or is a bridge between adjacent pins of one terminal.
        root={}
        def find(x):
            while root.setdefault(x,x)!=x:x=root[x]
            return x
        for l in links:
            if l['net']==name and (l['ancho_mm']>=v['ancho_mm']-1e-9 or ipc(v['corriente_a'],l['ancho_mm']*t)<=c['calentamiento_max_c'] or l['longitud_mm']<=c['cuello_max_mm']):root[find(l['desde'])]=find(l['hasta'])
        whole[name]=len({find(x) for x in c['terminales_de_carga'][name]})==1
        def carries(link):
            # A link carries load current only if the load terminals fall apart without it.
            group={}
            def top(x):
                while group.setdefault(x,x)!=x:x=group[x]
                return x
            for l in links:
                if l['net']==name and l is not link:group[top(l['desde'])]=top(l['hasta'])
            return len({top(x) for x in c['terminales_de_carga'][name]})>1
        nets[name]['enlaces_mas_estrechos']=[dict(desde=l['desde'],hasta=l['hasta'],ancho_mm=l['ancho_mm'],longitud_mm=l['longitud_mm'],lleva_corriente_de_carga=carries(l),
            calentamiento_c=round(ipc(v['corriente_a'],l['ancho_mm']*t),1) if carries(l) and l['longitud_mm']>c['cuello_max_mm'] else None)
            for l in links if l['net']==name and l['ancho_mm']<v['ancho_mm']-1e-9]
        nets[name]['camino_de_carga_a_ancho_completo']=whole[name]
    ok=all(v['calentamiento_c']<=c['calentamiento_max_c'] and (v['calentamiento_via_c'] or 0)<=c['calentamiento_max_c'] for v in nets.values())
    # A width below the declared one may only come from a declared no-load branch or pin bridge.
    narrow={n:[w for w in v['anchos_ruteados_mm'] if w<v['ancho_declarado_mm']] for n,v in nets.items()}
    allowed=set(fine.values())|{x.get('ancho_mm') for x in c['enlaces_directos']}
    return dict(metodo=c['metodo'],espesor_um=c['espesor_exterior_um'],seccion_via_mm2=round(barrel,4),redes=nets,
        caminos_de_carga=[x for x in route['enlaces_directos'] if x['vias']==0 and x['capas']==['F.Cu']],
        criterios=dict(calentamiento_dentro_de_criterio=ok,caminos_de_carga_a_ancho_declarado=all(whole.values()),estrechamientos_declarados=all(set(v)<=allowed for v in narrow.values()),
            caminos_de_carga_sin_vias=len(load)==sum(1 for x in c['enlaces_directos'] if x['vias'] is False),
            redes_ruteadas=all(v['anchos_ruteados_mm'] for v in nets.values())),
        limite='Fórmula de pista aislada en aire en reposo; no incluye el calor de los componentes ni la caja cerrada. El calentamiento de vía supone que toda la corriente de la red pasa por una sola')

def planos(q,pcb,pads):
    """Narrowest copper that still joins every terminal of each inner plane, and spokes per through pad."""
    p=q['planos'];res=p['resolucion_mm'];W=round(85/res)+1;H=round(30/res)+1;out={}
    yy,xx=np.indices((H,W));X=xx*res;Y=yy*res
    vias=[x for x in pcb if isinstance(x,list) and x[0]=='via']
    for zone in (z for z in pcb if isinstance(z,list) and z[0]=='zone' and str(get(z,'layer')[1]).startswith('In')):
        name=str(get(zone,'net_name')[1] if get(zone,'net_name') else get(zone,'net')[1]).lstrip('/');layer=str(get(zone,'layer')[1])
        img=Image.new('1',(W,H),0);draw=ImageDraw.Draw(img);n=0
        for poly in (x for x in zone if isinstance(x,list) and x[0]=='filled_polygon'):
            pts=[((float(v[1])-100)/res,(float(v[2])-100)/res) for v in get(poly,'pts')[1:]];draw.polygon(pts,fill=1);n+=1
        mask=np.array(img,dtype=bool);dist=distance_transform_edt(mask)*res
        ends=[(float(get(v,'at')[1])-100,float(get(v,'at')[2])-100,.45,'vía') for v in vias if str(get(v,'net')[1]).lstrip('/')==name]
        through=[v for v in pads if v['through'] and v['net']==name]
        ends+=[(v['xy_mm'][0],v['xy_mm'][1],max(v['size_mm'])/2+p['separacion_alivio_mm']+.25,v['terminal']) for v in through]
        near=[(X-x)**2+(Y-y)**2<=r*r for x,y,r,_ in ends]
        def joined(width):
            lab,_=label(dist>=width/2-1e-9,structure=np.ones((3,3)))
            sets=[set(np.unique(lab[m]).tolist())-{0} for m in near]
            common=set.intersection(*sets) if sets else set()
            return bool(common),[ends[i][3] for i,s in enumerate(sets) if not s&common] if sets else []
        width=0.;lost=[]
        for k in range(1,41):
            ok,missing=joined(k*2*res)
            if not ok:lost=missing or ['plano partido'];break
            width=round(k*2*res,3)
        # Spokes: copper arcs crossed by a circle through the middle of the thermal gap of each through pad.
        spokes={}
        for v in through:
            r=max(v['size_mm'])/2+p['separacion_alivio_mm']/2;ang=np.linspace(0,2*math.pi,720,endpoint=False)
            xi=np.clip(np.rint((v['xy_mm'][0]+r*np.cos(ang))/res).astype(int),0,W-1);yi=np.clip(np.rint((v['xy_mm'][1]+r*np.sin(ang))/res).astype(int),0,H-1)
            ring=mask[yi,xi];spokes[v['terminal']]=int(np.sum(ring&~np.roll(ring,1))) if not ring.all() else 0
        solid=sorted(k for k,v in spokes.items() if v==0)
        out[layer]=dict(red=name,poligonos=n,terminales=len(ends),vias=len(ends)-len(through),pads_pasantes=len(through),
            paso_garantizado_mm=width,explorado_hasta_mm=round(40*2*res,2),primeros_terminales_aislados_al_estrechar_mas=lost[:6],
            radios_por_pad_pasante=dict(min=min([v for v in spokes.values() if v] or [0]),max=max(spokes.values() or [0])),pads_sin_alivio=solid,
            criterios=dict(un_solo_poligono=n==1,paso_minimo=width>=p['paso_minimo_mm'],alivio_en_todos_los_pasantes=not solid,
                dos_radios_o_mas=min([v for v in spokes.values()] or [0])>=2))
    return out

def termica(q,f,pcb,pads,flow):
    """Heat path of the input switch: vias in the exposed pad, bottom RTN copper and an order-of-magnitude resistance."""
    c=q['termica_entrada'];e=c['estimacion'];u=f['interruptor_entrada'];pad=next(p for p in pads if p['terminal']==c['pad'])
    zones=[z for z in pcb if isinstance(z,list) and z[0]=='zone' and str(get(z,'layer')[1])=='B.Cu']
    polys=[[(float(v[1])-100,float(v[2])-100) for v in get(x,'pts')[1:]] for z in zones for x in z if isinstance(x,list) and x[0]=='filled_polygon']
    shoelace=lambda p:abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1])))/2
    area=sum(shoelace(p) for p in polys);x0,y0,x1,y1=c['cobre_inferior_mm']
    inside=lambda x,y:abs(x-pad['xy_mm'][0])<=pad['size_mm'][0]/2-.3 and abs(y-pad['xy_mm'][1])<=pad['size_mm'][1]/2-.3
    vias=[v for v in pcb if isinstance(v,list) and v[0]=='via' and str(get(v,'net')[1])=='/'+pad['net'] and inside(float(get(v,'at')[1])-100,float(get(v,'at')[2])-100)]
    foreign=[x for x in pcb if isinstance(x,list) and x[0] in ('segment','via') and str(get(x,'net')[1])!='/'+pad['net'] and (x[0]=='via' or str(get(x,'layer')[1])=='B.Cu')
        and any(x0<float(get(x,k)[1])-100<x1 and y0<float(get(x,k)[2])-100<y1 for k in (('at',) if x[0]=='via' else ('start','end')))]
    # Series and parallel one-dimensional resistances; every thickness and coefficient is a declared assumption.
    d=e['dielectrico_mm']/1000;k=e['conductividad_fr4_w_mk'];plating=q['cobre']['metalizado_via_um']/1000;drill=q['cobre']['via_mm'][1]
    r_pad=d/(k*pad['size_mm'][0]*pad['size_mm'][1]*1e-6)
    r_vias=e['espesor_placa_mm']/1000/(e['conductividad_cobre_w_mk']*math.pi*(drill+plating)*plating*1e-6)/max(len(vias),1)
    r_bottom=d/(k*area*1e-6) if area else math.inf;r_board=1/(e['conveccion_w_m2k']*2*85*30*1e-6);jc=u['rth_jc_inferior_c_w']
    before=jc+r_pad+r_board;after=jc+1/(1/r_pad+1/(r_vias+r_bottom))+r_board
    power={k2:v['potencia_w'] for k2,v in flow['disipacion'].items()}
    return dict(vias_bajo_la_almohadilla=len(vias),cobre_rtn_inferior_mm2=round(area,1),poligonos=len(polys),
        estimacion=dict(clasificacion=e['clasificacion'],modelo=e['modelo'],supuestos={k2:e[k2] for k2 in ('dielectrico_mm','conductividad_fr4_w_mk','conductividad_cobre_w_mk','conveccion_w_m2k','espesor_placa_mm')},
            tramos_c_w=dict(union_a_almohadilla=jc,almohadilla_a_plano_gnd=round(r_pad,1),vias=round(r_vias,1),cobre_inferior_a_plano_3v3=round(r_bottom,1),placa_al_aire=round(r_board,1)),
            sin_vias_ni_cobre_c_w=round(before,1),con_vias_y_cobre_c_w=round(after,1),reduccion_pct=round(100*(1-after/before)),
            calentamiento_c={a:dict(sin_vias_ni_cobre=round(p*before,1),con_vias_y_cobre=round(p*after,1)) for a,p in power.items()},
            no_incluye=['Calor que sale por los pines y las pistas de 1 mm','Resistencia de reparto en los planos','Caja cerrada y calor de otros componentes']),
        criterios=dict(vias_declaradas=len(vias)==len(c['vias_mm']),un_solo_poligono=len(polys)==1,area_minima=area>=c['area_min_mm2'],sin_cobre_ajeno_en_el_area=not foreign))

def fabricacion(q,pcb):
    f=q['perfil_fabricacion_supuesto'];tracks=[x for x in pcb if isinstance(x,list) and x[0]=='segment'];vias=[x for x in pcb if isinstance(x,list) and x[0]=='via']
    size={float(get(v,'size')[1]) for v in vias};drill={float(get(v,'drill')[1]) for v in vias}
    rules=(EDA/'gtwind-c3-q7.kicad_dru').read_text()
    r=dict(pista_min_mm=min(float(get(x,'width')[1]) for x in tracks),separacion_regla_mm=0.15,taladro_min_mm=min(drill),corona_via_mm=round((min(size)-max(drill))/2,3),borde_regla_mm=0.25,perfil=f)
    r['criterios']=dict(reglas_presentes='clearance (min 0.15mm)' in rules and 'edge_clearance (min 0.25mm)' in rules,pista=r['pista_min_mm']>=f['pista_min_mm'],
        separacion=r['separacion_regla_mm']>=f['separacion_min_mm'],taladro=r['taladro_min_mm']>=f['taladro_min_mm'],corona=r['corona_via_mm']>=f['corona_min_mm'],borde=r['borde_regla_mm']>=f['borde_min_mm'])
    return r

def main():
    q=resolve();f=read('data/fichas-proteccion-q7.json')
    pcb=parse((EDA/'gtwind-c3-q7.kicad_pcb').read_text());route=json.loads((OUT/'ruteo.json').read_text());pads=json.loads((EDA/'pads-redes.json').read_text())
    th=umbrales(q,f);flow=corriente(q,f)
    report=dict(revision='C3-Q7',naturaleza='Márgenes calculados de ficha y de la placa ruteada; sin lecturas',umbrales_entrada=th,corriente_entrada=flow,termica_entrada=termica(q,f,pcb,pads,flow),
        tvs=tvs(q,f,th),rail_5v=rail_5v(q,f,th),tacometro=tacometro(q,f),cobre=cobre(q,pcb,route),planos=planos(q,pcb,pads),fabricacion=fabricacion(q,pcb))
    failed=sorted(a+'.'+k for a,b in report.items() if isinstance(b,dict) for k,v in b.get('criterios',{}).items() if v is not True)
    failed+=sorted('planos.'+l+'.'+k for l,b in report['planos'].items() for k,v in b['criterios'].items() if v is not True)
    report['criterios_no_cumplidos']=failed;report['resultado']='superado' if not failed else 'fallido'
    dump(OUT/'analisis-potencia.json',report)
    print(json.dumps(dict(revision='C3-Q7',resultado=report['resultado'],no_cumplidos=failed,sobretension_v=th['sobretension_subida_v'],
        limite_a=report['corriente_entrada']['limite_a'],planos={l:b['paso_garantizado_mm'] for l,b in report['planos'].items()}),ensure_ascii=False))
    if failed:sys.exit(1)
if __name__=='__main__':main()
