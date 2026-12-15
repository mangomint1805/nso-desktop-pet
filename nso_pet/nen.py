"""Lớp nền tảng của bé: chỗ nào Linux với Windows khác nhau thì gom về đây.
Platform layer: everything that differs between Linux (GTK/X11) and Windows lives here.

Linux: giữ y nguyên cách cũ (đường dẫn ~/.config, paplay, notify-send, X11…).
Windows: phần riêng nằm trong nen_win.py (Win32 + WinRT qua ctypes/winrt); tính năng nào thiếu thì tắt êm.

GHI CHÚ ĐỒNG BỘ: file này và nen_win.py chỉ có trong repo nso-desktop-pet (không có ở ~/Downloads/nso-widgets).
Các chỗ kangel-pet.py / be_them.py / be_canh.py / wizard.py gọi vào đây được đánh dấu "nen." — khi sinh lại
nso_pet/ từ nso-widgets nhớ giữ các chỗ đó (xem docs/WINDOWS-PORT.md).
"""
import os, subprocess, sys, time

APP = "nso-desktop-pet"
WIN = sys.platform.startswith("win")
FROZEN = bool(getattr(sys, "frozen", False))              # chạy từ bản đóng gói PyInstaller (.exe)
HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------- đường dẫn ----------------
if WIN:
    _local = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~\\AppData\\Local")
    _roam = os.environ.get("APPDATA") or os.path.expanduser("~\\AppData\\Roaming")
    CONF = os.path.join(_roam, APP)                       # trùng tainguyen.config_dir()
    DATA = os.path.join(_local, APP)                      # trùng tainguyen.data_dir()
    CACHE = os.path.join(DATA, "cache")
    VENV_PY = os.path.join(DATA, "venv", "Scripts", "python.exe")
    VENV_SITE = os.path.join(DATA, "venv", "Lib", "site-packages")
else:
    CONF = os.path.expanduser(f"~/.config/{APP}")
    DATA = os.path.expanduser(f"~/.local/share/{APP}")
    CACHE = os.path.expanduser(f"~/.cache/{APP}")
    VENV_PY = os.path.join(DATA, "venv", "bin", "python")
    VENV_SITE = os.path.join(DATA, "venv", "lib", "python3*", "site-packages")

def venv_sites():
    import glob
    return glob.glob(VENV_SITE)

# ---------------- chuẩn bị riêng cho Windows ----------------
def ensure_utf8():
    """Windows, chạy thẳng bằng python (chưa đóng gói): chạy lại với UTF-8 mode để open()/json đọc ghi tiếng Việt đúng.
    Bản .exe đã bật sẵn (PyInstaller: X utf8). Chỉ kangel-pet.py gọi, lúc mới khởi động."""
    if WIN and not FROZEN and not sys.flags.utf8_mode and os.environ.get("NSO_PET_NO_REEXEC") != "1":
        os.environ["NSO_PET_NO_REEXEC"] = "1"
        sys.exit(subprocess.call([sys.executable, "-X", "utf8", *sys.argv]))

def _win_prepare():
    # GTK cài kiểu gvsbuild (C:\gtk) mà chưa đóng gói: Python 3.8+ hông đọc PATH để tìm DLL nữa
    if not FROZEN:
        for d in filter(None, [os.environ.get("NSO_GTK_DIR"), r"C:\gtk"]):
            b = os.path.join(d, "bin")
            if os.path.isdir(b):
                try: os.add_dll_directory(b)
                except (OSError, AttributeError): pass
                os.environ["PATH"] = b + os.pathsep + os.environ.get("PATH", "")
                os.environ.setdefault("PYGI_DLL_DIRS", b)
                break
    # Bé là app cửa sổ: báo cho Windows biết để thông báo/taskbar nhận đúng tên
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(AUMID)
    except Exception: pass

AUMID = "MangoMint.NSODesktopPet"                         # trùng AppUserModelID của lối tắt Start Menu trong bộ cài
if WIN: _win_prepare()

_W = None
def W():
    """module nen_win (chỉ nạp trên Windows)"""
    global _W
    if _W is None:
        import nen_win; _W = nen_win
    return _W

