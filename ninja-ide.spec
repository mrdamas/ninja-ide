# -*- mode: python ; coding: utf-8 -*-
# Especificacion PyInstaller de Ninja-IDE (ADR-007: v0.1-alpha para
# Windows, macOS y Linux). Genera la app con sus datos junto al
# ejecutable (resources.PRJ_PATH funciona en modo frozen con ese layout).
import sys
from PyInstaller.utils.hooks import collect_all, collect_data_files

jedi_datas, jedi_binaries, jedi_hidden = collect_all('jedi')

# Todos los datos del paquete (qml, themes, syntaxes, styles, fonts,
# images...) preservando su ruta interna: resources.PRJ_PATH los espera
# dentro de ninja_ide/ en el bundle.
datas = collect_data_files('ninja_ide')
datas += jedi_datas

binaries = jedi_binaries

hiddenimports = jedi_hidden + [
    'PyQt6.QtSvg',
    'PyQt6.QtQml',
    'PyQt6.QtQuick',
    'PyQt6.QtQuickWidgets',
    'PyQt6.QtNetwork',
    'pyflakes',
    'pycodestyle',
]

a = Analysis(
    ['ninja-ide.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ninja-ide',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon='icon.png',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='ninja-ide',
    contents_directory='.',
)
