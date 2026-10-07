"""End retention, continuous nut insertion, cap/grille service and seals."""
import json
from pathlib import Path
import runpy
import sys

import manifold3d
import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[1]
sys.argv=[str(ROOT/'tests/minimal_c3_test.py')]+(sys.argv[1:] or ['--config',str(ROOT/'data/c3-extremos.json')])
ctx=runpy.run_path(str(ROOT/'tests/minimal_c3_test.py'))
world=ctx['world'];refs=ctx['refs'];hit=ctx['hit'];CAT=ctx['CAT'];OUT=ctx['OUT'];C=ctx['C'];report=ctx['report']
allparts={**world,**refs}
assert not any(n.startswith(('pared_frontal_', 'pared_entrada_lado_', 'enderezador_')) for n in world)
assert len([n for n in world if n.startswith('plenum_entrada_')])==2


def swept(mesh,delta):
    points=np.vstack([mesh.vertices,mesh.vertices+np.asarray(delta)])
    hull=manifold3d.Manifold.hull_points(points).to_mesh()
    return trimesh.Trimesh(vertices=hull.vert_properties[:,:3],faces=hull.tri_verts)


insertions=[]
for entry in CAT['inserciones_tuercas_extremos']:
    f=next(f for f in CAT['fijaciones'] if f['id']==entry['fijacion'])
    targets={n:v for n,v in allparts.items() if n not in {f['tuerca'],f['tornillo']}
        and not n.startswith(('ref_panel', 'ref_coche', 'apoyo_rueda_'))}
    if f['grupo']=='tapas_extremos':
        targets={n:v for n,v in targets.items() if not n.startswith(('tapa_entrada_', 'tapa_salida_'))}
    if f['grupo']=='rejilla_a_salida':targets.pop('rejilla_salida_vertical')
    collisions=hit(swept(refs[f['tuerca']],entry['desplazamiento_mm']),targets)
    assert not collisions,(entry,collisions)
    insertions.append({**entry,'colisiones':collisions})
assert len(insertions)==20

service=[]
for prefix,delta,groups in [('tapa_', (0,0,20),{'tapas_extremos'}),
                          ('rejilla_salida_',(-15,0,0),{'rejilla_a_salida'})]:
    removed={n for f in CAT['fijaciones'] if f['grupo'] in groups for n in (f['tuerca'],f['tornillo'])}
    targets={n:v for n,v in allparts.items() if n not in removed and not n.startswith(
        ('ref_panel', 'ref_coche',prefix))}
    if prefix=='tapa_':targets={n:v for n,v in targets.items() if not n.startswith('ref_junta_extremo_')}
    # Convex hull bounds actual solid travel conservatively; cap gasket must
    # first be peeled from the cap-wall interface, not claimed reusable.
    for n,v in world.items():
        if not (n.startswith(('tapa_entrada_','tapa_salida_')) if prefix=='tapa_' else n=='rejilla_salida_vertical'):continue
        parts=[v]
        if prefix=='tapa_':
            # Partition the actual thin skirts from the upper plate. A hull
            # of the entire cap would falsely fill the space under its plate.
            def clip(z0,z1):
                region=trimesh.creation.box(extents=(402,242,z1-z0))
                region.apply_translation((200,120,(z0+z1)/2))
                return trimesh.boolean.intersection([v,region],engine='manifold')
            upper=clip(200,211);lower=clip(190,200)
            assert abs(upper.volume+lower.volume-v.volume)<.02
            lower.update_faces(np.any(lower.triangles[:,:,2]<199.9999,axis=1))
            lower.remove_unreferenced_vertices()
            parts=[upper,*lower.split(only_watertight=False)]
        collisions=[entry for part in parts for entry in hit(swept(part,delta),targets)]
        assert not collisions,(n,collisions)
        service.append(dict(pieza=n,recorrido_mm=list(delta),colisiones=collisions,
            particiones_solido=len(parts),
            requiere=('Retirar cubierta y tornillos; despegar junta del extremo antes de separar tapas' if prefix=='tapa_' else 'Retirar cubierta y cuatro tornillos de rejilla')))
assert len(service)==5

covered=[]
for end,x in [('entrada',.1),('salida',399.1)]:
    for y in (35,100,140,205):
        probe=trimesh.creation.box(extents=(.8,5,2))
        probe.apply_translation((x+.4,y,195.3))
        contacts=hit(probe,world)
        assert contacts and all(c['pieza'].startswith(f'tapa_{end}_') for c in contacts)
        covered.append(dict(extremo=end,y_mm=y,tapa_cubre_boca=True))

gaskets={n:v for n,v in refs.items() if n.startswith('ref_junta_extremo_')}
assert len(gaskets)==2
for n,v in gaskets.items():
    assert v.is_volume and np.allclose(v.extents,[1,231,120],atol=.001)
    assert not hit(v,world),'Gasket must occupy its actual recess and pane gap'
    bounds=v.bounds
    assert np.allclose(bounds[:,0],[24.5,25.5] if n.endswith('entrada') else [374.5,375.5],atol=.001)
    pane_edge=25.5 if n.endswith('entrada') else 374.5
    assert np.isclose(bounds[1 if n.endswith('entrada') else 0,0],pane_edge,atol=.001)
    # For each gasket strip, check that printed material carries its recessed
    # back face; a floating clear reference would otherwise also pass collisions.
    x=24.35 if n.endswith('entrada') else 375.5
    for y,z,size in [(4.5,91,(.15,3,108)),(232.5,91,(.15,3,108)),(10,207,(.15,100,3)),(130,207,(.15,100,3))]:
        support=trimesh.creation.box(extents=size);support.apply_translation(np.asarray((x,y,z))+np.asarray(size)/2)
        assert hit(support,world),(n,'unsupported gasket seat',y,z)

for i in range(11):
    size=np.array([4.2,111.8,5.8]);origin=np.array([374.9,64.1,94.1+i*9])
    probe=trimesh.creation.box(extents=size);probe.apply_translation(origin+size/2)
    assert not hit(probe,world),(i,'blocked reinforced grille slot')

report['ranuras_rejilla_verificadas']=dict(cantidad=11,ancho_nominal_mm=112,alto_nominal_mm=6,area_nominal_mm2=7392)
report.update(insercion_tuercas_extremos=insertions,retirada_tapas_y_rejilla=service,
    bocas_tuercas_cubiertas_por_tapas=covered,
    extremos_tapas_rejilla_conectados_por_asientos=True,enderezador_integrado_en_plenum=True,
    alojamientos_juntas_comprobados=2,juntas_en_estado_instalado_supuesto=True,
    compresion_material_simulada=False,estanqueidad_validada=False,
    alcance='Geometría de retención de extremos y juntas nominales; no valida impresión, apriete, adhesivo, fugas ni cubierta')
(OUT/'verificacion-montaje.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(revision=C['revision'],inserciones_nuevas=len(insertions),servicios_tapas_rejilla=len(service),
    alojamientos_junta=len(gaskets),choques=0,ensayos_fisicos=0),ensure_ascii=False))
