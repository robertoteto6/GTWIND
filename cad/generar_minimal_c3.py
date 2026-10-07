"""C3-M3: frameless bonded transparent U cover, seated in buried base sockets.

Nominal glass joints are contact faces, not a simulated adhesive or strength
claim. Cover has gravity retention and is lifted as one bonded unit. mm STL,
metre GLB; the six new sockets never rise above the 90 mm floor.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

import generar_montaje_c3 as m

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-minimal.json').read_text())
m.C=C;m.OUT=ROOT/C['salida'];m.SOURCE=ROOT/C['montaje']['fuente_geometria']
m.CAT=json.loads((m.SOURCE/'catalogo.json').read_text())


def main():
    m.load_source();m.fixations.extend(m.CAT['fijaciones'])
    deck=m.union(*[mesh for n,mesh in m.world.items() if n.startswith('suelo_camara_')])
    for name in list(m.world):
        if name.startswith('marco_lateral_'):
            del m.world[name];del m.groups[name]

    # Seam-free clear faces: three commercial panes form a bonded U. The
    # adhesive system and real joint thickness are still to be specified.
    m.refs['ref_panel_techo']=m.box((349,231,3),(25.5,4.5,207))
    for side,y in ((1,4.5),(2,232.5)):
        m.refs[f'ref_panel_lateral_{side}']=m.box((349,3,120),(25.5,y,87))
    for name in ('ref_panel_techo','ref_panel_lateral_1','ref_panel_lateral_2'):
        m.refs[name].visual.vertex_colors=[205,225,231,42]

    # Recesses end at Z=90. No post, opaque upper rail or roof clamp remains.
    feet=((45,105),(171,235),(298,355))
    segments=((25.5,400/3-3),(400/3+3,800/3-3),(800/3+3,374.5))
    for side in (1,2):
        rail_y=3 if side==1 else 230
        slot_y=4.1 if side==1 else 232.1
        nut_y=18 if side==1 else 222
        flange_y=8 if side==1 else 217
        # Slots continue through the floor ligaments between socket pieces.
        # Keeping those ligaments below Z=87 preserves connected floor tiles.
        deck=m.cut(deck,m.box((349.2,3.8,3.2),(25.4,slot_y,87)))
        for segment,centres in enumerate(feet,1):
            xa,xb=segments[segment-1]
            rail=m.box((xb-xa,7,4),(xa,rail_y,86))
            rail=m.cut(rail,m.box((xb-xa+.2,3.8,4),(xa-.1,slot_y,87)))
            # Pockets keep 0.2 mm assembly clearance around buried rail sides.
            deck=m.cut(deck,m.box((xb-xa+.2,7.4,4.2),(xa-.1,rail_y-.2,85.9)))
            for k,x in enumerate(centres,1):
                flange=m.box((12,15,3.5),(x-6,flange_y,82.5))
                rail=m.union(rail,flange)
                rail=m.receiver(rail,x,nut_y,83,23 if side==1 else 217)
                pilot=m.fixation(f'zocalo_{side}_{segment}_{k}','zocalos_a_suelo',
                    (x,nut_y,90),(0,0,-1),8,4.5,
                    removals=('cubierta transparente completa','coche y apoyos','retirar canales de luz'))
                rail=m.cut(rail,pilot);deck=m.cut(deck,pilot)
            # Original six floor screws remain in place. Their countersinks
            # slightly enter the inner socket wall, away from the clear pane.
            for f in m.fixations:
                if f['grupo']=='suelo_a_base':
                    rail=m.cut(rail,m.frustum_profile(f['origen_mm'],f['direccion'],14,True))
            name=f'zocalo_oculto_{side}_{segment}'
            m.world[name]=rail;m.groups[name]='estructura'

    # Light lives beside the floor instead of bordering the upper glazing.
    for side in (1,2):
        delta=(0,2.5 if side==1 else -2.5,-105)
        for segment in (1,2):
            m.world[f'canal_luz_{side}_{segment}'].apply_translation(delta)
            m.refs[f'ref_led_{side}_{segment}'].apply_translation(delta)
    m.split_xy('suelo_camara',deck)
    m.export()
    catalogue=json.loads((m.OUT/'catalogo.json').read_text())
    catalogue['cubierta_transparente']=dict(componentes=['ref_panel_lateral_1','ref_panel_lateral_2','ref_panel_techo'],
        union='Dos uniones transparentes a canto, sistema adhesivo por validar',
        retencion_vertical='Peso propio; retirada vertical libre, sin cierre positivo',
        asiento_z_mm=87,profundidad_bajo_suelo_mm=3,ranura_mm=3.8,
        posicion_lateral_limitada_por_ranuras=True,rigidez_union_validada=False,
        adhesivo_modelado=False,transporte_validado=False)
    for item in catalogue['referencias_no_imprimir']:
        if item['id'].startswith('ref_panel'):
            item['nota']='Panel transparente C3-M3, no imprimir; corte/unión/espesor real pendientes de confirmar'
    # Calibration sample from an actual socket, including its thin nut lip.
    sample=trimesh.boolean.intersection([m.world['zocalo_oculto_1_1'],m.box((24,22,8),(33,2,82.25))],engine='manifold')
    assert sample.is_volume and len(sample.split())==1
    origin=sample.bounds[0].copy();sample.apply_translation(-origin)
    path=m.OUT/'3d/cupon_zocalo_oculto.stl';sample.export(path)
    catalogue['muestra_zocalo_fuera_montaje']=dict(archivo=path.name,
        fuente='zocalo_oculto_1_1',origen_en_montaje_mm=origin.tolist(),
        envolvente_mm=sample.extents.round(4).tolist(),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        estado='Muestra para ranura y entrada de tuerca; sin ensayo físico')
    (m.OUT/'catalogo.json').write_text(json.dumps(catalogue,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
