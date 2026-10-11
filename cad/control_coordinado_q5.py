"""Build and check isolated coordinated firmware. No hardware upload or circuit change."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from proyecto import ROOT,read,dump,sha,check_sources

CONFIG='data/control-coordinado-q5.json'
OUTPUT='outputs/control-coordinado-q5-20261009'
ZIP='control-coordinado-q5.zip'
FIRMWARE='firmware/gtwind_c3_q5'
EDITABLE=('cad/control_coordinado_q5.py','cad/compilar_control_q5.py','tests/control_coordinado_q5_test.cpp',
          'docs/44-control-coordinado-c3-q5.md','cad/proyecto.py',CONFIG)
APPROVALS=(ZIP,'manifest.json','verificacion-flujo.json','verificacion-logica.json',
           'verificacion-reproduccion.json','compilaciones.json')


def source_names():
    return {'data/c3-electronica-q3-resuelta.json','data/corte-independiente-q4.json','data/fichas-corte-q4.json'} | {
        str(p.relative_to(ROOT)) for p in (ROOT/'firmware/gtwind_c3_q3').iterdir() if p.is_file()}


def resolve(path=None):
    c=read(path or ROOT/CONFIG)
    for k,v in dict(revision='C3-Q5',mecanica='C3-M12',electronica_referencia='C3-E1',salida=OUTPUT,
            firmware=FIRMWARE,sustituye_referencia=False,fabricacion_liberada=False,
            niebla_habilitada=False,habilitar_banco_seco=False).items():
        if c.get(k)!=v or (v is False and c.get(k) is not False):
            raise ValueError('Q5 referencias o permisos incompatibles: '+k)
    if {e['ruta'] for e in c['fuentes']}!=source_names():raise ValueError('Cierre de fuentes Q5 incompleto')
    check_sources(c['fuentes'])
    if c['latido']!=dict(gpio=4,etiqueta_nano='A3',semiperiodo_ms=15,pausa_max_ms=10,habilitar_salida=False):
        raise ValueError('Q5 latido o permiso incompatible')
    if c['rearme']!=dict(estabilidad_ms=100) or any(v is not None for v in c['medidas'].values()):
        raise ValueError('Q5 tiempos o medidas sin evidencia')
    h=(ROOT/FIRMWARE/'ajustes_q5.h').read_text()
    required={'HABILITAR_BANCO_SECO':'false','HABILITAR_WDI':'false',
        'ESTABILIDAD_MS':'100','SEMIPERIODO_MS':'15','MAX_PAUSA_MS':'10'}
    for k,v in required.items():
        if not re.search(r'\b'+k+r'\s*=\s*'+v+r'\b',h):raise ValueError('Ajuste firmware Q5 divergente: '+k)
    pins=read(ROOT/'data/c3-electronica-q3-resuelta.json')['pines']
    if c['latido']['gpio'] in [v['gpio'] for v in pins.values()]:raise ValueError('GPIO WDI ocupado')
    if not re.search(r'\bWDI\s*=\s*4\b',(ROOT/FIRMWARE/'perfil.h').read_text()):raise ValueError('GPIO firmware divergente')
    return c


def protected():
    names=source_names()
    names.update(str(p.relative_to(ROOT)) for p in (ROOT/'outputs').rglob('*') if p.is_file() and
        'registro' in p.name.lower() and p.suffix in ('.json','.csv'))
    for folder in ('firmware/gtwind_c3_e1','electronica/c3-e1','electronica/c3-q3'):
        names.update(str(p.relative_to(ROOT)) for p in (ROOT/folder).rglob('*') if p.is_file())
    for folder in ('outputs/c3-entrada-boquillas-20261007','outputs/c3-niebla-20261007'):
        names.update(str(p.relative_to(ROOT)) for p in (ROOT/folder).rglob('*') if p.is_file())
    return {n:sha(ROOT/n) for n in sorted(names) if (ROOT/n).is_file()}


def archive(out):
    if not (out/ZIP).exists():return
    with zipfile.ZipFile(out/ZIP) as z:
        if z.testzip():raise ValueError('Entrega anterior Q5 dañada')
    digest=sha(out/ZIP);saved=ROOT/'outputs/historico'/(out.name+'-'+digest+'.zip')
    saved.parent.mkdir(parents=True,exist_ok=True)
    if not saved.exists():shutil.copyfile(out/ZIP,saved)
    if sha(saved)!=digest:raise ValueError('Archivo histórico Q5 divergente')
    dump(saved.with_suffix('.json'),dict(origen=OUTPUT+'/'+ZIP,sha256=digest,fuentes_incluidas=True))


def execute(args,out,name,env=None):
    result=subprocess.run(args,cwd=ROOT,env=env,text=True,capture_output=True)
    (out/(name+'.txt')).write_text(result.stdout+result.stderr)
    if result.returncode:raise RuntimeError(name+' fallido: '+(result.stdout+result.stderr)[-5000:])
    return result.stdout


def package(c,out):
    names=set(EDITABLE)|{e['ruta'] for e in c['fuentes']}
    names.update(str(p.relative_to(ROOT)) for p in (ROOT/FIRMWARE).iterdir() if p.is_file())
    names.update(str(p.relative_to(ROOT)) for p in out.rglob('*') if p.is_file() and p.name not in (ZIP,'manifest.json'))
    entries=[dict(ruta=n,sha256=sha(ROOT/n)) for n in sorted(names)]
    dump(out/'manifest.json',dict(revision='C3-Q5',archivos=entries,niebla='OFF',fabricacion_liberada=False))
    with zipfile.ZipFile(out/ZIP,'w',zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names|{OUTPUT+'/manifest.json'}):z.write(ROOT/n,n)
    with zipfile.ZipFile(out/ZIP) as z:
        if z.testzip() or any(hashlib.sha256(z.read(e['ruta'])).hexdigest()!=e['sha256'] for e in entries):
            raise ValueError('Paquete Q5 inconsistente')


def reproduce(out):
    expected=sha(out/'verificacion-logica.json')
    with tempfile.TemporaryDirectory(prefix='gtwind-q5-reproduccion-') as d:
        work=Path(d)
        with zipfile.ZipFile(out/ZIP) as z:z.extractall(work)
        for e in read(work/OUTPUT/'manifest.json')['archivos']:
            if sha(work/e['ruta'])!=e['sha256']:raise ValueError('Fuente Q5 extraída alterada')
        shutil.rmtree(work/OUTPUT)
        fixture=work/'outputs/registro-temporal.json';fixture.write_text('{"presion_pa":null,"pulsos":0}\n')
        prior=fixture.read_bytes()
        command=[sys.executable,'cad/control_coordinado_q5.py']
        result=subprocess.run(command,cwd=work,capture_output=True,text=True)
        if result.returncode:raise RuntimeError('Reconstrucción Q5 fallida: '+result.stdout+result.stderr)
        if sha(work/OUTPUT/'verificacion-logica.json')!=expected:raise ValueError('Lógica Q5 reconstruida divergente')
        compiled=read(work/OUTPUT/'compilaciones.json')
        if len(compiled['perfiles'])!=2 or not all(p['compilacion_superada'] for p in compiled['perfiles'].values()):
            raise ValueError('Recompilación Q5 incompleta')
        previous=sha(work/OUTPUT/ZIP)
        c=read(work/CONFIG);c['habilitar_banco_seco']=True;dump(work/CONFIG,c)
        failed=subprocess.run(command,cwd=work,capture_output=True,text=True)
        if failed.returncode==0 or read(work/OUTPUT/'verificacion-flujo.json')['resultado']!='fallido':
            raise ValueError('Permiso Q5 inválido no rechazado')
        if any((work/OUTPUT/n).exists() for n in APPROVALS if n!='verificacion-flujo.json'):
            raise ValueError('Fallo Q5 mantiene aprobaciones anteriores')
        if fixture.read_bytes()!=prior or not any(sha(p)==previous for p in (work/'outputs/historico').glob('*.zip')):
            raise ValueError('Registro o entrega Q5 anterior alterados')
        c['habilitar_banco_seco']=False;dump(work/CONFIG,c)
        with (work/'firmware/gtwind_c3_q3/control.h').open('a') as f:f.write('\n// altered temporary input\n')
        failed=subprocess.run(command,cwd=work,capture_output=True,text=True)
        if failed.returncode==0 or 'Fuente cambiada' not in failed.stderr:
            raise ValueError('Fuente Q5 alterada no rechazada')
    dump(out/'verificacion-reproduccion.json',dict(revision='C3-Q5',resultado='superado',
        logica_identica=True,ambos_perfiles_recompilados=True,fuente_y_permiso_alterados_rechazados=True,
        fallo_sin_aprobaciones=True,entrega_anterior_archivada=True,registro_null_y_cero_preservado=True))


def run(reconstruction=False):
    out=ROOT/OUTPUT
    if out.exists() and any(out.iterdir()) and not (out/'verificacion-flujo.json').exists():
        raise ValueError('Salida Q5 ocupada sin identidad')
    if (out/'verificacion-flujo.json').exists() and read(out/'verificacion-flujo.json').get('revision')!='C3-Q5':
        raise ValueError('Salida Q5 ocupada por otro estudio')
    out.mkdir(parents=True,exist_ok=True);archive(out)
    for n in APPROVALS:(out/n).unlink(missing_ok=True)
    before=protected()
    try:
        c=resolve()
        names=set(EDITABLE)|{e['ruta'] for e in c['fuentes']}
        names.update(str(p.relative_to(ROOT)) for p in (ROOT/FIRMWARE).iterdir() if p.is_file())
        inputs={n:sha(ROOT/n) for n in sorted(names)}
        with tempfile.TemporaryDirectory(prefix='gtwind-q5-test-') as d:
            binary=str(Path(d)/'control-q5')
            execute([os.environ.get('GTWIND_CXX','c++'),'-std=c++17','-Wall','-Wextra','-Werror',
                '-fsanitize=undefined,address','tests/control_coordinado_q5_test.cpp','-o',binary],out,'compilacion-pruebas')
            logical=json.loads(execute([binary],out,'pruebas-logicas'))
            dump(out/'verificacion-logica.json',logical)
        print('Q5: lógica comprobada; compilando Nano ESP32 y N16R8 sin cargar placas…',flush=True)
        cli=os.environ.get('GTWIND_ARDUINO_CLI') or shutil.which('arduino-cli') or '/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli'
        if not Path(cli).is_file():raise RuntimeError('Falta Arduino CLI existente; GTWIND_ARDUINO_CLI')
        execute([sys.executable,'cad/compilar_control_q5.py'],out,'compilacion-perfiles',dict(os.environ,GTWIND_ARDUINO_CLI=cli))
        (out/'LEEME.md').write_text((ROOT/'docs/44-control-coordinado-c3-q5.md').read_text())
        result=dict(revision='C3-Q5',resultado='superado',historias_logicas=logical['historias_logicas'],
            combinaciones_puerta=128,perfiles_compilados=2,fuentes_y_registros_preservados=True,
            niebla='OFF',banco_seco_habilitado=False,wdi_habilitado=False,circuito_q4_implementado=False,
            fabricacion_liberada=False,ensayos_fisicos=0,reconstruccion_desde_zip=False)
        if protected()!=before or any(sha(ROOT/n)!=h for n,h in inputs.items()):raise ValueError('Referencias Q5 alteradas')
        dump(out/'verificacion-flujo.json',result);package(c,out)
        if reconstruction:reproduce(out);result['reconstruccion_desde_zip']=True
        if protected()!=before or any(sha(ROOT/n)!=h for n,h in inputs.items()):raise ValueError('Fuentes Q5 alteradas')
        dump(out/'verificacion-flujo.json',result);package(c,out)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except Exception as error:
        for n in APPROVALS:(out/n).unlink(missing_ok=True)
        # No old binaries can be mistaken for the failed current candidate.
        if (out/'firmware').exists():shutil.rmtree(out/'firmware')
        dump(out/'verificacion-flujo.json',dict(revision='C3-Q5',resultado='fallido',error=str(error),
            niebla='OFF',fabricacion_liberada=False))
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--reproducir',action='store_true')
    args=parser.parse_args();run(args.reproducir)