# ---------------- chỉ cho một bé chạy ----------------
_LOCK = None
def single_instance(name="kangel-pet.lock", tries=30):
    """True nếu giữ được khoá (chưa có bé nào khác). Bé cũ vừa tắt thì chờ tối đa ~3 giây."""
    global _LOCK
    os.makedirs(CACHE, exist_ok=True)
    _LOCK = open(os.path.join(CACHE, name), "a+")
    for _ in range(tries):
        try:
            if WIN:
                import msvcrt; _LOCK.seek(0); msvcrt.locking(_LOCK.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl; fcntl.flock(_LOCK, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError: time.sleep(.1)
    return False

# ---------------- âm thanh ----------------
def can_play():
    if WIN: return True
    import shutil; return bool(shutil.which("paplay"))

def play(path):
    """Phát file .wav, trả về đối tượng có .poll()/.terminate() (giống Popen) hoặc None."""
    if not os.path.exists(path): return None
    try:
        if WIN: return W().play_wav(path)
        import shutil
        if shutil.which("paplay"):
            return subprocess.Popen(["paplay", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception: pass
    return None

# ---------------- thông báo hệ thống ----------------
def notify(app, title, body):
    try:
        if WIN: W().toast(title, body); return
        import shutil
        if shutil.which("notify-send"): subprocess.Popen(["notify-send", "-a", app, title, body])
    except Exception: pass

# ---------------- tín hiệu (Linux: pkill -USR1/-USR2) ----------------
def signal_add(signame, fn):
    """Windows không có SIGUSR1/2 → bỏ qua êm."""
    if WIN: return False
    try:
        import signal
        from gi.repository import GLib
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, getattr(signal, signame), lambda: (fn(), True)[1]); return True
    except Exception: return False

# ---------------- click xuyên qua chỗ trống ----------------
def input_shape(gtkwin, rect):
    """Chỉ nhận chuột trong rect=(x, y, w, h) (toạ độ trong cửa sổ); rect=None → không nhận chuột chút nào.
    Linux: input shape của X11. Windows: GDK win32 biến input shape thành window shape (cắt luôn phần vẽ)
    nên dùng cách riêng: canh vị trí chuột, ngoài rect thì bật WS_EX_TRANSPARENT."""
    try:
        if WIN: W().click_through(gtkwin, rect); return
        import cairo
        r = rect or (0, 0, 1, 1)
        gtkwin.input_shape_combine_region(cairo.Region(cairo.RectangleInt(*map(int, r))))
    except Exception: pass

# ---------------- màn hình ----------------
def ground_area(mon):
    """Vùng để tính mặt đất: Linux lấy cả màn hình (dock tự né bằng DOCK_OFFSET);
    Windows lấy vùng làm việc (trừ taskbar) → bé đứng ngay trên taskbar."""
    if WIN:
        try: return mon.get_workarea()
        except Exception: pass
    return mon.get_geometry()

def screen_off():
    if WIN: W().screen_off(); return
    import shutil
    if shutil.which("xset"): subprocess.Popen(["xset", "dpms", "force", "off"])

def cpu_high():
    if WIN: return W().cpu_load() > .9
    try:
        with open("/proc/loadavg") as f: return float(f.read().split()[0]) > os.cpu_count() * .9
    except Exception: return False

# ---------------- mở app kia (bé ↔ wizard) ----------------
def _exe(name):
    return os.path.join(os.path.dirname(sys.executable), name + ".exe")

def open_wizard():
    """Mở wizard lấy tài nguyên. Bản .exe: nso-desktop-pet-setup.exe nằm cạnh bé."""
    if FROZEN:
        exe = _exe("nso-desktop-pet-setup")
        if os.path.exists(exe):
            subprocess.Popen([exe]); return True
        return False
    wz = os.path.join(HERE, "wizard.py")
    if not os.path.exists(wz): return False
    for py in (VENV_PY, sys.executable, "python3" if not WIN else "python"):
        try:
            if subprocess.call([py, "-c", "import PySide6"], stderr=subprocess.DEVNULL) == 0:
                subprocess.Popen([py, wz], start_new_session=not WIN); return True
        except OSError: pass
    return False

def open_pet():
    """Gọi bé ra (từ wizard)."""
    if FROZEN:
        exe = _exe("nso-desktop-pet")
        if os.path.exists(exe): subprocess.Popen([exe]); return True
        return False
    pet = os.path.join(HERE, "kangel-pet.py")
    if not os.path.exists(pet): return False
    py = sys.executable
    if WIN:                                                # pythonw: khỏi bật cửa sổ đen
        pw = os.path.join(os.path.dirname(py), "pythonw.exe"); py = pw if os.path.exists(pw) else py
    subprocess.Popen([py, pet], start_new_session=not WIN); return True
