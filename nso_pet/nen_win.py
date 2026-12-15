"""Phần Windows của lớp nền tảng (nen.py gọi vào). Chỉ dùng ctypes + thư viện chuẩn; WinRT (winrt-*) là tuỳ chọn.
Windows backend: Win32 via ctypes, media/toasts via WinRT when the `winrt-*` packages are installed.
Mọi hàm đều nuốt lỗi: thiếu gì thì tính năng đó tắt, bé vẫn chạy."""
import asyncio, ctypes, os, threading, time, wave
from ctypes import wintypes as wt

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
try: dwmapi = ctypes.WinDLL("dwmapi")
except OSError: dwmapi = None
try: winmm = ctypes.WinDLL("winmm")
except OSError: winmm = None

SCALE = 1           # hệ số scale của GDK (kangel-pet.py đặt theo màn hình); toạ độ Win32 / SCALE = toạ độ GTK
PID = os.getpid()

# ---------------- khai báo Win32 ----------------
class POINT(ctypes.Structure): _fields_ = [("x", wt.LONG), ("y", wt.LONG)]
class LASTINPUTINFO(ctypes.Structure): _fields_ = [("cbSize", wt.UINT), ("dwTime", wt.DWORD)]
class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [("dwLength", wt.DWORD), ("dwMemoryLoad", wt.DWORD), ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
user32.EnumWindows.argtypes = [WNDENUMPROC, wt.LPARAM]
user32.GetForegroundWindow.restype = wt.HWND
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.GetWindowTextLengthW.argtypes = [wt.HWND]
user32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.IsWindow.argtypes = user32.IsWindowVisible.argtypes = user32.IsIconic.argtypes = user32.IsZoomed.argtypes = [wt.HWND]
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.MonitorFromWindow.argtypes = [wt.HWND, wt.DWORD]; user32.MonitorFromWindow.restype = wt.HMONITOR
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
_LONG_PTR = ctypes.c_ssize_t
try:
    _GetWL, _SetWL = user32.GetWindowLongPtrW, user32.SetWindowLongPtrW
except AttributeError:                                     # Windows 32-bit
    _GetWL, _SetWL = user32.GetWindowLongW, user32.SetWindowLongW
_GetWL.argtypes = [wt.HWND, ctypes.c_int]; _GetWL.restype = _LONG_PTR
_SetWL.argtypes = [wt.HWND, ctypes.c_int, _LONG_PTR]; _SetWL.restype = _LONG_PTR

GWL_EXSTYLE = -20
WS_EX_TRANSPARENT, WS_EX_LAYERED, WS_EX_TOOLWINDOW = 0x20, 0x80000, 0x80
DWMWA_EXTENDED_FRAME_BOUNDS, DWMWA_CLOAKED = 9, 14
SKIP_CLASSES = {"Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Progman", "WorkerW", "Windows.UI.Core.CoreWindow",
                "NotifyIconOverflowWindow", "TopLevelWindowForOverflowXamlIsland", "XamlExplorerHostIslandWindow"}

def _title(h):
    n = user32.GetWindowTextLengthW(h)
    if n <= 0: return ""
    b = ctypes.create_unicode_buffer(n + 1); user32.GetWindowTextW(h, b, n + 1); return b.value
def _cls(h):
    b = ctypes.create_unicode_buffer(256); user32.GetClassNameW(h, b, 256); return b.value
def _pid(h):
    p = wt.DWORD(); user32.GetWindowThreadProcessId(h, ctypes.byref(p)); return p.value
def _cloaked(h):
    if not dwmapi: return False
    v = ctypes.c_int(0)
    try: return dwmapi.DwmGetWindowAttribute(wt.HWND(h), DWMWA_CLOAKED, ctypes.byref(v), ctypes.sizeof(v)) == 0 and v.value != 0
    except Exception: return False
def _rect_px(h):
    """khung nhìn thấy (không tính bóng đổ của Windows 10/11), đơn vị pixel thật"""
    r = wt.RECT()
    if dwmapi:
        try:
            if dwmapi.DwmGetWindowAttribute(wt.HWND(h), DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(r), ctypes.sizeof(r)) == 0:
                return r.left, r.top, r.right, r.bottom
        except Exception: pass
    if not user32.GetWindowRect(h, ctypes.byref(r)): return None
    return r.left, r.top, r.right, r.bottom

def _monitor_px(h):
    class MI(ctypes.Structure):
        _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT), ("rcWork", wt.RECT), ("dwFlags", wt.DWORD)]
    mi = MI(); mi.cbSize = ctypes.sizeof(MI)
    hm = user32.MonitorFromWindow(h, 2)                    # MONITOR_DEFAULTTONEAREST
    if not hm or not user32.GetMonitorInfoW(hm, ctypes.byref(mi)): return None
    m = mi.rcMonitor; return m.left, m.top, m.right, m.bottom

