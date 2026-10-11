"""OpenFOAM Foundation 14 cases, dedicated Multipass runtime and fail-closed checks.

No shell interpolation of user paths: commands use argument lists, and the only
shell entry point inside Ubuntu has a constant, project-owned script body.
"""
import json
import math
import re
import shutil
import subprocess
import time
import hashlib
import tarfile
import tempfile
from pathlib import Path


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def foam_file(path, content, cls='dictionary'):
    path = Path(path)
    write(path, 'FoamFile\n{ version 2.0; format ascii; class '+cls+'; object '+path.name+'; }\n'+content+'\n')


def vector(values):
    return '('+' '.join(format(float(v), '.12g') for v in values)+')'


def campaign(config, registered):
    area = .225*.117
    cases = []
    for speed in config['fisica']['velocidades_equivalentes_m_s']:
        cases.append(dict(id=f'M12-U{round(speed*100):03d}-SST-media-HISTORICA', u=speed,
                          modelo='kOmegaSST', malla=1, variante='HISTORICA'))
    for mesh in (0, 2):
        cases.append(dict(id=f'M12-U030-SST-{config["mallas"]["nombres"][mesh]}-HISTORICA',
                          u=.3, modelo='kOmegaSST', malla=mesh, variante='HISTORICA'))
    for name in ('VACIA', 'TARGET', 'LIMA'):
        cases.append(dict(id='M12-U030-SST-media-'+name, u=.3, modelo='kOmegaSST', malla=1, variante=name))
    cases.append(dict(id='M12-U030-laminar-media-HISTORICA', u=.3, modelo='laminar', malla=1, variante='HISTORICA'))
    for case in cases:
        case['caudal_principal_m3_s'] = area*case['u']
        case['caudales_boquillas_m3_s'] = registered['caudales_boquillas_m3_s']
        case['caudal_fan_m3_s'] = case['caudal_principal_m3_s']+sum(registered['caudales_boquillas_m3_s'])
        case['medidas'] = None
    return cases


def transport_properties(case, config):
    foam_file(case/'constant/physicalProperties', 'viscosityModel constant;\nnu '+str(config['fisica']['mu_pa_s']/config['fisica']['rho_kg_m3'])+';')


def write_fields(case, config, setting, patches, areas):
    names = ['entrada', 'salida', 'T1', 'T2', 'T3', 'T4', 'T5', 'paredes']
    target = setting['caudales_boquillas_m3_s']
    k = 1.5*(setting['u']*config['fisica']['intensidad_turbulencia_supuesta'])**2
    omega = math.sqrt(k)/(.09**.25*config['fisica']['longitud_turbulencia_m'])
    for field in ('U', 'p', 'k', 'omega', 'nut'):
        if setting['modelo'] == 'laminar' and field in ('k', 'omega', 'nut'):
            continue
        vector_field = field == 'U'
        dimensions = {'U':'[0 1 -1 0 0 0 0]', 'p':'[0 2 -2 0 0 0 0]',
                      'k':'[0 2 -2 0 0 0 0]', 'omega':'[0 0 -1 0 0 0 0]', 'nut':'[0 2 -1 0 0 0 0]'}[field]
        initial = '(0 0 0)' if vector_field else str({'p':0, 'k':k, 'omega':omega, 'nut':0}[field])
        boundary = []
        for name in names:
            actual = patches[name]
            if field == 'U':
                if name == 'paredes':
                    data = 'type noSlip;'
                elif name.startswith('T'):
                    q = target[int(name[1])-1]
                    data = 'type flowRateInletVelocity; volumetricFlowRate constant '+str(q)+'; value uniform '+vector([q/areas[name], 0, 0])+';'
                else:
                    data = 'type pressureInletOutletVelocity; value uniform (0 0 0);'
            elif field == 'p':
                # Total pressure at the two open ends: a fixed static value with free
                # inflow velocity let the M12 solve diverge (temporary VM probe, 10 Oct 2026).
                data = 'type totalPressure; p0 uniform 0; value uniform 0;' if name in ('entrada', 'salida') else ('type fixedFluxPressure; value uniform 0;' if name.startswith('T') else 'type zeroGradient;')
            elif name == 'paredes':
                wall_type = {'k':'kqRWallFunction', 'omega':'omegaWallFunction', 'nut':'nutkWallFunction'}[field]
                data = 'type '+wall_type+'; value uniform '+initial+';'
            elif name == 'salida':
                data = 'type inletOutlet; inletValue uniform '+initial+'; value uniform '+initial+';'
            elif field == 'nut':
                data = 'type calculated; value uniform 0;'
            else:
                data = 'type fixedValue; value uniform '+initial+';'
            boundary.append(actual+' { '+data+' }')
        foam_file(case/'0'/field, 'dimensions '+dimensions+';\ninternalField uniform '+initial+';\nboundaryField\n{\n'+'\n'.join(boundary)+'\n}',
                  'volVectorField' if vector_field else 'volScalarField')


