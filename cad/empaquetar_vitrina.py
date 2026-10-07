"""Archive the reviewed C2 kit, sources and history without caches or this ZIP."""
import hashlib
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C = json.loads((ROOT / 'data/c2-vitrina-digital.json').read_text())
OUT = ROOT / C['salida']
archive = OUT / 'kit-vitrina-c2-d1.zip'
catalog = json.loads((OUT / 'catalogo.json').read_text())
expected = {p['archivo'] for p in catalog['piezas']}
assert {p.name for p in (OUT / '3d').glob('*.stl')} == expected
for item in catalog['piezas']:
    assert hashlib.sha256((OUT / '3d' / item['archivo']).read_bytes()).hexdigest() == item['sha256']
digital = json.loads((OUT / 'verificacion-digital.json').read_text())
assert digital['mallas_verificadas'] and not digital['colisiones_impresos']
assert not digital['colisiones_componentes_verificados'] and not digital['pasos_tornillo_obstruidos']

# Verify cut coordinates and explicit millimetre units against configuration.
for name, dims in [('panel-lateral', C['paneles_transparentes']['laterales_mm']),
                   ('panel-techo', C['paneles_transparentes']['techo_mm'])]:
    raw = (OUT / 'planos' / f'{name}.dxf').read_text().splitlines()
    pairs = list(zip(raw[::2], raw[1::2]))
    assert ('9', '$INSUNITS') in pairs and ('70', '4') in pairs
    x = [float(v) for code, v in pairs if code == '10']
    y = [float(v) for code, v in pairs if code == '20']
    assert x == [0, dims[0], dims[0], 0] and y == [0, 0, dims[1], dims[1]]

files = [ROOT / 'README.md']
for directory in ['cad', 'data', 'docs', 'firmware', 'tests', 'outputs']:
    files += [p for p in (ROOT / directory).rglob('*') if p.is_file()
              and p != archive and p.name != 'verificacion-paquete.json'
              and not any(part.startswith('.') or part == '__pycache__' for part in p.relative_to(ROOT).parts)
              and p.suffix not in {'.pyc', '.ply', '.ndjson'}]

# Ignore the link to this archive until it exists; all other local MD links
# must resolve inside the saved project. Directory links are valid.
missing = []
for p in files:
    if p.suffix != '.md':
        continue
    for target in re.findall(r'\]\(([^)]+)\)', p.read_text()):
        if '://' in target or target.startswith('#'):
            continue
        target = target.split('#')[0]
        dest = (p.parent / target).resolve()
        if dest != archive and not dest.exists():
            missing.append([str(p.relative_to(ROOT)), target])
assert not missing, missing
report = {'revision': C['revision'], 'stl_actuales': len(expected),
          'cantidad_impresa': sum(p['cantidad'] for p in catalog['piezas']),
          'huellas_stl_coinciden': True, 'dxf_en_mm_y_cotas_coinciden': True,
          'enlaces_locales_comprobados': True, 'contiene_antecedentes_separados': True,
          'impresion_realizada': False, 'gcode_generado': False, 'archivo': archive.name}
(OUT / 'verificacion-paquete.json').write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n')
files.append(OUT / 'verificacion-paquete.json')
with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
    for p in sorted(files):
        z.write(p, p.relative_to(ROOT))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    stls = [name for name in z.namelist() if name.startswith(C['salida']+'/3d/') and name.endswith('.stl')]
    assert len(stls) == len(expected)
print(json.dumps({'zip': str(archive), 'archivos': len(files), 'bytes': archive.stat().st_size,
                  'integridad_zip': True, 'stl_actuales': len(stls)}, ensure_ascii=False))
