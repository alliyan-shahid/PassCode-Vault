"""Reproducible Windows build; run with the interpreter holding app dependencies."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
if __name__ == '__main__':
    environment = os.environ.copy()
    tools = ROOT / '.build-tools'
    if tools.is_dir():
        environment['PYTHONPATH'] = str(tools) + os.pathsep + environment.get('PYTHONPATH', '')
    subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean',
                    str(ROOT/'PasscodeVault.spec')], cwd=ROOT, env=environment, check=True)
