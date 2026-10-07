"""M7: removable LED edge retainers and split nozzle guides.

All dimensions describe the existing nominal LED/tube references. Actual
LED positions, cable routes, optical/thermal performance and axial tube
retention remain unvalidated. No tube compression is modelled.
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
C=json.loads((ROOT/'data/c3-retencion.json').read_text())
m.C=C;m.OUT=ROOT/C['salida'];m.SOURCE=ROOT/C['montaje']['fuente_geometria']
m.CAT=json.loads((m.SOURCE/'catalogo.json').read_text())
leds=[];guides=[]


def main():
    m.load_source();m.fixations.extend(m.CAT['fijaciones'])
    deck=m.union(*[v for n,v in m.world.items() if n.startswith('suelo_camara_')])
    for side in (1,2):
        by=29.5 if side==1 else 210.5
        for seg,start in ((1,36),(2,269)):
            suffix=f'{side}_{seg}';name='canal_luz_'+suffix;body=m.world[name]
            led=m.refs['ref_led_'+suffix];lo,hi=led.bounds
            frame=m.cut(m.box((88.5,8.2,1),(lo[0]-.5,lo[1]-1.1,93.95)),
                m.box((86.5,5.2,2),(lo[0]+.5,lo[1]+.4,93.5)))
            blank=frame.copy()
            xs=[start+46,start+67]
            for k,x in enumerate(xs,1):
                y0=24.5 if side==1 else 205.5
                body=m.union(body,m.box((12,10,6),(x-6,y0,87)))
                deck=m.cut(deck,m.box((12.4,10.4,3.2),(x-6.2,y0-.2,86.9)))
                wing_y=hi[1]+.25 if side==1 else y0
                wing_end=y0+10 if side==1 else lo[1]-.25
                wing=m.box((12,wing_end-wing_y,2),(x-6,wing_y,93))
                frame=m.union(frame,wing);blank=m.union(blank,wing)
                body,frame=joint(body,frame,f'reten_led_{suffix}_{k}','retenedores_a_canales',
                    (x,by,95),(0,0,-1),6,3.1,1,34.5 if side==1 else 205.5,
                    ['canal retirado del suelo y apoyado en banco','retenedor retirado para cargar tuercas'])
            raised=blank.copy();raised.apply_translation((0,0,.2))
            body=m.cut(body,m.union(blank,raised))
            m.world[name]=body
            key='retenedor_led_'+suffix;m.world[key]=frame;m.groups[key]='estructura'
            leds.append(dict(canal=name,retenedor=key,tira='ref_led_'+suffix,
                abertura_nominal_mm=[86.5,5.2],holgura_superior_tira_mm=.15,
                solape_bordes_mm=.4,solape_extremos_mm=.5,
                perfil_real_y_emisores_validados=False))
    m.split_xy('suelo_camara',deck)

    for i,y in enumerate(C['boquillas']['y_mm'],1):
        heights=C['boquillas']['alturas_centrales_desde_suelo_mm'] if i==2 else [45]
        for h in heights:
            suffix=f'{i}_{h}';name='guia_tubo_'+suffix;z=90+h
            guide=m.world[name]
            body=trimesh.boolean.intersection([guide,m.box((8,16,5),(34,y-8,z-5))],engine='manifold')
            cap=trimesh.boolean.intersection([guide,m.box((8,16,5),(34,y-8,z))],engine='manifold')
            # A rear receiver avoids the existing horizontal guide screw.
            body=m.union(body,m.box((8,8,9),(34,y+1,z-9)))
            cap=m.union(cap,m.box((8,2,5),(34,y+7,z)))
            # Front locating key, with clearance in its pocket, keeps the
            # cap registered without squeezing the nominal Ø4 tube.
            body=m.union(body,m.box((4,2,5),(35,y-9,z-5)))
            cap=m.union(cap,m.box((2,2,2),(36,y-9,z-2)))
            body=m.cut(body,m.box((2.4,2.4,2.2),(35.8,y-9.2,z-2.1)))
            body,cap=joint(body,cap,f'tapa_guia_{suffix}','tapas_a_guias',
                (38,y+5,z+5),(0,0,-1),12,9.1,1,y+9,
                ['guía retirada del mástil y apoyada en banco','tapa de guía retirada para cargar tuerca'])
            # Restore the full circular guide clearance after adding bosses.
            bore=m.cylinder(4.3,10,(33,y,z),(1,0,0))
            body=m.cut(body,bore);cap=m.cut(cap,bore)
            m.world[name]=body;key='tapa_guia_'+suffix;m.world[key]=cap;m.groups[key]='aire'
            guides.append(dict(guia=name,tapa=key,tubo='ref_tubo_'+suffix,
                centro_yz_mm=[y,z],diametro_guia_mm=4.3,diametro_tubo_mm=4,
                apriete_sobre_tubo_modelado=False,retencion_axial_validada=False))
    m.export()
    catalog=json.loads((m.OUT/'catalogo.json').read_text())
    # Preserve all untouched STL bytes and placements instead of normalising
    # an already delivered mesh twice (which can change float32 normals).
    old_parts={p['archivo']:p for p in m.CAT['piezas']}
    unchanged=set()
    for p in catalog['piezas']:
        if p['archivo'] in old_parts and not p['archivo'].startswith(('suelo_camara_','canal_luz_','guia_tubo_')):
            shutil.copyfile(m.SOURCE/'3d'/p['archivo'],m.OUT/'3d'/p['archivo'])
            p.update(old_parts[p['archivo']]);unchanged.add(p['archivo'])
    old_instances={i['id']:i for i in m.CAT['instancias']}
    for i in catalog['instancias']:
        if i['pieza']+'.stl' in unchanged:i.update(old_instances[i['id']])
    for key in ('cubierta_transparente','muestra_zocalo_fuera_montaje','inserciones_tuercas_extremos',
                'juntas_extremos','inserciones_tuercas_servicios','pasos_servicios',
                'muestra_pie_mastil_fuera_montaje','inserciones_tuercas_modulos',
                'modulos_inferiores','muestra_anclaje_modulo_fuera_montaje'):
        catalog[key]=m.CAT[key]
    for key in ('muestra_zocalo_fuera_montaje','muestra_pie_mastil_fuera_montaje','muestra_anclaje_modulo_fuera_montaje'):
        sample=m.CAT[key]['archivo'];shutil.copyfile(m.SOURCE/'3d'/sample,m.OUT/'3d'/sample)
    catalog['inserciones_tuercas_retencion']=insertions
    catalog['retenedores_led']=leds;catalog['guias_partidas']=guides
    # Two specimens cropped from the actual new bodies, outside assembly.
    for label,name,volume in (
        ('retenedor_led','canal_luz_1_1',m.box((12,10,8),(76,24.5,87))),
        ('guia_partida','guia_tubo_1_45',m.box((8,18,9),(34,41,126)))):
        sample=trimesh.boolean.intersection([m.world[name],volume],engine='manifold')
        assert sample.is_volume and len(sample.split())==1
        origin=sample.bounds[0].copy();sample.apply_translation(-origin)
        path=m.OUT/'3d'/f'cupon_{label}.stl';sample.export(path)
        catalog['muestra_'+label+'_fuera_montaje']=dict(archivo=path.name,fuente=name,
            origen_en_montaje_mm=origin.tolist(),envolvente_mm=sample.extents.tolist(),
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),estado='Recorte real; ensayo de impresión/apriete pendiente')
    for ref in catalog['referencias_no_imprimir']:
        if ref['id'].startswith('ref_panel'):ref['nota']='Vidrio nominal M3–M7 conservado; corte y unión finales pendientes'
        if ref['id'].startswith('ref_led_'):ref['nota']='Tira nominal 87,5×6×1,8; emisores, altura real y disipación por comprobar con retenedor'
        if ref['id'].startswith('ref_tubo_'):ref['nota']='Tubo nominal 4/2, guía partida con holgura; no valida fijación axial ni alimentación completa'
    (m.OUT/'catalogo.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
