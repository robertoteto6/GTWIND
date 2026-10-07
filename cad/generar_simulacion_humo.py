"""Generate a self-contained offline simulator from the shared JS solver."""
import argparse
import json
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def generar(config_path, output=None):
    config = json.loads(Path(config_path).read_text())
    for source in config.get('integracion', {}).get('sources', []):
        path = ROOT / source['path']
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != source['sha256']:
            raise ValueError('Fuente del proyecto cambiada: ' + source['path'] + '. Ejecuta cad/preparar_simulacion_proyecto.py --revision ' + config['metadata']['revision'])
    output = Path(output or ROOT / config['metadata']['salida'])
    template = (ROOT / 'cad/simulador_humo.html').read_text()
    engine = (ROOT / 'cad/flujo3d.js').read_text()
    if template.count('__FLOW_ENGINE__') != 1 or template.count('__FLOW_CONFIG__') != 1:
        raise ValueError('Marcadores del simulador inválidos')
    config_text = json.dumps(config, ensure_ascii=False, allow_nan=False).replace('<', '\\u003c')
    engine = engine.replace('</script', '<\\/script')
    html = template.replace('__FLOW_CONFIG__', config_text).replace('__FLOW_ENGINE__', engine)
    for marker,filename in [('__FLOW_PROJECT__','proyecto_humo.js'),('__FLOW_PROJECT_UI__','proyecto_humo_ui.js'),('__FLOW_VIEW__','visor_humo.js'),('__FLOW_INSPECT__','inspeccion_humo.js'),('__FLOW_CASES__','comparador_humo.js'),('__FLOW_LIBRARY__','biblioteca_humo.js'),('__FLOW_NOTEBOOK__','cuaderno_humo.js'),('__FLOW_NOTEBOOK_UI__','cuaderno_humo_ui.js')]:
        if html.count(marker) != 1:
            raise ValueError('Marcador inválido: ' + marker)
        html = html.replace(marker,(ROOT / 'cad' / filename).read_text().replace('</script','<\\/script'))
    output.mkdir(parents=True, exist_ok=True)
    (output / 'simulador-humo.html').write_text(html)
    (output / 'configuracion-base.json').write_text(json.dumps(config, ensure_ascii=False, indent=2) + '\n')
    return {'revision': config['metadata']['revision'], 'salida': str(output.resolve()),
            'solver': 'MAC 3D, proyección PCG, advección semilagrangiana, gotas Stokes',
            'validacion_fisica': False}

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=ROOT / 'data/simulacion-humo-a8.json')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    print(json.dumps(generar(args.config, args.output), ensure_ascii=False))
