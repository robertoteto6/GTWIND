"""C3-M4: retained technical ends, integrated inlet grid and gasket seats.

The clear cover remains unlatched. Gaskets are nominal installed envelopes,
not a material/compression simulation or proof of sealing. Units: mm STL, m GLB.
"""
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np

import generar_montaje_c3 as m

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-extremos.json').read_text())
m.C=C;m.OUT=ROOT/C['salida'];m.SOURCE=ROOT/C['montaje']['fuente_geometria']
m.CAT=json.loads((m.SOURCE/'catalogo.json').read_text())
insertions=[]


def joint(body,other,identity,group,p,d,length,depth,slot_axis,edge,removals):
    """Cut actual screw seats and side-entry nut pocket in the receiver."""
    p=np.asarray(p,dtype=float);d=np.asarray(d,dtype=float)
    pilot=m.fixation(identity,group,p,d,length,depth,removals=removals)
    cavity=m.hexagon(5.9,2.6,p+(depth-.1)*d,d)
    lo,hi=cavity.bounds.copy()
    centre=(lo[slot_axis]+hi[slot_axis])/2
    lo[slot_axis]=min(centre,edge)-.1;hi[slot_axis]=max(centre,edge)+.1
    slot=m.box(hi-lo,lo)
    # The nut enters with the other clamped part and screw absent.
    displacement=np.zeros(3);displacement[slot_axis]=edge-centre+(-5 if edge<centre else 5)
    insertions.append(dict(fijacion=identity,desplazamiento_mm=displacement.tolist(),
        retirar_para_insertar=removals,grupo=group))
    return m.cut(body,pilot,cavity,slot),m.cut(other,pilot)


def main():
    m.load_source();m.fixations.extend(m.CAT['fijaciones'])
    deck=m.union(*[v for n,v in m.world.items() if n.startswith('suelo_camara_')])
    for side in (1,2):
        names=[f'pared_frontal_{side}',f'pared_entrada_lado_{side}',f'enderezador_{side}']
        body=m.union(*[m.world[n] for n in names])
        for n in names:del m.world[n];del m.groups[n]
        m.world[f'plenum_entrada_{side}']=body;m.groups[f'plenum_entrada_{side}']='aire'

    # Two anchors per upper half, reached from the underside of the lifted
    # floor. The transparent U is removed first; technical ends travel with it.
    for end in ('entrada','salida'):
        for side,y in ((1,8 if end=='entrada' else 20),(2,232 if end=='entrada' else 220)):
            name=f'plenum_entrada_{side}' if end=='entrada' else f'pared_salida_1_{side}'
            body=m.world[name]
            for k,x in enumerate((8,20) if end=='entrada' else (382,393),1):
                body,deck=joint(body,deck,f'extremo_{end}_{side}_{k}','extremos_a_suelo',
                    (x,y,86),(0,0,1),12,7.1,1,0 if side==1 else 240,
                    ['cubierta, coche y luces retirados','suelo completo levantado con extremos'])
            m.world[name]=body

    # Upper caps clamp to side-loaded nuts. Front pockets load from the front
    # face; rear cap pockets from the rear face. All are on the technical ends.
    for end in ('entrada','salida'):
        for side,ys in ((1,(35,100)),(2,(140,205))):
            name=f'plenum_entrada_{side}' if end=='entrada' else f'pared_salida_1_{side}'
            capname=f'tapa_{end}_{side}';body=m.world[name];cap=m.world[capname]
            x=7.5 if end=='entrada' else 394
            for k,y in enumerate(ys,1):
                boss=m.box((9 if end=='entrada' else 8,10,12),
                    (3 if end=='entrada' else 390,y-5,188))
                body=m.union(body,boss)
                body,cap=joint(body,cap,f'tapa_{end}_{side}_{k}','tapas_extremos',
                    (x,y,210),(0,0,-1),20,13.5,0,0 if end=='entrada' else 400,
                    ['tapa del extremo retirada','tornillo de esa estación retirado'])
                # Flush cap skirts close the external nut-entry apertures.
                # 0.2 mm clearance is for assembly, not proof of an air seal.
                lip_x=0 if end=='entrada' else 399
                recess_x=-.1 if end=='entrada' else 398.8
                body=m.cut(body,m.box((1.3,12.4,9.2),(recess_x,y-6.2,190.8)))
                cap=m.union(cap,m.box((1,12,9),(lip_x,y-6,191)))
            m.world[name]=body;m.world[capname]=cap

    grille=m.world['rejilla_salida_vertical']
    for side,y in ((1,60),(2,180)):
        name=f'pared_salida_1_{side}';body=m.world[name]
        # Wider edge rails give the countersinks a complete bearing surface.
        grille=m.union(grille,m.box((4,8,110),(375,56 if side==1 else 176,90)))
        for k,z in enumerate((111,181),1):
            body=m.union(body,m.box((12,8,10),(379,56 if side==1 else 176,z-5)))
            body,grille=joint(body,grille,f'rejilla_{side}_{k}','rejilla_a_salida',
                (375,y,z),(1,0,0),12,7.1,1,64 if side==1 else 176,
                ['cubierta retirada','rejilla retirada para cargar tuercas'])
        m.world[name]=body
    m.world['rejilla_salida_vertical']=grille

    # Shallow end-face recesses carry 3 mm wide strips. The references fill
    # 0.5 mm of recess and the existing 0.5 mm gap to the pane edge. Nominal
    # contact at X=25.5/374.5 leaves vertical removal possible in CAD only.
    for end,x in (('entrada',24.5),('salida',374.5)):
        gasket=m.union(m.box((1,3,117),(x,4.5,90)),
            m.box((1,3,117),(x,232.5,90)),m.box((1,231,3),(x,4.5,207)))
        for n in list(m.world):
            if n.startswith(('plenum_entrada_','tapa_entrada_') if end=='entrada' else ('pared_salida_','tapa_salida_')):
                m.world[n]=m.cut(m.world[n],gasket)
        gasket.visual.vertex_colors=[80,84,85,255]
        m.refs[f'ref_junta_extremo_{end}']=gasket
    m.split_xy('suelo_camara',deck)
    m.export()
    catalog=json.loads((m.OUT/'catalogo.json').read_text())
    catalog['cubierta_transparente']=m.CAT['cubierta_transparente']
    catalog['muestra_zocalo_fuera_montaje']=m.CAT['muestra_zocalo_fuera_montaje']
    sample=m.CAT['muestra_zocalo_fuera_montaje']['archivo']
    shutil.copyfile(m.SOURCE/'3d'/sample,m.OUT/'3d'/sample)
    assert hashlib.sha256((m.OUT/'3d'/sample).read_bytes()).hexdigest()==catalog['muestra_zocalo_fuera_montaje']['sha256']
    catalog['inserciones_tuercas_extremos']=insertions
    catalog['juntas_extremos']=C['juntas_extremos']
    for ref in catalog['referencias_no_imprimir']:
        if ref['id'].startswith('ref_junta_'):ref['nota']='Junta flexible nominal instalada; no imprimir, material/adhesivo/compresión reales pendientes'
        if ref['id'].startswith('ref_panel'):ref['nota']='Vidrio nominal C3-M3/M4 conservado; unión y corte final por validar'
    (m.OUT/'catalogo.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
