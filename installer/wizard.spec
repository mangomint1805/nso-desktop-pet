# -*- mode: python ; coding: utf-8 -*-
# PyInstaller (onedir) cho wizard lấy tài nguyên: nso-desktop-pet-setup.exe + _setup\ (PySide6, UnityPy, Pillow).
# Đóng gói riêng (Python khác với bé) rồi chép chung thư mục; hai thư mục nội bộ khác tên nên hông đè nhau.
import os
from PyInstaller.utils.hooks import collect_all

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
SRC = os.path.join(ROOT, "nso_pet")

datas, binaries, hidden = [], [], ["nen", "tainguyen"]
for pkg in ("UnityPy", "fmod_toolkit", "pyfmodex", "archspec", "texture2ddecoder", "etcpak", "astc_encoder"):
    try:
        d, b, h = collect_all(pkg); datas += d; binaries += b; hidden += h
    except Exception as e:
        print("bỏ qua", pkg, e)

a = Analysis(
    [os.path.join(SRC, "wizard.py")],
    pathex=[SRC],
    datas=datas, binaries=binaries, hiddenimports=hidden,
    excludes=["gi", "cairo", "tkinter", "nen_win"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts,
    [("X utf8", None, "OPTION")],
    exclude_binaries=True,
    name="nso-desktop-pet-setup",
    console=False,
    contents_directory="_setup",
)
coll = COLLECT(exe, a.binaries, a.datas, name="nso-desktop-pet-setup")
