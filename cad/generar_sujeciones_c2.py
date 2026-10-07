"""C2-M1: removable fuse tray, PCB supports and service-guide eyes.

Uses the delivered E6 case in the original D1 frame; never overwrites D1/E6.
Mesh checks include nominal hardware, E6 routes and sampled vertical removal.
Run with the project's CAD requirements, from any working directory.
"""
import base64
import hashlib
import itertools
import json
import math
from pathlib import Path
import re
import zipfile
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from verificar_espacio_e6 import box, segment, volume

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'outputs/c2-sujeciones-20261004'
D1 = ROOT/'outputs/c2-vitrina-completa-20261003'
E6 = ROOT/'outputs/c2-placa-arnes-20261003'
REV = 'C2-M1'
COLOR = {'case':[99,125,145,100], 'tray':[222,166,64,255], 'pcb':[44,130,99,255],
         'uno':[52,126,169,255], 'fuse':[205,113,64,255], 'hardware':[120,128,138,255]}


def dump(path, obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def union(*parts):
    return trimesh.boolean.union(list(parts),engine='manifold')


def cut(body, *parts):
    return trimesh.boolean.difference([body,*parts],engine='manifold')


def cylinder(x,y,z,diameter,height,sections=40):
    m=trimesh.creation.cylinder(radius=diameter/2,height=height,sections=sections)
    m.apply_translation([x,y,z+height/2])
    return m


def hexagon(x,y,z,af,height,turn=0):
    m=cylinder(0,0,0,af*2/math.sqrt(3),height,6)
    m.apply_transform(trimesh.transformations.rotation_matrix(turn,[0,0,1]))
    m.apply_translation([x,y,z])
    return m


def nut_pocket(x,y,z,direction,length=8):
    # A rectangular entry joins the hex recess to an accessible face.
    h,af=2.6,5.7
    if direction=='x+': entry=box([x,y-af/2,z],[length,af,h]); turn=0
    elif direction=='x-': entry=box([x-length,y-af/2,z],[length,af,h]); turn=0
    elif direction=='y+': entry=box([x-af/2,y,z],[af,length,h]); turn=math.pi/2
    else: entry=box([x-af/2,y-length,z],[af,length,h]); turn=math.pi/2
    return union(hexagon(x,y,z,af,h,turn),entry)


def hardware(x,y,head_z,pocket_z,turn=0):
    # Smooth nominal references only; threads, tool torque and tolerances excluded.
    bolt=union(cylinder(x,y,head_z-8,3,8),cylinder(x,y,head_z,5.5,3))
    nut=cut(hexagon(x,y,pocket_z+.1,5.5,2.4,turn),cylinder(x,y,pocket_z-.2,2.5,3))
    return bolt,nut


def config():
    return dict(revision=REV,fecha='2026-10-04',base_mecanica='C2-D2/C2-E6',
        caja_origen_mm=[205,3.2,4],placa_origen_mm=[211,10,13],
        pcb_centros_montaje_mm=[[214,13],[214,37],[288,13],[288,37]],
        bandeja_origen_mm=[208.5,42,40],bandeja_tamano_mm=[94.5,68,3],
        bandeja_tornillos_xy_mm=[[211.5,49],[211.5,105]],
        apoyos_bandeja=[dict(origen=[207,42,34],tamano=[14,68,6]),
                         dict(origen=[297,42,34],tamano=[19,68,6])],
        ranura_correa_mm=[6,1.8],correas_fusible=8,correas_guia_salida=1,
        correas_especificacion='Reutilizables, ancho <=5 mm y espesor <=1 mm; referencia/fuerza pendientes',
        herrajes=dict(tornillo='M3x8, cabeza cilíndrica nominal Ø5,5×3 mm',cantidad_tornillos=6,
                     tuerca='M3 DIN 934, nominal 5,5 mm entre caras y 2,4 mm altura',cantidad_tuercas=6,
                     taladro_impreso_mm=3.4,cavidad_tuerca_entre_caras_mm=5.7,cavidad_altura_mm=2.6,
                     roscas_modeladas=False,referencias_comerciales_confirmadas=False),
        extraccion=dict(direccion='+Z',desplazamiento_mm=75,paso_muestreo_mm=1,
                       requiere=['Retirar suelo_camara_2_1 y tapa_control',
                                 'Desconectar/soltar cableado de fusibles y correa de guía',
                                 'Retirar los dos tornillos de bandeja; retirar placa después si hace falta'],
                       accesibilidad_conductor_individual_verificada=False),
        cantidad_conjunto_impresa=112,cupon_fuera_de_conjunto=True,
        impresora_material_laminado_definidos=False,pruebas_fisicas=0,
        firmware='C2-E6 seco sin cambios',placa_sin_pistas=True,
        fuentes=[dict(url='https://nederland.bossard.com/en-us/standard-fastening-elements/screws/screws-and-bolts-with-internal-drive/912000a20030030',
                      consulta='2026-10-04',uso='Sólo geometría de cabeza M3 ISO 4762; no referencia de compra ni largo 30'),
                 dict(url='https://bossard.partcommunity.com/3d-cad-models/?info=bossard%2F01%2F01_100%2F01_100_200%2F01_100_200_10%2Fbn_115_116_117_20237_20539_20540_118_82415_119%2Fbn_116.prj',
                      consulta='2026-10-04',uso='Dimensiones nominales M3 DIN 934: 5,5 entre caras / 2,4 altura')])


def load_world(catalog):
    world={}
    for p in catalog['instancias']:
        m=trimesh.load_mesh(D1/'3d'/f'{p["pieza"]}.stl');m.apply_transform(p['stl_a_mundo_mm'])
        world[p['id']]=m
    for mod in json.loads((E6/'verificacion-espacio.json').read_text())['modificaciones_C2_D2']:
        m=trimesh.load_mesh(ROOT/mod['archivo'])
        inst=next(i for i in catalog['instancias'] if i['id']==mod['instance'])
        m.apply_transform(inst['stl_a_mundo_mm']);world[inst['id']]=m
    refs=trimesh.load(D1/'3d/vitrina-ensamblada.glb',force='scene')
    for n in ['ref_panel_lateral_1','ref_panel_lateral_2','ref_panel_techo','ref_ventilador','ref_deposito']:
        m=refs.geometry[n].copy();m.apply_scale(1000);world[n]=m
    return world


def build(c, case):
    supports=[];voids=[]
    for x,y in c['pcb_centros_montaje_mm']:
        supports.append(box([x-4,y-4,6.8],[8,8,6.2]))
        voids += [nut_pocket(x,y,8.1,'y+' if y==13 else 'y-',5),cylinder(x,y,6.4,3.4,7)]
    for p in c['apoyos_bandeja']:supports.append(box(p['origen'],p['tamano']))
    for x,y in c['bandeja_tornillos_xy_mm']:
        voids += [nut_pocket(x,y,35.2,'x+',8),cylinder(x,y,34.2,3.4,6.2)]
    # Two eyes join the wall for a loose, removable cable-guide loop.
    for y in [53,71]:
        supports.append(box([310,y,49],[6,8,8]))
        voids.append(box([309,y+1,51],[8,6,2]))
    new_case=cut(union(case,*supports),*voids)
    # The original transducer lead rises beside the rear-right tray corner.
    # Relieve the support only, leaving the original side wall (X >=315) intact.
    new_case=cut(new_case,box([294,106,33],[21,8,8]))
    # Preserve the E6 service hole through the added right support rail.
    new_case=cut(new_case,segment([309,64.2,45],[320,64.2,45],7.15))
    tray=box(c['bandeja_origen_mm'],c['bandeja_tamano_mm'])
    tray_voids=[cylinder(x,y,39,3.4,5) for x,y in c['bandeja_tornillos_xy_mm']]
    tray_voids.append(box([294,106,39],[22,8,5]))
    strap_slots=[]
    for y in [46,62,78,94]:
        for x in [235,261]:
            for sy in [y-2,y+11.2]:
                tray_voids.append(box([x-3,sy,39],[6,1.8,5]));strap_slots.append([x-3,sy,6,1.8])
        # Openings outside the fuse body; no thermal/airflow claim.
        tray_voids.append(box([279,y,39],[17,10,5]))
    tray=cut(tray,*tray_voids)
    # Print coupon tests the same nut entry, clearance hole and strap slots.
    coupon=box([0,0,0],[32,26,9])
    coupon=cut(coupon,nut_pocket(8,10,4.1,'x-',10),cylinder(8,10,2.4,3.4,7),
               box([19,5,-1],[6,1.8,11]),box([19,19,-1],[6,1.8,11]))
    c['ranuras_fusibles_xy_mm']=strap_slots
    return new_case,tray,coupon


def envelopes(h):
    p={'PCB_E6':box([211,10,13],[85,30,1.6]),
       'UNO_E6':box(h['mecanica']['uno_origen_propuesto_mm'],[68.6,53.4,24]),
       'GROVE_RESERVA':box([255,99,13],[40,20,12]),
       'USB_PLUG_RESERVA':box([210,47,18],[15,14,12])}
    for f in h['mecanica']['portafusibles']:
        p[f['id']]=box(f['origen_mm'],f['envolvente_mm'])
        o=f['origen_mm'];p[f['id']+'_EXTREMOS']=box([o[0]-10,o[1],o[2]],[68.5,11,11])
    placement=json.loads((ROOT/'electronica/c2-e6/colocacion.json').read_text())
    for t in placement['componentes']:
        b=t['courtyard'];height=20 if t['ref']=='QLED' else 10.1 if t['ref']=='DCDC' else 2
        p['COMP_'+t['ref']]=box([211+b[0],10+b[1],14.6],[b[2]-b[0],b[3]-b[1],height])
    return p


def collisions(objects, obstacles):
    hits=[]
    for n,a in objects.items():
        for k,b in obstacles.items():
            v=volume(a,b)
            if v>.02:hits.append(dict(objeto=n,obstaculo=k,volumen_mm3=round(v,4)))
    return hits


def verify(c, world, case, tray, p, h):
    case_key='caja_control_seca__1'
    retained={n:m for n,m in world.items() if n!=case_key}
    conflicts=collisions({'CAJA_M1':case,'BANDEJA_M1':tray},p)
    conflicts+=collisions({'CAJA_M1':case,'BANDEJA_M1':tray},retained)
    conflicts+=collisions({'BANDEJA_M1':tray},{'CAJA_M1':case})
    routes={}
    for r in h['rutas']:
        for i,(a,b) in enumerate(zip(r['waypoints_mm'],r['waypoints_mm'][1:])):
            routes[f'{r["id"]}_{i}']=segment(a,b,r['diametro_reserva_mm']/2)
    conflicts+=collisions(routes,{'CAJA_M1':case,'BANDEJA_M1':tray})
    metal={}
    for i,(x,y) in enumerate(c['pcb_centros_montaje_mm']+c['bandeja_tornillos_xy_mm'],1):
        is_pcb=i<=4; bz,nz=(14.6,8.1) if is_pcb else (43,35.2)
        bolt,nut=hardware(x,y,bz,nz,math.pi/2 if is_pcb else 0);metal[f'TORNILLO_{i}']=bolt;metal[f'TUERCA_{i}']=nut
        # Head/shank PCB contact and nut/shank threads are intentional.
        obs={n:m for n,m in p.items() if n!='PCB_E6'}
        conflicts+=collisions({f'TORNILLO_{i}':bolt,f'TUERCA_{i}':nut},obs)
        conflicts+=collisions({f'TORNILLO_{i}':bolt,f'TUERCA_{i}':nut},
                              {'CAJA_M1':case,'BANDEJA_M1':tray,**routes})
    # Tool cylinders refer to straight access with the tray removed.
    tools={}
    for i,(x,y) in enumerate(c['pcb_centros_montaje_mm'],1):tools[f'HERRAMIENTA_PCB_{i}']=cylinder(x,y,17.6,6,50)
    for i,(x,y) in enumerate(c['bandeja_tornillos_xy_mm'],1):tools[f'HERRAMIENTA_BANDEJA_{i}']=cylinder(x,y,46,6,30)
    conflicts+=collisions(tools,{'CAJA_M1':case,**{n:m for n,m in p.items() if not n.startswith('HF')}})
    # Lid and one chamber-floor panel must be removed before lifting the tray.
    removed=['tapa_control__1','suelo_camara_2_1__1']
    fixed={n:m for n,m in retained.items() if n not in removed}
    fixed['CAJA_M1']=case
    fixed.update({n:m for n,m in p.items() if not n.startswith('HF')})
    fixed.update(routes)
    moving={'BANDEJA_M1':tray,**{n:m for n,m in p.items() if n.startswith('HF')}}
    extraction=[]
    for dz in range(0,76):
        for n,m in moving.items():
            moved=m.copy();moved.apply_translation([0,0,dz])
            for hit in collisions({n:moved},fixed):hit['desplazamiento_z_mm']=dz;extraction.append(hit)
    # Exact continuous sweep for the tray's constant-section footprint.
    # Top triangles preserve all slots and the relieved rear-right corner.
    top=tray.faces[tray.face_normals[:,2]>.999]
    vertices,inverse=np.unique(tray.vertices[top.reshape(-1)],axis=0,return_inverse=True)
    sweep=trimesh.creation.extrude_triangulation(vertices[:,:2],inverse.reshape(-1,3),78)
    sweep.apply_translation([0,0,40])
    assert sweep.is_volume
    swept={'BANDEJA_M1':sweep}
    for n,m in moving.items():
        if n=='BANDEJA_M1':continue
        size=m.extents.copy();size[2]+=75
        swept[n]=box(m.bounds[0],size)
    continuous=collisions(swept,fixed)
    # Fastening slot is deliberately larger than a nut, but needs calibration.
    screw_bottoms=[14.6-8,43-8]
    return dict(revision=REV,envolventes_e6=len(p),
        conflictos_estaticos=conflicts,conflictos_extraccion=extraction,
        conflictos_barrido_continuo=continuous,barrido_continuo_verificado=True,
        extraccion_posiciones_muestreadas=76,piezas_retiradas_para_acceso=removed,
        acceso_herramienta_recta_mm=6,herrajes_nominales=len(metal),
        fondo_minimo_bajo_tornillo_pcb_mm=round(screw_bottoms[0]-4,2),
        espesor_fondo_restante_bajo_taladro_pcb_mm=2.4,
        holgura_vertical_uno_bandeja_mm=3,
        holgura_lateral_uno_apoyo_derecho_mm=round(297-(225+68.6),2),
        holgura_cabeza_tornillo_bandeja_reserva_cable_fusible_mm=.75,
        curvas_cables_verificadas=False,retencion_carga_correas_verificada=False,
        impresion_validada=False,rigidez_termica_validada=False,estanqueidad_validada=False,
        alcance='Intersecciones nominales >0,02 mm³; barrido continuo +Z de 75 mm y muestras cada 1 mm; cables E6 incluidos, cables de fusibles/correas no modelados'),metal,routes


def export_piece(name,m,kind,quantity,transform=None):
    t=np.eye(4) if transform is None else np.array(transform).copy()
    printed=m.copy();printed.apply_transform(t)
    shift=-printed.bounds[0];printed.apply_translation(shift);t[:3,3]+=shift
    path=OUT/'3d'/f'{name}.stl';printed.export(path)
    loaded=trimesh.load_mesh(path)
    assert loaded.is_watertight and loaded.is_volume and len(loaded.split())==1,name
    assert max(loaded.extents)<=180,name
    return dict(id=name,archivo=str(path.relative_to(ROOT)),uso=kind,cantidad=quantity,
        limites_impresion_mm=loaded.extents.round(3).tolist(),volumen_mm3=round(loaded.volume,3),
        malla_cerrada=True,solidos=1,sha256=sha(path),
        stl_a_mundo_mm=np.linalg.inv(t).round(8).tolist())


def visual(world,case,tray,p,metal,routes):
    objects={}
    # Focused viewer uses mm; GLB export uses metres.
    objects['CAJA_M1']=case.copy();objects['CAJA_M1'].visual.vertex_colors=COLOR['case']
    objects['BANDEJA_M1']=tray.copy();objects['BANDEJA_M1'].visual.vertex_colors=COLOR['tray']
    for n,m in p.items():
        if n.endswith('_EXTREMOS'):continue
        mm=m.copy();mm.visual.vertex_colors=(COLOR['fuse'] if n.startswith('HF') else COLOR['pcb'] if n.startswith(('PCB','COMP')) else COLOR['uno'])
        objects[n]=mm
    for n,m in metal.items():
        mm=m.copy();mm.visual.vertex_colors=COLOR['hardware'];objects[n]=mm
    for n,m in routes.items():
        mm=m.copy();mm.visual.vertex_colors=[150,72,176,200];objects[n]=mm
    scene=trimesh.Scene()
    data=[]
    for n,m in objects.items():
        scene.add_geometry(m,geom_name=n,node_name=n)
        verts=np.column_stack((m.triangles.reshape(-1,3),np.repeat(m.face_normals,3,axis=0))).astype('<f4')
        data.append(dict(name=n,color=(m.visual.vertex_colors[0]/255).round(4).tolist(),count=len(verts),buf=base64.b64encode(verts.tobytes()).decode()))
    template=(ROOT/'cad/visor_vitrina.html').read_text().replace('__GEOMETRY__',json.dumps(data,separators=(',',':')))
    template=template.replace('GTWIND · C2-D1','GTWIND · C2-M1').replace('Vitrina completa C2-D1','Caja desmontable C2-M1')
    template=template.replace('660 × 432 × 260 mm · Diseño digital para el Huracán Performante 1:18','Bandeja de fusibles y apoyos de placa · Propuesta digital sin ensayos físicos')
    template=template.replace('<option value="inside">Interior de la base</option><option value="structure">Piezas impresas</option>',
        '<option value="inside">Sin bandeja ni fusibles</option><option value="structure">Sólo piezas impresas</option>')
    template=template.replace('<label><input type="checkbox" id="glass" checked> Mostrar ventanas</label>',
        '<label><input type="checkbox" id="glass" checked> Mostrar caja</label>')
    template=template.replace("o.name.startsWith('ref_panel')","o.name==='CAJA_M1'")
    template=template.replace("return !o.name.startsWith('ref_');","return /^(CAJA_M1|BANDEJA_M1)$/.test(o.name);")
    template=re.sub(r"if\(mode==='inside'\)return /\^.*?\.test\(o.name\);", "if(mode==='inside')return !/^(BANDEJA_M1|HF|TORNILLO_[56])/.test(o.name);",template)
    template=template.replace('s=zoom/450','s=zoom/88').replace('center=[330,216,125]','center=[262,66,36]')
    template=template.replace('El bloque ámbar reserva 280 × 145 × 90 mm para el coche. Ventanas y componentes comerciales aparecen como referencias. El modelo permite inspeccionar encajes y accesos; el flujo de aire y el efecto de la niebla siguen sin validar.',
        'Bandeja ocre, placa verde, referencias de componentes y herrajes grises. La salida incorpora dos ojales para una correa de guía suelta; no valida sellado ni resistencia. Cables internos de fusibles y correas no están modelados.')
    template=template.replace('Interior: vaso, caja seca y extractor. La base se muestra transparente.','Bandeja retirada: acceso a la placa. Requiere quitar tapa y suelo frontal central del conjunto.')
    (OUT/'visor-caja.html').write_text(template)
    scene.apply_scale(.001);scene.export(OUT/'montaje-caja.glb')
    render(objects)


def render(objects):
    image=Image.new('RGB',(1500,900),'#eff3f5');draw=ImageDraw.Draw(image)
    font=lambda s:ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',s)
    draw.text((48,32),'GTWIND C2-M1 · Interior desmontable',font=font(32),fill='#203743')
    draw.text((48,80),'Bandeja 94,5 × 68 mm · 4 apoyos para placa · Tuercas accesibles antes de montar',font=font(21),fill='#526c78')
    right=np.array([.90,-.44,0]);up=np.array([.24,.49,.84]);depth=np.cross(right,up)
    pixels=np.array(image).copy();zbuffer=np.full((900,1500),-np.inf)
    for idx,title in enumerate(['Conjunto instalado','Bandeja levantada 35 mm']):
        cx=385+idx*735;cy=465;s=4.4
        for name,original in objects.items():
            if name.startswith(('FAN_','TRANSDUCTOR_','LED_')):continue
            m=original.copy()
            if idx and name in ['TORNILLO_5','TORNILLO_6']:continue
            if idx and (name=='BANDEJA_M1' or name.startswith('HF')):
                m.apply_translation([0,0,35])
            if name=='CAJA_M1':
                # Cutaway removes front and right wall above the floor for a readable view.
                m=cut(m,box([296,0,7],[40,140,80]),box([200,0,7],[130,7,80]))
            color=np.array(m.visual.vertex_colors[0][:3] if name!='CAJA_M1' else [187,202,214])
            for tri,normal in zip(m.triangles,m.face_normals):
                pts=tri-[261.5,65.5,35]
                xy=np.column_stack((cx+pts@right*s,cy-pts@up*s))
                shade=.72+.25*abs(float(normal@np.array([.3,-.4,.866])))
                # Per-pixel depth prevents artifacts from overlapping large faces.
                left,top=np.maximum(np.floor(xy.min(axis=0)).astype(int),[0,0])
                right_edge,bottom=np.minimum(np.ceil(xy.max(axis=0)).astype(int),[1499,899])
                if left>right_edge or top>bottom:continue
                a,b,c=xy;den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
                if abs(den)<1e-8:continue
                yy,xx=np.mgrid[top:bottom+1,left:right_edge+1];xx=xx+.5;yy=yy+.5
                wa=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
                wb=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den;wc=1-wa-wb
                depths=pts@depth;zz=wa*depths[0]+wb*depths[1]+wc*depths[2]
                target=zbuffer[top:bottom+1,left:right_edge+1]
                mask=(wa>=-1e-8)&(wb>=-1e-8)&(wc>=-1e-8)&(zz>target)
                target[mask]=zz[mask]
                pixels[top:bottom+1,left:right_edge+1][mask]=np.clip(color*shade,0,255).astype(np.uint8)
    image=Image.fromarray(pixels);draw=ImageDraw.Draw(image)
    for idx,title in enumerate(['Conjunto instalado','Bandeja levantada 35 mm']):
        draw.text((165+idx*735,765),title,font=font(23),fill='#203743')
    draw.text((48,830),'Vista con paredes recortadas para inspección · Geometría y movimiento nominales verificados',font=font(20),fill='#203743')
    draw.text((48,865),'Sin impresión, cableado completo, ensayo de rigidez ni estanqueidad; el circuito E6 sigue sin pistas.',font=font(18),fill='#526c78')
    image.save(OUT/'vista-caja.png')


def preserve(catalog):
    for p in catalog['piezas']:assert sha(D1/'3d'/p['archivo'])==p['sha256'],p['archivo']
    living={'README.md','cad/README.md','data/README.md','firmware/README.md'}
    entries=json.loads((E6/'manifest.json').read_text())['archivos']
    for p in entries:
        if p['ruta'] not in living:assert sha(ROOT/p['ruta'])==p['sha256'],p['ruta']
    return dict(STL_D1_preservados=len(catalog['piezas']),fuentes_E6_preservadas=True)


def package():
    files=[ROOT/'cad/generar_sujeciones_c2.py',ROOT/'data/c2-sujeciones.json',ROOT/'docs/13-caja-desmontable-c2.md',
           ROOT/'README.md',ROOT/'cad/README.md',ROOT/'data/README.md']
    files+=sorted(p for p in OUT.rglob('*') if p.is_file() and p.name!='manifest.json' and p.suffix!='.zip')
    dump(OUT/'manifest.json',dict(revision=REV,archivos=[dict(ruta=str(p.relative_to(ROOT)),sha256=sha(p)) for p in files]))
    with zipfile.ZipFile(OUT/'kit-sujeciones-c2-m1.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in files+[OUT/'manifest.json']:z.write(p,p.relative_to(ROOT))


def main():
    (OUT/'3d').mkdir(parents=True,exist_ok=True)
    c=config();catalog=json.loads((D1/'catalogo.json').read_text());integrity=preserve(catalog)
    world=load_world(catalog);h=json.loads((E6/'arnes.json').read_text());p=envelopes(h)
    case,tray,coupon=build(c,world['caja_control_seca__1'])
    report,metal,routes=verify(c,world,case,tray,p,h);report.update(integrity)
    dump(OUT/'verificacion-sujeciones.json',report)
    assert not report['conflictos_estaticos'],report['conflictos_estaticos']
    assert not report['conflictos_extraccion'],report['conflictos_extraccion'][:20]
    assert not report['conflictos_barrido_continuo'],report['conflictos_barrido_continuo']
    pieces=[export_piece('caja_control_seca-m1',case,'Sustituye caja_control_seca-e6 y caja_control_seca D1',1),
            export_piece('bandeja_fusibles-m1',tray,'Añade una pieza al conjunto',1),
            export_piece('cupon_sujeciones-m1',coupon,'Calibración fuera del montaje',1)]
    dump(ROOT/'data/c2-sujeciones.json',c)
    dump(OUT/'catalogo-sujeciones.json',dict(revision=REV,piezas=pieces,cantidad_conjunto=112,
        cantidad_extra_calibracion=1,base_D1_requerida=True,suelos_E6_requeridos=True))
    visual(world,case,tray,p,metal,routes)
    reg=OUT/'registro-validacion.json'
    if not reg.exists():dump(reg,dict(revision=REV,pruebas=[dict(id=f'M1-{i:02}',nombre=n,estado='pendiente',resultado=None,evidencias=[]) for i,n in enumerate([
        'Cupón: tuerca/tornillo/correas y calidad del puente', 'Bandeja: apoyo, rigidez y ciclos de desmontaje',
        'Caja: montaje real de PCB y componentes', 'Salida: guía, roce y retención real',
        'Térmica, salpicaduras y estanqueidad de caja'],1)]))
    print(json.dumps(dict(revision=REV,STL=len(pieces),envolventes=len(p),
        posiciones_extraccion=76,conflictos_estaticos=len(report['conflictos_estaticos']),
        conflictos_extraccion=len(report['conflictos_extraccion']),**integrity),ensure_ascii=False))


if __name__=='__main__':main()
