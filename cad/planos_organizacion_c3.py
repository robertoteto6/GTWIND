"""Top view of actual M8 meshes and thirteen local reservations; no routes."""
import json
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
import trimesh

ROOT=Path(__file__).resolve().parents[1]
C=json.loads((ROOT/'data/c3-organizacion.json').read_text());OUT=ROOT/C['salida']
CAT=json.loads((OUT/'catalogo.json').read_text());scale=1.6

def xy(x,y):return 65+x*scale,105+(240-y)*scale
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="650" viewBox="0 0 900 650" role="img" aria-labelledby="title desc">',
 '<title id="title">C3-M8: organización local bajo el suelo</title>',
 '<desc id="desc">Vista superior de tres peines desmontables para ocho mazos y cinco tubos locales, sin recorridos completos ni conexiones asignadas.</desc>',
 '<rect width="900" height="650" fill="#f5f4f1"/>',
 '<g font-family="Arial,sans-serif" fill="#243447">']
def text(x,y,s,size=14,color='#243447'):
 svg.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{color}">{escape(s)}</text>')
def rect(bounds,fill,stroke,opacity=1):
 lo,hi=np.asarray(bounds);x,y=xy(lo[0],hi[1]);w,h=(hi-lo)[:2]*scale
 svg.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="2" fill="{fill}" stroke="{stroke}" opacity="{opacity}"/>')
def line(a,b,color,width=2):
 x1,y1=xy(*a);x2,y2=xy(*b);svg.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color}" stroke-width="{width}"/>')
text(65,45,'Cables y tubos · C3-M8',29)
text(65,75,'Vista superior bajo el suelo · exterior 40 × 24 × 21 cm',16)
rect([[0,0,0],[400,240,0]],'#fff','#788793')
world={}
for p in CAT['piezas']:
 i=next(i for i in CAT['instancias'] if i['pieza']==Path(p['archivo']).stem)
 m=trimesh.load_mesh(OUT/'3d'/p['archivo']);m.apply_transform(i['stl_a_mundo_mm']);world[i['id']]=m
for n,label in [('caja_control_seca','Caja seca'),('bandeja_deposito','Depósito'),('caja_descarga_ventilador','Extractor')]:
 bounds=world[n].bounds;rect(bounds,'#e6e9eb','#b3bec5',.7)
 x,y=xy(*bounds.mean(axis=0)[:2])
 if n=='caja_control_seca':x,y=xy(119,114);text(x,y,label,12,'#61707b')
 else:text(x-25,y+5,label,12,'#61707b')
for c in CAT['peines_organizacion']:
 color='#b97320' if c['tipo']=='cables' else '#2086a3'
 rect(world[c['id']].bounds,'#e8dac9' if c['tipo']=='cables' else '#cbe1e6',color)
 for r in c['referencias']:
  x,y,z=r['centro_mm'];l=r['longitud_local_mm']/2
  if r['eje']=='X':
   line((x-l,y),(x+l,y),color,2.8)
   suffix='F' if 'frontal' in r['id'] else 'R'
   centre_y=sum(t['centro_mm'][1] for t in c['referencias'])/len(c['referencias'])
   label_y=centre_y+(y-centre_y)*1.8
   line((x+l+1,y),(x+l+12,label_y),color,.8)
   sx,sy=xy(x+l+14,label_y);text(sx,sy+3,f'C-{suffix}{r["canal"]}',11,color)
  else:
   line((x,y-l),(x,y+l),color,3)
   label_x=72+(x-72)*1.5
   line((x,y+l),(label_x,y+l+8),color,.8)
   sx,sy=xy(label_x,y+l+10);text(sx-6,sy,f'T{r["canal"]}',11,color)
for p in CAT['pasos_servicios']:
 x,y=xy(*p['centro_xy_mm']);svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.2" fill="#906baf" stroke="#fff"/>')
text(735,140,'Referencias locales',16)
for y,label,color in [(175,'C-F1…4 · frontal','#b97320'),(201,'C-R1…4 · trasero','#b97320'),(227,'T1…5 · tubos','#2086a3'),(265,'● Pasos en el suelo','#906baf')]:text(735,y,label,13,color)
text(735,309,'Mazos Ø2,4 mm',13);text(735,333,'Tubos 4/2 mm',13)
text(735,375,'Sin asignación',13);text(735,397,'de conexiones',13)
text(65,525,'400 mm',15);text(365,525,'FRENTE',13)
text(65,565,'Tres peines sujetos al suelo extraíble; retirar el peine para abrir su tapa en banco.',15)
text(65,592,'Los segmentos indican reservas dentro del peine; no son recorridos de alimentación.',14)
text(65,618,'Conectores, arnés, sujeción axial y ajustes de piezas reales pendientes de definir y probar.',13)
svg+=['</g></svg>'];(OUT/'organizacion-interior.svg').write_text('\n'.join(svg)+'\n')
print('Plano local de organización exportado')
