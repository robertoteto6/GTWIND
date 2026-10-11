"""Compare airflow design proposals before further CAD migration. No hardware changes."""
import argparse
import copy
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

from proyecto import ROOT, read, dump, sha, check_sources
import simulacion_m12_a9 as a9

CONFIG = 'data/orientacion-trazas-a11.json'
OUTPUT = 'outputs/orientacion-trazas-a11-20261009'
ZIP = 'orientacion-trazas-a11.zip'
EDITABLE = ('cad/orientacion_trazas_a11.py', 'cad/calcular_orientacion_trazas_a11.cjs',
    'cad/visor_orientacion_trazas_a11.html', 'cad/flujo3d_a11.js', 'tests/orientacion_trazas_a11_test.py',
    'tests/orientacion_trazas_a11_test.cjs', 'tests/orientacion_trazas_a11_visor_test.cjs',
    'docs/43-orientacion-trazas-a11.md')
GENERATED = ('campana-calculos.json', 'resultados-comparacion.json', 'decision-diseno.json',
    'comparacion-diseno.md', 'visor-comparacion.html', 'LEEME.md')
APPROVALS = (ZIP, 'manifest.json', 'verificacion-flujo.json', 'verificacion-visor.json',
    'verificacion-reproduccion.json')


def resolve(path=None):
    c = read(path or ROOT / CONFIG)
    for key, value in dict(revision='A11-C3', mecanica_referencia='C3-M12',
            electronica_referencia='C3-E1', salida=OUTPUT, sustituye_montaje=False,
            fabricacion_liberada=False, niebla_habilitada=False).items():
        if c.get(key) != value or (value is False and c.get(key) is not False):
            raise ValueError('A11: referencias, salida o permisos incompatibles: '+key)
    source_paths = set(a9.source_names()) | {'data/simulacion-m12-a9.json',
        'cad/simulacion_m12_a9.py', 'cad/flujo3d_a9.js', 'data/mejora-trazas-a10.json',
        'cad/calcular_mejora_trazas_a10.cjs', 'cad/mejora_trazas_a10.py'}
    if {e['ruta'] for e in c['fuentes']} != source_paths:
        raise ValueError('Cierre de fuentes A11 incompleto')
    check_sources(c['fuentes'])
    original = a9.resolve()
    if c['medidas'] != original['medidas']:
        raise ValueError('No se admiten medidas ficticias; desconocidos conservan null')
    if c['metodo'] != dict(velocidad_principal_m_s=.3, malla_principal=32, radio_principal_mm=12,
            duracion_s=1.5, preparacion_s=.15, banda_seccion_mm=15, edad_minima_cohorte_s=1,
            divisiones_longitud=10, sensibilidad_mallas=[24,48],
            sensibilidad_velocidades_m_s=[.2,.4], sensibilidad_radio_mm=18):
        raise ValueError('Método A11 diferente; requiere revisar campaña y criterios')
    expected = [('REF',0,0),('H10',10,0),('P5',0,5),('P10',0,10),('P15',0,15),
        ('H10P5',10,5),('H10M5',10,-5)]
    if len(c['alternativas']) != len(expected):
        raise ValueError('Lista A11 incompleta')
    for a, (ident,h,angle) in zip(c['alternativas'], expected):
        if (a['id'],a['elevacion_t2_mm'],a['inclinacion_t2_grados']) != (ident,h,angle) or a['desplazamiento_coche_mm'] != 0 or a['control'] is not (ident in ('REF','H10')):
            raise ValueError('Alternativa A11 fuera del contrato')
    out = ROOT / OUTPUT
    if out.exists() and any(out.iterdir()) and (out/'campana-calculos.json').exists():
        if read(out/'campana-calculos.json')['revision'] != 'A11-C3':
            raise ValueError('Salida ocupada por otro estudio')
    return c


