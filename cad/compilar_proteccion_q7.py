"""Compile the unchanged Q5 firmware for both Q7 profiles; never uploads or enumerates boards."""
import os,json,hashlib,subprocess,tempfile,shutil,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'outputs/proteccion-potencia-q7-20261012'

def main():
 cfg=json.loads((ROOT/'data/c3-electronica-q7-resuelta.json').read_text());cli=os.environ.get('GTWIND_ARDUINO_CLI','arduino-cli');profiles={}
 version=subprocess.check_output([cli,'version'],text=True).strip()
 cores=json.loads(subprocess.check_output([cli,'core','list','--format','json'],text=True));core=next(p for p in cores['platforms'] if p['id']=='esp32:esp32')
 for name,p in cfg['perfiles'].items():
  with tempfile.TemporaryDirectory(prefix='gtwind-c3-build-') as d:
   result=subprocess.run([cli,'compile','--fqbn',p['fqbn'],'--build-path',d,str(ROOT/'firmware/gtwind_c3_q5')],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
   (OUT/('compilacion-'+name+'.txt')).write_text(result.stdout);assert result.returncode==0,result.stdout
   target=OUT/'firmware'/name;target.mkdir(parents=True,exist_ok=True);artifacts=[]
   for src in sorted(Path(d).iterdir()):
    if src.suffix in ('.bin','.elf','.map'):
     shutil.copyfile(src,target/src.name);artifacts.append(dict(archivo=str((target/src.name).relative_to(ROOT)),sha256=hashlib.sha256(src.read_bytes()).hexdigest()))
   commands=json.loads((Path(d)/'compile_commands.json').read_text());args=commands[0]['arguments']
   headers=[Path(a[2:])/'sdkconfig.h' for a in args if a.startswith('-I') and 'qio_opi/include' in a]
   assert headers and headers[0].is_file(),'Missing effective OPI SDK header'
   sdk=headers[0].read_text();assert '#define CONFIG_SPIRAM_MODE_OCT 1' in sdk
   mem=[l for l in sdk.splitlines() if l.startswith(('#define CONFIG_SPIRAM_MODE_','#define CONFIG_IDF_INIT_VERSION','#define CONFIG_IDF_TARGET_'))]
   profiles[name]=dict(fqbn=p['fqbn'],flash_mb=p['flash_mb'],psram_mb=p['psram_mb'],opciones_sdk_efectivas=mem,sdk_seleccionado='esp32s3-libs/'+core['installed_version']+'/qio_opi/include/sdkconfig.h',sdk_sha256=hashlib.sha256(headers[0].read_bytes()).hexdigest(),resultado=result.stdout.strip(),artefactos=artifacts,compilacion_superada=True)
 sources=[dict(ruta=str(p.relative_to(ROOT)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted((ROOT/'firmware/gtwind_c3_q5').iterdir()) if p.suffix in ('.h','.ino')]
 assert cfg['pines']['latido_wdi']['gpio']==4 and 'WDI=4' in (ROOT/'firmware/gtwind_c3_q5/perfil.h').read_text() and 'HABILITAR_WDI=false' in (ROOT/'firmware/gtwind_c3_q5/ajustes_q5.h').read_text()
 report=dict(revision='C3-Q7',firmware='C3-Q5 sin modificar',arduino_cli=version,core_esp32=core['installed_version'],perfiles=profiles,fuentes=sources,programa_cargado=False,niebla=False,wifi=False,bluetooth=False,wdi_habilitado=False,banco_seco_habilitado=False,circuito_q7='esquema y placa candidatos; sin hardware',alcance='Compilación sin conexión física a placas; no valida controlador real, memoria montada ni watchdog físico')
 (OUT/'compilaciones.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(dict(core=report['core_esp32'],perfiles=list(profiles),cargado=False)))
if __name__=='__main__':main()
