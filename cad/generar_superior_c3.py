"""C3-M2: side frames anchored to the deck, removable roof bridge clamps.

Uses the verified M1 exported solids. All coordinates and STL are millimetres;
the GLB is metres. Hardware is nominal, without threads or physical tests.
"""
import json
from pathlib import Path

import numpy as np
import trimesh

import generar_montaje_c3 as m

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-superior.json').read_text())
m.C=C;m.OUT=ROOT/C['salida'];m.SOURCE=ROOT/C['montaje']['fuente_geometria']
m.CAT=json.loads((m.SOURCE/'catalogo.json').read_text())


def top_nut(identity,x,y):
    # Flat faces parallel to Y fit the outer 6.1 mm rail; the lateral glass
    # starts at Y=6.5 / 230.5. This rotation is shared by hardware and cavity.
    centre=np.array([x,y,201.7])
    rotation=trimesh.transformations.rotation_matrix(np.pi/2,(0,0,1),centre)
    m.refs[f'ref_fijacion_{identity}_tuerca'].apply_transform(rotation)
    cavity=m.hexagon(5.9,2.6,(x,y,200.4))
    cavity.apply_transform(rotation)
    # Insert from outside before fitting the roof; opening is below its seat.
    slot=m.box((6.9,3.2,2.6),(x-3.45,0 if y==3 else 236.8,200.4))
    return cavity,slot


def main():
    m.load_source();m.fixations.extend(m.CAT['fijaciones'])
    deck=m.union(*[v for n,v in m.world.items() if n.startswith('suelo_camara_')])
    # Lower the roof 4 mm. The same roof cut fits; lateral cuts shorten 2 mm.
    m.refs['ref_panel_techo']=m.box((349,230,3),(25.5,5,203))
    for side,y in ((1,6.5),(2,230.5)):
        m.refs[f'ref_panel_lateral_{side}']=m.box((349,3,110.5),(25.5,y,92.5))
    for name in ('ref_panel_techo','ref_panel_lateral_1','ref_panel_lateral_2'):
        m.refs[name].visual.vertex_colors=[153,205,223,55]

    feet=((45,120),(163,235),(295,355))
    for side in (1,2):
        y=17 if side==1 else 223
        for segment,centres in enumerate(feet,1):
            name=f'marco_lateral_{side}_{segment}'
            frame=m.world[name]
            # 0.4 mm seams and open roof rebate at Z=203.
            xa=25+(segment-1)*350/3+(.2 if segment>1 else 0)
            xb=25+segment*350/3-(.2 if segment<3 else 0)
            frame=trimesh.boolean.intersection([frame,m.box((xb-xa,24,120),(xa,0 if side==1 else 216,90))],engine='manifold')
            frame=m.cut(frame,m.box((xb-xa+.2,11,8),(xa-.1,5 if side==1 else 224,203)))
            for k,x in enumerate(centres,1):
                foot=m.box((20,14,4),(x-10,10 if side==1 else 216,90))
                frame=m.union(frame,foot)
                boss=m.box((10,10,3.5),(x-5,y-5,82.5))
                deck=m.union(deck,boss)
                # The complete nut fits BELOW the slab: its side-loading path
                # must not end inside the solid floor. Union before cutting.
                deck=m.receiver(deck,x,y,83,22 if side==1 else 218)
                pilot=m.fixation(f'marco_{side}_{segment}_{k}','marcos_a_suelo',(x,y,94),(0,0,-1),12,8.5,
                    removals=('coche y apoyos','techo y paneles laterales','desconectar luces'))
                frame=m.cut(frame,pilot);deck=m.cut(deck,pilot)
            m.world[name]=frame

    # Four bridge clamps connect the segment seams; four end clamps hold the
    # roof corners. All have a 4 mm body and finish flush at the 210 mm envelope.
    for side in (1,2):
        y=3 if side==1 else 237
        plans=[('extremo_1',35,18,[35]),('union_1',25+350/3,36,[25+350/3-9,25+350/3+9]),
               ('union_2',25+700/3,36,[25+700/3-9,25+700/3+9]),('extremo_2',365,18,[365])]
        for label,xc,width,centres in plans:
            name=f'brida_techo_{side}_{label}'
            start=(xc-width/2,0 if side==1 else 216,206)
            clip=m.box((width,24,4),start)
            recess=m.box((width,24,5),start)
            for x in centres:
                segment=min(3,int((x-25)/(350/3))+1)
                frame_name=f'marco_lateral_{side}_{segment}'
                frame=m.world[frame_name]
                identity=f'techo_{side}_{label}_{round(x,2)}'
                pilot=m.fixation(identity,'bridas_techo',(x,y,210),(0,0,-1),12,7.1,
                    removals=('ninguna: acceso directo desde arriba',))
                cavity,slot=top_nut(identity,x,y)
                frame=m.cut(frame,recess,pilot,cavity,slot)
                m.world[frame_name]=frame
                clip=m.cut(clip,pilot)
            # Recess the full clip width in BOTH frames of a joint, not just
            # the screw vicinity. No overlap between removable solids.
            for segment in range(1,4):
                frame_name=f'marco_lateral_{side}_{segment}'
                m.world[frame_name]=m.cut(m.world[frame_name],recess)
            m.world[name]=clip;m.groups[name]='estructura'
    m.split_xy('suelo_camara',deck)
    m.export()
    coupons()


def coupons():
    """Two calibration pairs, clipped from the ACTUAL nominal assembly."""
    import hashlib
    sections=[('cupon_superior_suelo','suelo_camara_1_1',(20,18,7.5),(35,8,82.5)),
              ('cupon_superior_pie','marco_lateral_1_1',(20,14,4),(35,10,90)),
              ('cupon_superior_rail','marco_lateral_1_1',(18,6,6),(26,0,200)),
              ('cupon_superior_brida','brida_techo_1_extremo_1',(18,24,4),(26,0,206))]
    records=[]
    for name,source,size,start in sections:
        mesh=trimesh.boolean.intersection([m.world[source],m.box(size,start)],engine='manifold')
        assert mesh.is_volume and len(mesh.split())==1,name
        origin=mesh.bounds[0].copy();mesh.apply_translation(-origin)
        path=m.OUT/'3d'/f'{name}.stl';mesh.export(path)
        records.append(dict(archivo=path.name,fuente=source,origen_en_montaje_mm=origin.tolist(),
            envolvente_mm=mesh.extents.round(4).tolist(),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            estado='Muestra de interfaz fuera del montaje, sin imprimir ni ensayar'))
    catalog=json.loads((m.OUT/'catalogo.json').read_text())
    for item in catalog['referencias_no_imprimir']:
        if item['id'].startswith('ref_panel'):
            item['nota']='Corte transparente C3-M2, no imprimir; dimensiones y material pendientes de ensayo'
    catalog['cupones_superiores_fuera_del_montaje']=records
    (m.OUT/'catalogo.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