def derive(c):
    registered = a9.derive(a9.resolve())
    original = next(x['settings'] for x in registered['casos'] if x['id']=='A9-M12-K2-U030-COCHE')
    cases = []
    origin = registered['origen_cad_mm']
    reserve = registered['reserva_coche_cad_mm']
    for proposal in c['alternativas']:
        s = copy.deepcopy(original)
        s['front'] += proposal['desplazamiento_coche_mm']
        s['jets'][1]['point'][2] += proposal['elevacion_t2_mm']
        angle = math.radians(proposal['inclinacion_t2_grados'])
        s['jets'][1]['direction'] = [math.cos(angle),0,math.sin(angle)]
        nose = origin[0]+s['front']
        if nose < reserve[0][0] or nose+s['car'][0] > reserve[1][0]:
            raise ValueError('Coche propuesto fuera de reserva nominal')
        if any(not 0 < j['point'][a] < s['chamber'][a] for j in s['jets'] for a in range(3)):
            raise ValueError('Punta propuesta fuera de caja')
        cases.append(dict(id=proposal['id']+'-principal', alternativa=proposal['id'], grupo='principal',
            nombre=proposal['nombre'], settings=s, posiciones_propuestas=proposal['id']!='REF',
            separacion_puntas_morro_supuesta_mm=s['front']-s['jets'][0]['point'][0],
            puntas_cad_mm=[[p+o for p,o in zip(j['point'],origin)] for j in s['jets']],
            encaje_cad_validado=False))
    return dict(revision='A11-C3', alternativas=c['alternativas'], metodo=c['metodo'], casos=cases,
        registro_geometria=registered, medidas=c['medidas'], fuentes=c['fuentes'],
        alcance='Caja y coche supuestos; cinco fuentes N4 con orientación propuesta de T2. Sólo se comparan posiciones propuestas; '
            'sin obstáculos completos, presión acoplada, chorro resuelto ni visibilidad.')


def prepare(c):
    out = ROOT / OUTPUT
    out.mkdir(parents=True, exist_ok=True)
    dump(out/'campana-calculos.json', derive(c))