# ---------------- cửa sổ để bé leo ----------------
def win_rect(wid):
    """(x, y, w, h) theo toạ độ GTK, hoặc None nếu cửa sổ đã đóng / thu nhỏ / phóng to / toàn màn hình."""
    try:
        h = wt.HWND(int(wid))
        if not user32.IsWindow(h) or not user32.IsWindowVisible(h) or user32.IsIconic(h) or user32.IsZoomed(h): return None
        if _cloaked(h): return None
        r = _rect_px(h)
        if not r: return None
        if _monitor_px(h) == r: return None               # toàn màn hình (game, video)
        s = SCALE or 1
        x, y, w, hh = r[0] / s, r[1] / s, (r[2] - r[0]) / s, (r[3] - r[1]) / s
        if w < 40 or hh < 40: return None
        return (int(x), int(y), int(w), int(hh))
    except Exception: return None

def _climbable(h):
    if not h or _pid(h) == PID: return False
    if _GetWL(h, GWL_EXSTYLE) & WS_EX_TOOLWINDOW: return False
    if _cls(h) in SKIP_CLASSES or not _title(h): return False
    return True

def active_window():
    try:
        h = user32.GetForegroundWindow()
        if not _climbable(h): return None, None
        r = win_rect(h)
        return (int(h), r) if r else (None, None)
    except Exception: return None, None

def _enum():
    out = []
    def cb(h, _l):
        if user32.IsWindowVisible(h): out.append(h)
        return True
    try: user32.EnumWindows(WNDENUMPROC(cb), 0)
    except Exception: pass
    return out

def window_titles():
    """Danh sách tiêu đề cửa sổ đang mở (thay cho `wmctrl -l`)."""
    return "\n".join(t for t in (_title(h) for h in _enum()) if t)

# ---------------- click xuyên qua chỗ trống ----------------
_CT = {}          # id(gtkwin) → dict(win, hwnd, rect)

def _hwnd_of(gtkwin):
    gw = gtkwin.get_window()
    if gw is None: return None
    try:                                                   # cách chuẩn: gdk_win32_window_get_handle
        ctypes.pythonapi.PyCapsule_GetPointer.restype = ctypes.c_void_p
        ctypes.pythonapi.PyCapsule_GetPointer.argtypes = [ctypes.py_object, ctypes.c_char_p]
        ptr = ctypes.pythonapi.PyCapsule_GetPointer(gw.__gpointer__, None)
        for dll in ("gdk-3-vs17.dll", "gdk-3-vs16.dll", "libgdk-3-0.dll", "gdk-3-3.0.dll"):
            try: lib = ctypes.CDLL(dll)
            except OSError: continue
            f = lib.gdk_win32_window_get_handle; f.restype = ctypes.c_void_p; f.argtypes = [ctypes.c_void_p]
            h = f(ptr)
            if h: return h
    except Exception: pass
    t = gtkwin.get_title() or ""                           # dự phòng: cửa sổ của chính mình có đúng tiêu đề
    for h in _enum():
        if _pid(h) == PID and _title(h) == t: return h
    return None

def click_through(gtkwin, rect):
    st = _CT.get(id(gtkwin))
    if st is None:
        st = _CT[id(gtkwin)] = dict(win=gtkwin, hwnd=None, rect=rect, on=None)
        from gi.repository import GLib
        GLib.timeout_add(40, _ct_tick, st)
        gtkwin.connect("destroy", lambda *_: _CT.pop(id(gtkwin), None))
    st["rect"] = rect

