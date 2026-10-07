"""C3-M3: actual frame removal, hidden support, cover lift and nut insertion."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

import manifold3d
import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[1]
sys.argv=[str(ROOT/'tests/montaje_c3_test.py')]+(sys.argv[1:] or ['--config',str(ROOT/'data/c3-minimal.json')])
context=runpy.run_path(str(ROOT/'tests/montaje_c3_test.py'))
world=context['world'];refs=context['refs'];hit=context['intersections']
CAT=context['CAT'];OUT=context['OUT'];C=context['C'];report=context['report']
assert not any(n.startswith(('marco_lateral_','brida_techo_')) for n in world)
assert (len(world),len(CAT['fijaciones']))==({'C3-M3':(69,58),'C3-M4':(65,78),'C3-M5':(65,97),'C3-M6':(64,113),'C3-M7':(73,126),'C3-M8':(79,138)}[C['revision']])
assert len([n for n in world if n.startswith('zocalo_oculto_')])==6
assert all(m.bounds[1,2]<=90.001 for n,m in world.items() if n.startswith('zocalo_oculto_'))
assert all(np.allclose(m.bounds[:,2],([87,95] if C['revision'] in {'C3-M7','C3-M8'} else [90,95]),atol=.001) for n,m in world.items() if n.startswith('canal_luz_'))
for side,y in ((1,0),(2,224)):
    zone=trimesh.creation.box(extents=[349,16,114.9]);zone.apply_translation([200,y+8,152.55])
    # Old frame zones above the new 5 mm light line contain NO opaque print.
    assert not hit(zone,world),(side,'printed frame still obstructs glazing')

sample=CAT['muestra_zocalo_fuera_montaje'];path=OUT/'3d'/sample['archivo'];mesh=trimesh.load_mesh(path)
assert hashlib.sha256(path.read_bytes()).hexdigest()==sample['sha256']
assert mesh.is_volume and len(mesh.split())==1 and path.stem not in world


def sweep(m,height):
    lo,hi=m.bounds.copy();hi[2]+=height
    mesh=trimesh.creation.box(extents=hi-lo);mesh.apply_translation((hi+lo)/2);return mesh


panes={n:m for n,m in refs.items() if n.startswith('ref_panel')}
assert set(panes)=={'ref_panel_techo','ref_panel_lateral_1','ref_panel_lateral_2'}
assert np.allclose(panes['ref_panel_techo'].bounds,[[25.5,4.5,207],[374.5,235.5,210]],atol=.001)
for n,m in panes.items():
    if 'lateral' in n:assert np.allclose(m.extents,[349,3,120],atol=.001)
visible_section=[panes['ref_panel_techo'].extents[0],
    panes['ref_panel_lateral_2'].bounds[0,1]-panes['ref_panel_lateral_1'].bounds[1,1],
    panes['ref_panel_techo'].bounds[0,2]-90]
assert np.allclose(visible_section,C['camara_libre_entre_cristales_mm'],atol=.001)
fixed={n:m for n,m in {**world,**refs}.items() if n not in panes}
cover_collisions=[]
for n,m in panes.items():
    collisions=hit(sweep(m,130),fixed);cover_collisions.extend(collisions)
assert not cover_collisions,cover_collisions
for side in (1,2):
    pane=panes[f'ref_panel_lateral_{side}']
    for delta in [(0,0,-1),(0,1,0),(0,-1,0)]:
        shifted=pane.copy();shifted.apply_translation(delta)
        assert hit(shifted,world),(side,'missing support or lateral guide',delta)
    # Nominal contact area for the bonded top joint. This verifies only the
    # intended meeting of panes, not adhesive or a physically rigid cover.
    assert np.isclose(pane.bounds[1,2],panes['ref_panel_techo'].bounds[0,2],atol=.001)

insertions=[]
for f in CAT['fijaciones']:
    if f['grupo']!='zocalos_a_suelo':continue
    side=int(f['id'].split('_')[1]);dy=9 if side==1 else -9;nut=refs[f['tuerca']]
    points=np.vstack([nut.vertices,nut.vertices+np.array([0,dy,0])])
    hull=manifold3d.Manifold.hull_points(points).to_mesh()
    probe=trimesh.Trimesh(vertices=hull.vert_properties[:,:3],faces=hull.tri_verts)
    targets={n:m for n,m in {**world,**refs}.items() if n not in {f['tuerca'],f['tornillo']}}
    if C['revision']=='C3-M8':
        # Load the hidden supports before fitting the removable cable combs.
        targets={n:v for n,v in targets.items() if not n.startswith(('peine_','tapa_peine_','ref_organizacion_','ref_fijacion_peine_','ref_fijacion_tapa_peine_'))}
    collisions=hit(probe,targets);assert not collisions,(f['id'],collisions)
    insertions.append(dict(fijacion=f['id'],deslizamiento_y_mm=dy,colisiones=collisions,requiere='Peines retirados en M8; cargar apoyos antes de montar peines'))
assert len(insertions)==12

report.pop('fuentes_D1_conservadas')
report.update(fuente_geometria_conservada=C['montaje']['fuente_geometria'],sin_marcos_ni_bridas_en_cristal=True,
    camara_libre_entre_cristales_mm=np.round(visible_section,3).tolist(),
    zocalos_enterrados_verificados=6,zonas_laterales_sin_piezas_opacas=True,
    canales_luz_trasladados_al_suelo=4,
    extraccion_cubierta=dict(recorrido_vertical_mm=130,colisiones=cover_collisions,
        piezas_comerciales_unidas=3,metodo='Prismas exactos del barrido continuo de cada panel, trasladados juntos',
        requiere='Uniones transparentes curadas y comprobadas; sujetar por ambos laterales',
        union_adhesiva_validada=False,cierre_vertical_positivo=False),
    insercion_tuercas_zocalos=insertions,muestra_zocalo_verificada=True,
    pendiente=C['montaje']['pendiente'],
    alcance='Vidrio sin marco y montaje nominal: no valida unión adhesiva, transporte, juntas, resistencia ni aire real')
report['extraccion_suelo']['requiere']=['Retirar cubierta completa, coche y apoyos',
    ('Retirar canales de luz y boquillas; desconectar tubos y cables; conservar extremos sujetos' if C['revision'] in {'C3-M4','C3-M5','C3-M6','C3-M7','C3-M8'} else 'Retirar canales de luz, boquillas y extremos; desconectar tubos y cables'),
    'Retirar seis tornillos de suelo a base y cuatro de colector a suelo',
    'Conservar tornillos de puentes, zócalos y extremos; levantar el conjunto completo']
if C['revision'] in {'C3-M5','C3-M6','C3-M7','C3-M8'}:
    report['extraccion_suelo']['requiere']=['Retirar cubierta, coche y apoyos',
        'Desconectar enlaces inferiores de tubos y cables; conservar luces, mástiles y extremos sujetos',
        'Retirar seis tornillos de suelo a base y cuatro de colector a suelo',
        'Levantar el conjunto completo; fijaciones de servicio se alcanzan en banco']
(OUT/'verificacion-montaje.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
entry_area=208*110/1e6;visible_area=visible_section[1]*visible_section[2]/1e6
air=dict(revision=C['revision'],seccion_entrada_mm=[208,110],seccion_visible_mm=np.round(visible_section[1:],3).tolist(),
    area_entrada_m2=entry_area,area_visible_m2=round(visible_area,9),
    objetivo_velocidad_seccion_visible=[dict(velocidad_m_s=v,caudal_ideal_m3_h=round(visible_area*v*3600,3),
        velocidad_media_ideal_entrada_m_s=round(visible_area*v/entry_area,4)) for v in C['velocidades_objetivo_m_s']],
    formula='Q=A·v; balance volumétrico ideal, no simula uniformidad ni pérdidas',
    calculador_A3_describe='Entrada nominal de 208×110; no la nueva sección visible de 225×117',
    flujo_real_validado=False,cfd_realizado=False,ensayos_fisicos=0)
(OUT/'secciones-y-caudales.json').write_text(json.dumps(air,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ('revision','fijaciones','sin_marcos_ni_bridas_en_cristal','extraccion_cubierta')},ensure_ascii=False,indent=2))
