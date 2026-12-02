# -*- mode: python ; coding: utf-8 -*-
import os

# 版本资源由 tools/gen_version_file.py 生成；缺失时置 None（不写文件属性），不阻断打包
_version_file = os.path.join(SPECPATH, 'build', 'version_info.txt')

a = Analysis(
    ['gui.py'],
    pathex=[],
    binaries=[],
    datas=[('icons\\app_icon.ico', 'icons')],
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
    [],
    exclude_binaries=True,
    name='psutil-gui',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['icons\\app_icon.ico'],
    version=_version_file if os.path.exists(_version_file) else None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='psutil-gui',
)
