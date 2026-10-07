"""Verify proposed envelopes/centreline tubes against delivered C2-D1 meshes.

No regeneration of D1. New LED holes are evaluated virtually and kept as a
separate proposed change; existing STL files remain byte-identical.
"""
import json
from pathlib import Path
import itertools
import base64
import hashlib
import numpy as np
import trimesh
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/c2-placa-arnes-20261003'
D1=ROOT/'outputs/c2-vitrina-completa-20261003'


def box(origin,size,color=None):
    m=trimesh.creation.box(size)
    m.apply_translation(np.array(origin)+np.array(size)/2)
    if color is not None: m.visual.vertex_colors=color
    return m


def segment(a,b,radius):
    a,b=np.array(a),np.array(b); direction=b-a
    m=trimesh.creation.cylinder(radius=radius,height=np.linalg.norm(direction),sections=16)
    t=trimesh.geometry.align_vectors([0,0,1],direction)
    t[:3,3]=(a+b)/2; m.apply_transform(t)
    return m


def overlap(a,b): return np.min(np.minimum(a.bounds[1],b.bounds[1])-np.maximum(a.bounds[0],b.bounds[0]))>1e-4


def volume(a,b):
    if not overlap(a,b): return 0
    m=trimesh.boolean.intersection([a,b],engine='manifold')
    return abs(float(m.volume)) if len(m.faces) else 0


