"""Kiểm tra cơ bản phần Windows của lớp nền tảng (nen.py + nen_win.py).
Basic smoke test for the Windows platform layer.

  Trên Windows (CI windows-latest):  python -X utf8 tests/smoke_windows.py
  Trên Linux (giả lập Win32, chỉ để bắt lỗi import/cú pháp):  python3 tests/smoke_windows.py --fake
"""
import os, sys, tempfile
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "nso_pet")
sys.path.insert(0, ROOT)
FAKE = "--fake" in sys.argv

if FAKE:                                   # giả Win32: mọi hàm DLL trả 0, đủ để import và chạy nhánh dự phòng
    import ctypes, asyncio  # noqa: F401  (nạp asyncio trước khi giả sys.platform)
    class _Fn:
        restype = argtypes = None
        def __call__(self, *a): return 0
    class _Dll:
        def __init__(self, *a, **k): self._f = {}
        def __getattr__(self, n): return self._f.setdefault(n, _Fn())
    ctypes.WinDLL = _Dll
    ctypes.windll = _Dll()
    ctypes.WINFUNCTYPE = ctypes.CFUNCTYPE
    sys.platform = "win32"
    os.environ.setdefault("LOCALAPPDATA", tempfile.mkdtemp()); os.environ.setdefault("APPDATA", tempfile.mkdtemp())
    os.environ["NSO_PET_NO_REEXEC"] = "1"

import nen
assert nen.WIN, "nen.WIN phải là True trên Windows"
W = nen.W()
ok = True
def check(name, fn, typ=None):
    global ok
    try:
        v = fn()
        if typ and not isinstance(v, typ): raise TypeError(f"{type(v).__name__} ≠ {typ}")
        print(f"  ✓ {name}: {str(v)[:70]!s}")
    except Exception as e:
        ok = False; print(f"  ✗ {name}: {type(e).__name__}: {e}")

print("đường dẫn:", nen.CONF, nen.DATA, nen.CACHE, sep="\n  ")
if not FAKE: check("single_instance", lambda: nen.single_instance("smoke.lock"), bool)
check("idle_seconds", W.idle_seconds, (int, float))
check("cpu_load", W.cpu_load, float)
check("cpu_high", nen.cpu_high, bool)
check("window_titles", W.window_titles, str)
check("active_window", W.active_window, tuple)
check("win_rect(0)", lambda: W.win_rect(0))
check("mem_info", W.mem_info)
check("uptime", W.uptime, float)
check("signal_add", lambda: nen.signal_add("SIGUSR1", lambda: None), bool)
check("notify", lambda: nen.notify("Bé KAngel", "smoke", "xin chào ♡"))
check("media_rows", W.media_rows, list)
check("music_on", W.music_on, bool)
check("media_position", lambda: W.media_position("x"), str)
wav = os.path.join(tempfile.mkdtemp(), "beep.wav")
import wave, struct
with wave.open(wav, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(struct.pack("<800h", *([0] * 800)))
def snd():
    s = nen.play(wav); s and s.terminate(); return s is not None or FAKE
check("play_wav", snd)
if not FAKE:                               # cần các gói đã cài trong bản Windows
    for mod in ("gi", "cairo", "winrt.windows.media.control", "winrt.windows.ui.notifications", "psutil"):
        check("import " + mod, lambda m=mod: __import__(m) and "ok")
print("OK" if ok else "CÓ LỖI"); sys.stdout.flush()
os._exit(0 if ok else 1)          # luồng nền (nhạc, toast) là daemon: thoát luôn