def function_objects(patches):
    entries = []
    for key in ('entrada', 'salida', 'T1', 'T2', 'T3', 'T4', 'T5'):
        entries.append(f'''flux_{key}
        {{ type surfaceFieldValue; libs ("libfieldFunctionObjects.so");
           writeControl timeStep; writeInterval 10; log false;
           patch {patches[key]}; operation sum; fields (phi); writeFields false; }}''')
    return '\n'.join(entries)


def numerics(case, config, patches, transient=False, conducto=False):
    end = config['fisica']['trazador']['duracion_s'] if transient else config['criterios']['iteraciones_max']
    functions = function_objects(patches)
    if transient:
        for field in config['fisica']['trazador']['campos']:
            functions += f'''\n{field}_transporte {{ type scalarTransport; libs ("libsolverFunctionObjects.so");
                field {field}; diffusivity viscosity; alphal {config['fisica']['trazador']['difusividad_laminar_m2_s']/(config['fisica']['mu_pa_s']/config['fisica']['rho_kg_m3'])};
                alphat {1/config['fisica']['trazador']['schmidt_turbulento_supuesto']}; }}'''
    foam_file(case/'system/controlDict', f'''application foamRun;
        solver incompressibleFluid;
        startFrom startTime; startTime 0; stopAt endTime; endTime {end};
        deltaT {'.001' if transient else '1'};
        writeControl {'adjustableRunTime' if transient else 'timeStep'};
        writeInterval {'.1' if transient else '100'};
        purgeWrite {2 if transient else 4}; writeFormat ascii; writePrecision 12; writeCompression off;
        timeFormat general; timePrecision 10; runTimeModifiable false;
        adjustTimeStep {'true' if transient else 'false'}; maxCo {config['criterios']['courant_max']}; maxDeltaT .01;
        functions {{ {functions} }}''')
    ddt = 'Euler' if transient else 'steadyState'
    # The orthogonal analytic duct keeps the original unlimited schemes. The snapped
    # M12 mesh (non-orthogonality up to 65 degrees) uses limited gradients and
    # non-orthogonal correction; with the originals the steady solve diverged.
    limited_grad = '' if conducto else ' grad(U) cellLimited Gauss linear 1; grad(k) cellLimited Gauss linear 1; grad(omega) cellLimited Gauss linear 1;'
    turbulent = 'limitedLinear 1' if conducto else 'upwind'
    normal = 'corrected' if conducto else 'limited 0.5'
    simple = 'consistent yes;' if conducto else 'consistent no;'
    relax = 'U .6; k .6; omega .6;' if conducto else 'U .5; k .5; omega .5;'
    scalar_schemes = '\n'.join('div(phi,'+n+') Gauss limitedLinear 1;' for n in config['fisica']['trazador']['campos'])
    foam_file(case/'system/fvSchemes', f'''ddtSchemes {{ default {ddt}; }}
        gradSchemes {{ default Gauss linear;{limited_grad} }}
        divSchemes {{ default none; div(phi,U) bounded Gauss linearUpwind grad(U);
            div(phi,k) bounded Gauss {turbulent}; div(phi,omega) bounded Gauss {turbulent};
            div((nuEff*dev2(T(grad(U))))) Gauss linear; {scalar_schemes} }}
        laplacianSchemes {{ default Gauss linear {normal}; }}
        interpolationSchemes {{ default linear; }} snGradSchemes {{ default {normal}; }}
        wallDist {{ method meshWave; }}''')
    foam_file(case/'system/fvSolution', '''solvers {
        p { solver GAMG; tolerance 1e-8; relTol .01; smoother GaussSeidel; }
        pcorr { solver GAMG; tolerance 1e-8; relTol 0; smoother GaussSeidel; }
        "(U|k|omega)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol .01; }
        "trazaT.*" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-9; relTol 0; }
    }
    SIMPLE { nNonOrthogonalCorrectors 2; '''+simple+''' }
    PIMPLE { nOuterCorrectors 1; nCorrectors 2; nNonOrthogonalCorrectors 2; }
    relaxationFactors { fields { p .3; } equations { '''+relax+''' } }
    ''')


