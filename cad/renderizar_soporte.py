"""Static CAD preview of delivered binary STLs. Requires Pillow.

Geometry illustration only: no airflow simulation or tested manufacturing.
"""
import argparse
import json
import math
import struct
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--config', type=Path, default=ROOT / 'data/c1-huracan.json')
args = parser.parse_args()
cfg = json.loads(args.config.read_text())
revision = cfg['revision']
retention = cfg['soporte_boquilla'].get('retencion_mastil')
OUT = ROOT / cfg.get('salida', 'outputs/c1-ensayo-20261003')
img = Image.new('RGB', (1400, 1000), '#F4F6F8')
d = ImageDraw.Draw(img)
def text(x,y,s,size=20,fill='#243447'):
    f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',size)
    d.text((x,y),s,font=f,fill=fill)
def read_stl(name):
    b=(OUT/'3d'/f'{name}.stl').read_bytes()
    n=struct.unpack_from('<I',b,80)[0]
    return [[struct.unpack_from('<fff',b,84+i*50+12+j*12) for j in range(3)] for i in range(n)]
def render(triangles, origin, scale, color, transform=lambda p:p):
    projected=[]
    for tri in triangles:
        pts=[transform(p) for p in tri]
        screen=[(origin[0]+scale*(0.866*p[0]-0.866*p[1]),origin[1]+scale*(0.5*p[0]+0.5*p[1]-p[2])) for p in pts]
        a=[pts[1][i]-pts[0][i] for i in range(3)]; b=[pts[2][i]-pts[0][i] for i in range(3)]
        n=(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
        length=math.sqrt(sum(v*v for v in n)) or 1
        shade=0.68+0.26*abs((n[0]*0.3+n[1]*0.2+n[2]*0.9)/length)
        projected.append((sum(sum(p) for p in pts)/3,screen,tuple(min(255,int(c*shade)) for c in color)))
    for _,screen,col in sorted(projected,key=lambda item:item[0]): d.polygon(screen,fill=col)

text(55,35,'GTWIND',34)
text(55,82,f'{revision} · Soporte ajustable de una boquilla',27)
text(55,126,'Huracán Performante 1:18 · Diseño de ensayo · 03/10/2026',19,'#617488')
d.rounded_rectangle((40,180,675,930),20,fill='white')
d.rounded_rectangle((700,180,1360,930),20,fill='white')
text(65,205,'Montaje de referencia',24)
text(65,244,'Eje del tubo a 70 mm; altura ajustable 29–123 mm.',18,'#617488')
base=read_stl('base'); mast=read_stl('mastil'); car=read_stl('carro'); coupon=read_stl('calibracion')
render(base,(280,550),2.1,(61,77,95))
render(mast,(280,550),2.1,(61,77,95),lambda p:(p[0]+25,8-p[2]+14,p[1]+3))
render(car,(280,550),2.1,(45,170,153),lambda p:(p[0]+25,p[1]+22,p[2]+57))
d.line((602,320,602,589),fill='#9AA8B6',width=2)
d.line((590,320,614,320),fill='#9AA8B6',width=2);d.line((590,589,614,589),fill='#9AA8B6',width=2)
text(505,456,'128 mm',19)

if retention:
    # Two screw axes in assembled coordinates. Drawing is a visual reference.
    for z, y0, y1 in [(7.5,-4.5,40.5),(62,12.5,47.5)]:
        def proj(y): return (280+2.1*(0.866*32-0.866*y),550+2.1*(0.5*32+0.5*y-z))
        d.line((proj(y0),proj(y1)),fill='#B9C2CA',width=5)
    text(65,695,'M3 × 45: atraviesa base y pie del mástil.',18)
    text(65,725,'M3 × 35: regula y sujeta el carro.',18)
text(65,795,'Guía: tubo rígido Ø4 mm exterior / Ø2 mm interior.',18)
text(65,826,'Fijación del carro: M3 con arandelas y tuerca.',18)
text(65,857,'Mástil: tornillo M3 × 45; tubo: retención externa.' if retention else 'Retención de mástil y tubo: externa y desmontable.',18)
text(65,893,'Colocar el soporte fuera del paso útil del aire.',18,'#A05828')
text(725,205,'Piezas y orientación de impresión',24)
render(base,(785,330),1.8,(61,77,95));text(740,458,f"Base · 90 × 36 × {cfg['soporte_boquilla']['base_mm'][2]} mm",18)
render(car,(1130,350),3.3,(45,170,153));text(1070,458,'Carro · 28 × 20 × 18 mm',18)
render(mast,(1000,535),2.5,(61,77,95));text(735,735,'Mástil tumbado · 14 × 125 × 8 mm',18)
render(coupon,(1160,620),2.1,(100,134,163));text(1050,735,'Taladros · 60 × 20 × 4 mm',18)
text(725,795,'Probeta extra: encaje de mástil, 44 × 28 × 12 mm.' if retention else 'Imprimir primero la probeta y comprobar holguras.',18)
text(725,826,'Todas las piezas quedan por debajo de 180 mm por eje.',18)
text(725,857,'Mallas verificadas; impresión y encajes aún pendientes.',18)
text(725,893,'El dibujo no representa una prueba de funcionamiento.',18,'#617488')
text(55,961,'STL individuales y montaje GLB incluidos. La carcasa final se definirá después de las pruebas.',17,'#617488')
img.save(OUT/'soporte-boquilla.png')
print(OUT/'soporte-boquilla.png')
