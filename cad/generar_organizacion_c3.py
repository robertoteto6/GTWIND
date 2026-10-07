"""M8: split organisers on the removable floor, without complete harnesses.

Local Ø2.4 cable-bundle and 4/2 tube references verify comb clearances only.
No circuit assignment, routing, connector fit, strain relief or seal claimed.
"""
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np

import generar_montaje_c3 as m
from generar_extremos_c3 import joint,insertions

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-organizacion.json').read_text())
m.C=C;m.OUT=ROOT/C['salida'];m.SOURCE=ROOT/C['montaje']['fuente_geometria']
m.CAT=json.loads((m.SOURCE/'catalogo.json').read_text())
combs=[]


def cable_comb(suffix,mirror=False):
    body=m.box((32,36,5),(177,20,71));cap=m.box((32,36,5),(177,20,76))
    for x in (176,210):body=m.union(body,m.box((12,12,15),(x-6,18,71)))
    for x in (176.8,203.8):cap=m.cut(cap,m.box((5.4,10.4,5.2),(x,19.8,75.9)))
    slots=[]
    for i,y in enumerate((32,36,40,44),1):
        bore=m.cylinder(3,34,(176,y,76),(1,0,0));body=m.cut(body,bore);cap=m.cut(cap,bore)
        reference=m.cylinder(2.4,32,(177,y,76),(1,0,0))
        slots.append((i,y,reference))
    body.apply_translation((0,8,0));cap.apply_translation((0,8,0))
    for _,_,ref in slots:ref.apply_translation((0,8,0))
    slots=[(i,y+8,ref) for i,y,ref in slots]
    if mirror:
        # Reflect around the rear/front centre plane while keeping mesh winding.
        matrix=np.diag([1,-1,1,1]);matrix[1,3]=240
        body.apply_transform(matrix);cap.apply_transform(matrix)
        for _,_,ref in slots:ref.apply_transform(matrix)
    return body,cap,slots