def _ct_tick(st):
    if _CT.get(id(st["win"])) is not st: return False
    try:
        if not st["hwnd"]:
            st["hwnd"] = _hwnd_of(st["win"])
            if not st["hwnd"]: return True
        h = st["hwnd"]; ex = _GetWL(h, GWL_EXSTYLE)
        if not ex & WS_EX_LAYERED: return True             # GTK hông dùng layered window → để nguyên, đừng làm hỏng
        p = POINT(); user32.GetCursorPos(ctypes.byref(p)); r = _rect_px(h)
        inside = False
        if r and st["rect"]:
            s = SCALE or 1; x, y, w, hh = st["rect"]
            inside = r[0] + x * s <= p.x < r[0] + (x + w) * s and r[1] + y * s <= p.y < r[1] + (y + hh) * s
        want = not inside
        if want != st["on"]:
            _SetWL(h, GWL_EXSTYLE, (ex | WS_EX_TRANSPARENT) if want else (ex & ~WS_EX_TRANSPARENT)); st["on"] = want
    except Exception: pass
    return True

# ---------------- âm thanh (MCI: phát nhiều tiếng cùng lúc; hỏng thì dùng winsound) ----------------
_mci_n = [0]
def _mci(cmd):
    buf = ctypes.create_unicode_buffer(128)
    err = winmm.mciSendStringW(cmd, buf, 128, None)
    return err, buf.value

class _Sound:
    def __init__(self, path):
        self.alias = None; self.t0 = time.time(); self.dur = 1.0
        try:
            with wave.open(path) as w: self.dur = w.getnframes() / float(w.getframerate())
        except Exception: pass
        if winmm:
            _mci_n[0] += 1; a = f"nsopet{_mci_n[0]}"
            if _mci(f'open "{path}" type waveaudio alias {a}')[0] == 0 and _mci(f"play {a}")[0] == 0:
                self.alias = a; _LIVE.append(self); return
            _mci(f"close {a}")
        import winsound
        winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    def poll(self):
        if time.time() - self.t0 < self.dur + .2: return None
        self._close(); return 0
    def terminate(self):
        if self.alias: _mci(f"stop {self.alias}"); self._close()
        else:
            import winsound; winsound.PlaySound(None, 0)
        self.dur = -1
    def _close(self):
        if self.alias:
            _mci(f"close {self.alias}"); self.alias = None
        if self in _LIVE: _LIVE.remove(self)
_LIVE = []

def play_wav(path):
    for s in list(_LIVE): s.poll()                         # dọn tiếng đã phát xong
    return _Sound(path)

# ---------------- thời gian rảnh, CPU, RAM, tắt màn hình ----------------
def idle_seconds():
    li = LASTINPUTINFO(); li.cbSize = ctypes.sizeof(li)
    if not user32.GetLastInputInfo(ctypes.byref(li)): return 0
    return ((kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000

_cpu = {"prev": None, "load": 0.0, "t": 0}
def cpu_load():
    """Tỉ lệ CPU bận (0–1), đo giữa hai lần gọi."""
    if time.time() - _cpu["t"] < 1: return _cpu["load"]
    i, k, u = wt.FILETIME(), wt.FILETIME(), wt.FILETIME()
    if not kernel32.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u)): return 0.0
    v = lambda f: (f.dwHighDateTime << 32) | f.dwLowDateTime
    cur = (v(i), v(k) + v(u)); prev = _cpu["prev"]; _cpu["prev"] = cur; _cpu["t"] = time.time()
    if prev:
        tot = cur[1] - prev[1]
        if tot > 0: _cpu["load"] = max(0.0, 1 - (cur[0] - prev[0]) / tot)
    return _cpu["load"]

def mem_info():
    m = MEMORYSTATUSEX(); m.dwLength = ctypes.sizeof(m)
    if not kernel32.GlobalMemoryStatusEx(ctypes.byref(m)): return None
    return m.ullTotalPhys, m.ullAvailPhys

def uptime():
    kernel32.GetTickCount64.restype = ctypes.c_ulonglong
    return kernel32.GetTickCount64() / 1000

def screen_off():
    try: user32.PostMessageW(wt.HWND(0xFFFF), 0x0112, 0xF170, 2)     # HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER, tắt
    except Exception: pass