def synthesize(c):
    out = ROOT / OUTPUT
    data = read(out/'resultados-comparacion.json')
    principal = [r for r in data['results'] if r['grupo']=='principal']
    decision = dict(revision='A11-C3', prioridad_usuario='Aire y trazas alrededor del coche',
        candidatos_a_estudiar=data['finalistas'], diseno_seleccionado=None,
        parametrizacion_adicional_aplazada=True, geometria_m12_modificada=False,
        validacion_fisica=False, encaje_cad_validado=False, niebla='OFF',
        condiciones_calculadas=len(data['results']), sensibilidad={})
    lines = ['# Comparación de diseño de aire y trazas · A11-C3', '',
        'Resultados calculados sobre coche supuesto. Inclinación positiva hacia arriba; las alternativas no son CAD validado.', '',
        '| Propuesta | Contactos T2 / 54 muestras | Llegan detrás / cohorte 18 | Tramos próximos T2 / 10 | Separación puntas–morro supuesta |',
        '| --- | ---: | ---: | ---: | ---: |']
    for r in principal:
        t = r['summary']['sources'][1]
        lines.append(f"| {r['nombre']} | {t['muestras']['car']} | {t['llegan_zona_trasera']} | {len(t['tramos_proximos'])} | {r['separacion_puntas_morro_supuesta_mm']:.1f} mm |")
    lines += ['', 'La cohorte incluye muestras que terminaron en contacto: no se seleccionan sólo supervivientes. '
        'La banda de 15 mm usa distancia en sección YZ del cuerpo supuesto; excluye ruedas, espejos y ala. '
        'Los diez tramos indican presencia de muestras, sin masa, densidad óptica ni visibilidad.', '',
        '## Sensibilidad de la referencia y dos candidatos', '',
        '| Propuesta | nx | U supuesta | Radio regularización | Contactos T2 / 54 | Llegan detrás / 18 | Tramos próximos / 10 |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for name in ['REF', 'H10', *data['finalistas']]:
        rows = [r for r in data['results'] if r['alternativa']==name]
        counts = [r['summary']['sources'][1]['muestras']['car'] for r in rows]
        decision['sensibilidad'][name] = dict(contactos_t2_min=min(counts), contactos_t2_max=max(counts),
            condiciones=len(rows), sin_contactos_en_todas=all(n==0 for n in counts))
        for r in rows:
            s, t = r['settings'], r['summary']['sources'][1]
            lines.append(f"| {name} | {s['nx']} | {s['u']} m/s | {s['sourceRadiusMM']} mm | {t['muestras']['car']} | {t['llegan_zona_trasera']} | {len(t['tramos_proximos'])} |")
    lines += ['', '## Decisión', '',
        'Se mantiene aplazada la migración de mástiles y se conservan los dos candidatos como hipótesis para mejorar el efecto. '
        'El orden principal favorece proximidad y llegada detrás. Referencia, control H10 y candidatos se comparan con las mismas sensibilidades; no se selecciona automáticamente un diseño. '
        'Las variaciones de malla, velocidad y radio no son un análisis de convergencia ni cubren sus combinaciones.', '',
        'Antes de diseñar los soportes definitivos: medir la miniatura y su posición; confirmar orientación y altura con aire real; '
        'incorporar entrada, salida y obstáculos del montaje al cálculo; comprobar colas/rutas y encaje CAD del cambio elegido. '
        'La presión disponible y gotas reales siguen desconocidas. No hay impresión liberada ni niebla habilitada.']
    dump(out/'decision-diseno.json', decision)
    (out/'comparacion-diseno.md').write_text('\n'.join(lines)+'\n')
    html = (ROOT/'cad/visor_orientacion_trazas_a11.html').read_text()
    html = html.replace('__DATA__', json.dumps(dict(campana=derive(c), resultados=data, decision=decision),
        ensure_ascii=False, allow_nan=False).replace('</','<\\/'))
    (out/'visor-comparacion.html').write_text(html)
    (out/'LEEME.md').write_text((ROOT/EDITABLE[-1]).read_text())
    return decision


def protected():
    files = a9.protected()
    active = read(ROOT/'data/proyecto-activo.json') if (ROOT/'data/proyecto-activo.json').exists() else {}
    for section in active.values():
        if isinstance(section, dict) and section.get('salida') and section['salida'] != OUTPUT:
            for p in (ROOT/section['salida']).rglob('*'):
                if p.is_file():
                    files[str(p.relative_to(ROOT))] = sha(p)
    return files


def package(c):
    out = ROOT/OUTPUT
    names = {e['ruta'] for e in c['fuentes']} | set(EDITABLE) | {CONFIG,'cad/proyecto.py','AGENTS.md'}
    names.update(str(p.relative_to(ROOT)) for p in out.iterdir() if p.is_file() and p.name not in (ZIP,'manifest.json'))
    entries = [dict(ruta=n,sha256=sha(ROOT/n)) for n in sorted(names)]
    dump(out/'manifest.json', dict(revision='A11-C3',archivos=entries,fabricacion_liberada=False,validacion_fisica=False))
    with zipfile.ZipFile(out/ZIP,'w',zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names | {OUTPUT+'/manifest.json'}): z.write(ROOT/n,n)
    import hashlib
    with zipfile.ZipFile(out/ZIP) as z:
        if z.testzip() or any(hashlib.sha256(z.read(e['ruta'])).hexdigest()!=e['sha256'] for e in entries):
            raise ValueError('Paquete A11 inconsistente')


def reproduce():
    out = ROOT/OUTPUT
    expected = {n:sha(out/n) for n in GENERATED}
    with tempfile.TemporaryDirectory(prefix='gtwind-a11-') as d:
        work = Path(d)
        with zipfile.ZipFile(out/ZIP) as z:z.extractall(work)
        for e in read(work/OUTPUT/'manifest.json')['archivos']:
            if sha(work/e['ruta'])!=e['sha256']:raise ValueError('Fuente extraída alterada')
        shutil.rmtree(work/OUTPUT)
        fixture = work/'outputs/registro-temporal.json'
        fixture.write_text('{"presion_pa":null,"caudal_l_min":0}\n');prior=fixture.read_bytes()
        command = [sys.executable,'cad/orientacion_trazas_a11.py']
        result = subprocess.run(command,cwd=work,capture_output=True,text=True)
        if result.returncode:raise RuntimeError(result.stdout+result.stderr)
        if any(sha(work/OUTPUT/n)!=h for n,h in expected.items()):raise ValueError('Reconstrucción A11 divergente')
        previous = sha(work/OUTPUT/ZIP)
        # Fail before computation, and prove old delivery is archived and invalidated.
        config = read(work/CONFIG);config['niebla_habilitada']=True;dump(work/CONFIG,config)
        failed = subprocess.run(command,cwd=work,capture_output=True,text=True)
        if failed.returncode==0 or 'permisos incompatibles' not in failed.stderr:raise ValueError('Permiso inválido no rechazado')
        if read(work/OUTPUT/'verificacion-flujo.json')['resultado']!='fallido' or any(
            (work/OUTPUT/n).exists() for n in APPROVALS if n!='verificacion-flujo.json'):
            raise ValueError('Fallo mantiene aprobaciones antiguas')
        if fixture.read_bytes()!=prior or not any(sha(p)==previous for p in (work/'outputs/historico').glob('*.zip')):
            raise ValueError('Registro o entrega anterior no conservados')
    dump(out/'verificacion-reproduccion.json',dict(revision='A11-C3',resultado='superado',
        artefactos_identicos=len(expected),recalculo_completo=True,fallo_sin_aprobaciones=True,
        entrega_anterior_archivada=True,registro_null_y_cero_preservado=True))


def run(browser=False,reconstruction=False):
    out=ROOT/OUTPUT
    if out.exists() and any(out.iterdir()) and not (out/'campana-calculos.json').exists():
        if not (out/'verificacion-flujo.json').exists() or read(out/'verificacion-flujo.json').get('revision')!='A11-C3':
            raise ValueError('Salida reservada ocupada; no sobrescribir otro estudio')
    if (out/'campana-calculos.json').exists() and read(out/'campana-calculos.json').get('revision')!='A11-C3':
        raise ValueError('Salida reservada ocupada por otro estudio')
    out.mkdir(parents=True,exist_ok=True)
    if (out/ZIP).exists():
        with zipfile.ZipFile(out/ZIP) as z:
            if z.testzip():raise ValueError('Entrega anterior dañada')
        digest=sha(out/ZIP);saved=ROOT/'outputs/historico'/(out.name+'-'+digest+'.zip')
        saved.parent.mkdir(parents=True,exist_ok=True)
        if saved.exists() and sha(saved)!=digest:raise ValueError('Historia divergente')
        if not saved.exists():shutil.copyfile(out/ZIP,saved)
        if sha(saved)!=digest:raise ValueError('Historia no conservada')
        dump(saved.with_suffix('.json'),dict(origen=OUTPUT+'/'+ZIP,sha256=digest,fuentes_incluidas=True))
    for n in APPROVALS+GENERATED:(out/n).unlink(missing_ok=True)
    before=protected()
    try:
        c=resolve()
        inputs={n:sha(ROOT/n) for n in set(EDITABLE)|{CONFIG,'cad/proyecto.py'}|{e['ruta'] for e in c['fuentes']}}
        prepare(c)
        subprocess.run([os.environ.get('GTWIND_NODE','node'),'cad/calcular_orientacion_trazas_a11.cjs'],cwd=ROOT,check=True)
        decision=synthesize(c)
        subprocess.run([sys.executable,'tests/orientacion_trazas_a11_test.py'],cwd=ROOT,check=True)
        subprocess.run([os.environ.get('GTWIND_NODE','node'),'tests/orientacion_trazas_a11_test.cjs'],cwd=ROOT,check=True)
        if browser:subprocess.run([os.environ.get('GTWIND_NODE','node'),'tests/orientacion_trazas_a11_visor_test.cjs'],cwd=ROOT,check=True)
        result=dict(revision='A11-C3',resultado='superado',condiciones_calculadas=decision['condiciones_calculadas'],
            finalistas=decision['candidatos_a_estudiar'],diseno_seleccionado=None,fuentes_y_registros_preservados=True,
            navegador_verificado=browser,reconstruccion_desde_zip=False,validacion_fisica=False,
            fabricacion_liberada=False,niebla='OFF',ensayos_fisicos=0)
        if protected()!=before or any(sha(ROOT/n)!=h for n,h in inputs.items()):raise ValueError('Fuentes o historia alteradas')
        dump(out/'verificacion-flujo.json',result);package(c)
        if reconstruction:reproduce();result['reconstruccion_desde_zip']=True
        if protected()!=before or any(sha(ROOT/n)!=h for n,h in inputs.items()):raise ValueError('Fuentes o historia alteradas')
        dump(out/'verificacion-flujo.json',result);package(c)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except Exception as error:
        for n in APPROVALS+GENERATED:(out/n).unlink(missing_ok=True)
        dump(out/'verificacion-flujo.json',dict(revision='A11-C3',resultado='fallido',error=str(error),niebla='OFF',fabricacion_liberada=False))
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--navegador',action='store_true');parser.add_argument('--reproducir',action='store_true')
    args=parser.parse_args();run(args.navegador,args.reproducir)
