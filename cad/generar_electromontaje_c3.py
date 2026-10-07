"""M11 electrical access and detachable Nano carrier, derived from M10.

No reservoir air path or nozzle is changed. Commercial bounds are conservative
candidates, not measured parts. Original M10 STL files remain immutable.
"""
import copy,json,hashlib,shutil
from pathlib import Path
import numpy as np,trimesh
import generar_montaje_c3 as m
from generar_extremos_c3 import joint,insertions
from recorridos_c3 import fillet_path,envelope
from preparar_electronica_c3 import dump,sha,ROOT
OUT=ROOT/'outputs/c3-electromontaje-20261006';SOURCE=ROOT/'outputs/c3-integracion-20261006'

def pathmesh(route,extra=0):
    meshes=[];length=0
    for s in route['tramos']:
        p,t,info=fillet_path(s['puntos_mm'],s['radio_mm']);meshes.append(envelope(p,t,route['diametro_mm']+extra));length+=info['longitud_mm']
    return m.union(*meshes),length

def main():
    c=copy.deepcopy(json.loads((ROOT/'data/c3-integracion.json').read_text()));e=json.loads((ROOT/'data/c3-electronica.json').read_text())
    c.update(revision='C3-M11',fecha='2026-10-07',salida=str(OUT.relative_to(ROOT)),electronica='C3-E1',estado='Electrónica compacta C3-E1, Nano desmontable, registros y doce rutas eléctricas sobre M10; envolventes nominales sin ensayos físicos')
    c['montaje']['fuente_geometria']=str(SOURCE.relative_to(ROOT));c['montaje']['alcance_catalogo']='Acceso al arnés, Nano desmontable, cinco fusibles y rutas eléctricas; digital sin liberación de fabricación'
    c['fuentes']=[dict(ruta=f['ruta'],sha256=f['sha256']) for f in e['fuentes_inmutables'] if 'c3-integracion' in f['ruta']]
    m.C=c;m.OUT=OUT;m.SOURCE=SOURCE;m.CAT=json.loads((SOURCE/'catalogo.json').read_text());old=m.CAT
    m.world.clear();m.groups.clear();m.refs.clear();m.fixations.clear();insertions.clear();m.load_source();m.fixations.extend(old['fijaciones'])
    # Replace the old controller references, never their parent archive.
    for n in list(m.refs):
        if n.startswith(('ref_control_COMP_','ref_control_UNO','ref_control_PCB','ref_control_USB')):del m.refs[n]
    m.refs['ref_control_PCB_C3']=m.cut(m.box((85,30,1.6),(124,10,13)),*[m.cylinder(3.2,3,(124+x,10+y,12.5)) for x,y in ((3,3),(3,27),(77,3),(77,27))])
    placements=json.loads((ROOT/'electronica/c3-e1/colocacion.json').read_text())
    for p in placements['componentes']:
        lo=p['courtyard'];height=20 if p['id']=='QLED' else 10.1 if p['id']=='DCDC' else 2
        m.refs['ref_control_COMP_'+p['id']]=m.box((lo[2]-lo[0],lo[3]-lo[1],height),(124+lo[0],10+lo[1],14.6))
    m.refs['ref_control_NANO_PCB']=m.box((45,18,1.6),(138,45,24.5))
    m.refs['ref_control_NANO_COMPONENTES']=m.box((45,13,4),(138,47.5,26.1))
    for i,y in enumerate((46.38,61.62),1):m.refs['ref_control_SOCKET_'+str(i)]=m.box((38.1,2.54,8.5),(141.45,y-1.27,16))
    m.refs['ref_control_USB_NANO']=m.box((15,10,6),(123,49,25))
    case=m.world['caja_control_seca'];carrier=m.box((53,30,3),(134,41,13))
    for k,(x,y) in enumerate(((138,43),(183,43),(138,68),(183,68)),1):
        case=m.union(case,m.box((8,8,6.5),(x-4,y-4,6.5)))
        case,carrier=joint(case,carrier,f'm11_nano_{k}','nano_a_caja',(x,y,16),(0,0,-1),10,7.1,1,y-4,
          ['suelo y tapa de caja retirados; Nano y bandeja fusibles fuera; tuercas antes de instalar soporte'])
    m.world['soporte_nano_desmontable']=carrier;m.groups['soporte_nano_desmontable']='control'
    # Service hatch above LED disconnects; the empty hatch carries no wiring.
    # Its two stages open before the wired main floor is lifted.
    for host,top,prefix,origin,size,xy in [
      ('suelo_camara_2_1',90,'suelo',(139,65),(86,40),((143,69),(221,69),(143,101),(221,101))),
      ('tapa_control',70,'caja',(149,73),(66,32),((153,77),(211,77),(153,101),(211,101)))]:
        body=m.world[host];bottom=top-4 if prefix=='suelo' else top-3
        cap=m.box((size[0]-.4,size[1]-.4,top-bottom),(origin[0]+.2,origin[1]+.2,bottom))
        body=m.cut(body,m.box((size[0],size[1],top-bottom+.2),(origin[0],origin[1],bottom-.1)))
        for k,(x,y) in enumerate(xy,1):
            body=m.union(body,m.box((8.4,8.4,8),(x-4.2,y-4.2,bottom-8)))
            body,cap=joint(body,cap,f'm11_registro_{prefix}_{k}','registro_'+prefix,(x,y,top),(0,0,-1),12,7.1,1,y-4 if k<=2 else y+4,
               ['registro sin cables retirado; tuercas cargadas en alojamiento antes del montaje'])
        m.world[host]=body;m.world['registro_'+prefix]=cap;m.groups['registro_'+prefix]='control' if prefix=='caja' else 'estructura'
    # Fifth protected branch: support the holder without resting it on electronics.
    tray=m.world['bandeja_fusibles'];tray=m.union(tray,m.box((58,16,3),(134,26,40)),m.box((8,18,3),(184,26,40)))
    tray=m.cut(tray,m.box((32,64,14),(187,45,30)),*[m.box((6,1.8,5),(x-3,y,39)) for x in (148,174) for y in (26,39.2)])
    m.world['bandeja_fusibles']=tray;m.refs['ref_control_HF5']=m.box((48.5,11,11),(138,28,43))
    # Candidate LED SM-4 pairs, separate 2-pin electrical maps within housings.
    connectors=[]
    for i,(y,z) in enumerate(zip((55,71,87,103),(32,35.2,38.4,41.6)),1):
        n=f'ref_conector_LED_{i}';m.refs[n]=m.box((30,12,8),(188,y-6,z-4))
        connectors.append(dict(id=n,tipo='JST SM 4 vías candidato',envolvente_mm=[30,12,8],centro_mm=[203,y,z],
          redes={'1':'LED_NEG_CONMUTADO','2':'+12V_LED','3':'NC','4':'NC'},desconexion_mm=[-12,0,0],
          estado='envolvente conservadora, conjunto comercial sin medir'))
    m.refs['ref_conector_FAN']=m.box((12,20,8),(270,185,30))
    connectors.append(dict(id='ref_conector_FAN',tipo='Conector 4 vías del ventilador original',envolvente_mm=[12,20,8],centro_mm=[276,195,34],desconexion_mm=[0,20,0],estado='reserva propia; ubicación original pendiente'))
    # Internal service opening enlarged for the four independently bent pairs.
    # Connector shelves are part of the case, with open strap slots.
    rack=m.box((4,64,36.5),(223,47,6.5))
    for v in connectors[:4]:
        y,z=v['centro_mm'][1:]
        shelf=m.box((40,14,2),(187,y-7,z-6))
        shelf=m.cut(shelf,*[m.box((6,1.8,3),(198,yy,z-6.5)) for yy in (y-7,y+5.2)])
        rack=m.union(rack,shelf)
    case=m.union(case,rack)
    case=m.cut(case,*[m.box((30.4,12.4,8.4),(187.8,v['centro_mm'][1]-6.2,v['centro_mm'][2]-4.2)) for v in connectors[:4]],m.box((8,64,22),(226,50,26)),m.cylinder(5.2,8,(226,84,18.5),(1,0,0)),m.cylinder(4,8,(144,121,25),(0,1,0)))
    m.world['caja_control_seca']=case
    routes=[]
    for i,oldr in enumerate(r for r in c['rutas'] if r['tipo']=='cable'):
        r=copy.deepcopy(oldr);r.update(interfaz_confirmada=False,conexion_interior_modelada=True)
        y,z=connectors[i]['centro_mm'][1:];exit=oldr['puntos_mm'][0];x=(230.6,227.4,224.2,221)[i]
        inside=[[218,y,z],[x,y,z],[x,exit[1],z],[x,exit[1],exit[2]],exit]
        r['tramos']=[dict(radio_mm=2.4,puntos_mm=inside),dict(radio_mm=8,puntos_mm=oldr['puntos_mm'])]
        r['radio_objetivo_mm']=2.4;r['origen']='Conector desmontable dentro de caja';r['destino']=oldr['destino']
        r['componentes_terminales']=[connectors[i]['id'],'ref_led_'+r['id'].split('-')[1]+'_'+r['id'].split('-')[2]]
        routes.append(r)
    def add(id,diam,points,radius,conductors,nets,terminals):
        routes.append(dict(id=id,tipo='cable',nombre=id,diametro_mm=diam,conductores=conductors,redes=nets,radio_objetivo_mm=radius,
           tramos=[dict(radio_mm=radius,puntos_mm=points)],puntos_mm=points,componentes_terminales=terminals,conexiones_fisicas_confirmadas=False,longitud_corte_mm=None))
    add('FAN',4,[[178,37,26.5],[223,37,26.5],[223,45,26.5],[223,45,18.5],[223,84,18.5],[245,84,18.5],[245,195,18.5],[276,195,18.5],[276,195,30]],2.5,4,
        ['GND','+12V_FAN','TACH_RAW','PWM_FAN'],['ref_control_PCB_C3','ref_conector_FAN'])
    add('GROVE_ORIGINAL',3,[[168,109,25],[144,109,25],[144,145,25],[112,145,25],[112,145,84],[70,145,84],[70,156,84],[70,156,80]],2, None,
        ['Cable original de excitación; no cortar ni extender'],['ref_control_GROVE_RESERVA'])
    add('MCU',5.6,[[206,32,21],[220,32,21],[220,41,21],[190,41,21],[190,72,21],[154,72,21],[154,64,21]],3.5,8,
        ['GND','+3V3_LOGICA','MIST_MANDO','LED_MANDO','FAN_PERMISO','TACH_LOGICA','PG_LOGICA','PWM_MANDO_INVERTIDO'],['ref_control_PCB_C3','ref_control_SOCKET_2'])
    add('GROVE_DRIVER',3.6,[[151,37,19],[151,37,35],[162,37,35],[162,95,35],[178,95,35],[178,99,25]],3,3,
        ['GND','+5V_MIST','MIST_SIG'],['ref_control_PCB_C3','ref_control_GROVE_RESERVA'])
    add('BUTTON',2.4,[[168.12,46.38,18.3],[168.12,42,18.3],[175,42,18.3],[175,10,18.3],[163,10,18.3],[163,10,50]],3,2,['BUTTON_SIGNAL','GND'],['ref_control_SOCKET_1','ref_control_BUTTON'])
    m.refs['ref_control_BUTTON']=m.cylinder(15,14,(163,3.2,50),(0,1,0))
    # Three reserved conductors for the panel adjustment; terminal fanout is
    # defined in the electrical map and remains a candidate on commercial parts.
    m.refs['ref_control_POT']=m.cylinder(17,7,(211,7.5,55),(0,1,0))
    m.refs['ref_control_POT_EJE']=m.cylinder(7,7.5,(211,0,55),(0,1,0))
    m.refs['ref_control_JACK12']=m.cylinder(7,12,(211,0,35),(0,1,0))
    add('POT',2.8,[[150.34,61.62,17.7],[148,61.62,17.7],[148,68.5,17.7],[148,68.5,37],[136,68.5,37],[136,20,37],[197,20,37],[197,14,37],[197,14,55],[211,14,55]],2,3,
        ['GND','+3V3_LOGICA','AJUSTE'],['ref_control_SOCKET_2','ref_control_NANO_PCB','ref_control_POT'])
    def bundle(id,diam,paths,radius,nets,terminals):
        add(id,diam,paths[0],radius,None,nets,terminals)
        routes[-1]['tramos']=[dict(radio_mm=radius,puntos_mm=p) for p in paths]
        routes[-1]['criterio_longitud']='Suma de tramos de reserva de mazo ramificado; no longitud de un conductor'
        routes[-1]['mazo_ramificado']=True
    m.refs['ref_control_DCTRL']=m.cylinder(4.2,10,(183,114,63),(1,0,0))
    ys=[33.5,51.5,67.5,83.5,99.5]
    power=[[[211,12,35],[211,19,35],[211,19,63],[132,19,63],[132,99.5,63]],
      [[127,25,24],[123.8,25,24],[123.8,25,63],[198,25,63],[198,114,63]],
      [[198,114,63],[172,114,63],[172,114,29],[172,66,29],[178.28,66,29],[178.28,66,19],[178.28,61.62,19]]]
    for y in ys:
        power.extend([[[132,y-3,63],[132,y-3,48.5],[138,y-3,48.5]],[[186.5,y-2,48.5],[198,y-2,48.5],[198,y-2,63]]])
    bundle('ALIMENTACION',4.8,power,3,
      ['GND','+12V_PRE_F12','+12V_FUSIBLE','+12V_FAN_PRE_CORTE','+12V_BUCK','+12V_LED','+12V_CTRL'],
      ['ref_control_JACK12','ref_control_DCTRL','ref_control_PCB_C3','ref_control_NANO_PCB','ref_control_SOCKET_2',*[n for n in m.refs if n.startswith('ref_control_HF')]])
    led=[[[134,37,24],[125,37,24],[125,37,57.2],[190,37,57.2],[190,103,57.2]]]
    led += [[[190,v['centro_mm'][1],57.2],[190,v['centro_mm'][1],v['centro_mm'][2]]] for v in connectors[:4]]
    bundle('LED_INTERIOR',4.8,led,3,['+12V_LED','LED_NEG_CONMUTADO'],['ref_control_PCB_C3',*[v['id'] for v in connectors[:4]]])
    # Tubes retain their complete M10 envelopes byte-for-byte in the scene.
    for r in routes:
        try:
            v,l=pathmesh(r);r['longitud_centrolinea_mm']=l;v.visual.vertex_colors=[222,158,52,255];m.refs['ref_recorrido_'+r['id']]=v
        except ValueError as error:r['error_geometria']=str(error)
    # The passages follow explicit cable envelopes and keep nominal 0.2 mm radial clearance.
    for r in routes:
        if r['id'].startswith('LED-') or r['id']=='FAN':
            probe,_=pathmesh(r,.4);case=m.cut(case,probe)
    m.world['caja_control_seca']=case
    # The original transducer cable remains Ø3 mm; the M11 pass is enlarged.
    m.world['campana_deposito']=m.cut(m.world['campana_deposito'],m.cylinder(3.8,12,(70,156,72)))
    c['rutas_electricas']=routes;c['conectores']=connectors;c['rutas']=routes;c['soporte_nano']='Placa extraíble sobre dos zócalos 15 vías; alturas candidatas sin componentes medidos'
    c['alimentacion_banco']='N16R8 externo por USB, no usar el VIN 12 V del Nano en placa de banco sin identificar'
    dump(ROOT/'data/c3-electromontaje.json',c);m.export()
    cat=json.loads((OUT/'catalogo.json').read_text());changed={'caja_control_seca.stl','tapa_control.stl','suelo_camara_2_1.stl','bandeja_fusibles.stl','campana_deposito.stl'}
    sourceparts={p['archivo']:p for p in old['piezas']};sourceinstances={p['id']:p for p in old['instancias']};same=[]
    for p in cat['piezas']:
        if p['archivo'] in sourceparts and p['archivo'] not in changed:
            shutil.copyfile(SOURCE/'3d'/p['archivo'],OUT/'3d'/p['archivo']);p.update(sourceparts[p['archivo']]);same.append(p['archivo'])
    for p in cat['instancias']:
        if p['pieza']+'.stl' in same:p.update(sourceinstances[p['id']])
    for k in ('boquillas_desmontables','guias_partidas','pasos_servicios','modulos_inferiores','cubierta_transparente','juntas_extremos','retenedores_led','peines_organizacion'):cat[k]=old[k]
    cat.update(piezas_m10_identicas=same,rutas_electricas=routes,conectores=connectors,inserciones_tuercas=insertions,electronica='C3-E1',fabricacion_liberada=False,ensayos_fisicos=0)
    dump(OUT/'catalogo.json',cat)
if __name__=='__main__':main()
