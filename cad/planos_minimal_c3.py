"""Nominal frameless M3 panel cutting outlines in millimetres, not a fabrication release."""
import argparse
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--config',type=Path,default=ROOT/'data/c3-minimal.json')
C=json.loads(parser.parse_args().config.read_text());OUT=ROOT/C['salida']
PANEL_ID=C['revision'].lower()
P=C['paneles_transparentes']
cuts=[('LATERAL_1',0,0,*P['laterales_mm']),('LATERAL_2',0,135,*P['laterales_mm']),
      ('TECHO',370,0,*P['techo_mm'])]
pairs=[(0,'SECTION'),(2,'HEADER'),(9,'$ACADVER'),(1,'AC1015'),(9,'$INSUNITS'),(70,4),
       (9,'$MEASUREMENT'),(70,1),(0,'ENDSEC'),(0,'SECTION'),(2,'ENTITIES')]
for name,x,y,w,h in cuts:
    pairs.extend([(0,'LWPOLYLINE'),(100,'AcDbEntity'),(8,name),(100,'AcDbPolyline'),(90,4),(70,1)])
    for px,py in ((x,y),(x+w,y),(x+w,y+h),(x,y+h)):
        pairs.extend([(10,px),(20,py)])
pairs.extend([(0,'ENDSEC'),(0,'EOF')])
(OUT/f'paneles-{PANEL_ID}.dxf').write_text(''.join(f'{code}\n{value}\n' for code,value in pairs))
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="759mm" height="340mm" viewBox="0 0 759 340">',
     '<rect width="759" height="340" fill="#f3f5f8"/>',
     f'<g font-family="Arial,sans-serif" fill="#243447"><text x="20" y="20" font-size="10">GTWIND {C["revision"]} · Paneles transparentes de 3 mm</text>',
     '<text x="20" y="37" font-size="6">Plano nominal; confirmar material, juntas y tolerancias antes de encargar.</text>']
for name,x,y,w,h in cuts:
    sx=x+20;sy=y+60
    svg.extend([f'<rect x="{sx}" y="{sy}" width="{w}" height="{h}" fill="#d7e7ed" stroke="#367787" stroke-width="0.5"/>',
                f'<text x="{sx+8}" y="{sy+18}" font-size="7">{name}: {w} × {h} mm</text>'])
svg.extend(['<text x="20" y="330" font-size="6">Dos laterales de 349 × 120 mm; techo de 349 × 231 mm. Uniones a canto y espesor real por confirmar.</text>',
            '</g></svg>'])
(OUT/f'paneles-{PANEL_ID}.svg').write_text('\n'.join(svg)+'\n')
(OUT/f'paneles-{PANEL_ID}.json').write_text(json.dumps(dict(revision=C['revision'],unidades='mm',
    espesor_mm=P['espesor_mm'],cortes=[dict(id=n,origen_plano_mm=[x,y],tamano_mm=[w,h]) for n,x,y,w,h in cuts],
    compensacion_corte_definida=False,material_confirmado=False,fabricacion_liberada=False),ensure_ascii=False,indent=2)+'\n')
# Independently read the delivered DXF entity stream and compare cut extents
# against the actual GLB reservations recorded in the exported catalogue.
lines=(OUT/f'paneles-{PANEL_ID}.dxf').read_text().splitlines()
stream=list(zip(map(int,lines[::2]),lines[1::2]));entities=[];current=None
for code,value in stream:
    if code==0:
        if current:entities.append(current)
        current=[] if value=='LWPOLYLINE' else None
    elif current is not None:current.append((code,value))
catalog=json.loads((OUT/'catalogo.json').read_text())
assert len(entities)==3
for entity,ref in zip(entities,('ref_panel_lateral_1','ref_panel_lateral_2','ref_panel_techo')):
    xs=[float(v) for code,v in entity if code==10];ys=[float(v) for code,v in entity if code==20]
    assert len(xs)==len(ys)==4 and (70,'1') in entity
    bounds=next(i['limites_mm'] for i in catalog['referencias_no_imprimir'] if i['id']==ref)
    size=[bounds[1][0]-bounds[0][0],bounds[1][2]-bounds[0][2] if 'lateral' in ref else bounds[1][1]-bounds[0][1]]
    assert abs(max(xs)-min(xs)-size[0])<.001 and abs(max(ys)-min(ys)-size[1])<.001
assert (9,'$INSUNITS') in stream and (70,'4') in stream
(OUT/'verificacion-paneles.json').write_text(json.dumps(dict(revision=C['revision'],
    entidades_cerradas=3,unidades_mm=True,dimensiones_conformes_catalogo_glb=True,
    alcances='Contornos nominales; no valida lector DXF externo, compensación de corte, material ni juntas'),ensure_ascii=False,indent=2)+'\n')
print('Tres contornos cerrados y dimensiones contrastadas con el montaje GLB.')
