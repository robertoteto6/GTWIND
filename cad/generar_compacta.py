"""C3-D1: compact 400 mm study. STL in mm, GLB in m.

Own architecture, never a scale transform of C2. Mechanical joints and
installed airflow remain design work; this export is not fabrication release.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
C = json.loads((ROOT / 'data/c3-vitrina-compacta.json').read_text())
OUT = ROOT / C['salida']
(OUT / '3d').mkdir(parents=True, exist_ok=True)
scene = trimesh.Scene()
parts, instances, references = {}, [], []
COLORS = {'base': [43,47,53,255], 'estructura': [60,65,73,255],
          'aire': [52,134,143,255], 'humedo': [59,117,166,255],
          'control': [90,95,126,255], 'coche': [135,140,146,255]}


def box(size, start=(0,0,0)):
    m = trimesh.creation.box(extents=size)
    m.apply_translation(np.asarray(start) + np.asarray(size)/2)
    return m


def cyl(d, length, start, axis='z'):
    direction = {'x': (1,0,0), 'y': (0,1,0), 'z': (0,0,1)}[axis]
    m = trimesh.creation.cylinder(radius=d/2, height=length, sections=40)
    m.apply_transform(trimesh.geometry.align_vectors((0,0,1), direction))
    m.apply_translation(np.asarray(start)+np.asarray(direction)*length/2)
    return m


def cut(body, *voids):
    return trimesh.boolean.difference([body,*voids], engine='manifold')


def union(*bodies):
    return trimesh.boolean.union(list(bodies), engine='manifold')


def add(name, mesh, group='base'):
    assert mesh.is_volume and len(mesh.split()) == 1, name
    origin = mesh.bounds[0].copy()
    stl = mesh.copy()
    stl.apply_translation(-origin)
    assert max(stl.extents) <= C['impresion']['envolvente_maxima_mm']+1e-4, (name,stl.extents)
    path = OUT/'3d'/f'{name}.stl'
    stl.export(path)
    matrix = np.eye(4)
    matrix[:3,3] = origin
    parts[name] = dict(archivo=path.name,cantidad=1,grupo=group,
        envolvente_impresion_mm=stl.extents.round(4).tolist(),
        volumen_solido_mm3=round(float(mesh.volume),3),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    instances.append(dict(id=name,pieza=name,grupo=group,stl_a_mundo_mm=matrix.tolist()))
    mesh.visual.vertex_colors=COLORS[group]
    scene.add_geometry(mesh,node_name=name,geom_name=name)


def ref(name, mesh, color, note):
    mesh.visual.vertex_colors=color
    scene.add_geometry(mesh,node_name=name,geom_name=name)
    references.append(dict(id=name,limites_mm=mesh.bounds.round(4).tolist(),nota=note))


def clipped_modules(name, mesh, xs, ys, group='base'):
    for i,(x0,x1) in enumerate(zip(xs,xs[1:]),1):
        for j,(y0,y1) in enumerate(zip(ys,ys[1:]),1):
            module=trimesh.boolean.intersection([mesh,box((x1-x0,y1-y0,230),(x0,y0,-1))],engine='manifold')
            if len(module.faces): add(f'{name}_{i}_{j}',module,group)


def main():
    assert C['exterior_mm'] == [400,240,210], 'Review interfaces before a different size'
    # No interior partition walls: they would cross the relocated M1 box.
    shell=cut(box((400,240,86)),box((394,234,85),(3,3,3)))
    shell=cut(shell,box((5,202,50),(-1,19,25)),box((5,120,21),(396,60,6)),
              cyl(16.2,6,(163,-1,50),'y'),cyl(8.3,6,(211,-1,35),'y'),cyl(8.3,6,(211,-1,55),'y'))
    clipped_modules('base',shell,[0,400/3,800/3,400],[0,120,240])
    deck=cut(box((400,240,4),(0,0,86)),box((18,208,6),(4,16,85)),
             box((18,128,6),(375,56,85)))
    # Tube and LED service holes, with locations independent of C2 routes.
    deck=cut(deck,cyl(6.3,6,(32,120,85)),cyl(6.3,6,(32,50,85)),cyl(6.3,6,(32,190,85)),
             cyl(5.3,6,(200,12,85)),cyl(5.3,6,(200,228,85)))
    clipped_modules('suelo_camara',deck,[0,400/3,800/3,400],[0,120,240])

    # Front rise, open to the ambient inlet through X=0 and upward at Z=90.
    for i,y in enumerate((16,120),1):
        duct=cut(box((21,104,62),(4,y,24)),box((20,98,62),(2,y+3,26)))
        add(f'conducto_entrada_{i}',duct,'aire')
        grid=box((12,104,110),(13,y,90))
        voids=[]
        for a in range(10):
            for b in range(11):
                voids.append(box((14,8.7,8.35),(12,y+3+a*9.8,93+b*9.45)))
        add(f'enderezador_{i}',cut(grid,*voids),'aire')
    for i,y in enumerate((0,120),1):
        add(f'pared_frontal_{i}',box((3,120,110),(0,y,90)),'estructura')
        add(f'tapa_entrada_{i}',box((25,120,10),(0,y,200)),'estructura')
        # Side closure of the front plenum, clear of the grid and glass.
    add('pared_entrada_lado_1',box((22,16,110),(3,0,90)),'estructura')
    add('pared_entrada_lado_2',box((22,16,110),(3,224,90)),'estructura')

    # Window frames have a continuous 3.8 mm sheet slot and roof seat at 207.
    segment=350/3
    for side,y in enumerate((0,224),1):
        for i in range(3):
            x=25+i*segment
            frame=cut(box((segment,16,120),(x,y,90)),
                      box((segment-8,18,106),(x+4,y-1,94)))
            frame=cut(frame,box((segment+2,3.8,114.5),(x-1,y+6.1,92.5)))
            rebate_y=y+5 if side==1 else y
            frame=cut(frame,box((segment+2,11,4),(x-1,rebate_y,207)))
            add(f'marco_lateral_{side}_{i+1}',frame,'estructura')

    # Rear vertical collector. The chamber ends at X=375 before the grille.
    rear=cut(box((25,240,110),(375,0,90)),box((23,128,112),(375,56,89)))
    clipped_modules('pared_salida',rear,[375,400],[0,120,240],'estructura')
    add('tapa_salida_1',box((25,120,10),(375,0,200)),'estructura')
    add('tapa_salida_2',box((25,120,10),(375,120,200)),'estructura')
    grille=box((4,128,110),(375,56,90))
    add('rejilla_salida_vertical',cut(grille,*[
        box((6,120,6),(374,60,94+i*9)) for i in range(11)]),'aire')

    # Fan retained at full commercial dimensions, flow downward.
    fx,fy=C['ventilador']['centro_xy_mm']
    holes=[(fx+dx,fy+dy) for dx in (-52.5,52.5) for dy in (-52.5,52.5)]
    mount=cut(box((126,126,4),(257,57,55)),cyl(112,6,(fx,fy,54)),
              *[cyl(4.3,6,(x,y,54)) for x,y in holes])
    add('placa_ventilador',mount,'aire')
    upper=cut(box((140,134,27),(253,53,59)),box((134,128,26),(256,56,62)),
              cyl(112,5,(fx,fy,58)))
    add('cuello_colector_ventilador',upper,'aire')
    lower=cut(box((126,126,27),(257,57,3)),box((123,120,26),(260,60,6)))
    add('caja_descarga_ventilador',lower,'aire')
    discharge=cut(box((14,126,27),(383,57,3)),box((16,120,21),(382,60,6)))
    add('conducto_descarga',discharge,'aire')
    ref('ref_ventilador',box((120,120,25),(260,60,30)),[125,139,147,150],
        'Envolvente ARCTIC P12 Pro PST; flujo hacia -Z; sin cable modelado')

    # Reuse the actual M1 meshes at full scale, with a translation only.
    source=ROOT/'outputs/c2-sujeciones-20261004'
    old=json.loads((source/'catalogo-sujeciones.json').read_text())
    delta=np.asarray(C['compactacion']['traslacion_m1_mm'])
    for item in old['piezas'][:2]:
        path=ROOT/item['archivo']
        assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256']
        m=trimesh.load_mesh(path)
        m.apply_transform(item['stl_a_mundo_mm'])
        m.apply_translation(delta)
        add(item['id'].replace('-m1',''),m,'control')
    add('tapa_control',box((113,122,3),(118,3.2,67)),'control')
    m1=trimesh.load(source/'montaje-caja.glb',force='scene')
    for node in m1.graph.nodes_geometry:
        if node in {'PCB_E6','UNO_E6','GROVE_RESERVA','USB_PLUG_RESERVA'} or node.startswith(('HF','COMP_','TORNILLO_','TUERCA_')):
            transform,g=m1.graph[node]
            mesh=m1.geometry[g].copy()
            mesh.apply_transform(transform)
            mesh.apply_scale(1000)  # Apply the GLB node transform, then m to mm.
            mesh.apply_translation(delta)
            if node=='PCB_E6':
                # The source GLB uses a rectangular PCB reservation. Open its
                # four actual mounting holes before testing the bolt shafts.
                mesh=cut(mesh,*[cyl(3.2,4,(x-87,y,12)) for x,y in
                    json.loads((ROOT/'data/c2-sujeciones.json').read_text())['pcb_centros_montaje_mm']])
            ref('ref_control_'+node,mesh,[69,174,148,190],
                'Reserva/herraje E6/M1 trasladado; arnés externo anterior excluido')

    # Same 100 mL vessel, keeping the wet and dry modules separate in plan.
    tray=cut(box((80,80,12),(30,147,3)),box((74,74,11),(33,150,6)))
    add('bandeja_deposito',tray,'humedo')
    cradle=cut(box((64,64,8),(38,155,6)),cyl(54,10,(70,187,5)))
    add('cuna_deposito',cradle,'humedo')
    hood=cut(box((70,70,10),(35,152,72)),box((64,64,8),(38,155,71)))
    hood=cut(hood,cyl(6.3,12,(85,187,71)),cyl(5.3,12,(57,187,71)),cyl(3.2,12,(70,170,71)))
    add('campana_deposito',hood,'humedo')
    ref('ref_deposito',cyl(50,70,(70,187,6)),[116,191,216,85],
        'Vaso nominal Ø50×70; borde/pico y montaje del transductor pendientes')

    # Short adjustable posts are entirely ahead of the car reservation.
    for i,y in enumerate(C['boquillas']['y_mm'],1):
        post=union(box((10,14,4),(27,y-7,90)),box((5,10,98),(28,y-5,90)))
        post=cut(post,box((7,3.6,78),(27,y-1.8,103)))
        heights=C['boquillas']['alturas_centrales_desde_suelo_mm'] if y==120 else [45]
        post=cut(post,*[cyl(4.3,7,(27,y,90+z),'x') for z in heights])
        add(f'mastil_boquillas_{i}',post,'aire')
        for z in heights:
            guide=cut(box((8,16,10),(34,y-8,90+z-5)),cyl(4.3,10,(33,y,90+z),'x'),
                      cyl(3.6,10,(33,y-5,90+z-2),'x'))
            add(f'guia_tubo_{i}_{z}',guide,'aire')
            tube=cut(cyl(4,19,(26,y,90+z),'x'),cyl(2,21,(25,y,90+z),'x'))
            ref(f'ref_tubo_{i}_{z}',tube,[183,190,196,255],
                'Tubo rígido nominal 4/2 mm; punta X=45, alimentación sin cerrar')
    for i,(x,y) in enumerate(((90,70),(90,170),(290,70),(290,170)),1):
        wheel=cut(box((36,26,4),(x-18,y-13,90)),box((14,28,2),(x-7,y-14,92.5)))
        add(f'apoyo_rueda_{i}',wheel,'coche')
    # Four full 87.5 mm LED strips rather than scaling a commercial strip.
    for side,y in enumerate((10.5,216),1):
        for i,x in enumerate((36,269),1):
            channel=cut(box((96,13.5,5),(x,y,195)),box((90,7.5,4),(x+3,y+3,197)))
            add(f'canal_luz_{side}_{i}',channel,'estructura')
            ref(f'ref_led_{side}_{i}',box((87.5,6,1.8),(x+4,y+3.7,197)),[243,231,171,255],
                'Tira blanca 12 V propuesta; cuatro tramos, cableado nuevo pendiente')

    ref('ref_panel_lateral_1',box((349,3,112.5),(25.5,6.5,92.5)),[153,205,223,55],'Panel cortado, no imprimir')
    ref('ref_panel_lateral_2',box((349,3,112.5),(25.5,230.5,92.5)),[153,205,223,55],'Panel cortado, no imprimir')
    ref('ref_panel_techo',box((349,230,3),(25.5,5,207)),[153,205,223,55],'Techo cortado, no imprimir')
    ref('ref_coche_reserva',box(C['envolvente_coche_reservada_mm'],C['origen_envolvente_coche_mm']),
        [222,156,62,65],'Reserva sin reducir de 280×145×90; miniatura sin medir')
    scene.apply_scale(.001)
    scene.metadata['units']='m'
    scene.export(OUT/'3d/vitrina-ensamblada.glb')
    catalog=dict(revision=C['revision'],unidades_stl='mm',unidades_glb='m',
        exterior_objetivo_mm=C['exterior_mm'],piezas=list(parts.values()),instancias=instances,
        referencias_no_imprimir=references,ensayos_fisicos=0,
        alcance='Anteproyecto de espacio y recorrido; fijaciones globales y arnés pendientes; no liberar fabricación')
    (OUT/'catalogo.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(revision=C['revision'],stl=len(parts),referencias=len(references),salida=str(OUT))))


if __name__=='__main__': main()
