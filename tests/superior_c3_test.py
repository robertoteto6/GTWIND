"""C3-M2 retention and continuous roof/side-glass maintenance sweeps."""
import json
import hashlib
from pathlib import Path
import runpy
import sys

import numpy as np
import manifold3d
import trimesh

ROOT=Path(__file__).resolve().parents[1]
sys.argv=[str(ROOT/'tests/montaje_c3_test.py'),'--config',str(ROOT/'data/c3-superior.json')]
context=runpy.run_path(str(ROOT/'tests/montaje_c3_test.py'))
world=context['world'];refs=context['refs'];hit=context['intersections']
CAT=context['CAT'];OUT=context['OUT'];C=context['C'];report=context['report']
all_meshes={**world,**refs}
for info in CAT['cupones_superiores_fuera_del_montaje']:
    path=OUT/'3d'/info['archivo'];coupon=trimesh.load_mesh(path)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==info['sha256']
    assert coupon.is_volume and len(coupon.split())==1 and max(coupon.extents)<=180
    assert info['archivo'][:-4] not in world
assert len(CAT['cupones_superiores_fuera_del_montaje'])==4
clips={n:m for n,m in world.items() if n.startswith('brida_techo_')}
roof=refs['ref_panel_techo']
assert len(clips)==8
assert np.allclose(roof.bounds,[[25.5,5,203],[374.5,235,206]],atol=1e-4)
upper_fasteners=[f for f in CAT['fijaciones'] if f['grupo'] in {'marcos_a_suelo','bridas_techo'}]
assert len(upper_fasteners)==24
assert len([f for f in upper_fasteners if f['grupo']=='marcos_a_suelo'])==12
insertions=[]
for f in upper_fasteners:
    nut=refs[f['tuerca']]
    side=int(f['id'].split('_')[1])
    dy=(9 if side==1 else -9) if f['grupo']=='marcos_a_suelo' else (-7 if side==1 else 7)
    # Convex hull of the two endpoint hexagons bounds the COMPLETE straight
    # slide; the nut hole is filled in this conservative insertion probe.
    points=np.vstack([nut.vertices,nut.vertices+np.array([0,dy,0])])
    hull=manifold3d.Manifold.hull_points(points).to_mesh()
    probe=trimesh.Trimesh(vertices=hull.vert_properties[:,:3],faces=hull.tri_verts)
    targets={n:m for n,m in all_meshes.items() if n not in {f['tornillo'],f['tuerca']}}
    collisions=hit(probe,targets)
    assert not collisions,(f['id'],'nut cannot be inserted',collisions)
    insertions.append(dict(fijacion=f['id'],desplazamiento_y_mm=dy,colisiones=collisions))
# The 12 nut pockets above are deliberately rotated to put flat faces along Y.
for f in upper_fasteners:
    if f['grupo']=='bridas_techo':
        assert np.isclose(refs[f['tuerca']].extents[1],5.5,atol=.001)

lifted=roof.copy();lifted.apply_translation((0,0,1))
roof_stops=hit(lifted,clips)
assert {v['pieza'] for v in roof_stops}==set(clips),'Every clamp must overlap the rising roof'


def sweep(m,distance):
    lo,hi=m.bounds.copy();hi[2]+=distance
    result=trimesh.creation.box(extents=hi-lo);result.apply_translation((lo+hi)/2)
    return result


