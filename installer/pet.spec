# -*- mode: python ; coding: utf-8 -*-
# PyInstaller (onedir) cho bé: nso-desktop-pet.exe + _internal\ (GTK3 từ gvsbuild, pycairo, PyGObject, winrt).
# Chạy:  pyinstaller --noconfirm installer/pet.spec     (xem .github/workflows/windows.yml)
# KHÔNG đóng gói tài nguyên game: chỉ có code Python của bé.
import os
from PyInstaller.utils.hooks import collect_submodules

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
SRC = os.path.join(ROOT, "nso_pet")

a = Analysis(
    [os.path.join(SRC, "kangel-pet.py")],
    pathex=[SRC],
    hiddenimports=["nen", "nen_win", "loithoai", "be_them", "be_canh", "psutil", "mutagen"] + collect_submodules("winrt"),
    excludes=["PySide6", "shiboken6", "UnityPy", "tkinter", "PIL"],
    hooksconfig={"gi": {"module-versions": {"Gtk": "3.0", "Gdk": "3.0"},
                        "icons": ["Adwaita", "hicolor"], "themes": ["Adwaita"],
                        "languages": ["vi", "en_GB"]}},
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts,
    [("X utf8", None, "OPTION")],            # UTF-8 mode: open()/json đọc ghi tiếng Việt đúng
    exclude_binaries=True,
    name="nso-desktop-pet",
    console=False,
    contents_directory="_internal",
)
coll = COLLECT(exe, a.binaries, a.datas, name="nso-desktop-pet")