def prepare_case(case, config, setting, geometry, registered):
    variant = next(v for v in geometry['variantes'] if v['id'] == setting['variante'])
    surfaces = {p['id']: p for p in variant['superficies']}
    areas = {n:p['area_m2'] for n,p in surfaces.items()}
    surface_dir = case/'constant/triSurface'
    surface_dir.mkdir(parents=True, exist_ok=True)
    # One closed multi-region ASCII STL: no accidental duplicated cap surfaces.
    import trimesh
    parts = []
    for name in surfaces:
        source = case.parents[1]/'geometria'/setting['variante']/(name+'.stl')
        mesh = trimesh.load_mesh(source, process=False)
        text = mesh.export(file_type='stl_ascii').splitlines()
        text[0], text[-1] = 'solid '+name, 'endsolid '+name
        parts.append('\n'.join(text))
    write(surface_dir/'circuito.stl', '\n'.join(parts)+'\n')
    h = config['mallas']['pasos_base_mm'][setting['malla']]/1000
    low, high = [-.003, -.003, -.003], [.403, .243, .213]
    vertices = [[low[0],low[1],low[2]], [high[0],low[1],low[2]], [high[0],high[1],low[2]], [low[0],high[1],low[2]],
                [low[0],low[1],high[2]], [high[0],low[1],high[2]], [high[0],high[1],high[2]], [low[0],high[1],high[2]]]
    counts = [math.ceil((b-a)/h) for a,b in zip(low,high)]
    actual_h = [(b-a)/n for a,b,n in zip(low,high,counts)]
    if max(actual_h)*1000/2**config['mallas']['nivel_puntas'] > 2/config['mallas']['celdas_min_diametro_punta']:
        raise ValueError('Malla insuficiente para Ø2 mm')
    foam_file(case/'system/blockMeshDict', 'convertToMeters 1;\nvertices\n(\n'+'\n'.join(vector(v) for v in vertices)+
        '\n);\nblocks (hex (0 1 2 3 4 5 6 7) '+vector(counts)+' simpleGrading (1 1 1));\nedges ();\ndefaultPatch { name exterior; type patch; }\nboundary ();\nmergePatchPairs ();')
    regions = '\n'.join(n+' { name '+n+'; }' for n in surfaces)
    levels = []
    for n in surfaces:
        lev = config['mallas']['nivel_puntas'] if n.startswith('T') else (1 if n=='paredes' else 2)
        levels.append(n+f' {{ level ({lev} {lev}); patchInfo {{ type '+('wall' if n=='paredes' else 'patch')+'; } }')
    zones = [('enderezador', [0.013,.016,.09], [.025,.224,.2]),
             ('rejilla', [.374,.056,.089], [.38,.184,.201])]
    zones += [(n['ramal']+'_refino', [v/1000-.003 for v in n['punta_cad_mm']],
               [v/1000+.003 for v in n['punta_cad_mm']]) for n in registered['boquillas']]
    boxes = '\n'.join(n+' { type searchableBox; min '+vector(a)+'; max '+vector(b)+'; }' for n,a,b in zones)
    refinements = '\n'.join(n+' { mode inside; level '+str(config['mallas']['nivel_puntas'] if n.startswith('T') else config['mallas']['nivel_enderezador_rejilla'])+'; }' for n,_,_ in zones)
    foam_file(case/'system/snappyHexMeshDict', f'''castellatedMesh true; snap true; addLayers {'true' if config['mallas']['capas_pared'] else 'false'};
        geometry {{ circuito {{ type triSurfaceMesh; file "circuito.stl"; scale .001; name circuito; regions {{ {regions} }} }} {boxes} }}
        castellatedMeshControls {{ maxLocalCells {config['mallas']['max_celdas']}; maxGlobalCells {config['mallas']['max_celdas']};
            minRefinementCells 0; maxLoadUnbalance .1; nCellsBetweenLevels 3;
            features (); refinementSurfaces {{ circuito {{ level (1 1); regions {{ {' '.join(levels)} }} }} }}
            resolveFeatureAngle 30; refinementRegions {{ {refinements} }};
            insidePoint (.1801 .1201 .1851); allowFreeStandingZoneFaces true;
        }}
        snapControls {{ nSmoothPatch 3; tolerance 1; nSolveIter 50; nRelaxIter 5;
            nFeatureSnapIter 10; implicitFeatureSnap true; explicitFeatureSnap false; multiRegionFeatureSnap true; }}
        addLayersControls {{ relativeSizes true; layers {{ paredes {{ nSurfaceLayers {config['mallas']['capas_pared']}; }} }}
            expansionRatio 1.2; finalLayerThickness .3; minThickness .05; nGrow 0; featureAngle 60;
            nRelaxIter 5; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10;
            maxFaceThicknessRatio .5; maxThicknessToMedialRatio .3; minMedialAxisAngle 90;
            nBufferCellsNoExtrude 0; nLayerIter 50; }}
        meshQualityControls {{ maxNonOrtho 65; maxBoundarySkewness 4; maxInternalSkewness 4;
            maxConcave 80; minVol 1e-18; minTetQuality 1e-12; minArea -1; minTwist .02;
            minDeterminant .002; minFaceWeight .05; minVolRatio .01; minTriangleTwist -1;
            nSmoothScale 4; errorReduction .75; }}
        mergeTolerance 1e-7;''')
    foam_file(case/'system/decomposeParDict', 'numberOfSubdomains '+str(config['entorno']['cpu'])+';\nmethod scotch;')
    # Foundation 14 zoneGenerator and fvConstraint syntax, independent of OpenCFD.
    foam_file(case/'system/fvConstraints', f'''fanIdeal {{ type meanVelocityForce;
        cellZone {{ type cylinder; point1 (.32 .12 .035); point2 (.32 .12 .05); radius .056; }}
        U U; Ubar (0 0 {-setting['caudal_fan_m3_s']/(math.pi*.056**2)}); relaxation .2; }}''')
    (case/'constant/fvConstraints').unlink(missing_ok=True)
    transport_properties(case, config)
    foam_file(case/'constant/momentumTransport', 'simulationType laminar;\nlaminar { model Stokes; }' if setting['modelo']=='laminar' else
        'simulationType RAS;\nRAS { model kOmegaSST; turbulence on; viscosityModel Newtonian; }')
    write_fields(case, config, setting, {n:n for n in surfaces}, areas)
    numerics(case, config, {n:n for n in surfaces})
    write(case/'caso.foam', '')
    write(case/'caso.json', json.dumps(dict(setting=setting, areas_m2=areas, paso_base_real_mm=[v*1000 for v in actual_h],
        refinamiento_minimo_punta_mm=max(actual_h)*1000/2**config['mallas']['nivel_puntas'],
        refinamiento_minimo_enderezador_mm=max(actual_h)*1000/2**config['mallas']['nivel_enderezador_rejilla'],
        variante_geometria=variant['sha256']), ensure_ascii=False, indent=2)+'\n')
    inputs = [case/'caso.json']
    for folder in ('0','system','constant/triSurface'):
        inputs += [p for p in (case/folder).rglob('*') if p.is_file()]
    inputs += [case/'constant/physicalProperties',case/'constant/momentumTransport']
    write(case/'entrada-generada-huellas.json',json.dumps({str(p.relative_to(case)):hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(set(inputs))},indent=2)+'\n')


