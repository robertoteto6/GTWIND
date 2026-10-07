"""Verify ZIP hashes, erase generated output, reconstruct and compare contracts."""
import hashlib, json, os, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
import numpy as np
import trimesh
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'cad'))
from preparar_electronica_c3 import parse,child
E='outputs/c3-electronica-20261006';M='outputs/c3-electromontaje-20261006'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def copper(path):
    board=parse(path.read_text());result=[]
    for p in board:
        if not isinstance(p,list) or p[0] not in ('segment','via'):continue
        fields=['start','end','width','layer','net'] if p[0]=='segment' else ['at','size','drill','layers','net']
        result.append((str(p[0]),tuple(tuple(map(str,child(p,k)[1:])) for k in fields)))
    return sorted(result)

def scene_parts(path):
    scene=trimesh.load(path,force='scene');result={}
    for name in scene.graph.nodes_geometry:
        tf,g=scene.graph[name];mesh=scene.geometry[g].copy();mesh.apply_transform(tf)
        result[name]=(mesh.bounds,mesh.volume)
    return result

def main():
    original_cat=json.loads((ROOT/M/'catalogo.json').read_text())
    baseline={p['archivo']:sha(ROOT/M/'3d'/p['archivo']) for p in original_cat['piezas']}
    original_scene=scene_parts(ROOT/M/'3d/vitrina-ensamblada.glb')
    original_copper=copper(ROOT/'electronica/c3-e1/gtwind-c3-e1.kicad_pcb')
    exact=['electronica/c3-e1/pads-redes.json',E+'/conexiones-placa.csv',E+'/conexiones-sistema.csv',E+'/bom-placa.csv',M+'/recorridos.csv',M+'/piezas.csv',M+'/fijaciones.csv','data/c3-electromontaje.json']
    original={p:(ROOT/p).read_bytes() for p in exact}
    log=[]
    with tempfile.TemporaryDirectory(prefix='gtwind-c3-e1-reproduction-') as td:
        work=Path(td)
        with zipfile.ZipFile(ROOT/E/'gtwind-c3-e1-m11.zip') as z:
            assert z.testzip() is None
            manifest=json.loads(z.read(E+'/manifest-c3-e1.json'))
            for entry in manifest['archivos']:
                assert hashlib.sha256(z.read(entry['ruta'])).hexdigest()==entry['sha256'],entry['ruta']
            z.extractall(work)
        # All candidate geometry, PCB, reports and binaries must be generated.
        for path in (E,M,'electronica/c3-e1'):
            shutil.rmtree(work/path)
        for name in ('c3-electronica.json','c3-electromontaje.json'):
            (work/'data'/name).unlink()
        process=subprocess.Popen([sys.executable,str(work/'cad/reproducir_c3_e1.py')],cwd=work,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        for line in process.stdout:
            log.append(line);print(line,end='',flush=True)
        code=process.wait()
        (ROOT/E/'reproduccion-temporal.txt').write_text(''.join(log))
        assert code==0,'Reconstruction failed; see reproduccion-temporal.txt'
        for p,value in original.items():assert (work/p).read_bytes()==value,p
        for name,digest in baseline.items():assert sha(work/M/'3d'/name)==digest,name
        candidate=copper(work/'electronica/c3-e1/gtwind-c3-e1.kicad_pcb')
        assert candidate==original_copper,'Copper geometry changed'
        rebuilt=scene_parts(work/M/'3d/vitrina-ensamblada.glb')
        assert set(rebuilt)==set(original_scene)
        for name,(bounds,volume) in original_scene.items():
            assert np.allclose(bounds,rebuilt[name][0],atol=2e-7),name
            assert np.isclose(volume,rebuilt[name][1],atol=1e-9,rtol=1e-6),name
        sources=json.loads((work/'data/c3-electronica.json').read_text())['fuentes_inmutables']
        for p in sources:assert sha(work/p['ruta'])==p['sha256'],p['ruta']
        compile_report=json.loads((work/E/'compilaciones.json').read_text())
        assert all(p['compilacion_superada'] and '#define CONFIG_SPIRAM_MODE_OCT 1' in p['opciones_sdk_efectivas'] for p in compile_report['perfiles'].values())
        history=json.loads((work/E/'reconstruccion-pasos.json').read_text())
    report=dict(revision='C3-E1/M11',reconstruccion_desde_zip=True,salidas_eda_geometria_binarios_borradas=True,configuraciones_candidatas_borradas=True,archivos_contrato_identicos=len(exact),STL_montaje_identicos=len(baseline),geometrias_GLB_comparadas=len(original_scene),cobre_identico_sin_comparar_uuid=True,pasos=history,ERC_DRC_nativos_repetidos=True,ambos_perfiles_recompilados=True,visor_sin_red_repetido=True,fuentes_antecedentes_intactas=True,criterio='STL y contratos idénticos; GLB por nodos/cotas/volumen y PCB por cobre. No exige UUID, PDF, rutas de símbolos ELF o sellos de tiempo idénticos.',fabricacion_liberada=False)
    (ROOT/E/'verificacion-reproduccion.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
