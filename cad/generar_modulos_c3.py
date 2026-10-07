"""M6: chassis-mounted dry case and removable wet carrier.

Wet anchors are on external ears: the catch basin's floor stays intact.
Glass vessel dimensions, soft supports, liquid seal and transducer are open.
"""
import hashlib
import json
from pathlib import Path
import shutil

import trimesh

import generar_montaje_c3 as m
from generar_extremos_c3 import joint,insertions

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-modulos.json').read_text())
m.C=C;m.OUT=ROOT/C['salida'];m.SOURCE=ROOT/C['montaje']['fuente_geometria']
m.CAT=json.loads((m.SOURCE/'catalogo.json').read_text())


def main():
    m.load_source();m.fixations.extend(m.CAT['fijaciones'])
    base=m.union(*[v for n,v in m.world.items() if n.startswith('base_')])
    case=m.world['caja_control_seca'];lid=m.world['tapa_control']
    # Outside ears bridge the existing 1 mm gap to the chassis. Anchors avoid
    # the old PCB/fuse receivers and do not perforate the case's interior floor.
    for side,x in ((1,115),(2,236)):
        for k,y in enumerate((27,97),1):
            ear=m.box((7 if side==1 else 12,12,12),(112 if side==1 else 230,y-6,3))
            case=m.union(case,ear)
            case,base=joint(case,base,f'caja_{side}_{k}','caja_a_base',
                (x,y,0),(0,0,1),12,9.1,1,y-6 if k==1 else y+6,
                ['suelo completo retirado','tuercas cargadas en caja antes de instalarla'])
    # Lid nuts load towards the interior, leaving the outside wall intact.
    for i,x in enumerate((125,224),1):
        for j,y in enumerate((14.5,118.2),1):
            case=m.union(case,m.box((8,8,12),(x-4,y-4,55)))
            case,lid=joint(case,lid,f'tapa_caja_{i}_{j}','tapa_a_caja',
                (x,y,70),(0,0,-1),12,8.5,1,y+4 if j==1 else y-4,
                ['suelo completo retirado','tapa de caja retirada para cargar tuercas'])
    m.world['caja_control_seca']=case;m.world['tapa_control']=lid

    tray=m.union(m.world['bandeja_deposito'],m.world['cuna_deposito'])
    # Shift the complete wet module 14 mm towards the centre, away from the
    # existing rear chassis receiver; vessel and all local fixing points follow.
    tray.apply_translation((0,-14,0));m.refs['ref_deposito'].apply_translation((0,-14,0))
    del m.world['cuna_deposito'];del m.groups['cuna_deposito']
    # Separate corner posts preserve a 64 mm square in the upper vessel area.
    # The roof still has nominal 3 mm clearance above the Ø50×70 reference.
    for x in (34,106):
        for y in (137,209):
            tray=m.union(tray,m.box((8,8,69),(x-4,y-4,3)),
                m.box((2,2,8),(37 if x==34 else 101,140 if y==137 else 204,6)))
    hood=m.cut(m.box((80,80,10),(30,133,72)),m.box((74,74,8),(33,136,71)))
    for x,y,d in ((85,173,6.3),(57,173,5.3),(70,156,3.2)):
        hood=m.cut(hood,m.cylinder(d,12,(x,y,71)))
    for i,x in enumerate((40,100),1):
        for j,y in enumerate((127,218),1):
            ear=m.box((12,13 if j==1 else 12,12),(x-6,121 if j==1 else 210,3))
            tray=m.union(tray,ear)
            tray,base=joint(tray,base,f'deposito_{i}_{j}','deposito_a_base',
                (x,y,0),(0,0,1),12,9.1,0,x-6,
                ['suelo completo retirado','tuercas cargadas fuera de la base'])
    for i,x in enumerate((34,106),1):
        for j,y in enumerate((137,209),1):
            tray,hood=joint(tray,hood,f'campana_{i}_{j}','campana_a_deposito',
                (x,y,82),(0,0,-1),16,12.5,1,y+4 if j==1 else y-4,
                ['suelo completo retirado','campana retirada para cargar tuercas'])
    m.world['bandeja_deposito']=tray;m.world['campana_deposito']=hood
    m.split_xy('base',base)
    m.export()
    catalog=json.loads((m.OUT/'catalogo.json').read_text())
    for key in ('cubierta_transparente','muestra_zocalo_fuera_montaje','inserciones_tuercas_extremos',
                'juntas_extremos','inserciones_tuercas_servicios','pasos_servicios','muestra_pie_mastil_fuera_montaje'):
        catalog[key]=m.CAT[key]
    for key in ('muestra_zocalo_fuera_montaje','muestra_pie_mastil_fuera_montaje'):
        sample=m.CAT[key]['archivo'];shutil.copyfile(m.SOURCE/'3d'/sample,m.OUT/'3d'/sample)
    catalog['inserciones_tuercas_modulos']=insertions
    catalog['modulos_inferiores']=C['montaje']['modulos']
    # Coupon is cropped from the actual reservoir carrier anchor ear.
    sample=trimesh.boolean.intersection([tray,m.box((12,12,12),(34,121,3))],engine='manifold')
    assert sample.is_volume and len(sample.split())==1
    origin=sample.bounds[0].copy();sample.apply_translation(-origin)
    path=m.OUT/'3d/cupon_anclaje_modulo.stl';sample.export(path)
    catalog['muestra_anclaje_modulo_fuera_montaje']=dict(archivo=path.name,fuente='bandeja_deposito',
        origen_en_montaje_mm=origin.tolist(),envolvente_mm=sample.extents.tolist(),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),estado='Cupón de asiento/inserción real; prueba física pendiente')
    for ref in catalog['referencias_no_imprimir']:
        if ref['id'].startswith('ref_paso_'):ref['nota']='Reserva local M5 conservada, conexiones completas y sellado pendientes'
        if ref['id'].startswith('ref_panel'):ref['nota']='Vidrio nominal M3–M6 conservado; corte/unión finales pendientes'
        if ref['id']=='ref_deposito':ref['nota']='Vaso nominal Ø50×70, guiado con holgura; pico/borde/forma real y transductor por validar'
        if ref['id'].startswith('ref_junta'):ref['nota']='Junta instalada nominal M4 conservada; material/compresión sin validar'
    (m.OUT/'catalogo.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
