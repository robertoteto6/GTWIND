"""M5: removable light holders, nozzle posts/guides and local service ports.

Short cable/tube envelopes describe passages only. No complete harness,
mist feed, strain relief, sealing or physical strength is claimed.
"""
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np
import trimesh

import generar_montaje_c3 as m
from generar_extremos_c3 import joint,insertions

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-servicios.json').read_text())
m.C=C;m.OUT=ROOT/C['salida'];m.SOURCE=ROOT/C['montaje']['fuente_geometria']
m.CAT=json.loads((m.SOURCE/'catalogo.json').read_text())
ports=[]


def main():
    m.load_source();m.fixations.extend(m.CAT['fijaciones'])
    deck=m.union(*[v for n,v in m.world.items() if n.startswith('suelo_camara_')])
    # Integral feet keep lights at Z=90..95 and place screw heads under the
    # floor. Loading nuts and reaching these screws require bench access.
    for side in (1,2):
        y=30 if side==1 else 210;edge=34 if side==1 else 206
        for seg,centres in ((1,(65,113)),(2,(300,350))):
            name=f'canal_luz_{side}_{seg}';body=m.world[name]
            for k,x in enumerate(centres,1):
                body=m.union(body,m.box((12,8.5,5),(x-6,25.5 if side==1 else 206,90)))
                body,deck=joint(body,deck,f'luz_{side}_{seg}_{k}','luces_a_suelo',
                    (x,y,86),(0,0,1),8,5.1,1,edge,
                    ['cubierta retirada','suelo completo levantado; acceso por el reverso'])
            m.world[name]=body

    for i,y in enumerate(C['boquillas']['y_mm'],1):
        name=f'mastil_boquillas_{i}';body=m.world[name]
        body=m.union(body,m.box((28,20,6),(27,y-10,90)))
        for k,by in enumerate((y-5,y+5),1):
            # The centre post sits over an existing floor bridge. Its screws
            # pass from that beam's underside and clamp beam/floor/post.
            z=76 if i==2 else 86;length=20 if i==2 else 10;depth=16.1 if i==2 else 6.1
            receiver_part=m.world['puente_suelo_central_1'] if i==2 else deck
            body,receiver_part=joint(body,receiver_part,f'mastil_{i}_{k}','mastiles_a_suelo',
                (44,by,z),(0,0,1),length,depth,1,y-10 if k==1 else y+10,
                ['cubierta retirada','suelo completo levantado; acceso por el reverso'])
            if i==2:
                m.world['puente_suelo_central_1']=receiver_part
                deck=m.cut(deck,m.frustum_profile((44,by,z),(0,0,1),length+2,True))
            else:deck=receiver_part
        heights=C['boquillas']['alturas_centrales_desde_suelo_mm'] if i==2 else [45]
        for h in heights:
            guide_name=f'guia_tubo_{i}_{h}';guide=m.world[guide_name];z=90+h
            body=m.union(body,m.box((7,8,10),(27,y-9,z-7)))
            body,guide=joint(body,guide,f'guia_{i}_{h}','guias_a_mastiles',
                (42,y-5,z-2),(-1,0,0),16,10.5,1,y-9,
                ['cubierta retirada','coche retirado','guía y su tornillo retirados para cargar tuerca'])
            body=m.cut(body,m.cylinder(4.3,20,(26,y,z),(1,0,0)))
            m.world[guide_name]=guide
        m.world[name]=body

    # Four cable ports. Rear ports also pass through the existing side beams.
    for side in (1,2):
        y=19.75 if side==1 else 220.25
        for seg,x in ((1,38),(2,271)):
            z=86 if seg==1 else 76
            hole=m.cylinder(4.5,20,(x,y,z-1))
            deck=m.cut(deck,hole)
            name=f'canal_luz_{side}_{seg}';m.world[name]=m.cut(m.world[name],hole)
            if seg==2:
                beam=f'puente_suelo_lateral_{side}';m.world[beam]=m.cut(m.world[beam],hole)
            identity=f'ref_paso_cable_{side}_{seg}'
            ref=m.cylinder(2.4,92-z,(x,y,z));ref.visual.vertex_colors=[222,157,76,255];m.refs[identity]=ref
            ports.append(dict(id=identity,tipo='cable',centro_xy_mm=[x,y],z_mm=[z,92],
                paso_mm=4.5,reserva_mm=2.4,canal=name,puente=(f'puente_suelo_lateral_{side}' if seg==2 else None)))

    # Five local tube passages lie ahead of the miniature. Centre passages
    # traverse the central floor bridge; short references stop at the foot top.
    for identity,i,y in [('1_45',1,50),('2_25',2,114),('2_55',2,120),('2_80',2,126),('3_45',3,190)]:
        x=51.5;z=76 if i==2 else 83
        hole=m.cylinder(5,98-z,(x,y,z-1))
        deck=m.cut(deck,hole);name=f'mastil_boquillas_{i}';m.world[name]=m.cut(m.world[name],hole)
        if i==2:m.world['puente_suelo_central_1']=m.cut(m.world['puente_suelo_central_1'],hole)
        ref=m.cut(m.cylinder(4,96-z,(x,y,z)),m.cylinder(2,96-z+.2,(x,y,z-.1)))
        ref.visual.vertex_colors=[143,178,192,255];key=f'ref_paso_tubo_{identity}';m.refs[key]=ref
        ports.append(dict(id=key,tipo='tubo',centro_xy_mm=[x,y],z_mm=[z,96],paso_mm=5,
            reserva_mm=4,interior_mm=2,mastil=name,puente=('puente_suelo_central_1' if i==2 else None),
            guia=f'guia_tubo_{identity}',conexion_superior_modelada=False))
    m.split_xy('suelo_camara',deck)
    m.export()
    catalog=json.loads((m.OUT/'catalogo.json').read_text())
    for key in ('cubierta_transparente','muestra_zocalo_fuera_montaje','inserciones_tuercas_extremos','juntas_extremos'):
        catalog[key]=m.CAT[key]
    sample=m.CAT['muestra_zocalo_fuera_montaje']['archivo'];shutil.copyfile(m.SOURCE/'3d'/sample,m.OUT/'3d'/sample)
    catalog['inserciones_tuercas_servicios']=insertions
    catalog['pasos_servicios']=ports
    # Actual post-foot crop for screw/nut entry and tube-port calibration.
    specimen=trimesh.boolean.intersection([m.world['mastil_boquillas_1'],m.box((28,20,6),(27,40,90))],engine='manifold')
    assert specimen.is_volume and len(specimen.split())==1
    origin=specimen.bounds[0].copy();specimen.apply_translation(-origin)
    path=m.OUT/'3d/cupon_pie_mastil.stl';specimen.export(path)
    catalog['muestra_pie_mastil_fuera_montaje']=dict(archivo=path.name,fuente='mastil_boquillas_1',
        origen_en_montaje_mm=origin.tolist(),envolvente_mm=specimen.extents.tolist(),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),estado='Calibración de cavidad lateral y paso; ensayo físico pendiente')
    for ref in catalog['referencias_no_imprimir']:
        if ref['id'].startswith('ref_paso_'):ref['nota']='Reserva local de servicio; no imprimir. No representa un cable/tubo completo ni su retención/sellado'
        if ref['id'].startswith('ref_panel'):ref['nota']='Vidrio nominal M3/M4/M5 conservado, corte y unión finales pendientes'
        if ref['id'].startswith('ref_junta'):ref['nota']='Junta flexible instalada nominal M4 conservada, material/compresión sin validar'
    (m.OUT/'catalogo.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