# ---------------- WinRT: chạy trong luồng riêng (luồng GTK đã là STA) ----------------
def _bg(fn, *a):
    threading.Thread(target=fn, args=a, daemon=True).start()

# ---- thông báo (toast) ----
def _esc(t): return (t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
PS_AUMID = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"   # luôn có sẵn, dùng khi chưa cài

def toast(title, body):
    def job():
        try:
            from winrt.windows.ui.notifications import ToastNotificationManager, ToastNotification
            from winrt.windows.data.xml.dom import XmlDocument
            import nen
            xml = XmlDocument()
            xml.load_xml(f"<toast><visual><binding template='ToastGeneric'><text>{_esc(title)}</text>"
                         f"<text>{_esc(body)}</text></binding></visual></toast>")
            aumid = nen.AUMID if nen.FROZEN else PS_AUMID   # bản cài: lối tắt Start Menu đã đăng ký AUMID của bé
            ToastNotificationManager.create_toast_notifier(aumid).show(ToastNotification(xml))
        except Exception as e:
            print("toast:", e)
    _bg(job)

# ---- nhạc đang phát (GlobalSystemMediaTransportControls) ----
MEDIA = {"rows": [], "t": 0.0, "ok": None, "thread": None}
_AUMID_NAMES = {"308046B0AF4A39CB": "firefox", "6F193CCC56814779": "firefox"}

def _secs(x):
    if x is None: return 0.0
    if hasattr(x, "total_seconds"): return x.total_seconds()
    if hasattr(x, "duration"): return x.duration / 1e7       # TimeSpan kiểu cũ: đơn vị 100ns
    try: return float(x) / 1e7
    except Exception: return 0.0

async def _snapshot():
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as M
    from datetime import datetime, timezone
    mgr = await M.request_async(); rows = []
    for s in mgr.get_sessions():
        try:
            pr = await s.try_get_media_properties_async(); pb = s.get_playback_info(); tl = s.get_timeline_properties()
            st = {4: "Playing", 5: "Paused"}.get(int(pb.playback_status), "Stopped")
            pos = _secs(tl.position); length = _secs(tl.end_time) - _secs(tl.start_time)
            try:
                last = tl.last_updated_time
                if st == "Playing" and last and last.year > 1601:
                    pos += max(0.0, (datetime.now(timezone.utc) - last).total_seconds())
            except Exception: pass
            app = s.source_app_user_model_id or "?"
            name = _AUMID_NAMES.get(app, app.split("!")[0].rsplit("\\", 1)[-1].replace(".exe", "").replace(".EXE", ""))
            rows.append(dict(name=name, status=st, artist=pr.artist or "", title=pr.title or "",
                             length=max(0.0, length), pos=pos, session=s))
        except Exception: pass
    return rows

def _media_loop():
    while True:
        try:
            MEDIA["rows"] = asyncio.run(_snapshot()); MEDIA["t"] = time.time(); MEDIA["ok"] = True
        except ImportError: MEDIA["ok"] = False; return       # chưa cài winrt → tắt karaoke/nhạc êm
        except Exception: MEDIA["rows"] = []
        time.sleep(1.2)

def media_available():
    if MEDIA["thread"] is None:
        MEDIA["thread"] = threading.Thread(target=_media_loop, daemon=True); MEDIA["thread"].start()
    return MEDIA["ok"] is not False

def media_rows():
    """Giống `playerctl -a metadata`: [tên, trạng thái, ca sĩ, tên bài, độ dài µs, url]. Trình duyệt trên Windows hông báo url."""
    media_available()
    return [[r["name"], r["status"], r["artist"], r["title"], str(int(r["length"] * 1e6)), ""] for r in MEDIA["rows"]]

def media_position(name):
    for r in MEDIA["rows"]:
        if r["name"] == name:
            p = r["pos"] + ((time.time() - MEDIA["t"]) if r["status"] == "Playing" else 0)
            return f"{p:.3f}"
    return ""

def music_on():
    media_available()
    return any(r["status"] == "Playing" for r in MEDIA["rows"])

def media_pause_all():
    async def go():
        for r in await _snapshot():
            try: await r["session"].try_pause_async()
            except Exception: pass
    try: asyncio.run(go())
    except Exception: pass
