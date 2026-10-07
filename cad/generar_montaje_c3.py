"""C3-M1: removable lower structure, using the actual C3-D1 assembly.

Exports mm STL / m GLB. Geometry, fasteners and service steps are nominal;
upper retention, sealing, stiffness, wiring and physical trials remain open.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-montaje.json').read_text())
OUT=ROOT/C['salida'];SOURCE=ROOT/C['montaje']['fuente_geometria']
CAT=json.loads((SOURCE/'catalogo.json').read_text())
world={};groups={};refs={};fixations=[]


def box(size,start=(0,0,0)):
    mesh=trimesh.creation.box(extents=size)
    mesh.apply_translation(np.asarray(start)+np.asarray(size)/2)
    return mesh


def transform(mesh,start,direction):
    mesh.apply_transform(trimesh.geometry.align_vectors((0,0,1),direction))
    mesh.apply_translation(start)
    return mesh


def cylinder(diameter,length,start,direction=(0,0,1),sections=40):
    mesh=trimesh.creation.cylinder(radius=diameter/2,height=length,sections=sections)
    mesh.apply_translation((0,0,length/2))
    return transform(mesh,start,direction)


def hexagon(af,length,start,direction=(0,0,1)):
    mesh=trimesh.creation.cylinder(radius=af/np.sqrt(3),height=length,sections=6)
    mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi/6,(0,0,1)))
    mesh.apply_translation((0,0,length/2))
    return transform(mesh,start,direction)


def union(*meshes):
    return trimesh.boolean.union(list(meshes),engine='manifold')


def cut(mesh,*voids):
    return trimesh.boolean.difference([mesh,*voids],engine='manifold')


def frustum_profile(start,direction,length,hole=False):
    r,shaft=(3.25,1.8) if hole else (3,1.5)
    extra=.15 if hole else 0
    profile=np.asarray([[0,-extra],[r,-extra],[r,0],[shaft,1.7],[shaft,length],[0,length]]) if hole else np.asarray([[0,0],[r,0],[shaft,1.7],[shaft,length],[0,length]])
    return transform(trimesh.creation.revolve(profile,sections=40),start,direction)


def fixation(identity,group,start,direction,length,nut_depth,head='avellanado',removals=()):
    p=np.asarray(start,dtype=float);d=np.asarray(direction,dtype=float)
    screw=frustum_profile(p,d,length) if head=='avellanado' else union(
        cylinder(3,length,p,d),cylinder(5.5,3,p-3*d,d))
    nut=cut(hexagon(5.5,2.4,p+nut_depth*d,d),cylinder(2.6,2.6,p+(nut_depth-.1)*d,d))
    refs[f'ref_fijacion_{identity}_tornillo']=screw
    refs[f'ref_fijacion_{identity}_tuerca']=nut
    fixations.append(dict(id=identity,grupo=group,cabeza=head,longitud_mm=length,
        origen_mm=p.tolist(),direccion=d.tolist(),tuerca_inicio_mm=(p+nut_depth*d).tolist(),
        acceso_requiere=list(removals),taladro_mm=3.6,
        tornillo=f'ref_fijacion_{identity}_tornillo',tuerca=f'ref_fijacion_{identity}_tuerca'))
    return frustum_profile(p,d,length+2,True) if head=='avellanado' else cylinder(3.6,length+2,p-d,d)


def receiver(mesh,x,y,z,edge_y):
    # Side-loaded hex socket, keeping a 3 mm shelf below a nominal M3 nut.
    cavity=hexagon(5.9,2.6,(x,y,z))
    slot=box((5.9,abs(edge_y-y)+.2,2.6),(x-2.95,min(y,edge_y)-.1,z))
    return cut(mesh,cavity,slot,cylinder(3.6,16,(x,y,z-4)))


def split_xy(prefix,mesh,gap=.4):
    for i in range(3):
        for j in range(2):
            x0=400*i/3+(gap/2 if i else 0)
            x1=400*(i+1)/3-(gap/2 if i<2 else 0)
            y0=120*j+(gap/2 if j else 0)
            y1=120*(j+1)-(gap/2 if j<1 else 0)
            m=trimesh.boolean.intersection([mesh,box((x1-x0,y1-y0,220),(x0,y0,0))],engine='manifold')
            world[f'{prefix}_{i+1}_{j+1}']=m


def load_source():
    for item in CAT['instancias']:
        part=next(p for p in CAT['piezas'] if p['archivo']==item['pieza']+'.stl')
        path=SOURCE/'3d'/part['archivo']
        assert hashlib.sha256(path.read_bytes()).hexdigest()==part['sha256']
        m=trimesh.load_mesh(path);m.apply_transform(item['stl_a_mundo_mm'])
        world[item['id']]=m;groups[item['id']]=item['grupo']
    s=trimesh.load(SOURCE/'3d/vitrina-ensamblada.glb',force='scene')
    for n in s.graph.nodes_geometry:
        if n.startswith('ref_'):
            t,g=s.graph[n];m=s.geometry[g].copy();m.apply_transform(t);m.apply_scale(1000)
            refs[n]=m


def main():
    load_source()
    base=union(*[m for n,m in world.items() if n.startswith('base_')])
    deck=union(*[m for n,m in world.items() if n.startswith('suelo_camara_')])
    # Six wall splices form a connected perimeter around the six base modules.
    specs=[]
    for x in (400/3,800/3):
        specs.extend([((x-17,3,74),(34,7,10),[(x-9,0,79),(x+9,0,79)],(0,1,0)),
                      ((x-17,230,74),(34,7,10),[(x-9,240,79),(x+9,240,79)],(0,-1,0))])
    specs.extend([((3,103,14),(7,34,10),[(0,111,19),(0,129,19)],(1,0,0)),
                  ((390,103,34),(7,34,10),[(400,111,39),(400,129,39)],(-1,0,0))])
    for k,(origin,size,centres,direction) in enumerate(specs,1):
        plate=box(size,origin)
        for index,p in enumerate(centres,1):
            identity=f'base_{k}_{index}'
            pilot=fixation(identity,'uniones_base',p,direction,10,6.1)
            base=cut(base,pilot)
            plate=cut(plate,pilot,hexagon(5.9,4.2,np.asarray(p)+6*np.asarray(direction),direction))
        name=f'placa_union_base_{k}';world[name]=plate;groups[name]='estructura'

    # Six cantilever seats in the chassis support the removable floor assembly.
    for i,x in enumerate((400/6,200,1000/3),1):
        for side,y in enumerate((11,229),1):
            start_y=3 if side==1 else 223
            boss=box((14,14,10),(x-7,start_y,76))
            boss=receiver(boss,x,y,79,17 if side==1 else 223)
            base=union(base,boss)
            deck=cut(deck,fixation(f'suelo_base_{i}_{side}','suelo_a_base',(x,y,90),(0,0,-1),12,8.5,
                removals=('coche, paneles y estructura superior','desconectar tubos y luces')))

    # Two beams tie both floor rows. First beam bridges the X=133.33 seam.
    for i,(xa,xb,centres) in enumerate(((25,149.8,(66,143)),(150.2,253,(230,))),1):
        beam=box((xb-xa,26,10),(xa,107,76))
        for x in centres:
            for y in (113,127):
                beam=receiver(beam,x,y,79,107 if y==113 else 133)
                deck=cut(deck,fixation(f'puente_{i}_{x}_{y}','puentes_suelo',(x,y,90),(0,0,-1),12,8.5,
                    removals=('coche, paneles y estructura superior',)))
        name=f'puente_suelo_central_{i}';world[name]=beam;groups[name]='estructura'
    # The second X seam sits beside the extractor, clear of its air volume.
    for i,y in enumerate((25,215),1):
        beam=box((36,16,10),(800/3-18,y-8,76))
        for x in (800/3-9,800/3+9):
            beam=receiver(beam,x,y,79,y+8)
            deck=cut(deck,fixation(f'puente_lateral_{i}_{int(x)}','puentes_suelo',(x,y,90),(0,0,-1),12,8.5,
                removals=('coche, paneles y estructura superior',)))
        name=f'puente_suelo_lateral_{i}';world[name]=beam;groups[name]='estructura'

    # Upper collector corner tabs avoid the 112 mm fan throat. Two floor pads
    # preserve a seat for screws beside the otherwise open rear transfer slot.
    upper=world['cuello_colector_ventilador']
    for x in (257,389):
        for y in (57,183):
            boss=box((8,8,14),(x-4,y-4,72))
            upper=union(upper,boss)
            upper=receiver(upper,x,y,75,53 if y==57 else 187)
            if x==389: deck=union(deck,box((8,10,4),(385,52 if y==57 else 178,86)))
            deck=cut(deck,fixation(f'colector_{x}_{y}','colector_a_suelo',(x,y,90),(0,0,-1),16,12.5,
                removals=('coche, paneles y estructura superior',)))
    world['cuello_colector_ventilador']=upper

    # Lower exhaust housing bolts through the chassis bottom, with flush heads.
    lower=world['caja_descarga_ventilador']
    for x in (261,379):
        for y in (61,179):
            boss=box((8,8,12),(x-4,y-4,3))
            lower=union(lower,boss)
            lower=cut(lower,hexagon(5.9,6.2,(x,y,9)),cylinder(3.6,14,(x,y,2)))
            base=cut(base,fixation(f'caja_fan_{x}_{y}','caja_fan_a_base',(x,y,0),(0,0,1),12,9.1))
    world['caja_descarga_ventilador']=lower
    duct=world['conducto_descarga']
    for y in (61,179):
        boss=box((12,8,9),(384,y-4,3))
        duct=union(duct,boss)
        duct=cut(duct,hexagon(5.9,6.2,(390,y,6)),cylinder(3.6,11,(390,y,2)))
        base=cut(base,fixation(f'descarga_{y}','descarga_a_base',(390,y,0),(0,0,1),10,6.1))
    world['conducto_descarga']=duct

    # Inlet ducts bolt from the front top strip, above the ambient opening.
    for i,ys in enumerate(((25,111),(129,215)),1):
        duct=world[f'conducto_entrada_{i}']
        for y in ys:
            a,b=(16,29) if y==25 else (107,120) if y==111 else (120,133) if y==129 else (211,224)
            boss=box((10,b-a,10),(3,a,75))
            pilot=fixation(f'entrada_{i}_{y}','entrada_a_base',(0,y,80),(1,0,0),10,7.1)
            boss=cut(boss,pilot,hexagon(5.9,6.2,(7,y,80),(1,0,0)))
            duct=union(duct,boss)
            base=cut(base,pilot)
        world[f'conducto_entrada_{i}']=duct

    # Fan clamp: same candidate M3×35 architecture, actual through-holes in
    # the reference frame, washers and lower nuts. Remove the collector first.
    upper=world['cuello_colector_ventilador']
    fan=refs['ref_ventilador']
    for x in (267.5,372.5):
        for y in (67.5,172.5):
            fixation(f'fan_{x}_{y}','fan_a_placa',(x,y,59),(0,0,-1),35,29.6,'cilindrico',
                ('suelo completo','colector superior','montar tuercas antes de la caja inferior'))
            upper=cut(upper,cylinder(7.4,5,(x,y,58)))
            fan=cut(fan,cylinder(4.3,27,(x,y,29)))
            refs[f'ref_fijacion_fan_{x}_{y}_arandela']=cut(cylinder(7,.5,(x,y,29.5)),cylinder(3.4,.7,(x,y,29.4)))
    world['cuello_colector_ventilador']=upper;refs['ref_ventilador']=fan
    split_xy('base',base);split_xy('suelo_camara',deck)
    export()


def export():
    (OUT/'3d').mkdir(parents=True,exist_ok=True)
    scene=trimesh.Scene();parts=[];instances=[];references=[]
    colors={'base':[43,47,53,255],'estructura':[93,107,123,255],
        'aire':[52,134,143,255],'humedo':[59,117,166,255],
        'control':[90,95,126,255],'coche':[135,140,146,255]}
    colors.update(C.get('colores_cad',{}))
    for name,m in world.items():
        assert m.is_volume and len(m.split())==1,name
        assert max(m.extents)<=180.0001,(name,m.extents)
        start=m.bounds[0];stl=m.copy();stl.apply_translation(-start)
        path=OUT/'3d'/f'{name}.stl';stl.export(path)
        matrix=np.eye(4);matrix[:3,3]=start
        parts.append(dict(archivo=path.name,cantidad=1,grupo=groups[name],
            envolvente_impresion_mm=m.extents.round(4).tolist(),
            volumen_solido_mm3=round(float(m.volume),3),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        instances.append(dict(id=name,pieza=name,grupo=groups[name],stl_a_mundo_mm=matrix.tolist()))
        m.visual.vertex_colors=colors[groups[name]];scene.add_geometry(m,node_name=name,geom_name=name)
    for name,m in refs.items():
        if name.startswith('ref_fijacion_'):m.visual.vertex_colors=C.get('color_herrajes_cad',[170,177,187,255])
        scene.add_geometry(m,node_name=name,geom_name=name)
        references.append(dict(id=name,limites_mm=m.bounds.round(4).tolist(),
            nota='Herraje nominal, rosca lisa; no imprimir' if name.startswith('ref_fijacion_') else 'Referencia C3-D1 heredada'))
    scene.apply_scale(.001);scene.metadata['units']='m';scene.export(OUT/'3d/vitrina-ensamblada.glb')
    catalog=dict(revision=C['revision'],unidades_stl='mm',unidades_glb='m',
        exterior_objetivo_mm=C['exterior_mm'],piezas=parts,instancias=instances,
        referencias_no_imprimir=references,fijaciones=fixations,
        geometria_fuente=str(SOURCE.relative_to(ROOT)),
        sha256_catalogo_fuente=hashlib.sha256((SOURCE/'catalogo.json').read_bytes()).hexdigest(),
        alcance=C['montaje'].get('alcance_catalogo', 'Base, suelo y extractor atornillados; retención superior, juntas, arnés y ensayos pendientes'),ensayos_fisicos=0)
    coupon=box((70,26,12))
    trials=[]
    for x,af,head_d in ((11,5.7,6.3),(35,5.9,6.5),(59,6.1,6.7)):
        profile=np.asarray([[0,-.15],[head_d/2,-.15],[head_d/2,0],[1.8,1.7],[1.8,13],[0,13]])
        countersink=transform(trimesh.creation.revolve(profile,sections=40),(x,13,0),(0,0,1))
        coupon=cut(coupon,countersink,hexagon(af,2.6,(x,13,6)),
            box((af,13.1,2.6),(x-af/2,13,6)))
        trials.append(dict(centro_xy_mm=[x,13],cavidad_af_mm=af,boca_avellanado_mm=head_d,
            profundidad_avellanado_mm=1.7,altura_cavidad_mm=2.6))
    assert coupon.is_volume and len(coupon.split())==1
    coupon_path=OUT/'3d/cupon_calibracion.stl';coupon.export(coupon_path)
    catalog['cupon_fuera_del_montaje']=dict(archivo=coupon_path.name,cantidad=1,envolvente_mm=[70,26,12],
        estaciones=trials,sha256=hashlib.sha256(coupon_path.read_bytes()).hexdigest(),
        estado='Probeta candidata para la futura impresora, sin ensayo físico')
    (OUT/'catalogo.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(revision=C['revision'],stl=len(parts),fijaciones=len(fixations),salida=str(OUT))))


if __name__=='__main__':main()