def main():
    h=json.loads((OUT/'arnes.json').read_text()); placement=json.loads((ROOT/'electronica/c2-e6/colocacion.json').read_text())
    catalog=json.loads((D1/'catalogo.json').read_text())
    world={}
    for p in catalog['instancias']:
        m=trimesh.load_mesh(D1/'3d'/f'{p["pieza"]}.stl')
        m.apply_transform(p['stl_a_mundo_mm']); world[p['id']]=m
    refs=trimesh.load(D1/'3d/vitrina-ensamblada.glb',force='scene')
    for name in ['ref_panel_lateral_1','ref_panel_lateral_2','ref_panel_techo','ref_ventilador','ref_deposito']:
        m=refs.geometry[name].copy(); m.apply_scale(1000); world[name]=m
    proposed={
        'UNO_E6':box(h['mecanica']['uno_origen_propuesto_mm'],[68.6,53.4,24],[68,140,170,255]),
        'GROVE_RESERVA':box(h['mecanica']['driver_origen_mm'],[40,20,12],[72,167,131,255]),
        'PCB_E6':box([211,10,13],[85,30,1.6],[32,110,78,255]),
        'USB_PLUG_RESERVA':box([210,47,18],[15,14,12],[145,151,158,255])}
    for f in h['mecanica']['portafusibles']:
        proposed[f['id']]=box(f['origen_mm'],f['envolvente_mm'],[230,168,75,255])
        # Axial ends form reservation boxes; same holder body intentionally overlaps.
        o=f['origen_mm']; proposed[f['id']+'_EXTREMOS']=box([o[0]-10,o[1],o[2]],
            [68.5,11,11],[220,192,140,80])
    for p in placement['componentes']:
        b=p['courtyard']
        height=20 if p['ref']=='QLED' else 10.1 if p['ref']=='DCDC' else 2
        proposed['COMP_'+p['ref']]=box([211+b[0],10+b[1],14.6],[b[2]-b[0],b[3]-b[1],height],[71,103,93,255])
    geometry_conflicts=[]
    for n,a in proposed.items():
        for other,b in world.items():
            v=volume(a,b)
            if v>.02: geometry_conflicts.append(dict(propuesta=n,existente=other,volumen_mm3=round(v,3)))
    envelope_conflicts=[]
    for (n,a),(other,b) in itertools.combinations(proposed.items(),2):
        # Board components intentionally touch the board; holder ends include their
        # body. Those contacts are not treated as unrelated-object intersections.
        if n.startswith('COMP_') and other=='PCB_E6' or other.startswith('COMP_') and n=='PCB_E6': continue
        if n.removesuffix('_EXTREMOS')==other.removesuffix('_EXTREMOS'): continue
        v=volume(a,b)
        if v>.02: envelope_conflicts.append(dict(primera=n,segunda=other,volumen_mm3=round(v,3)))
    # Four candidate wires are separate routes, not a packed/bent physical bundle.
    holes=[dict(x=300,y=30,diametro=6.3,pieza='suelo_camara_2_1'),
           dict(x=300,y=402,diametro=6.3,pieza='suelo_camara_2_3')]
    virtual={k:v.copy() for k,v in world.items()}
    modifications=[]
    for hole in holes:
        cutter=segment([hole['x'],hole['y'],94],[hole['x'],hole['y'],102],hole['diametro']/2)
        keys=[k for k in world if k.startswith(hole['pieza']+'__')]; assert len(keys)==1
        virtual[keys[0]]=trimesh.boolean.difference([virtual[keys[0]],cutter],engine='manifold')
        modifications.append(dict(pieza=hole['pieza'],instance=keys[0],cambio=hole))
    cutter=segment([312,64.2,45],[320,64.2,45],14.3/2)
    key=next(k for k in world if k.startswith('caja_control_seca__'))
    virtual[key]=trimesh.boolean.difference([virtual[key],cutter],engine='manifold')
    modifications.append(dict(pieza='caja_control_seca',instance=key,
        cambio=dict(centro_mm=[318,64.2,45],eje='x',diametro_original_mm=8.3,diametro_nuevo_mm=14.3)))
    routes=[]; tubes={}
    for route in h['rutas']:
        tubes[route['id']]=[]; existing_hits=[]; virtual_hits=[]; props=[]
        for i,(a,b) in enumerate(zip(route['waypoints_mm'],route['waypoints_mm'][1:])):
            tube=segment(a,b,route['diametro_reserva_mm']/2)
            tubes[route['id']].append(tube)
            for name,m in world.items():
                v=volume(tube,m)
                if v>.02: existing_hits.append(dict(segmento=i,pieza=name,volumen_mm3=round(v,3)))
            for name,m in virtual.items():
                v=volume(tube,m)
                if v>.02: virtual_hits.append(dict(segmento=i,pieza=name,volumen_mm3=round(v,3)))
            for name,m in proposed.items():
                if name=='PCB_E6' or name.startswith('COMP_'): continue
                # The original Grove lead begins at its own module boundary.
                if route['id']=='TRANSDUCTOR' and name=='GROVE_RESERVA' and i==0: continue
                v=volume(tube,m)
                if v>.02: props.append(dict(segmento=i,reserva=name,volumen_mm3=round(v,3)))
        routes.append(dict(id=route['id'],conflictos_C2_D1=existing_hits,conflictos_con_pasadas_LED_propuestas=virtual_hits,
                          conflictos_reservas=props,curvaturas_y_bundle_validados=False))
    report=dict(revision='C2-E6',reservas=len(proposed),conflictos_reservas_geometria=geometry_conflicts,
        conflictos_entre_reservas=envelope_conflicts,rutas=routes,pasos_LED_propuestos=holes,modificaciones_C2_D2=modifications,
        STL_C2_D1_modificados=False,encaje_fisico_validado=False,
        exclusiones=['Clips/bandeja de portafusibles, contactos/terminales y conductores internos individuales',
                    'Radios de curvatura, varios cables juntos en gland, caudal/salpicaduras y accesibilidad',
                    'Grove/USB en reservas propias, cable transductor original sin medidas, puntos de servicio fan supuestos'])
    (OUT/'verificacion-espacio.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    assert not geometry_conflicts,geometry_conflicts
    assert not envelope_conflicts,envelope_conflicts
    assert not any(r['conflictos_con_pasadas_LED_propuestas'] or r['conflictos_reservas'] for r in routes),routes
    folder=OUT/'3d-c2-d2'; folder.mkdir(exist_ok=True)
    for mod in modifications:
        inst=next(p for p in catalog['instancias'] if p['id']==mod['instance'])
        m=virtual[mod['instance']].copy()
        m.apply_transform(np.linalg.inv(inst['stl_a_mundo_mm']))
        assert m.is_watertight and m.is_volume and len(m.split())==1
        assert max(m.extents)<=180+1e-4
        path=folder/(mod['pieza']+'-e6.stl'); m.export(path)
        mod.update(archivo=str(path.relative_to(ROOT)),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                   cantidad_sustitucion=1,malla_cerrada=True,orientacion='Orientación de impresión heredada C2-D1')
    (OUT/'verificacion-espacio.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    # Viewer assembly is a supplement; exact D1 printed meshes remain unchanged.
    scene=trimesh.Scene()
    for name,m in virtual.items():
        mm=m.copy(); mm.visual.vertex_colors=[173,183,190,90]; scene.add_geometry(mm,node_name=name,geom_name=name)
    for name,m in proposed.items(): scene.add_geometry(m,node_name=name,geom_name=name)
    for rid,parts in tubes.items():
        col={'FAN':[33,119,160,255],'TRANSDUCTOR':[160,84,170,255],
             'LED_FRONTAL':[222,151,45,255],'LED_TRASERO':[52,160,91,255]}[rid]
        for i,m in enumerate(parts):
            m.visual.vertex_colors=col; scene.add_geometry(m,node_name=f'{rid}_{i}',geom_name=f'{rid}_{i}')
    data=[]
    for name,m in scene.geometry.items():
        pos=m.triangles.reshape(-1,3).astype('<f4')
        normals=np.repeat(m.face_normals,3,axis=0).astype('<f4')
        buf=np.column_stack((pos,normals)).astype('<f4').tobytes()
        data.append(dict(name=name,color=(m.visual.vertex_colors[0]/255).round(4).tolist(),
                         count=len(pos),buf=base64.b64encode(buf).decode()))
    template=(ROOT/'cad/visor_vitrina.html').read_text()
    template=template.replace('__GEOMETRY__',json.dumps(data,separators=(',',':')))
    template=template.replace('GTWIND · C2-D1','GTWIND · C2-E6').replace('Vitrina completa C2-D1','Placa y arnés C2-E6')
    template=template.replace('value="inside"','value="inside" selected').replace('value="structure">Piezas impresas','value="control">Caja de control')
    template=template.replace("mode==='structure'","mode==='control'").replace("return !o.name.startsWith('ref_');",
        "return /^(caja_control|UNO_E6|GROVE|PCB_E6|USB_PLUG|HF|COMP_)/.test(o.name);")
    template=template.replace('ref_ventilador)/','ref_ventilador|UNO_E6|GROVE|PCB_E6|USB_PLUG|HF|COMP_|FAN_|TRANSDUCTOR_|LED_)/')
    template=template.replace('s=zoom/450','s=zoom/(document.getElementById(\'mode\').value===\'control\'?110:450)')
    template=template.replace('center=[330,216,125]','center=document.getElementById(\'mode\').value===\'control\'?[260,66,35]:[330,216,125]')
    template=template.replace('El bloque ámbar reserva 280 × 145 × 90 mm para el coche. Ventanas y componentes comerciales aparecen como referencias. El modelo permite inspeccionar encajes y accesos; el flujo de aire y el efecto de la niebla siguen sin validar.',
        'Propuesta C2-E6: placa sin pistas, cuerpos y reservas de componentes, cuatro rutas sin curvas físicas y tres piezas C2-D2 alternativas. Faltan retención, medidas reales, ruteo y pruebas eléctricas.')
    template=template.replace('Interior: vaso, caja seca y extractor. La base se muestra transparente.',
        'Interior E6: placa, portafusibles y recorridos propuestos. La geometría estructural se muestra transparente.')
    (OUT/'visor-placa-arnes.html').write_text(template)
    scene.apply_scale(.001); scene.export(OUT/'montaje-placa-arnes.glb')
    render_board(placement)
    print(json.dumps(dict(reservas=len(proposed),conflictos_reservas=0,
        rutas=[dict(id=r['id'],conflictos_actuales=len(r['conflictos_C2_D1']),conflictos_virtuales=len(r['conflictos_con_pasadas_LED_propuestas'])) for r in routes]),ensure_ascii=False))


def render_board(p):
    img=Image.new('RGB',(1500,740),'#f2f5f6'); d=ImageDraw.Draw(img)
    path='/System/Library/Fonts/Supplemental/Arial.ttf'
    def font(size):return ImageFont.truetype(path,size)
    d.text((70,38),'GTWIND C2-E6 · Colocación de placa 85 × 30 mm',fill='#203743',font=font(31))
    d.text((70,86),'42 componentes y 5 grupos de pads · Sin pistas, DRC ni aprobación de fabricación',fill='#526c78',font=font(21))
    ox,oy,s=70,155,16
    d.rectangle((ox,oy,ox+85*s,oy+30*s),fill='#e0efdf',outline='#2b5c47',width=3)
    for item in p['componentes']:
        b=item['courtyard']; rect=[ox+b[0]*s,oy+b[1]*s,ox+b[2]*s,oy+b[3]*s]
        col='#d0e3f3' if item['ref'].startswith(('U','ISO','DCDC')) else '#f4e1b5' if item['ref'].startswith('Q') else '#fff'
        d.rectangle(rect,fill=col,outline='#71908a',width=1)
        size=13
        while size>7 and d.textlength(item['ref'],font=font(size))>rect[2]-rect[0]-4:size-=1
        d.text((rect[0]+2,rect[1]+3),item['ref'],fill='#193d37',font=font(size))
    for ref,v in p['puertos'].items():
        x,y=v['at']
        for i in range(len(v['nets'])):
            px,py=ox+(x+(0 if v['vertical'] else i*2.54))*s,oy+(y+(i*2.54 if v['vertical'] else 0))*s
            d.ellipse((px-12,py-12,px+12,py+12),fill='#dab873',outline='#785c32')
            d.ellipse((px-4,py-4,px+4,py+4),fill='white')
        d.text((ox+x*s-18,oy+y*s-30),ref,fill='#23483d',font=font(12))
    for x,y in p['agujeros_montaje_mm']:
        px,py=ox+x*s,oy+y*s;r=1.6*s
        d.ellipse((px-r,py-r,px+r,py+r),fill='#f2f5f6',outline='#2b5c47',width=2)
    d.text((70,666),'Vista superior · Huellas oficiales KiCad con redes asignadas · Archivo editable incluido',fill='#203743',font=font(20))
    d.text((70,699),'La ausencia de solapes entre huellas no valida disipación, fabricación ni montaje físico.',fill='#526c78',font=font(18))
    img.save(OUT/'placa-colocacion.png')


if __name__=='__main__': main()
