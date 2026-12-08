# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

resource_datas = [
    (str(path), 'resources')
    for path in Path('resources').iterdir()
    if path.is_file() and path.name.lower() != 'thumbs.db'
]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[('icon.png', '.'), ('111.png', '.'), ('config.default.json', '.'), *resource_datas, ('dist/快捷卡片更新助手.exe', '.')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='快捷卡片启动器1.77',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['icon.png'],
)



