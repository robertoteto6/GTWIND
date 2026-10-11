"""Run failing generations only in extracted temporary copies."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'cad'))
from corte_independiente_q4 import APPROVALS, OUTPUT, ZIP, dump


def main():
    rows = []
    for case in ('fuente_alterada', 'json_invalido', 'permiso_niebla', 'fallo_prueba'):
        with tempfile.TemporaryDirectory(prefix='gtwind-q4-fallo-') as tmp:
            work = Path(tmp)
            with zipfile.ZipFile(ROOT / OUTPUT / ZIP) as z:
                z.extractall(work)
            out = work / OUTPUT
            # A ZIP does not contain itself: supply the previous delivery explicitly.
            shutil.copyfile(ROOT / OUTPUT / ZIP, out / ZIP)
            record = out / 'registro-temporal.json'
            record.write_text('{"dato":null,"temporal":true}\n')
            digest = hashlib.sha256(record.read_bytes()).hexdigest()
            if case == 'fuente_alterada':
                p = work / 'data/fichas-corte-q4.json'
                p.write_text(p.read_text() + '\n')
            elif case == 'json_invalido':
                (work / 'data/corte-independiente-q4.json').write_text('{')
            elif case == 'permiso_niebla':
                p = work / 'data/corte-independiente-q4.json'
                c = json.loads(p.read_text())
                c['niebla_habilitada'] = True
                p.write_text(json.dumps(c))
            else:
                (work / 'tests/corte_q4_test.py').write_text('raise RuntimeError("Fallo temporal de prueba")\n')
            r = subprocess.run([sys.executable, 'cad/corte_independiente_q4.py'], cwd=work,
                               capture_output=True, text=True)
            if r.returncode == 0:
                raise AssertionError('Fallo no rechazado: ' + case)
            if json.loads((out / 'verificacion-flujo.json').read_text())['resultado'] != 'fallido':
                raise AssertionError('Resultado fallido ausente')
            if any((out / n).exists() for n in APPROVALS if n != 'verificacion-flujo.json'):
                raise AssertionError('Aprobación antigua conservada')
            if hashlib.sha256(record.read_bytes()).hexdigest() != digest:
                raise AssertionError('Registro temporal modificado')
            if not list((work / 'outputs/historico').glob('q4-*.zip')):
                raise AssertionError('Entrega previa no conservada')
            rows.append(dict(caso=case, rechazado=True, aprobaciones_eliminadas=True, registro_preservado=True))
    dump(ROOT / OUTPUT / 'verificacion-fallos.json', dict(revision='C3-Q4', resultado='superado', pruebas_temporales=rows))
    print('PASS Q4: four failed temporary generations invalidate approvals and preserve records/history')


if __name__ == '__main__':
    main()
