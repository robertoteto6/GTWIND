"""A12-C3 independent full-circuit CFD diagnostic and reproducible delivery.

Failed meshes/solves are preserved as evidence, with no approved result. The
reference M12/N4 and E1 files are always inputs, never regeneration targets.
"""
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT=Path(__file__).resolve().parents[1]
CONFIG='data/circuito-aire-a12.json'
OUTPUT='outputs/circuito-aire-a12-20261010'
SOURCES=('gtwind.py','cad/circuito_aire_a12.py','cad/geometria_cfd_a12.py','cad/openfoam_a12.py',
         'cad/postproceso_cfd_a12.py','cad/instalar_cfd_a12.py','cad/visor_circuito_a12.html',
         'tests/circuito_a12_test.py','tests/circuito_a12_visor_test.cjs','docs/45-circuito-aire-a12.md')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path): return json.loads(Path(path).read_text())


def dump(path,data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def resolve(root=ROOT):
    c=read(root/CONFIG)
    if (c['revision']!='A12-C3' or c['mecanica']!='C3-M12' or c['electronica_referencia']!='C3-E1'
        or c['salida']!=OUTPUT or any(c[k] is not False for k in ('sustituye_montaje','fabricacion_liberada','niebla_habilitada','validacion_fisica'))
        or c['diseno_seleccionado'] is not None): raise ValueError('A12: referencias o permisos incompatibles')
    expected={'data/miniatura-maisto-31391.json','data/c3-electromontaje.json','data/c3-niebla-cad.json',
        'data/simulacion-humo-a6.json','outputs/c3-entrada-boquillas-20261007/catalogo.json',
        'outputs/c3-entrada-boquillas-20261007/comparacion-aire.json',
        'outputs/c3-entrada-boquillas-20261007/3d/vitrina-ensamblada.glb','cad/requirements-piloto.lock.txt'}
    if {e['ruta'] for e in c['fuentes']}!=expected or len(c['fuentes'])!=len(expected):
        raise ValueError('Cierre de fuentes A12 incompleto')
    for e in c['fuentes']:
        path=(root/e['ruta']).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file() or sha(path)!=e['sha256']:
            raise ValueError('Fuente A12 cambiada o ausente: '+e['ruta'])
    if any(v is not None for v in c['medidas'].values()): raise ValueError('Medidas reales requieren expediente de ensayo')
    if c['entorno']['version']!=14 or c['entorno']['arquitectura']!='arm64' or c['entorno']['cpu']!=6 or c['entorno']['memoria_gb']!=12:
        raise ValueError('Entorno CFD distinto del aprobado')
    mini=read(root/c['miniatura'])
    if mini['dimensiones_exactas_mm'] is not None or mini['dimensiones_medidas_mm'] is not None:
        raise ValueError('Dimensiones comerciales no son medidas exactas')
    if [d['dimensiones_mm'] for d in mini['dimensiones_publicadas']] != [[241.3,127,63.5],[250,95,65]]:
        raise ValueError('Sensibilidades comerciales distintas de las acordadas')
    for key,value in c['criterios'].items():
        if not isinstance(value,(int,float)) or not math.isfinite(value) or value<=0:
            raise ValueError('Criterio numérico inválido: '+key)
    for key,maximum in (('error_conducto_max',.05),('error_balance_max',.001),
                        ('error_caudal_individual_max',.001),('diferencia_mallas_max',.05)):
        if c['criterios'][key]>maximum: raise ValueError('No relajar el criterio aprobado: '+key)
    if (c['fisica']['velocidades_equivalentes_m_s']!=[.2,.3,.4]
            or c['mallas']['celdas_min_paso']<4 or c['mallas']['celdas_min_diametro_punta']<8
            or c['mallas']['capas_pared']!=0 or c['mallas']['incidencias_checkmesh_declaradas']!=['Concave cells']
            or c['fisica']['rho_kg_m3']<=0 or c['fisica']['mu_pa_s']<=0):
        raise ValueError('Campaña, propiedades o resolución incompatibles con el plan A12')
    return c


def derive(root,c):
    cat=read(root/'outputs/c3-entrada-boquillas-20261007/catalogo.json')
    network=read(root/'outputs/c3-entrada-boquillas-20261007/comparacion-aire.json')
    if cat['revision']!='C3-M12' or network['revision']!='C3-M12': raise ValueError('No se ha registrado M12')
    if network['fuente_catalogo']['sha256']!=sha(root/'outputs/c3-entrada-boquillas-20261007/catalogo.json'):
        raise ValueError('N4 no corresponde al catálogo M12')
    e=next(e for e in network['escenarios'] if e['perdidas']=='K2')['objetivo']
    names=['T'+str(i) for i in range(1,6)]
    nozzles=cat['boquillas_desmontables']
    if [n['ramal'] for n in nozzles]!=names or [n['id'] for n in e['ramales']]!=names:
        raise ValueError('T1–T5 deben mantener el mismo orden')
    flows=e['caudales_m3_s']
    if len(flows)!=5 or not all(math.isfinite(q) and q>0 for q in flows): raise ValueError('Caudal N4 inválido')
    r=dict(revision='A12-C3',mecanica='C3-M12',unidades_cad='mm',unidades_calculo='SI',conversion_mm_m=.001,
        caudales_boquillas_m3_s=flows,clasificacion_caudales='resultado_calculado_N4_impuesto',
        boquillas=[dict(ramal=n['ramal'],pieza=n['id'],punta_cad_mm=n['punta_mm'],
                       punta_si_m=[v*.001 for v in n['punta_mm']],direccion=[1,0,0],diametro_boca_m=.002)
                  for n in nozzles],diseno_seleccionado=None,validacion_fisica=False)
    return r


def source_closure(root,c):
    names=set(SOURCES)|{CONFIG,'AGENTS.md','data/proyecto-activo.json','docs/00-versiones-y-nomenclatura.md',
                             'cad/proyecto.py','cad/requirements-piloto.lock.txt'}
    names.update(e['ruta'] for e in c['fuentes'])
    # The packaged active-state file also names independent studies. Include
    # their input closure so `gtwind.py estado` remains usable after extraction.
    active=read(root/'data/proyecto-activo.json')
    for entry in active.values():
        if not isinstance(entry,dict) or 'configuracion' not in entry: continue
        names.add(entry['configuracion'])
        candidate=read(root/entry['configuracion'])
        names.update(e['ruta'] for e in candidate.get('fuentes',[]) if isinstance(e,dict) and 'ruta' in e)
        for key in ('geometria_referencia',):
            value=entry.get(key)
            if isinstance(value,str) and (root/value).is_file(): names.add(value)
    names.update(e['ruta'] for e in active['fuentes'])
    cat=read(root/'outputs/c3-entrada-boquillas-20261007/catalogo.json')
    names.update('outputs/c3-entrada-boquillas-20261007/3d/'+p['archivo'] for p in cat['piezas'])
    return sorted(names)


def prepare(root,c,out):
    from geometria_cfd_a12 import prepare_geometry
    from openfoam_a12 import campaign,prepare_case
    r=derive(root,c); dump(out/'parametros-resueltos.json',r)
    geometry=prepare_geometry(root,c,out,sha)
    cases=campaign(c,r)
    for s in cases: prepare_case(out/'casos'/s['id'],c,s,geometry,r)
    dump(out/'campana.json',cases)
    return r,geometry,cases


def preserve(root):
    # Historical deliveries and every existing trial record remain byte-identical.
    files={}
    for folder in ('outputs','electronica','firmware','GTWIND'):
        if (root/folder).exists():
            for p in (root/folder).rglob('*'):
                if p.is_file() and '.git' not in p.relative_to(root).parts and not p.is_relative_to(root/OUTPUT):
                    files[str(p.relative_to(root))]=sha(p)
    return files


def check_preserved(root,before):
    changed=[name for name,digest in before.items() if not (root/name).is_file() or sha(root/name)!=digest]
    if changed: raise ValueError('Histórico modificado: '+', '.join(changed[:10]))
    return dict(archivos_verificados=len(before),alterados=0)


def render_viewer(out,state):
    template=(ROOT/'cad/visor_circuito_a12.html').read_text()
    # Embedded payload makes the viewer usable directly from file://, no server/CDN.
    payload=json.dumps(state,ensure_ascii=False,allow_nan=False).replace('</','<\\/')
    (out/'visor-circuito-a12.html').write_text(template.replace('__DATOS_A12__',payload))


def report(out,state):
    success=state['resultado']=='aprobado'
    text='# A12-C3 · Circuito completo M12\n\nEstado: **'+state['resultado'].upper()+'**.\n\n'
    text+='M12/N4 y E1 siguen vigentes. Fabricación sin liberar; niebla OFF. Diseño seleccionado: ninguno.\n\n'
    text+='Dimensiones exactas y medidas reales desconocidas. Target y Lima se mantienen como sensibilidades comerciales discrepantes; espejos desconocidos. Coche reconstruido con perfil supuesto A6.\n\n'
    text+='Impulsión ideal en el alojamiento Ø112 nominal. Los caudales N4/K2 se imponen simultáneamente. Las presiones son necesidades calculadas; el punto real del ventilador sigue desconocido.\n\n'
    if state.get('conducto'):
        text+='Contraste analítico: error de presión '+format(state['conducto']['error_relativo']*100,'.3f')+' %.\n\n'
    if not success:
        text+='La entrega no tiene aprobación aerodinámica: '+state.get('error','Comprobaciones pendientes')+'\n\n'
        text+='No se publican pérdidas, recorridos o recomendaciones geométricas como validadas. Corregir primero el fallo registrado, repetir malla y balance, y completar la campaña.\n'
    else:
        text+='| Caso | Presión necesaria (Pa) | Balance (%) |\n|---|---:|---:|\n'
        for r in state['casos']: text+='| '+r['id']+' | '+format(r['presion_necesaria_pa'],'.4g')+' | '+format(r['balance']['error_balance']*100,'.4g')+' |\n'
        text+='\nMejoras propuestas, pendientes de comparación CAD y de ensayos:\n\n'
        main=next(r for r in state['casos'] if r['id']=='M12-U030-SST-media-HISTORICA')
        sections=main['diagnostico']['secciones']
        losses=[]
        for a,b in zip(sections,sections[1:]):
            if a['presion_total_ponderada_pa'] is not None and b['presion_total_ponderada_pa'] is not None:
                losses.append((a['presion_total_ponderada_pa']-b['presion_total_ponderada_pa'],a['id'],b['id']))
        for value,a,b in sorted(losses,reverse=True)[:3]:
            text+='- Revisar el tramo '+a+' → '+b+': descenso calculado de presión total '+format(value,'.4g')+' Pa; comparar transiciones conservando acceso y montaje.\n'
        worst=max((s for s in sections if s['id'].startswith('camara')),key=lambda s:s['fraccion_area_retroceso'])
        text+='- Revisar obstáculos y reparto cerca de '+worst['id']+': retroceso calculado en '+format(worst['fraccion_area_retroceso']*100,'.3g')+' % del área.\n'
        text+='- Medir la curva instalada y las juntas antes de decidir potencia o validar este caudal.\n'
    text+='\nLos trazadores pasivos representan transporte de aire identificado, no gotas ni visibilidad de niebla. Juntas cerradas idealmente; depósito fuera del diagnóstico. La comparación T2 elevada 10 mm queda para después.\n'
    (out/'INFORME.md').write_text(text)


def browser(out):
    subprocess.run(['node',str(ROOT/'tests/circuito_a12_visor_test.cjs'),str(out/'visor-circuito-a12.html')],check=True)
    dump(out/'verificacion-visor.json',dict(aprobado=True,visor_local=True))


def evidence(out,state):
    dump(out/'estado-ejecucion.json',state)
    dump(out/'verificacion-cfd.json',dict(resultado=state['resultado'],aprobado=state['resultado']=='aprobado',
        error=state.get('error'),conducto=state.get('conducto'),contraste_mallas=state.get('contraste_mallas'),
        casos_aprobados=len(state['casos']),casos_exigidos=9,validacion_fisica=False))
    render_viewer(out,state); report(out,state)


def package(root,c,out,state):
    sources=source_closure(root,c)
    entries={name:sha(root/name) for name in sources}
    generated={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()
               and p.name not in ('manifest.json','circuito-aire-a12.zip','diagnostico-fallido-a12.zip')}
    manifest=dict(revision='A12-C3',resultado=state['resultado'],aprobado=state['resultado']=='aprobado',
                  fuentes=entries,archivos=generated,validacion_fisica=False,diseno_seleccionado=None)
    dump(out/'manifest.json',manifest)
    target=out/('circuito-aire-a12.zip' if manifest['aprobado'] else 'diagnostico-fallido-a12.zip')
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for name in sources: z.write(root/name,'fuentes/'+name)
        z.write(out/'manifest.json','resultados/manifest.json')
        for name in generated: z.write(out/name,'resultados/'+name)
    if zipfile.ZipFile(target).testzip() is not None: raise ValueError('Paquete dañado')
    return target


def reproduce(package_path,out,c):
    with tempfile.TemporaryDirectory(prefix='gtwind-a12-repro-') as temp:
        directory=Path(temp)
        with zipfile.ZipFile(package_path) as z:
            for name in z.namelist():
                target=(directory/name).resolve()
                if not target.is_relative_to(directory.resolve()): raise ValueError('Ruta insegura en ZIP')
            z.extractall(directory)
        root=directory/'fuentes'; saved=directory/'resultados'; manifest=read(saved/'manifest.json')
        for name,digest in manifest['fuentes'].items():
            if sha(root/name)!=digest: raise ValueError('Fuente empaquetada divergente: '+name)
        for name,digest in manifest['archivos'].items():
            if sha(saved/name)!=digest: raise ValueError('Resultado empaquetado divergente: '+name)
        rebuilt=root/OUTPUT; rebuilt.mkdir(parents=True)
        # Rebuild with the exact editable sources extracted from this package.
        program='import sys; from pathlib import Path; sys.path.insert(0,str(Path.cwd()/"cad")); import circuito_aire_a12 as a; c=a.resolve(Path.cwd()); a.prepare(Path.cwd(),c,Path.cwd()/a.OUTPUT)'
        subprocess.run([sys.executable,'-c',program],cwd=root,check=True)
        a=read(rebuilt/'geometria-registrada.json'); b=read(saved/'geometria-registrada.json')
        if a!=b: raise ValueError('Geometría reconstruida divergente')
        if read(rebuilt/'campana.json')!=read(saved/'campana.json'): raise ValueError('Campaña reconstruida divergente')
        for setting in read(rebuilt/'campana.json'):
            name='casos/'+setting['id']+'/entrada-generada-huellas.json'
            if read(rebuilt/name)!=read(saved/name): raise ValueError('Diccionarios reconstruidos divergentes: '+setting['id'])
        browser(saved)
        # Fully recompute the analytical reference in a separate temporary VM workspace.
        import openfoam_a12 as of
        engine=of.runtime(c,rebuilt); analytic=rebuilt/'conducto-analitico'
        ref=of.analytic_case(analytic,c); of.push_case(engine,'conducto-analitico',analytic)
        for cmd,name in [(['blockMesh'],'blockMesh'),(['foamRun'],'solver')]:
            of.execute(engine,'conducto-analitico',cmd,analytic/'logs'/(name+'.log'))
        of.pull_case(engine,'conducto-analitico',analytic)
        checked=of.validate_analytic(analytic,c,ref)
        return dict(aprobado=True,fuentes=len(manifest['fuentes']),archivos=len(manifest['archivos']),
                    geometria_reconstruida=True,campana_reconstruida=True,visor_verificado=True,
                    conducto_recalculado=checked,resultado_aerodinamico=manifest['resultado'],
                    alcance='Reconstrucción de geometría y casos; integridad de campos y recálculo analítico. M12 se recalcula con el comando de campaña.')


def run(navegador=False,reproducir=False):
    import openfoam_a12 as of
    from postproceso_cfd_a12 import summarize,compare_meshes,mesh_resolution,steady_integral_stability
    root=ROOT; out=root/OUTPUT; out.mkdir(parents=True,exist_ok=True)
    before=preserve(root)
    # Keep previous packages with hashes before replacing current evidence.
    for name in ('circuito-aire-a12.zip','diagnostico-fallido-a12.zip'):
        old=out/name
        if old.exists():
            history=root/'outputs/historico'; history.mkdir(exist_ok=True)
            dest=history/(out.name+'-'+sha(old)+'.zip')
            if not dest.exists(): shutil.copy2(old,dest)
            old.unlink()
    for name in ('verificacion-cfd.json','verificacion-reproduccion.json','manifest.json','verificacion-visor.json'):
        (out/name).unlink(missing_ok=True)
    state=dict(revision='A12-C3',resultado='pendiente',casos=[],diseno_seleccionado=None,
               validacion_fisica=False,fabricacion_liberada=False,niebla_habilitada=False)
    failure=None; c=None
    executed_sources={}
    try:
        c=resolve(root)
        executed_sources={name:sha(root/name) for name in source_closure(root,c)}
        state['fuentes_ejecucion']=executed_sources
        print('A12: reconstruyendo superficies M12 y nueve casos independientes.',flush=True)
        r,g,cases=prepare(root,c,out)
        state['campana']=cases; state['geometria']=g
        engine=of.runtime(c,out)
        analytic=out/'conducto-analitico'; ref=of.analytic_case(analytic,c)
        of.push_case(engine,'conducto-analitico',analytic)
        for cmd,name in [(['blockMesh'],'blockMesh'),(['checkMesh','-allTopology','-allGeometry'],'checkMesh'),(['foamRun'],'solver')]:
            of.execute(engine,'conducto-analitico',cmd,analytic/'logs'/(name+'.log'))
        of.pull_case(engine,'conducto-analitico',analytic)
        state['conducto']=of.validate_analytic(analytic,c,ref)
        print('A12: conducto analítico aprobado; error '+format(state['conducto']['error_relativo']*100,'.3f')+' %.',flush=True)
        # The first central coarse case establishes actual circuit continuity.
        order=[cases[3]]+[s for s in cases if s!=cases[3]]
        for setting in order:
            case=out/'casos'/setting['id']; relative='casos/'+setting['id']
            state['caso_en_curso']=setting['id']; state['etapa']='malla'
            dump(out/'estado-ejecucion.json',state)
            print('A12: '+setting['id']+' — malla y continuidad.',flush=True)
            cache=of.cached_mesh(case,engine)
            of.push_case(engine,relative,case)
            commands=[] if cache else [(['blockMesh'],'blockMesh'),(['snappyHexMesh'],'snappy')]
            if cache: print('A12: malla con huellas idénticas; comprobación de calidad nueva.',flush=True)
            commands += [(['checkMesh','-allTopology','-allGeometry'],'checkMesh')]
            for cmd,name in commands:
                of.execute(engine,relative,cmd,case/'logs'/(name+'.log'))
            of.pull_case(engine,relative,case)
            of.save_mesh_stamp(case,engine)
            mesh=of.mesh_acceptance(case,c); dump(case/'verificacion-malla.json',mesh)
            mesh['resolucion']=mesh_resolution(case,c,r)
            patches=mesh['puertos']; areas=read(case/'caso.json')['areas_m2']
            of.write_fields(case,c,setting,patches,areas); of.numerics(case,c,patches)
            of.push_case(engine,relative,case)
            state['etapa']='solucion'; dump(out/'estado-ejecucion.json',state)
            print('A12: '+setting['id']+' — solución SST/laminar.',flush=True)
            of.solve_imposed_flow(engine,relative,case,c,setting)
            balance=of.acceptance(case,c,setting)
            gradients=of.pressure_gradient(case)
            pressure=gradients[-1][1]*c['fisica']['rho_kg_m3']*.015
            window=[v for t,v in gradients if t>=gradients[-1][0]-c['criterios']['ventana_estabilizacion']]
            if len(window)<3 or (max(window)-min(window))/abs(window[-1])>=c['criterios']['deriva_integrales_max']:
                raise ValueError('Presión de impulsión sin estabilizar')
            stability=steady_integral_stability(case,c,setting,pressure)
            state['etapa']='transporte_pasivo'; dump(out/'estado-ejecucion.json',state)
            passive=case/'pasivo'; of.passive_case(case,passive,c,setting,patches)
            relative_passive=relative+'/pasivo'; of.push_case(engine,relative_passive,passive)
            of.solve(engine,relative_passive,passive,c)
            of.pull_case(engine,relative_passive,passive)
            diagnostic=summarize(passive,c,setting)
            if diagnostic['campos_pasivos']!=c['fisica']['trazador']['campos']: raise ValueError('Faltan cinco trazadores calculados')
            state['casos'].append(dict(id=setting['id'],malla=mesh,balance=balance,
                presion_necesaria_pa=pressure,estabilizacion=stability,
                diagnostico=diagnostic,cortes=read(passive/'cortes-visor.json')))
            dump(case/'resultado-caso.json',state['casos'][-1])
        state['contraste_mallas']=compare_meshes(state['casos'],c)
        state['resultado']='aprobado'; state['etapa']='completado'
    except Exception as error:
        failure=error; state['resultado']='fallido'; state['error']=str(error)
    try:
        state['historicos']=check_preserved(root,before)
        changed=[name for name,digest in executed_sources.items() if sha(root/name)!=digest]
        if changed: raise ValueError('Fuentes modificadas durante la ejecución: '+', '.join(changed))
    except Exception as error:
        failure=failure or error; state['resultado']='fallido'; state['error']=str(error)
    evidence(out,state)
    if navegador:
        try: browser(out)
        except Exception as error:
            failure=failure or error; state['resultado']='fallido'; state['error']=str(error)
            evidence(out,state)
    if c is not None:
        target=package(root,c,out,state)
        if reproducir:
            try: verification=reproduce(target,out,c)
            except Exception as error:
                verification=dict(aprobado=False,error=str(error))
                failure=failure or error; state['resultado']='fallido'; state['error']=str(error)
                # No successful package may survive a failed reconstruction.
                approved=out/'circuito-aire-a12.zip'
                if approved.exists():
                    history=root/'outputs/historico'; history.mkdir(exist_ok=True)
                    shutil.copy2(approved,history/(out.name+'-'+sha(approved)+'.zip'))
                    approved.unlink()
            dump(out/'verificacion-reproduccion.json',verification)
            evidence(out,state)
            package(root,c,out,state)
    if failure: raise RuntimeError('A12 FALLIDO; conservar casos y registros: '+str(failure)) from failure
    print('A12 aprobado: '+str(out),flush=True)
