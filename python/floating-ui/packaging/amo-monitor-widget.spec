# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller one-file build for the native AMO Monitor widget + gallery.

Build from python/floating-ui/:
    pyinstaller --noconfirm --clean packaging/amo-monitor-widget.spec
Output: dist/amo-monitor-widget (single self-contained executable).
"""

from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent      # python/floating-ui
PY_ROOT = ROOT.parent                       # python/ (contains amo_monitor SDK)
ICON = ROOT / "assets" / "icon.png"

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT), str(PY_ROOT)],
    binaries=[],
    datas=[],
    hiddenimports=["amo_monitor"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "PySide6.QtQml",
        "PySide6.QtQuick",
        "PySide6.QtQuickWidgets",
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtWebChannel",
        "PySide6.QtMultimedia",
        "PySide6.QtSql",
        "PySide6.QtTest",
        "PySide6.QtDesigner",
        "PySide6.QtPdf",
        "PySide6.QtPdfWidgets",
    ],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="amo-monitor-widget",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ICON) if ICON.exists() else None,
)