removed=set(clips)
removed.update(f['tornillo'] for f in upper_fasteners if f['grupo']=='bridas_techo')
roof_obstacles={n:m for n,m in all_meshes.items() if n not in removed and n!='ref_panel_techo'}
roof_hits=hit(sweep(roof,75),roof_obstacles)
assert not roof_hits,roof_hits
panel_results=[]
for side in (1,2):
    name=f'ref_panel_lateral_{side}';pane=refs[name]
    assert np.allclose(pane.extents,[349,3,110.5],atol=1e-4)
    # Retention at the bottom, outer and inner faces; neither a floating pane
    # nor a missing groove can pass merely because its upward sweep is clear.
    frames={n:m for n,m in world.items() if n.startswith(f'marco_lateral_{side}_')}
    checks={}
    for label,delta in [('abajo',(0,0,-1)),('hacia_fuera',(0,-1 if side==1 else 1,0)),
                        ('hacia_dentro',(0,1 if side==1 else -1,0))]:
        shifted=pane.copy();shifted.apply_translation(delta)
        stops=hit(shifted,frames);assert stops,(name,label,'missing groove stop')
        checks[label]=[v['pieza'] for v in stops]
    raised=pane.copy();raised.apply_translation((0,0,1))
    assert hit(raised,{'techo':roof}),(name,'roof must prevent vertical escape')
    obstacles={n:m for n,m in all_meshes.items() if n not in removed and n not in {name,'ref_panel_techo'}}
    collisions=hit(sweep(pane,130),obstacles)
    assert not collisions,(name,collisions)
    panel_results.append(dict(panel=name,recorrido_vertical_mm=130,colisiones=collisions,
        retencion_ranura=checks,tope_superior_techo=True))

frame_removals=removed|{'ref_panel_techo','ref_panel_lateral_1','ref_panel_lateral_2'}
frame_removals.update(n for n in all_meshes if n.startswith(('ref_coche','apoyo_rueda_','canal_luz_','ref_led_')))
frame_removals.update(f['tornillo'] for f in upper_fasteners if f['grupo']=='marcos_a_suelo')
frame_results=[]
for name,frame in world.items():
    if not name.startswith('marco_lateral_'):continue
    own_nuts={f['tuerca']:refs[f['tuerca']] for f in upper_fasteners if f['grupo']=='bridas_techo'
        and name in next(v for v in report['asientos_cabeza_y_tuerca'] if v['fijacion']==f['id'])['asiento_tuerca']}
    moving={name:frame,**own_nuts}
    obstacles={n:m for n,m in all_meshes.items() if n not in frame_removals and n not in moving}
    collisions=[]
    for n,m in moving.items():
        collisions.extend(hit(sweep(m,120),obstacles))
    assert not collisions,(name,'frame lift',collisions)
    frame_results.append(dict(marco=name,recorrido_vertical_mm=120,colisiones=collisions,
        tuercas_techo_acompanan=len(own_nuts)))

report.update(
    muestras_interfaz_superior_verificadas=4,
    marcos_y_bridas_conectados_a_base_por_asientos=True,
    retencion_laterales_y_techo_nominal=True,
    insercion_tuercas_superiores=dict(recorridos_evaluados=len(insertions),
        metodo='Envolvente convexa del deslizamiento recto continuo, sin tornillo instalado',recorridos=insertions),
    extraccion_techo=dict(recorrido_vertical_mm=75,colisiones=roof_hits,
        requiere=['Retirar los doce tornillos de techo y las ocho bridas'],
        metodo='Prisma exacto del barrido continuo del panel rectangular',
        bridas_con_tope_ascendente=[v['pieza'] for v in roof_stops]),
    extraccion_paneles_laterales=panel_results,
    extraccion_marcos=dict(requiere=['Retirar bridas, techo, paneles, coche y apoyos',
        'Desconectar y retirar cuatro canales de luz y sus tiras','Retirar los doce tornillos de marcos al suelo'],recorridos=frame_results),
    pendiente=C['montaje']['pendiente'],
    alcance='Retención nominal, asientos, herramienta corta y mantenimiento geométrico; sin validar apriete, resistencia, juntas ni aire real')
report.pop('fuentes_D1_conservadas')
report['fuente_M1_conservada']=True
report['extraccion_suelo']['requiere'].insert(0,'Retirar doce tornillos de marcos al suelo; conservar las doce tuercas en el conjunto de suelo')
report['extraccion_suelo']['requiere'].append('Recuperar cualquier tuerca suelta: la cavidad nominal no prueba retención durante transporte')
(OUT/'verificacion-montaje.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ('revision','fijaciones','extraccion_techo','extraccion_paneles_laterales','marcos_y_bridas_conectados_a_base_por_asientos')},ensure_ascii=False,indent=2))
