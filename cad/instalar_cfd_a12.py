"""Idempotent dedicated runtime setup; preserves the CAD environment."""
import json
import shutil
import subprocess
from pathlib import Path


def install(root=None):
    root = Path(root or Path(__file__).resolve().parents[1])
    c = json.loads((root/'data/circuito-aire-a12.json').read_text())['entorno']
    executable = shutil.which('multipass')
    if executable is None:
        raise RuntimeError('Instalar Multipass con el instalador oficial para macOS; requiere autorización local del sistema.')
    names = json.loads(subprocess.run([executable,'list','--format','json'],check=True,capture_output=True,text=True).stdout)
    vm = next((v for v in names['list'] if v['name']==c['maquina']), None)
    if vm is None:
        subprocess.run([executable,'launch',c['ubuntu'],'--name',c['maquina'],'--cpus',str(c['cpu']),
                        '--memory',str(c['memoria_gb'])+'G','--disk',str(c['disco_gb'])+'G'],check=True)
    elif vm['state'] != 'Running':
        subprocess.run([executable,'start',c['maquina']],check=True)
    script = '''set -eu
wget -qO /etc/apt/trusted.gpg.d/openfoam.asc https://dl.openfoam.org/gpg.key
printf '%s\\n' 'deb http://dl.openfoam.org/ubuntu noble main' > /etc/apt/sources.list.d/gtwind-openfoam.list
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y openfoam14
apt-mark hold openfoam14
dpkg-query -W openfoam14
'''
    subprocess.run([executable,'exec',c['maquina'],'--','sudo','bash','-c',script],check=True)


if __name__ == '__main__':
    install()
