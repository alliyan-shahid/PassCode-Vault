# Build using: python build_exe.py
from pathlib import Path
from PyInstaller.utils.hooks import collect_all

root = Path(SPECPATH)
datas, binaries, hiddenimports = collect_all('customtkinter')
datas += [(str(root / 'assets' / 'passcode-vault.ico'), 'assets'),
          (str(root / 'assets' / 'vault-artwork.png'), 'assets')]
a = Analysis(
    [str(root / 'main.py')], pathex=[str(root)], binaries=binaries,
    datas=datas, hiddenimports=hiddenimports,
    hookspath=[], hooksconfig={}, runtime_hooks=[],
    excludes=['unittest', 'pydoc', 'pytest', 'IPython'], noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True,
    name='PasscodeVault', debug=False, bootloader_ignore_signals=False,
    strip=False, upx=False, console=False,
    disable_windowed_traceback=True,
    icon=str(root / 'assets' / 'passcode-vault.ico'),
)
collection = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False,
                     name='PasscodeVault')