def main():
    m.load_source();m.fixations.extend(m.CAT['fijaciones'])
    for f in m.fixations:
        if f['grupo']=='zocalos_a_suelo':
            f['acceso_requiere']=f['acceso_requiere']+['cargar tuercas de zócalos antes de instalar peines M8']
    deck=m.union(*[v for n,v in m.world.items() if n.startswith('suelo_camara_')])
    for suffix,mirror in (('frontal',False),('trasero',True)):
        body,cap,slots=cable_comb(suffix,mirror)
        by=208 if mirror else 32
        for k,x in enumerate((176,210),1):
            body,deck=joint(body,deck,f'peine_{suffix}_{k}','peines_a_suelo',
                (x,by,90),(0,0,-1),16,11.1,1,214 if mirror else 26,
                ['suelo completo retirado y en banco','tuercas cargadas antes de montar peine'])
        for k,y in enumerate((206,182) if mirror else (34,58),1):
            body,cap=joint(body,cap,f'tapa_peine_{suffix}_{k}','tapas_a_peines',
                (193,y,81),(0,0,-1),10,6.1,0,170 if k==1 else 209,
                ['peine retirado del suelo y en banco','tapa retirada para cargar tuercas'])
        name='peine_cables_'+suffix;capname='tapa_peine_'+suffix
        m.world[name]=body;m.groups[name]='estructura';m.world[capname]=cap;m.groups[capname]='estructura'
        references=[]
        for i,y,ref in slots:
            key=f'ref_organizacion_cable_{suffix}_{i}';ref.visual.vertex_colors=[222,157,76,255];m.refs[key]=ref
            references.append(dict(id=key,canal=i,diametro_nominal_mm=2.4,
                centro_mm=[193,240-y if mirror else y,76],eje='X',longitud_local_mm=32,red_asignada=None))
        combs.append(dict(id=name,tapa=capname,tipo='cables',canales=4,
            diametro_paso_mm=3,referencias=references,apoyo_inferior_mm=71,
            condicion='Referencias de mazos locales, sin señales ni conexiones asignadas'))

    body=m.box((68,36,5),(36,95,61));cap=m.box((68,36,5),(36,95,66))
    for x in (36,104):body=m.union(body,m.box((12,12,15),(x-6,108,61)))
    for x in (35.8,97.8):cap=m.cut(cap,m.box((6.4,12.4,5.2),(x,107.8,65.9)))
    references=[]
    for i,x in enumerate((60,66,72,78,84),1):
        bore=m.cylinder(4.6,38,(x,94,66),(0,1,0));body=m.cut(body,bore);cap=m.cut(cap,bore)
        ref=m.cut(m.cylinder(4,36,(x,95,66),(0,1,0)),m.cylinder(2,36.2,(x,94.9,66),(0,1,0)))
        ref.visual.vertex_colors=[116,191,216,150];key=f'ref_organizacion_tubo_{i}';m.refs[key]=ref
        references.append(dict(id=key,canal=i,diametro_nominal_mm=4,interior_mm=2,
            centro_mm=[x,113,66],eje='Y',longitud_local_mm=36,conexion_asignada=None))
    beam=m.world['puente_suelo_central_1']
    for k,x in enumerate((36,104),1):
        body,beam=joint(body,beam,f'peine_tubos_{k}','peines_a_suelo',
            (x,114,90),(0,0,-1),25,21.1,0,x-6 if k==1 else x+6,
            ['suelo completo en banco','mástil central y sus tubos retirados','tuercas cargadas antes de montar peine'])
        deck=m.cut(deck,m.frustum_profile((x,114,90),(0,0,-1),27,True))
    m.world['puente_suelo_central_1']=beam
    for k,(x,y) in enumerate(((54,101),(92,125)),1):
        body,cap=joint(body,cap,f'tapa_peine_tubos_{k}','tapas_a_peines',
            (x,y,71),(0,0,-1),10,6.1,1,95 if k==1 else 131,
            ['peine retirado del suelo y en banco','tapa retirada para cargar tuercas'])
    m.world['peine_tubos']=body;m.groups['peine_tubos']='aire'
    m.world['tapa_peine_tubos']=cap;m.groups['tapa_peine_tubos']='aire'
    combs.append(dict(id='peine_tubos',tapa='tapa_peine_tubos',tipo='tubos',canales=5,
        diametro_paso_mm=4.6,referencias=references,apoyo_inferior_mm=61,
        condicion='Referencias locales 4/2, sin alimentación ni retención axial completas'))
    m.split_xy('suelo_camara',deck);m.export()
    catalog=json.loads((m.OUT/'catalogo.json').read_text())
    old_parts={p['archivo']:p for p in m.CAT['piezas']};unchanged=set()
    for p in catalog['piezas']:
        if p['archivo'] in old_parts and not p['archivo'].startswith(('suelo_camara_','puente_suelo_central_1.')):
            shutil.copyfile(m.SOURCE/'3d'/p['archivo'],m.OUT/'3d'/p['archivo'])
            p.update(old_parts[p['archivo']]);unchanged.add(p['archivo'])
    old_instances={i['id']:i for i in m.CAT['instancias']}
    for i in catalog['instancias']:
        if i['pieza']+'.stl' in unchanged:i.update(old_instances[i['id']])
    for key in ('cubierta_transparente','muestra_zocalo_fuera_montaje','inserciones_tuercas_extremos',
                'juntas_extremos','inserciones_tuercas_servicios','pasos_servicios','muestra_pie_mastil_fuera_montaje',
                'inserciones_tuercas_modulos','modulos_inferiores','muestra_anclaje_modulo_fuera_montaje',
                'inserciones_tuercas_retencion','retenedores_led','guias_partidas',
                'muestra_retenedor_led_fuera_montaje','muestra_guia_partida_fuera_montaje'):
        catalog[key]=m.CAT[key]
    for key in ('muestra_zocalo_fuera_montaje','muestra_pie_mastil_fuera_montaje','muestra_anclaje_modulo_fuera_montaje',
                'muestra_retenedor_led_fuera_montaje','muestra_guia_partida_fuera_montaje'):
        sample=m.CAT[key]['archivo'];shutil.copyfile(m.SOURCE/'3d'/sample,m.OUT/'3d'/sample)
    catalog['inserciones_tuercas_organizacion']=insertions;catalog['peines_organizacion']=combs
    # Full lower tube-comb coupon includes passages, nut seats and receiver feet.
    sample=m.world['peine_tubos'].copy();origin=sample.bounds[0].copy();sample.apply_translation(-origin)
    path=m.OUT/'3d/cupon_peine_tubos.stl';sample.export(path)
    catalog['muestra_peine_fuera_montaje']=dict(archivo=path.name,fuente='peine_tubos',
        origen_en_montaje_mm=origin.tolist(),envolvente_mm=sample.extents.tolist(),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),estado='Cuerpo real completo para ensayo de ajuste; no ensayado')
    for ref in catalog['referencias_no_imprimir']:
        if ref['id'].startswith('ref_organizacion_'):ref['nota']='Referencia local de organización, sin conexiones completas ni alivio de tracción validado'
        if ref['id'].startswith('ref_panel'):ref['nota']='Vidrio nominal M3–M8 conservado; corte y unión finales pendientes'
    (m.OUT/'catalogo.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