def runtime(config, output):
    multipass = shutil.which('multipass')
    if not multipass:
        raise RuntimeError('Falta Multipass; instalar con cad/instalar_cfd_a12.py')
    name = config['entorno']['maquina']
    info = subprocess.run([multipass,'info',name,'--format','json'],capture_output=True,text=True,check=True)
    machine = json.loads(info.stdout)['info'][name]
    if machine.get('state') != 'Running':
        raise RuntimeError('La máquina CFD debe estar en ejecución: '+name)
    disk = sum(int(d['total']) for d in machine.get('disks',{}).values())
    if (int(machine.get('cpu_count',0))!=config['entorno']['cpu']
            or int(machine.get('memory',{}).get('total',0))<config['entorno']['memoria_gb']*10**9
            or disk<config['entorno']['disco_gb']*10**9
            or not machine.get('release','').startswith('Ubuntu 24.04')):
        raise RuntimeError('La máquina dedicada no cumple CPU/memoria/disco/Ubuntu aprobados')
    # Native VM files avoid macOS Documents privacy restrictions on the
    # Multipass daemon and the severe random-I/O overhead of SSHFS.
    mount = '/home/ubuntu/gtwind-a12-native/'+hashlib.sha256(str(output.resolve()).encode()).hexdigest()[:16]
    subprocess.run([multipass,'exec',name,'--','mkdir','-p',mount],check=True)
    command = [multipass,'exec',name,'--','bash','-c',
               'source /opt/openfoam14/etc/bashrc; foamVersion; dpkg-query -W openfoam14; uname -m']
    version = subprocess.run(command,capture_output=True,text=True,check=True).stdout
    if '14' not in version or 'aarch64' not in version:
        raise RuntimeError('Versión o arquitectura CFD incompatible: '+version)
    report = dict(resultado='disponible', maquina=name, versiones=version.strip().splitlines(),
                  multipass=subprocess.run([multipass,'version'],capture_output=True,text=True,check=True).stdout.strip(),
                  cpu=machine.get('cpu_count'), memoria_gb=config['entorno']['memoria_gb'],
                  disco_gb=config['entorno']['disco_gb'], ubuntu=machine.get('release'),
                  memoria_real_bytes=int(machine['memory']['total']), disco_real_bytes=disk,
                  intercambio='archivos temporales transferidos; cálculo en disco nativo Ubuntu', ruta_calculo=mount)
    write(output/'entorno-cfd.json', json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    return multipass, name, mount


def execute(engine, relative_case, command, logfile, timeout=7200):
    multipass, name, mount = engine
    # $1 is a path argument, $2 a fixed program name. No interpolated shell source.
    script = 'set -e; source /opt/openfoam14/etc/bashrc; set -u; cd "$1"; shift; echo "$$" > .gtwind-cfd.pid; exec "$@"'
    args = [multipass,'exec',name,'--','setsid','bash','-c',script,'gtwind-cfd',mount+'/'+relative_case,*command]
    logfile.parent.mkdir(parents=True,exist_ok=True)
    with logfile.open('w') as log:
        process = subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT)
        try:
            result = process.wait(timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            stop = 'set -eu; read -r pid < "$1/.gtwind-cfd.pid"; if [ "$(readlink /proc/$pid/cwd)" = "$1" ]; then kill -TERM -- "-$pid"; fi'
            subprocess.run([multipass,'exec',name,'--','bash','-c',stop,'gtwind-stop',mount+'/'+relative_case],
                           capture_output=True,timeout=15)
            process.terminate()
            process.wait(timeout=15)
            raise RuntimeError('Tiempo de cálculo agotado: '+str(logfile))
    if result:
        tail = '\n'.join(logfile.read_text(errors='replace').splitlines()[-35:])
        raise RuntimeError('OpenFOAM devolvió fallo: '+' '.join(command)+'\n'+tail)


def push_case(engine, relative, case):
    multipass,name,base=engine
    with tempfile.TemporaryDirectory(prefix='gtwind-a12-transfer-') as temp:
        archive=Path(temp)/'case.tar.gz'
        with tarfile.open(archive,'w:gz') as tar:
            for folder in ('0','constant','system'):
                tar.add(case/folder,arcname=folder)
        remote='/tmp/gtwind-a12-'+hashlib.sha256(relative.encode()).hexdigest()[:16]+'.tar.gz'
        subprocess.run([multipass,'transfer',str(archive),name+':'+remote],check=True)
        subprocess.run([multipass,'exec',name,'--','mkdir','-p',base+'/'+relative],check=True)
        subprocess.run([multipass,'exec',name,'--','tar','-xzf',remote,'-C',base+'/'+relative],check=True)
        subprocess.run([multipass,'exec',name,'--','rm',remote],check=True)


def pull_case(engine,relative,case):
    multipass,name,base=engine
    remote='/tmp/gtwind-a12-'+hashlib.sha256(relative.encode()).hexdigest()[:16]+'.tar.gz'
    subprocess.run([multipass,'exec',name,'--','tar','--exclude=processor*','--exclude=constant/triSurface',
                    '-czf',remote,'-C',base+'/'+relative,'.'],check=True)
    with tempfile.TemporaryDirectory(prefix='gtwind-a12-transfer-') as temp:
        archive=Path(temp)/'case.tar.gz'
        subprocess.run([multipass,'transfer',name+':'+remote,str(archive)],check=True)
        with tarfile.open(archive) as tar:
            remote_times = {Path(m.name).parts[0] for m in tar.getmembers()
                if Path(m.name).parts and re.fullmatch(r'\d+(?:\.\d+)?',Path(m.name).parts[0])}
            # Previous delivered fields are already preserved in the historical
            # package. Remove stale local computed times that Ubuntu purged,
            # so every retained field belongs to the current mesh and solve.
            for folder in case.iterdir():
                if (folder.is_dir() and re.fullmatch(r'\d+(?:\.\d+)?',folder.name)
                        and float(folder.name)>0 and folder.name not in remote_times):
                    shutil.rmtree(folder)
            tar.extractall(case,filter='data')
    subprocess.run([multipass,'exec',name,'--','rm',remote],check=True)


def patch_names(case):
    text = (case/'constant/polyMesh/boundary').read_text()
    patches = {}
    for name in ('entrada','salida','paredes','T1','T2','T3','T4','T5'):
        found = re.findall(r'\b((?:circuito_)?'+name+r')\s*\{[^{}]*?nFaces\s+(\d+)\s*;',text,re.S)
        if len(found)!=1 or int(found[0][1])<1:
            raise ValueError('Puerto ausente o ambiguo en malla: '+name)
        patches[name] = found[0][0]
    return patches


def flux_history(case, name):
    files = sorted((case/'postProcessing'/('flux_'+name)).glob('*/surfaceFieldValue.dat'))
    rows = {}
    for file in files:
        for line in file.read_text().splitlines():
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            values = [float(v) for v in line.split()]
            if len(values)!=2 or not all(math.isfinite(v) for v in values):
                raise ValueError('Serie de caudal inválida')
            rows[values[0]] = values[1]
    if not rows:
        raise ValueError('Falta serie calculada de caudal: '+name)
    return sorted(rows.items())


def acceptance(case, config, setting):
    fluxes = {n:flux_history(case,n) for n in ('entrada','salida','T1','T2','T3','T4','T5')}
    times = set(t for t,_ in fluxes['entrada'])
    if any(set(t for t,_ in rows)!=times for rows in fluxes.values()):
        raise ValueError('Series de caudal no sincronizadas')
    latest = max(times)
    window = config['criterios']['ventana_estabilizacion']
    if latest < window or len([t for t in times if t>=latest-window])<20:
        raise ValueError('Falta ventana de estabilización calculada')
    q = {n:dict(rows)[latest] for n,rows in fluxes.items()}
    balance = abs(sum(q.values()))/setting['caudal_fan_m3_s']
    source_errors = [abs(-q['T'+str(i+1)]/target-1) for i,target in enumerate(setting['caudales_boquillas_m3_s'])]
    fan_error = abs(q['salida']/setting['caudal_fan_m3_s']-1)
    derivations = {n:(max(v for t,v in rows if t>=latest-window)-min(v for t,v in rows if t>=latest-window))/max(abs(q[n]),1e-20)
                  for n,rows in fluxes.items()}
    log = (case/'logs/solver.log').read_text(errors='replace')
    iterations = re.split(r'\nTime = ',log)[-window:]
    residuals = []
    for part in iterations:
        residuals += [float(v) for v in re.findall(r'Initial residual = ([0-9.eE+-]+)',part)]
    if not residuals or not all(math.isfinite(v) for v in residuals):
        raise ValueError('Residuos calculados ausentes o inválidos')
    metrics = dict(iteracion_final=latest, tiempo_fisico_s=None, caudales_frontera_m3_s=q, error_balance=balance,
                   errores_caudal_boquilla=source_errors, error_caudal_fan=fan_error,
                   deriva_caudales=derivations, residuo_max_ventana=max(residuals))
    limits = config['criterios']
    if balance>=limits['error_balance_max'] or max(source_errors+[fan_error])>=limits['error_caudal_individual_max']:
        raise ValueError('Balance o caudales fuera de criterio: '+json.dumps(metrics))
    if max(derivations.values())>=limits['deriva_integrales_max'] or max(residuals)>limits['residuo_max']:
        raise ValueError('Cálculo sin estabilizar: '+json.dumps(metrics))
    return metrics


def analytic_case(case, config):
    """Periodic square duct, exact Poiseuille series, independent of M12 geometry."""
    a, length, u = .01, .1, .02
    points = [[0,0,0],[length,0,0],[length,a,0],[0,a,0],
              [0,0,a],[length,0,a],[length,a,a],[0,a,a]]
    foam_file(case/'system/blockMeshDict', 'convertToMeters 1; vertices ('+' '.join(vector(p) for p in points)+''');
    blocks (hex (0 1 2 3 4 5 6 7) (10 32 32) simpleGrading (1 1 1)); edges ();
    boundary (
    entrada { type cyclic; neighbourPatch salida; faces ((0 4 7 3)); }
    salida { type cyclic; neighbourPatch entrada; faces ((1 2 6 5)); }
    paredes { type wall; faces ((0 1 5 4) (3 7 6 2) (0 3 2 1) (4 5 6 7)); }
    ); mergePatchPairs ();''')
    transport_properties(case, config)
    foam_file(case/'constant/momentumTransport', 'simulationType laminar; laminar { model Stokes; }')
    foam_file(case/'system/fvConstraints', 'fanIdeal { type meanVelocityForce; cellZone all; Ubar (.02 0 0); relaxation .5; }')
    for name, dim, value, cls in [('U','[0 1 -1 0 0 0 0]','(.02 0 0)','volVectorField'),
                                   ('p','[0 2 -2 0 0 0 0]','0','volScalarField')]:
        wall = 'type noSlip;' if name=='U' else 'type zeroGradient;'
        foam_file(case/'0'/name, 'dimensions '+dim+'; internalField uniform '+value+''';
        boundaryField { entrada { type cyclic; } salida { type cyclic; } paredes { '''+wall+' } }',cls)
    numerics(case,config,{'entrada':'entrada','salida':'salida','T1':'entrada','T2':'entrada','T3':'entrada','T4':'entrada','T5':'entrada'},conducto=True)
    control = (case/'system/controlDict').read_text()
    control = control[:control.index('functions {')]+'functions {};\n'
    write(case/'system/controlDict',control.replace('endTime 4000','endTime 1000'))
    solution=(case/'system/fvSolution').read_text().replace('nOuterCorrectors 1;', 'nOuterCorrectors 1; pRefCell 0; pRefValue 0;')
    write(case/'system/fvSolution',solution)
    # Rectangular duct solution: Q= a^4/(12 mu) (-dp/dx) times this convergent factor.
    factor=1-192/math.pi**5*sum(math.tanh(n*math.pi/2)/n**5 for n in range(1,10000,2))
    return dict(ancho_m=a,longitud_m=length,velocidad_media_m_s=u,
                presion_analitica_pa=12*config['fisica']['mu_pa_s']*length*u/(a*a*factor),
                clasificacion='solucion_analitica',serie_terminos=5000)


def pressure_gradient(case):
    times=sorted((p for p in case.iterdir() if p.is_dir() and re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',p.name)),key=lambda p:float(p.name))
    values=[]
    for folder in times:
        source=folder/'uniform/fanIdealProperties'
        if source.exists():
            found=re.search(r'gradient\s+([-+0-9.eE]+)\s*;',source.read_text())
            if found:
                value=float(found.group(1))
                if not math.isfinite(value): raise ValueError('Presión calculada no finita')
                values.append((float(folder.name),value))
    if not values: raise ValueError('Falta gradiente calculado de impulsión')
    return values


def solve(engine,relative,case,config,parallel=True):
    if parallel:
        execute(engine,relative,['decomposePar','-force'],case/'logs/decomposePar.log')
        execute(engine,relative,['mpirun','-np',str(config['entorno']['cpu']),'foamRun','-parallel'],case/'logs/solver.log')
        execute(engine,relative,['reconstructPar'],case/'logs/reconstructPar.log')
    else:
        execute(engine,relative,['foamRun'],case/'logs/solver.log')


def validate_analytic(case,config,reference):
    measured=pressure_gradient(case)[-1][1]*config['fisica']['rho_kg_m3']*reference['longitud_m']
    error=abs(measured/reference['presion_analitica_pa']-1)
    result=dict(reference,presion_calculada_pa=measured,error_relativo=error,
                aprobado=error<config['criterios']['error_conducto_max'])
    write(case/'verificacion-conducto.json',json.dumps(result,indent=2)+'\n')
    if not result['aprobado']: raise ValueError('Conducto analítico: error de presión >=5%')
    return result


def mesh_acceptance(case,config):
    log=(case/'logs/checkMesh.log').read_text(errors='replace')
    regions=re.search(r'Number of regions:\s+(\d+)',log)
    cells=re.search(r'^\s*cells:\s+(\d+)',log,re.M)
    result=dict(aprobado=False,regiones=int(regions.group(1)) if regions else None,
        celdas=int(cells.group(1)) if cells else None,
        incidencias=[line.strip() for line in log.splitlines() if line.lstrip().startswith('***')],
        clasificacion='comprobacion_numerica',validacion_fisica=False)
    # Only the declared -allGeometry incidences may remain, and they are recorded
    # with their counts. Every other failed check rejects the mesh.
    declared=config['mallas']['incidencias_checkmesh_declaradas']
    allowed=[line for line in result['incidencias'] if any(line.startswith('***'+name) for name in declared)]
    failed=re.search(r'Failed (\d+) mesh checks',log)
    result['incidencias_declaradas']=allowed
    result['incidencias_no_admitidas']=[line for line in result['incidencias'] if line not in allowed]
    try:
        if result['regiones']!=1:
            raise ValueError('Circuito discontinuo: número de regiones distinto de uno')
        complete=bool(re.search(r'^End\s*$',log,re.M))
        clean='Mesh OK.' in log and not failed and not result['incidencias']
        tolerated=(bool(failed) and 'Mesh OK.' not in log and not result['incidencias_no_admitidas']
                   and int(failed.group(1))==len(allowed)>0)
        if not complete or not (clean or tolerated):
            try:
                result['puertos']=patch_names(case)
                result['continuidad_y_puertos']=True
            except (ValueError,OSError) as error:
                result['error_puertos']=str(error)
            raise ValueError('Malla CFD no aprobada por checkMesh: '+('; '.join(result['incidencias_no_admitidas'] or result['incidencias']) or str(case)))
        names=patch_names(case); result['puertos']=names
        result['continuidad_y_puertos']=True
        result['aprobado']=True
        return result
    finally:
        write(case/'verificacion-malla.json',json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    # All intended ports must survive actual meshing; topology and geometry are
    # checked on the discretisation, not inferred from closed boundary shells.


def passive_case(case,destination,config,setting,patches):
    gradients=pressure_gradient(case)
    last=str(int(gradients[-1][0]))
    source=case/last
    if not source.exists(): raise ValueError('Tiempo estacionario no guardado')
    destination.mkdir(parents=True,exist_ok=True)
    shutil.copytree(case/'constant',destination/'constant',dirs_exist_ok=True)
    shutil.copytree(case/'system',destination/'system',dirs_exist_ok=True)
    shutil.copytree(source,destination/'0',dirs_exist_ok=True)
    for i,field in enumerate(config['fisica']['trazador']['campos']):
        data=[]
        for name,actual in patches.items():
            if name=='paredes': bc='type zeroGradient;'
            elif name=='salida': bc='type inletOutlet; inletValue uniform 0; value uniform 0;'
            else: bc='type fixedValue; value uniform '+str(1 if name=='T'+str(i+1) else 0)+';'
            data.append(actual+' { '+bc+' }')
        foam_file(destination/'0'/field,'dimensions [0 0 0 0 0 0 0]; internalField uniform 0; boundaryField { '+ '\n'.join(data)+' }','volScalarField')
    numerics(destination,config,patches,transient=True)
    solution=(destination/'system/fvSolution').read_text().replace('nOuterCorrectors 1;', 'nOuterCorrectors 1; flow false;')
    write(destination/'system/fvSolution',solution)
    if not (destination/'0/phi').is_file():
        raise ValueError('El transporte pasivo necesita el flujo phi estacionario guardado')
    # First-order upwind preserves bounds; its numerical spreading is measured
    # by the required mesh contrast, never interpreted as droplet diffusion.
    schemes=(destination/'system/fvSchemes').read_text()
    for field in config['fisica']['trazador']['campos']:
        schemes=schemes.replace('div(phi,'+field+') Gauss limitedLinear 1;', 'div(phi,'+field+') Gauss upwind;')
    write(destination/'system/fvSchemes',schemes)
    write(destination/'caso.foam','')


MESH_INPUTS=('system/blockMeshDict','system/snappyHexMeshDict','constant/triSurface/circuito.stl')


def mesh_stamp(case,engine):
    def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
    files={str(p.relative_to(case)):digest(p) for p in (case/'constant/polyMesh').rglob('*') if p.is_file()}
    if not files: raise ValueError('No se puede guardar una malla ausente')
    return dict(entradas={name:digest(case/name) for name in MESH_INPUTS},archivos=files,
                motor=engine[1],resultado_no_inferido=True,
                nota='Reutiliza solo la malla con entradas y archivos idénticos; checkMesh se ejecuta siempre de nuevo.')


def cached_mesh(case,engine):
    stamp=case/'malla-huellas.json'
    if not stamp.exists(): return False
    try:
        return json.loads(stamp.read_text())==mesh_stamp(case,engine)
    except (ValueError,OSError): return False


def save_mesh_stamp(case,engine):
    write(case/'malla-huellas.json',json.dumps(mesh_stamp(case,engine),indent=2)+'\n')


def solve_imposed_flow(engine,relative,case,config,setting):
    """Inverse ideal pumping: adjust mean speed to the actual computed exit flux."""
    attempts=[]
    for attempt in range(1,4):
        solve(engine,relative,case,config)
        pull_case(engine,relative,case)
        q=flux_history(case,'salida')[-1][1]
        desired=setting['caudal_fan_m3_s']
        if not math.isfinite(q) or q<=0: raise ValueError('Caudal calculado de descarga no positivo')
        error=abs(q/desired-1)
        attempts.append(dict(intento=attempt,caudal_calculado_m3_s=q,objetivo_m3_s=desired,error_relativo=error))
        write(case/'control-caudal-ideal.json',json.dumps(dict(clasificacion='resultado_calculado',
            curva_ventilador_real=None,intentos=attempts),indent=2)+'\n')
        if error<config['criterios']['error_caudal_individual_max']*.5: return
        if attempt==3: raise ValueError('Impulsión ideal no alcanza el caudal impuesto en tres reajustes')
        ratio=desired/q
        if not .5<ratio<2: raise ValueError('Respuesta de impulsión incompatible con el caudal nominal')
        source=case/'system/fvConstraints';text=source.read_text()
        match=re.search(r'\bUbar\s*\(\s*0\s+0\s+([-+0-9.eE]+)\s*\)\s*;',text)
        if not match: raise ValueError('Impulsión ideal debe conservar dirección -Z')
        current=float(match.group(1));value=current*ratio
        if not math.isfinite(value) or value>=0: raise ValueError('Velocidad de impulsión ideal inválida')
        write(source,text[:match.start()]+'Ubar (0 0 '+format(value,'.16g')+');'+text[match.end():])
        shutil.copy2(case/'logs/solver.log',case/'logs'/('solver-reajuste-'+str(attempt)+'.log'))
        push_case(engine,relative,case)
