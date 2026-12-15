#!/usr/bin/env python3
# Bé KAngel yukkuri — thú cưng desktop
# Chuột trái: chọc · giữ + kéo: nhấc bé (quăng mạnh thì bé bay) · rê qua lại: xoa đầu
# Bấm đúp: bé nhảy xuống đất · Chuột phải: menu
# Bé còn biết leo lên cửa sổ, đọc thông báo, và thỉnh thoảng Ame ghé chơi
import urllib.parse
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nen                                   # lớp nền tảng Linux/Windows (nen.py, nen_win.py)
nen.ensure_utf8()
WIN = nen.WIN
import re, json, random, math, time, shutil, subprocess, textwrap, struct, wave, cairo
import gi
gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GLib

SCALE = 1            # độ lớn của bé (1 = gốc, 2 = gấp đôi)
DOCK_OFFSET = 70     # bé đứng cao hơn đáy màn hình bao nhiêu px (để né dock)
GRAVITY = True       # True: thả ra là rớt xuống đáy; False: thả đâu ngồi đó (quăng mạnh vẫn bay) — lưu trong pet.json
SOUND = True         # tiếng kêu (tắt được trong menu chuột phải)
TALK = True          # bé nói chuyện bằng bong bóng chữ
NOTIFY = True        # có thông báo (Discord, Zalo…) thì bé báo
AME_EVERY = (8, 20)  # Ame ghé chơi mỗi 8–20 phút
CLIMB = True         # bé leo lên đứng trên cửa sổ đang mở
AME_ON = True        # Ame thỉnh thoảng ghé chơi
MENU_TIMEOUT = 3     # menu chuột phải tự tắt sau mấy giây không đụng tới
HOP_H, HOP_DX, HOP_MS = 22, 34, 520
FPS = 30
TOP = 112            # chỗ trống trên đầu cho sticker / bong bóng
WW = 220             # bề ngang cửa sổ (đủ chỗ cho bong bóng chữ)
# ---------------- cấu hình người dùng (~/.config/nso-desktop-pet/config.json) ----------------
import json as _json
CFG_FILE = os.path.join(nen.CONF, "config.json")
try: CFG = _json.load(open(CFG_FILE))
except Exception: CFG = {}
ASSETS = os.path.expanduser(os.environ.get("NSO_PET_ASSETS") or CFG.get("asset_dir") or os.path.join(nen.DATA, "assets"))
D = os.path.join(ASSETS, "pet")                # tài nguyên do người dùng tự lấy từ game của mình (xem README)
SFX = os.path.join(D, "sfx")

def load(folder):
    p = os.path.join(D, folder) if folder else D
    if not os.path.isdir(p): return {}
    out = {}
    for n in os.listdir(p):
        if n.endswith(".png"):
            try: out[n[:-4]] = cairo.ImageSurface.create_from_png(os.path.join(p, n))
            except Exception: pass
    return out
fr = load(""); st = load("stamp"); am = load("../ame")
amy = load("../ame_yk")                                 # Ame dạng yukkuri (tuỳ chọn)
FACES = ["idle_000", "idle_001", "smile_000", "smile_001", "smile_002", "smile_003", "anger_000", "cry_000",
         "teach_000", "teach_001", "wink_000", "bye_000", "pout_000", "rage_000", "rage_001", "rage_002", "uhh_000", "uhh_001"]
def open_wizard():
    """mở wizard lấy tài nguyên (Qt) bằng python có PySide6: venv của bé hoặc python hệ thống (bản .exe: setup.exe)"""
    return nen.open_wizard()
if not fr:
    if open_wizard(): raise SystemExit(0)                  # lần đầu: wizard lo, xong bấm "Gọi bé ra chơi"
    msg = ("Chưa có hình của bé! Chạy: python3 lay-tai-nguyen.py <thư mục tài nguyên game>\n"
           "No sprites found. Run: python3 lay-tai-nguyen.py <your extracted game asset folder>\n"
           f"(đang tìm ở / looking in: {D})")
    print(msg)
    try:
        import gi; gi.require_version("Gtk", "3.0"); from gi.repository import Gtk as _G
        dlg = _G.MessageDialog(message_type=_G.MessageType.INFO, buttons=_G.ButtonsType.OK, text="NSO Desktop Pet"); dlg.format_secondary_text(msg)
        dlg.run()
    except Exception: pass
    raise SystemExit(1)
_base = fr.get("idle_000") or next(iter(fr.values()))
_FALL = {"pout_000": "anger_000", "rage_000": "anger_000", "rage_001": "anger_000", "rage_002": "anger_000",
         "uhh_000": "idle_000", "uhh_001": "idle_001"}
for _f in FACES: fr.setdefault(_f, fr.get(_FALL.get(_f, "idle_000"), _base))   # thiếu mặt nào thì mượn mặt gần giống
AMY_OF = {"neutral": "normal", "blink": "eyes_close", "wink": "eyes_close", "wink2": "eyes_close", "smug": "happy",
          "smirk": "happy", "tongue": "normal", "hands": "normal", "phone": "ehhh", "anxious": "ehhh",
          "fist": "mad", "shout": "really_mad", "mad": "mad", "cry": "crying"}
SW = int(max(s.get_width() for s in fr.values()) * SCALE)
SH = int(max(s.get_height() for s in fr.values()) * SCALE)
WH = SH + TOP

# ---------------- câu nói (sửa trong loithoai.py) ----------------
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ---------------- chỉ cho 1 bé chạy (autostart trùng / bấm mở 2 lần) ----------------
if not nen.single_instance("kangel-pet.lock"):     # bé cũ vừa bị tắt thì chờ nó đi hẳn (tối đa ~3 giây)
    print("Bé đang chạy rồi, hông mở thêm bé thứ hai đâu 🍉"); sys.exit(0)

from loithoai import CTX_LINES
from loithoai import LINES, CHATS, NIGHT_CHATS, XMAS_CHATS, BIRTHDAY_CHAT
try: from loithoai import MORNING_CHATS, MUSIC_CHATS
except ImportError: MORNING_CHATS, MUSIC_CHATS = [], []
try: from loithoai import DUO_HELLO, DUO_CHATS, AME_SOLO, AME_JEALOUS, AME_GOODNIGHT
except ImportError: DUO_HELLO, DUO_CHATS, AME_SOLO, AME_JEALOUS, AME_GOODNIGHT = [], [], [], [], []
BIRTHDAY = tuple(CFG["birthday"]) if CFG.get("birthday") else (0, 0)   # [ngày, tháng] trong config.json
TET = {2027: (6, 2), 2028: (26, 1), 2029: (13, 2), 2030: (3, 2)}

def today(): lt = time.localtime(); return lt.tm_mday, lt.tm_mon, lt.tm_year
def is_xmas(): d, m, _ = today(); return m == 12 and d <= 26
def special_greeting():
    d, m, y = today()
    if (d, m) == BIRTHDAY: return "Chúc mừng sinh nhật anh!!"
    if (d, m) in ((24, 12), (25, 12)): return "Merry Christmas anh ơi~!"
    if (d, m) == (1, 1): return "Chúc mừng năm mới anh!"
    if TET.get(y) == (d, m): return "Chúc mừng năm mới! Lì xì bé đi~"
    if (d, m) == (14, 2): return "Valentine nè… tặng anh trái tim!"
    if (d, m) == (31, 10): return "Trick or treat! Cho kẹo hông?"
    if (d, m) == (20, 11): return "Hôm nay 20/11 nè, nhớ chúc thầy cô nha~"
    return None

PET_FILE = os.path.join(nen.CONF, "pet.json")
os.makedirs(os.path.dirname(PET_FILE), exist_ok=True)
try: PET = json.load(open(PET_FILE))
except Exception: PET = {}
PET.setdefault("outfit", "auto"); PET.setdefault("reminders", [])
GRAVITY = PET.get("gravity", GRAVITY)
if PET.get("moods_v") != 3: PET["moods"] = {}; PET["moods_v"] = 3      # đoán cảm xúc kiểu mới → đoán lại hết
def save_pet():
    try: json.dump(PET, open(PET_FILE, "w"), ensure_ascii=False)
    except Exception: pass

_RECENT = {}
def line(k):
    if k == "idle" and is_xmas() and random.random() < .3: k = "xmas"
    opts = LINES[k]; seen = _RECENT.setdefault(k, [])
    t = random.choice([x for x in opts if x not in seen] or opts)          # hông lặp lại câu vừa nói gần đây
    seen.append(t); del seen[:-max(1, len(opts) // 2)]
    return t

# ---------------- cửa sổ ----------------
win = Gtk.Window(title="KAngel pet")
win.set_decorated(False); win.set_skip_taskbar_hint(True); win.set_skip_pager_hint(True)
win.set_keep_above(True); win.stick(); win.set_resizable(False)
win.set_type_hint(Gdk.WindowTypeHint.UTILITY)
vis = win.get_screen().get_rgba_visual()
if vis: win.set_visual(vis)
win.set_app_paintable(True); win.set_default_size(WW, WH)

mon = Gdk.Display.get_default().get_primary_monitor() or Gdk.Display.get_default().get_monitor(0)
geo = mon.get_geometry()
_ga = nen.ground_area(mon)                         # Windows: vùng làm việc → bé đứng ngay trên taskbar
GROUND = _ga.y + _ga.height - (0 if WIN else DOCK_OFFSET) - WH
if WIN: nen.W().SCALE = mon.get_scale_factor()
LEFT, RIGHT = geo.x - (WW - SW) // 2, geo.x + geo.width - (WW + SW) // 2
CEIL = geo.y - TOP

S = dict(x=random.randint(LEFT, RIGHT), y=GROUND, face="idle_000", mode="idle", t=0, until=60,
         target=None, hop0=0, hopx=0, vx=0.0, vy=0.0, drag=None, pokes=0, clock=0,
         dirx=1, turning=0, spin=0, stamp=None, stamp_t=0, fx=None, fx_t=0,
         bubble=None, bubble_t=0, music=False, was_music=False,
         pat=[], last_px=None, last_dir=0, ground=GROUND, trail=[],
         hour=time.localtime().tm_hour, sat=time.time(), bat_warned=False, plugged=None, food=None,
         perch=None, prect=None, leap=None, chat=None, ame_next=time.time() + random.randint(*AME_EVERY) * 60, notes=[])

def play(name):
    if not os.path.exists(os.path.join(SFX, name + ".wav")): return      # thiếu âm thanh thì im lặng
    if SOUND: nen.play(os.path.join(SFX, name + ".wav"))

def say(name, frames=60):               # sticker (thiếu hình sticker thì bỏ qua)
    if name not in st: return
    S["stamp"] = name; S["stamp_t"] = frames; S["bubble"] = None
# ---- bé gọi người dùng là gì: "anh" (mặc định), "chị", hoặc tên tự đặt ----
def goi(): return (PET.get("goi") or "").strip() or ("chị" if PET.get("gioi") == "nu" else "anh")
def xung(t):
    """Đổi "anh" trong câu thoại thành cách gọi đã chọn (giữ nguyên "tiếng Anh")."""
    g = goi(); nu = PET.get("gioi") == "nu"
    if not t or (g == "anh" and not nu): return t
    t = re.sub(r"(?i)\b(tiếng) anh\b", lambda m: m.group(1) + " \x00", t)
    t = re.sub(r"\b[Aa]nh\b", lambda m: (g[:1].upper() + g[1:]) if m.group(0)[0] == "A" else g, t)
    if nu: t = t.replace("đẹp trai", "xinh gái").replace("Đẹp trai", "Xinh gái")
    return t.replace("\x00", "Anh")

def talk(text, frames=100, force=False):             # bong bóng chữ
    if S.get("bedtime") and not force: return              # đã cho bé đi ngủ rồi thì im lặng
    text = xung(text)
    if TALK: S["bubble"] = text; S["bubble_t"] = S["bubble_t0"] = frames; S["stamp"] = None
def fx(kind, frames=90):
    S["fx"] = kind; S["fx_t"] = frames
def set_mode(m, frames, force=False):
    if S.get("bedtime") and not force and m not in ("sleep", "drag"): return   # ngủ thật: chỉ anh đánh thức được
    S["mode"] = m; S["t"] = 0; S["until"] = frames
def face_to(d):
    if d != S["dirx"]: S["dirx"] = d; S["turning"] = 8

def period():
    h = time.localtime().tm_hour
    return "late" if h < 5 else "morning" if h < 11 else "noon" if h < 14 else "evening" if h < 22 else "night"

def cpu_high(): return nen.cpu_high()

def music_on():
    if WIN: return nen.W().music_on()
    if not shutil.which("playerctl"): return False
    try: return subprocess.run(["playerctl", "status"], capture_output=True, text=True, timeout=1).stdout.strip() == "Playing"
    except Exception: return False

def battery():
    try:
        import psutil; b = psutil.sensors_battery(); return (b.percent, b.power_plugged) if b else None
    except Exception: return None

def pointer_x():
    try:
        _s, x, _y = Gdk.Display.get_default().get_default_seat().get_pointer().get_position(); return x
    except Exception: return None

# ---------------- hành động ----------------
def laugh(stamp=True):
    S["face"] = "smile_001"
    if stamp: say(random.choice(["saikou", "hao", "ok", "this", "sorena"]), 50)
    set_mode("laugh", 48)

def dance(frames=150):
    S["face"] = "smile_000"; fx("note", frames); set_mode("dance", frames)

def feed():
    S["food"] = [random.randint(-40, 40), -TOP]; S["face"] = "smile_000"; say("ok", 30); set_mode("eat", 75)

def bounds():
    r = S["prect"]
    if S["perch"] and r: return r[0] - (WW - SW) // 2, r[0] + r[2] - (WW + SW) // 2
    return LEFT, RIGHT

def start_hop():
    lo, hi = bounds()
    S["target"] = max(lo, min(hi, S["target"]))
    d = 1 if S["target"] > S["x"] else -1
    face_to(d)
    S["hop0"] = S["x"]; S["hopx"] = int(max(lo, min(hi, S["x"] + d * HOP_DX * SCALE))); set_mode("hop", 0)

# ---------------- leo cửa sổ (X11) ----------------
def sh(*cmd):
    try: return subprocess.run(cmd, capture_output=True, text=True, timeout=1).stdout
    except Exception: return ""

def win_rect(wid):
    """khung nhìn thấy của cửa sổ (đã trừ bóng CSD, cộng thanh tiêu đề)"""
    if WIN: return nen.W().win_rect(wid)
    info = sh("xwininfo", "-id", wid)
    if "IsViewable" not in info: return None
    num = lambda k: int(re.search(k + r":\s+(-?\d+)", info).group(1))
    try: x, y, w, h = num("Absolute upper-left X"), num("Absolute upper-left Y"), num("Width"), num("Height")
    except Exception: return None
    pr = sh("xprop", "-id", wid, "_NET_FRAME_EXTENTS", "_GTK_FRAME_EXTENTS", "_NET_WM_STATE", "_NET_WM_WINDOW_TYPE")
    if re.search(r"MAXIMIZED_VERT|FULLSCREEN|HIDDEN", pr): return None
    if "_NET_WM_WINDOW_TYPE_NORMAL" not in pr and "_NET_WM_WINDOW_TYPE_DIALOG" not in pr: return None
    m = re.search(r"_GTK_FRAME_EXTENTS\(CARDINAL\) = (\d+), (\d+), (\d+), (\d+)", pr)
    if m:
        l, r_, t, b = map(int, m.groups()); x += l; y += t; w -= l + r_; h -= t + b
    m = re.search(r"_NET_FRAME_EXTENTS\(CARDINAL\) = (\d+), (\d+), (\d+), (\d+)", pr)
    if m:
        l, r_, t, b = map(int, m.groups()); x -= l; y -= t; w += l + r_; h += t + b
    return (x, y, w, h)

def active_window():
    if WIN: return nen.W().active_window()
    m = re.search(r"window id # (0x[0-9a-f]+)", sh("xprop", "-root", "_NET_ACTIVE_WINDOW"))
    if not m or int(m.group(1), 16) == 0: return None, None
    wid = m.group(1); return wid, win_rect(wid)

def leap(x1, y1, frames=26, arc=70):
    S["leap"] = (S["x"], S["y"], x1, y1, frames, arc); face_to(1 if x1 > S["x"] else -1); set_mode("leap", 0)

def try_climb():
    if not CLIMB or not (WIN or shutil.which("xwininfo")): return False
    wid, r = active_window()
    if not r or r[1] < geo.y + TOP + 20 or r[2] < SW + 20: return False
    S["perch"] = wid; S["prect"] = r
    lo, hi = bounds()
    leap(max(lo, min(hi, S["x"])), r[1] - WH + 3)
    return True

def unperch(msg=None):
    if not S["perch"]: return
    S["perch"] = None; S["prect"] = None; S["ground"] = GROUND
    if msg: talk(line(msg), 50)

def track():
    """cửa sổ di chuyển thì bé đi theo, cửa sổ mất thì bé rớt"""
    if S["perch"] and S["mode"] not in ("drag", "fly", "fall", "leap"):
        r = win_rect(S["perch"])
        if not r:
            unperch("lost"); S["vy"] = -4; S["vx"] = 0; set_mode("fall", 0)
        elif r != S["prect"]:
            o = S["prect"]; dx, dy = r[0] - o[0], r[1] - o[1]
            S["prect"] = r; S["x"] += dx; S["y"] += dy; S["ground"] = r[1] - WH + 3
            S["hop0"] += dx; S["hopx"] += dx
            if r[2] != o[2]:
                lo, hi = bounds(); S["x"] = max(lo, min(hi, S["x"]))
    return True

def idle_pick():
    r = random.random()
    p = period()
    if p == "late" and r < .5:
        S["face"] = "idle_001"; fx("zzz", 240); set_mode("sleep", 240)
        if random.random() < .3: talk(line("late"))
        return
    if cpu_high() and r < .4:
        S["face"] = "cry_000"; talk(line("hot")); fx("sweat", 80); set_mode("emote", 80); return
    if karaoke_active(): set_mode("idle", 9999); return
    if PET.get("furniture", "auto") in ("bed", "chair") and not S["perch"]:      # có giường/ghế → ngồi yên tại chỗ
        if random.random() < .15: talk(line(random.choice(["idle", period()])), 90); set_mode("emote", 80)
        else: set_mode("idle", random.randint(90, 200))
        return
    if S["music"] and r < .3: dance(); return
    if r < .006: angel(); return
    if not S["perch"] and r < .025: hide(); return
    if period() == "noon" and r < .06:
        S["face"] = "idle_001"; fx("zzz", 200); talk("Ngủ trưa xíu…", 50); set_mode("sleep", 200); return
    if S["perch"] and r < .08:
        unperch(); talk(line("jumpdown"), 40); S["vy"] = -10; S["vx"] = random.choice([-5, 5]); set_mode("fall", 0); return
    if not S["perch"] and .08 <= r < .14 and try_climb(): return
    if r < .07:
        px = pointer_x()
        if px is not None:
            S["target"] = int(px - WW / 2); say("this", 40); start_hop(); return
    if .3 <= r < .5: act(); return
    if r < .5:
        lo, hi = bounds(); S["target"] = random.randint(lo, max(lo, hi)); start_hop()
    elif r < .56:
        S["spin"] = 20; S["face"] = "smile_000"; set_mode("emote", 30)
    elif r < .62:
        laugh()
    elif r < .74:
        face, stamp = random.choice([("teach_000", "this"), ("wink_000", "heart"), ("bye_000", None),
                                     ("teach_001", None), ("smile_000", "ok"), ("wink_000", None)])
        S["face"] = face
        if stamp: say(stamp)
        set_mode("emote", 50)
    elif r < .8:
        S["face"] = random.choice(["teach_000", "wink_000", "smile_000"]); talk(line("idle")); set_mode("emote", 70)
    elif r < .88:
        face_to(-S["dirx"]); set_mode("idle", 40)
    else:
        set_mode("idle", random.randint(60, 150))

# ---- hành động mới: bé tròn vo nên lăn, bẹp, chảy, lắc… (chỉ biến dạng hình gốc, hông vẽ mặt mới) ----
ACT_INFO = {   # tên: (số khung, mặt, câu nói hoặc None)
    "roll":    (60, "smile_000", ["Lăn lăn lăn~", "Bé là trái banh!", "Wheee~"]),
    "squish":  (36, "smile_001", ["Bẹp!", "Boing~", "Nhún nhún~"]),
    "wobble":  (70, "smile_000", ["Lắc lư lắc lư~", "La la~", None]),
    "melt":    (110, "uhh_001",  ["Mệt quá… chảy luôn…", "Bé tan chảy rồi…", "Hông muốn làm gì hết…"]),
    "shiver":  (60, "cry_000",   ["Lạnh quá à…", "Brrr…", "Ai mở máy lạnh vậy…"]),
    "look":    (80, "idle_000",  [None, "Hửm?", "Có ai đó hả…?"]),
    "bigjump": (44, "smile_001", ["Bay nè!!", "Nhảy cao nhất desktop!", "Yaaa~"]),
    "sneeze":  (50, "uhh_000",   ["HẮT XÌ!!", "Hắt… hắt… XÌ!", "Ai nhắc bé vậy ta?"]),
    "yawn":    (80, "uhh_000",   ["Oáp…", "Buồn ngủ quá…", None]),
    "lean":    (70, "teach_000", ["Anh làm gì đó?", "Cho bé coi với~", "Ủa cái gì vậy?"]),
    "wiggle":  (60, "wink_000",  ["Ehehe~", "Thương anh nhiều lắm~", None]),
    "stretch": (70, "smile_000", ["Vươn vai nèee~", "Duỗi người xíu~", None]),
}
def act(name=None):
    if name is None:
        pool = list(ACT_INFO)
        if period() in ("late", "night"): pool += ["yawn", "yawn", "melt"]
        if cpu_high(): pool += ["melt", "melt"]
        if S["perch"]: pool = [k for k in pool if k not in ("roll", "bigjump")]
        name = random.choice(pool)
    n, face, says = ACT_INFO[name]
    S.update(act=name, act_x0=S["x"], face=face, act_dir=random.choice([-1, 1]))
    if name == "roll":
        lo, hi = bounds(); d = S["act_dir"]
        if not (lo <= S["x"] + d * 160 <= hi): S["act_dir"] = d = -d
        face_to(d)
    if name == "lean": px = pointer_x(); S["act_dir"] = (1 if px is not None and px > S["x"] + WW / 2 else -1); face_to(S["act_dir"])
    t = random.choice(says)
    if t and random.random() < .7: talk(t, min(n + 20, 110))
    if name == "sneeze": fx("sweat", 40)
    if name == "wiggle": fx("hearts", 60)
    if name == "shiver": fx("sweat", 60)
    set_mode("act", n)

def act_step():
    """chạy 1 khung của hành động; trả về biến dạng (dx, dy, xoay, co x, co y)"""
    a = S.get("act"); k = S["t"] / max(1, S["until"]); t = S["t"]; g = S["ground"]
    dx = dy = rot = 0.0; qx = qy = 1.0
    if a == "roll":
        S["x"] = int(S["act_x0"] + S["act_dir"] * 160 * k); rot = S["act_dir"] * 2 * math.pi * k * 1.5
        dy = -6 * abs(math.sin(math.pi * k * 3))
    elif a == "squish":
        w = math.sin(math.pi * k * 3) * (1 - k)
        qy = 1 - .35 * max(0, w); qx = 1 + .3 * max(0, w); qy += .2 * max(0, -w); qx -= .12 * max(0, -w)
    elif a == "wobble": rot = .25 * math.sin(t / 5) * math.sin(math.pi * k)
    elif a == "melt":
        m = min(1, k * 3) if k < .8 else (1 - k) * 5
        qy = 1 - .45 * m; qx = 1 + .35 * m
        if k > .8 and S["face"] != "smile_000": S["face"] = "smile_000"
    elif a == "shiver": dx = random.choice([-2, -1, 1, 2]) if t % 2 == 0 else 0
    elif a == "look":
        if t in (1, 30, 55): face_to(-S["dirx"])
        if t == 40: S["face"] = "teach_000"; say("this", 25) if random.random() < .4 else None
        rot = .1 * S["dirx"] * math.sin(math.pi * min(1, k * 2))
    elif a == "bigjump":
        if k < .15: qy = 1 - k * 2; qx = 1 + k * 1.5                       # lấy đà
        else:
            j = (k - .15) / .85; dy = -110 * math.sin(math.pi * j); rot = 2 * math.pi * j * S["act_dir"]
            if j > .92: qy = .8; qx = 1.15
    elif a == "sneeze":
        if k < .6: qy = 1 + .15 * k / .6; qx = 1 + .1 * k / .6               # hít hít… phồng lên
        elif k < .7:
            qy, qx = .75, 1.25; dx = -S["dirx"] * 8
            if S["face"] != "rage_001": S["face"] = "rage_001"; play("pop_tutorial")
        else: S["face"] = "uhh_000"; dx = -S["dirx"] * 8 * (1 - (k - .7) / .3)
    elif a == "yawn":
        y = math.sin(math.pi * min(1, k * 1.6)); qy = 1 + .12 * y; qx = 1 - .05 * y
        if k > .6: S["face"] = "idle_001"
    elif a == "lean": rot = S["act_dir"] * .3 * math.sin(math.pi * k); dx = S["act_dir"] * 10 * math.sin(math.pi * k)
    elif a == "wiggle": qx = 1 + .06 * math.sin(t / 2); qy = 1 - .06 * math.sin(t / 2); rot = .08 * math.sin(t / 3)
    elif a == "stretch":
        y = math.sin(math.pi * k); qy = 1 + .3 * y; qx = 1 - .15 * y
    S["y"] = g
    return dx, dy, rot, qx, qy

def angel():
    S["spin"] = 20; S["face"] = "smile_001"; fx("sparkle", 90); talk(line("angel"), 90); play("piporo")
    set_mode("laugh", 60)

def hide():
    """bé đi trốn ở mép màn hình, chỉ ló một chút"""
    side = random.choice([-1, 1])
    x = (geo.x - (WW - SW) // 2 - int(SW * .65)) if side < 0 else (geo.x + geo.width - (WW + SW) // 2 + int(SW * .65))
    talk(line("hide"), 50); S["hide_side"] = side
    leap(x, GROUND, 30, 50); S["after_leap"] = "hide"

def checks():
    """mấy việc kiểm tra mỗi giây"""
    if S.get("bedtime"):                                         # đang ngủ thật: hông báo giờ, hông nhắc, hông nhảy
        S["notes"].clear(); S["hour"] = time.localtime().tm_hour; S["sat"] = time.time()
        if S["clock"] % (FPS * 5) == 0: S["music"] = S["was_music"] = music_on()
        return
    if am and AME_ON and not A.get("stay") and time.time() > S["ame_next"] and S["mode"] in ("idle", "emote") and not S["drag"]:
        if karaoke_active(): S["ame_next"] = time.time() + 300                # đang hát thì Ame đợi xíu
        else: ame_visit()
    if S["notes"] and not NOTIFY: S["notes"].clear()
    if S["notes"] and S["mode"] in ("idle", "emote", "sleep", "hop"):
        app, summ = S["notes"].pop(0); S["notes"].clear()
        S["face"] = "teach_000"; fx(None, 0); S["flinch"] = 6
        talk(f"Có tin {app} nè anh!" + (f" ({summ})" if summ else ""), 150); play("piporo")
        S["vy"] = -14 if not S["perch"] else 0; S["vx"] = 0
        set_mode("emote", 120) if S["perch"] else set_mode("fall", 0)
        S["ground"] = S["ground"]
    if S["clock"] % (FPS * 5) == 0: S["music"] = music_on()
    if S["music"] and not S["was_music"] and S["mode"] == "idle" and not karaoke_active():
        talk(line("music")); dance(120)
    S["was_music"] = S["music"]
    lt = time.localtime()
    if lt.tm_hour != S["hour"]:                                  # báo giờ
        S["hour"] = lt.tm_hour
        S["face"] = "teach_000"; talk(f"Đúng {lt.tm_hour} giờ rồi nè!", 120); play("piporo"); set_mode("emote", 90)
    if time.time() - S["sat"] > 50 * 60:                         # nhắc vươn vai
        S["sat"] = time.time(); S["face"] = "teach_001"; talk(line("stretch"), 140); set_mode("emote", 100)
    b = battery()
    if b:
        pct, plug = b
        if S["plugged"] is False and plug: S["face"] = "smile_000"; talk(line("plug")); set_mode("emote", 60)
        S["plugged"] = plug
        if not plug and pct <= 20 and not S["bat_warned"]:
            S["bat_warned"] = True; S["face"] = "cry_000"; talk(f"Pin còn {int(pct)}% á, cắm sạc đi!", 160)
            fx("sweat", 90); set_mode("emote", 120)
        if plug or pct > 25: S["bat_warned"] = False

# ---------------- vòng lặp ----------------
def step():
    m = S["mode"]; S["t"] += 1; S["clock"] += 1
    if S.get("bedtime"): S["face"] = "idle_001"; S["flinch"] = 0
    if S.get("flinch", 0) > 0: S["flinch"] -= 1
    elif m == "idle" and S["face"] == "idle_000" and random.random() < .0006: S["flinch"] = 10   # ngó lên một cái
    if S["clock"] % FPS == 0 and m not in ("drag", "fly", "fall"): checks(); m = S["mode"]
    if S["music"] and S["fx"] is None and random.random() < .01 and not karaoke_active(): fx("note", 70)
    g = S["ground"]
    if m == "idle":
        S["face"] = "idle_001" if S["clock"] % 110 > 104 else "idle_000"
        if S["t"] > S["until"]: idle_pick()
    elif m == "hop":
        k = S["t"] / (HOP_MS / 1000 * FPS)
        if k >= 1:
            S["y"] = g; S["x"] = S["hopx"]
            if S["target"] is not None and abs(S["target"] - S["x"]) > HOP_DX / 2: start_hop()
            else: set_mode("idle", random.randint(60, 200))
        else:
            S["x"] = int(S["hop0"] + (S["hopx"] - S["hop0"]) * k)
            S["y"] = int(g - math.sin(math.pi * k) * HOP_H * SCALE)
            S["face"] = "smile_000" if k < .5 else "idle_000"
    elif m == "laugh":
        S["face"] = "smile_00%d" % (1 + (S["t"] // 4) % 3)
        if S["t"] > S["until"]: set_mode("idle", random.randint(60, 150))
    elif m == "dance":
        beat = S["t"] % 16
        S["y"] = int(g - abs(math.sin(math.pi * beat / 16)) * 12)
        if beat == 0: face_to(-S["dirx"]); S["face"] = random.choice(["smile_000", "wink_000", "smile_002"])
        if S["t"] > S["until"]: S["y"] = g; set_mode("idle", 90)
    elif m == "eat":
        f = S["food"]
        if f:
            f[1] += 3
            if f[1] >= 20:
                S["food"] = None; laugh(False); talk(line("food")); fx("hearts", 60); play("nadenade_1")
                set_mode("laugh", 50)
        elif S["t"] > S["until"]: set_mode("idle", 60)
    elif m in ("emote", "sleep"):
        if S["t"] > S["until"]: set_mode("idle", random.randint(60, 150))
    elif m == "act":
        S["warp"] = act_step()
        if S["t"] > S["until"]: S["warp"] = None; S["act"] = None; S["y"] = g; set_mode("idle", random.randint(60, 150))
    elif m in ("fall", "fly"):
        S["vy"] += 1.4; S["x"] += S["vx"]; S["y"] = int(S["y"] + S["vy"]); S["face"] = "cry_000"
        S["vx"] *= .99
        if S["x"] < LEFT: S["x"] = LEFT; S["vx"] = -S["vx"] * .7; play("pop_tutorial"); face_to(1)
        if S["x"] > RIGHT: S["x"] = RIGHT; S["vx"] = -S["vx"] * .7; play("pop_tutorial"); face_to(-1)
        if S["y"] < CEIL: S["y"] = CEIL; S["vy"] = abs(S["vy"]) * .5
        if m == "fly" and abs(S["vx"]) > 4 and not S["spin"]: S["spin"] = 20
        gy = S["ground"]
        if S["y"] >= gy:
            S["y"] = gy
            if S["vy"] > 12:                                     # nảy lên một cái
                S["vy"] = -S["vy"] * .4; play("pop_tutorial")
            else:
                S["vy"] = 0; S["vx"] = 0; S["ground"] = gy
                if S["bubble"] and "Có tin" in S["bubble"]: set_mode("emote", 90)
                elif m == "fly":
                    S["face"] = "anger_000"
                    if random.random() < .5: say(random.choice(["omg", "imded", "pien", "pien2"]))
                    else: talk(line("land"))
                    set_mode("emote", 60)
                else: S["face"] = "wink_000"; set_mode("emote", 30)
        S["x"] = int(S["x"])
    elif m == "leap":
        x0, y0, x1, y1, n, arc = S["leap"]; k = min(1, S["t"] / n)
        S["x"] = round(x0 + (x1 - x0) * k); S["y"] = round(y0 + (y1 - y0) * k - math.sin(math.pi * k) * arc)
        S["face"] = "smile_000" if k < .6 else "wink_000"
        if k >= 1:
            S["ground"] = y1
            if S.get("after_leap") == "hide":
                S["after_leap"] = None; S["hiding"] = True; face_to(-S["hide_side"])
                S["face"] = "idle_000"; set_mode("hiding", random.randint(FPS * 15, FPS * 30)); return True
            if S["perch"]: talk(line("climb"), 60)
            play("pop_tutorial"); set_mode("emote", 40)
    elif m == "chat":
        pass
    elif m == "sing":
        sing_step()
    elif m == "alarm":
        alarm_step()
    elif m == "hiding":
        S["face"] = "wink_000" if (S["t"] // 45) % 4 == 3 else "idle_000"
        if S["t"] > S["until"]:
            S["hiding"] = False; talk(line("hide_bored"), 60); S["target"] = random.randint(LEFT, RIGHT); start_hop()
    elif m == "drag":
        if S.get("drag_fast"):
            S["face"] = "cry_000"
            if S["bubble"] and S["bubble"] in LINES["carry"]: say("pien", 999)
        else: S["face"] = "wink_000" if (S["t"] // 20) % 3 == 2 else "smile_000"
    if S["clock"] % 90 == 0 and S["pokes"] > 0: S["pokes"] -= 1
    for k in ("turning", "spin"):
        if S[k]: S[k] -= 1
    if S["stamp_t"]: S["stamp_t"] -= 1
    else: S["stamp"] = None
    karaoke_tick()
    if S["bubble_t"]: S["bubble_t"] -= 1
    else: S["bubble"] = None
    if S["fx_t"]: S["fx_t"] -= 1
    else: S["fx"] = None
    win.move(int(S["x"]), int(S["y"])); win.queue_draw()
    return True

# ---------------- vẽ ----------------
PURPLE = (0x50/255, 0x20/255, 0xD0/255); BUBBLE = (0xF3/255, 0xD3/255, 0xF2/255)

def pixfont(cr, face, size):
    cr.select_font_face(face); cr.set_font_size(size)
    fo = cairo.FontOptions(); fo.set_antialias(cairo.ANTIALIAS_NONE); cr.set_font_options(fo)

def pxwrap(cr, text, mw):
    rows = []
    for para in str(text).split("\n"):
        line = ""
        for tok in re.findall(r"[\u3000-\u9fff\uff00-\uffef]|[^\s\u3000-\u9fff\uff00-\uffef]+\s*|\s+", para):
            t = line + tok
            if cr.text_extents(t.rstrip()).x_advance <= mw or not line.strip(): line = t
            else: rows.append(line.rstrip()); line = tok.lstrip()
            while cr.text_extents(line.rstrip()).x_advance > mw and len(line) > 1:     # từ quá dài thì cắt
                k = len(line) - 1
                while k > 1 and cr.text_extents(line[:k]).x_advance > mw: k -= 1
                rows.append(line[:k]); line = line[k:]
        rows.append(line.rstrip())
    return [r for r in rows if r] or [""]

NO_EMOJI = re.compile("[\U00010000-\U0010FFFF\uFE0F\u200D]")
def draw_bubble(cr, text, dark=False):
    global BUBBLE, PURPLE
    if dark: BUBBLE, PURPLE = (.16, .12, .22), (.55, .1, .2)
    else: BUBBLE, PURPLE = (0xF3/255, 0xD3/255, 0xF2/255), (0x50/255, 0x20/255, 0xD0/255)
    pixfont(cr, "Unifont", 16)
    text = NO_EMOJI.sub("", text).replace("  ", " ").strip() or "…"          # font pixel hông có emoji → bỏ cho khỏi ra ô vuông
    rows = pxwrap(cr, text, WW - 20); more = False
    if len(rows) > 5:
        if text == NO_EMOJI.sub("", S.get("bubble") or "").replace("  ", " ").strip():   # câu dài → lật trang 4 dòng một
            pages = [rows[i:i + 4] for i in range(0, len(rows), 4)]; t0 = max(1, S.get("bubble_t0", 1))
            i = min(len(pages) - 1, int((t0 - S["bubble_t"]) * len(pages) / t0))
            rows = list(pages[i]); more = i < len(pages) - 1          # còn trang sau → mũi tên nhấp nháy góc dưới
        else: rows = rows[:5]
    tw = max(cr.text_extents(r).x_advance for r in rows); lh = 17
    w = int(tw) + 16; h = lh * len(rows) + 10 + (8 if more else 0)
    x = max(1, min(WW - w - 1, int(WW / 2 - w / 2))); y = int(TOP - 12 - h)
    cr.set_source_rgb(*PURPLE)
    cr.rectangle(x + 2, y, w - 4, h); cr.rectangle(x, y + 2, w, h - 4); cr.rectangle(x + 1, y + 1, w - 2, h - 2); cr.fill()
    cr.set_source_rgb(*BUBBLE); cr.rectangle(x + 2, y + 2, w - 4, h - 4); cr.fill()
    tx = int(WW / 2)                                            # đuôi bong bóng
    for i in range(7):
        cr.set_source_rgb(*PURPLE); cr.rectangle(tx - 6 + i, y + h - 2 + i, 8 - i, 1); cr.fill()
        if i < 6: cr.set_source_rgb(*BUBBLE); cr.rectangle(tx - 5 + i, y + h - 2 + i, 6 - i, 1); cr.fill()
    cr.set_source_rgb(*((.95, .85, .95) if dark else (0x3B/255, 0x1F/255, 0x8C/255)))
    for i, r in enumerate(rows):
        cr.move_to(x + 8, y + 5 + 13 + i * lh); cr.show_text(r)
    if more and (S.get("clock", 0) // 12) % 2 == 0:                  # ▼ kiểu hộp thoại game: còn chữ nữa
        for j in range(4): cr.rectangle(x + w - 16 + j, y + h - 9 + j, 8 - 2 * j, 1)
        cr.fill()

def draw_heart(cr, x, y, a):
    cr.set_source_rgba(.97, .42, .7, a)
    for dx, dy, w in ((1, 0, 2), (4, 0, 2), (0, 1, 7), (0, 2, 7), (1, 3, 5), (2, 4, 3), (3, 5, 1)):
        cr.rectangle(x + dx, y + dy, w, 1)
    cr.fill()

def draw_cake(cr, x, y):
    for (dx, dy, w, h, c) in ((0, 6, 14, 6, (1, .93, .75)), (0, 4, 14, 2, (1, .75, .88)), (1, 3, 12, 1, (1, .75, .88)),
                              (6, 0, 2, 3, (.95, .2, .35)), (0, 12, 14, 1, (.6, .4, .3))):
        cr.set_source_rgb(*c); cr.rectangle(int(x) + dx, int(y) + dy, w, h); cr.fill()

HAT = ["...............WWW......",
       "..............WWWWW.....",
       "..........RRR.WWWWW.....",
       "........RRRRRRDWWW......",
       ".......RRRRRRRRD........",
       "......RRRRRRRRRRD.......",
       ".....RRRRRRRRRRRRD......",
       "....RRRRRRRRRRRRRRD.....",
       "...RRRRRRRRRRRRRRRRD....",
       "..WWWWWWWWWWWWWWWWWWWW..",
       ".WWWWWWWWWWWWWWWWWWWWWW.",
       ".GWWWWWWWWWWWWWWWWWWWWG.",
       "..GGGGGGGGGGGGGGGGGGGG.."]
HAT_COL = {"R": (.88, .13, .22), "D": (.6, .05, .13), "W": (1, 1, 1), "G": (.82, .8, .9)}

def draw_hat(cr, top):
    """nón Noel pixel (2x), đội lệch qua phải xíu"""
    px = 2; ox = -len(HAT[0]) * px / 2 + 3; oy = top + 14 - len(HAT) * px
    for y, row in enumerate(HAT):
        for x, c in enumerate(row):
            if c != ".":
                cr.set_source_rgb(*HAT_COL[c]); cr.rectangle(ox + x * px, oy + y * px, px, px); cr.fill()

# ---------------- thay đồ ----------------
def grid(cr, art, colors, x0, y0, px):
    for y, row in enumerate(art):
        for x, c in enumerate(row):
            if c != ".": cr.set_source_rgb(*colors[c]); cr.rectangle(x0 + x * px, y0 + y * px, px, px); cr.fill()
K_ = (.3, .15, .45)
OUTFITS = {
 "crown": (["Y.....Y.....Y", "YY...YYY...YY", "YYY.YYYYY.YYY", "YYYYYYYYYYYYY", "YYRYYYBYYYRYY", "YYYYYYYYYYYYY", "OOOOOOOOOOOOO"],
           {"Y": (1, .85, .25), "O": (.85, .58, .1), "R": (.9, .15, .3), "B": (.3, .6, 1)}, 32, -8, 2),
 "ears":  (["...KK...", "..KLLK..", "..KLPK..", ".KLPPLK.", ".KLPPLK.", "KLLPPLLK", "KKKKKKKK"],
           {"K": K_, "L": (.86, .8, 1), "P": (1, .6, .8)}, None, None, 2),
 "bow":   (["KK.....KK", "KRK...KRK", "KRRKKKRRK", "KRRKRKRRK", "KRRKKKRRK", "KRK...KRK", "KK.....KK"],
           {"K": (.45, .05, .2), "R": (.95, .3, .5)}, 8, -4, 2),
}
DP, MP, GD = (.22, .12, .32), (.5, .3, .75), (1, .82, .3)
OUTFITS.update({
 "witch": ([".........KK......", "........KPPK.....", ".......KPPPK.....", "......KPPPPK.....", ".....KPPPPPPK....",
            "....KPPYYYPPPK...", "KKKKKKKKKKKKKKKKK", ".KKKKKKKKKKKKKKK."], {"K": DP, "P": MP, "Y": GD}, 30, -14, 2),
 "party": (["....Y....", "...PPP...", "...PWP...", "..PPPPP..", "..PWPWP..", ".PPPPPPP.", ".PWPPPWP.", "PPPPPPPPP"],
           {"Y": GD, "P": (.98, .45, .7), "W": (1, 1, 1)}, 38, -16, 2),
 "beret": (["......RR........", "...RRRRRRRRR....", ".RRRRRRRRRRRRR..", "RRRRRRRRRRRRRRRR", ".RRRRRRRRRRRRRR.", "..DDDDDDDDDDDD.."],
           {"R": (.85, .2, .35), "D": (.6, .1, .22)}, 26, -6, 2),
 "grad":  (["......KKKKKKKKKK......", "..KKKKKKKKKKKKKKKKKK..", "KKKKKKKKKKKKKKKKKKKKKK", "..KKKKKKKKKKKKKKKKKKY.",
            "......KKKKKKKKKK....Y.", "......KKKKKKKKKK....YY", "......KKKKKKKKKK......"], {"K": (.15, .12, .22), "Y": GD}, 26, -10, 2),
 "beanie": ([".......WW.......", "......WWWW......", "....PPPPPPPP....", "..PPPPPPPPPPPP..", ".PPPPPPPPPPPPPP.",
             "PPPPPPPPPPPPPPPP", "WPWPWPWPWPWPWPWP", "PWPWPWPWPWPWPWPW"], {"P": (.55, .75, 1), "W": (1, 1, 1)}, 30, -10, 2),
 "nightcap": (["..................WW", ".................WWW", "...............BB...", ".............BBB....", "..........BBBBB.....",
               ".......BBBBBBBB.....", "....BBBBBBBBBBB.....", "..BBBBBBBBBBBBB.....", "WWWWWWWWWWWWWWWW...."],
              {"B": (.45, .55, .95), "W": (1, 1, 1)}, 28, -12, 2),
 "sprout": (["..GG..GG..", ".GGGG.GGGG", "..GG.GG...", "....GG....", "....G.....", "....G....."],
            {"G": (.35, .78, .4)}, 40, -10, 2),
})
OUTFIT_NAMES = [("auto", "✨ Tự động theo ngữ cảnh"), ("none", "Không đội gì"), ("santa", "Nón Noel"), ("crown", "Vương miện"),
                ("ears", "Tai mèo"), ("halo", "Hào quang thiên thần"), ("witch", "Nón phù thuỷ"), ("party", "Nón sinh nhật"),
                ("beret", "Mũ nồi hoạ sĩ"), ("beanie", "Mũ len"), ("nightcap", "Mũ ngủ"), ("grad", "Mũ tốt nghiệp"),
                ("flowers", "Vòng hoa"), ("mai", "Vòng hoa mai (Tết)"), ("hachimaki", "Băng đô tập trung"),
                ("umbrella", "Cầm dù"), ("sprout", "Mầm cây trên đầu"), ("shades", "Kính râm"), ("phones", "Tai nghe"), ("bow", "Nơ đỏ to")]

# ---- ngữ cảnh: ngày đặc biệt, thời tiết, giờ giấc, việc anh đang làm → bé tự chọn đồ ----
TET = {(2027, 2): range(5, 11), (2028, 1): range(25, 31), (2029, 2): range(12, 18), (2030, 2): range(2, 8)}
WEATHER = {"t": 0, "rain": False, "temp": None}
def weather_poll():
    def job():
        try:
            city = CFG.get("city")
            if not city: return                                   # chưa đặt thành phố → hông xem thời tiết
            j = json.load(urllib.request.urlopen("https://wttr.in/" + urllib.parse.quote(city) + "?format=j1", timeout=15))
            c = j["current_condition"][0]; code = int(c.get("weatherCode", 113))
            WEATHER.update(t=time.time(), temp=int(c.get("temp_C", 30)),
                           rain=code in (176, 263, 266, 281, 284, 293, 296, 299, 302, 305, 308, 311, 314, 353, 356, 359, 386, 389, 392, 200))
        except Exception: WEATHER["t"] = time.time() - 1500          # lỗi mạng: thử lại sau 5 phút
    threading.Thread(target=job, daemon=True).start(); return True

def context_now():
    """(đồ, tên ngữ cảnh) bé nên mặc lúc này."""
    d, mth, y = today(); hr = time.localtime().tm_hour
    if (y, mth) in TET and d in TET[(y, mth)]: return "mai", "tet"
    if (d, mth) == BIRTHDAY: return "party", "birthday"
    if mth == 12 and 20 <= d <= 26: return "santa", "xmas"
    if (d, mth) == (31, 10): return "witch", "halloween"
    if (d, mth) == (14, 2): return "bow", "valentine"
    if (d, mth) == (20, 11): return "grad", "teacher"
    if (d, mth) in ((31, 12), (1, 1)): return "party", "newyear"
    try:
        if bt.POMO["on"] and bt.POMO["phase"] == "work": return "hachimaki", "focus"
    except NameError: pass
    try:
        if bc.headphones_on(): return "phones", "music" if LYR.get("playing") else "headphones"   # cắm tai nghe thật → bé đeo
    except NameError: pass
    if WEATHER["rain"]: return "umbrella", "rain"
    if LYR.get("playing") and LYR.get("lines"): return "none", "music"
    if hr >= 23 or hr < 5: return "nightcap", "late"
    if WEATHER["temp"] is not None and WEATHER["temp"] <= 21: return "beanie", "cold"
    if mth == 12: return "santa", "xmas"
    return "none", "normal"

CTX = {"last": None, "said": 0}
def context_tick():
    """Đổi ngữ cảnh thì bé nói một câu; lâu lâu nói thêm câu theo ngữ cảnh."""
    if PET.get("outfit", "auto") != "auto": return True
    _, ctx = context_now(); now = time.time()
    quiet = S["mode"] not in ("idle", "hop") or (LYR.get("playing") and LYR.get("lines"))
    if ctx != CTX["last"]:
        first = CTX["last"] is None; CTX["last"] = ctx
        if not first and not quiet and ctx in CTX_LINES:
            S["spin"] = 20; talk(random.choice(CTX_LINES[ctx]["on"]), 120); set_mode("emote", 60); CTX["said"] = now
    elif TALK and not quiet and ctx in CTX_LINES and now - CTX["said"] > 900 and random.random() < .05:
        talk(random.choice(CTX_LINES[ctx]["idle"]), 110); set_mode("emote", 50); CTX["said"] = now
    return True

def draw_outfit(cr, w, h):
    o = PET.get("outfit", "auto")
    if o == "auto": o = context_now()[0]
    if o == "none": return
    if o == "santa": draw_hat(cr, -h); return
    cr.save(); cr.translate(-w / 2, -h)                         # từ đây là toạ độ pixel của sprite (98×74)
    if o == "ears":
        art, col, _, _, px = OUTFITS["ears"]; grid(cr, art, col, 18, -6, px); grid(cr, art, col, 58, -6, px)
    elif o in OUTFITS:
        art, col, x, y, px = OUTFITS[o]; grid(cr, art, col, x, y, px)
    elif o in ("flowers", "mai"):                                # vòng hoa trên đầu
        cols = [(1, .82, .3)] * 6 if o == "mai" else [(1, .55, .75), (1, .9, .4), (.7, .6, 1), (1, .55, .75), (1, 1, 1), (.7, .6, 1)]
        for i in range(6):
            x0, y0 = 16 + i * 12, (2 if i in (0, 5) else -2 if i in (1, 4) else -4)
            cr.set_source_rgb(.35, .7, .4); cr.rectangle(x0 + 6, y0 + 6, 6, 2); cr.fill()
            cr.set_source_rgb(*cols[i]); cr.rectangle(x0 + 2, y0, 4, 8); cr.rectangle(x0, y0 + 2, 8, 4); cr.fill()
            cr.set_source_rgb(*((.95, .45, .2) if o == "mai" else (1, .95, .6))); cr.rectangle(x0 + 3, y0 + 3, 2, 2); cr.fill()
    elif o == "hachimaki":                                      # băng đô trắng chấm đỏ
        cr.set_source_rgb(1, 1, 1); cr.rectangle(8, 18, 82, 6); cr.fill()
        cr.set_source_rgb(.85, .85, .9); cr.rectangle(8, 23, 82, 1); cr.fill()
        cr.set_source_rgb(.9, .15, .25); cr.rectangle(44, 18, 8, 6); cr.rectangle(46, 17, 4, 8); cr.fill()
        wav = int(math.sin(S["clock"] / 5) * 2)
        cr.set_source_rgb(1, 1, 1); cr.rectangle(88, 20, 10, 3); cr.rectangle(94, 23 + wav, 8, 3); cr.rectangle(90, 24, 6, 3); cr.fill()
    elif o == "umbrella":                                       # dù hồng che trên đầu, mưa rơi hai bên
        cx, top = 48, -40
        for j in range(10):
            half = 6 + j * 4; seg = (1, .55, .78) if j % 2 == 0 else (1, .75, .88)
            cr.set_source_rgb(*seg); cr.rectangle(cx - half, top + j * 2, half * 2, 2); cr.fill()
        cr.set_source_rgb(.6, .2, .45)
        for k in range(-2, 3): cr.rectangle(cx + k * 10 - 1, top + 20, 3, 2)
        cr.fill(); cr.rectangle(cx - 1, top - 4, 2, 4); cr.rectangle(cx + 34, top + 18, 2, 34); cr.rectangle(cx + 30, top + 50, 6, 2); cr.fill()
        if WEATHER["rain"]:
            cr.set_source_rgba(.5, .7, 1, .8)
            for k in range(6):
                ph = (S["clock"] / 20 + k * .37) % 1; xx = [-6, 4, 92, 100, -2, 96][k]
                cr.rectangle(xx, top + 24 + ph * 60, 1, 4); cr.fill()
    elif o == "halo":
        bob = math.sin(S["clock"] / 8) * 1.5
        for (r, c, a) in ((5, (1, .95, .6), .35), (3, (1, .85, .3), 1), (1, (1, 1, .9), 1)):
            cr.save(); cr.translate(47, -9 + bob); cr.scale(19, 4.5); cr.arc(0, 0, 1, 0, 2 * math.pi); cr.restore()
            cr.set_source_rgba(*c, a); cr.set_line_width(r * .6); cr.stroke()
    elif o == "shades":
        cr.set_source_rgb(.08, .05, .12)
        cr.rectangle(17, 34, 15, 9); cr.rectangle(48, 34, 15, 9); cr.rectangle(31, 36, 18, 2); cr.fill()
        cr.set_source_rgb(.55, .45, .75); cr.rectangle(19, 35, 4, 2); cr.rectangle(50, 35, 4, 2); cr.fill()
    elif o == "phones":
        cr.set_source_rgb(*K_); cr.rectangle(10, -2, 76, 5); cr.rectangle(8, 0, 5, 34); cr.rectangle(83, 0, 5, 34); cr.fill()
        cr.set_source_rgb(1, .6, .8); cr.rectangle(11, -1, 74, 3); cr.fill()
        for x in (2, 80):
            cr.set_source_rgb(*K_); cr.rectangle(x, 28, 16, 22); cr.fill()
            cr.set_source_rgb(1, .6, .8); cr.rectangle(x + 2, 30, 12, 18); cr.fill()
            cr.set_source_rgb(1, .85, .93); cr.rectangle(x + 4, 32, 4, 6); cr.fill()
    cr.restore()

def set_outfit(o):
    PET["outfit"] = o; save_pet(); S["spin"] = 20; S["face"] = "wink_000"
    talk(random.choice(["Đẹp hông anh?", "Bé hợp đồ này ghê~", "Ehehe, xinh chưa~"]), 60); set_mode("emote", 50)

# ---------------- bé hát (nhạc chiptune tự làm) ----------------
SONGS = {
 "vui": dict(bpm=150, notes=[72, 74, 76, 79, 76, 74, 72, 74, 76, 76, 79, 81, 79, 76, 74, 72, 74, 74, 76, 74, 72, 69, 67, 69, 72, 74, 76, 79, 81, 79, 76, 72] * 2,
             lyrics=["La la la~ bé là thiên thần~", "Internet Angel nè~", "Anh ơi nhìn bé đi~", "Follower tăng vèo vèo~",
                     "Kashikoma kashikoma~", "Cả thế giới xem bé hát~", "Thả tim cho bé nha~", "La la lá la la~"]),
 "banh": dict(bpm=132, notes=[67, 72, 72, 74, 76, 72, 74, 72, 69, 72, 72, 74, 76, 79, 76, 74, 67, 72, 72, 74, 76, 72, 74, 76, 79, 76, 74, 72, 74, 72, 0, 0] * 2,
              lyrics=["Bánh dâu ngọt ngào~", "Măm măm cả ngày~", "Kem tươi trên đầu~", "Anh mua thêm nha~",
                      "Một cái chưa đủ~", "Hai cái mới vui~", "Bé ăn hết luôn~", "Hông chừa anh đâu~"]),
 "ru": dict(bpm=96, notes=[76, 74, 72, 74, 76, 76, 76, 0, 74, 74, 74, 0, 76, 79, 79, 0, 76, 74, 72, 74, 76, 76, 76, 72, 74, 74, 76, 74, 72, 0, 0, 0],
            lyrics=["Ngủ ngoan anh ơi~", "Trăng lên cao rồi~", "Tắt máy đi nha~", "Mai mình chơi tiếp~"]),
}
def make_song(name):
    path = os.path.join(nen.CACHE, f"song_{name}.wav")
    if os.path.exists(path): return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sg = SONGS[name]; sr = 22050; step = 60 / sg["bpm"] / 2; n = int(sr * step)
    bass = [48, 45, 41, 43]; out = bytearray()
    for i, note in enumerate(sg["notes"]):
        f = 440 * 2 ** ((note - 69) / 12) if note else 0
        b = 440 * 2 ** ((bass[(i // 8) % 4] - 69) / 12)
        for k in range(n):
            t = k / sr; env = max(0, 1 - k / n * .9)
            v = 0
            if f: v += (.16 if (t * f) % 1 < .25 else -.16) * env           # sóng vuông kiểu máy game
            v += (2 * abs(2 * ((t * b) % 1) - 1) - 1) * .12                  # bass tam giác
            out += struct.pack("<h", int(max(-1, min(1, v)) * 32000))
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(bytes(out))
    return path

def sing(name=None):
    if S["mode"] in ("drag", "fly", "fall"): return
    name = name or ("ru" if period() in ("late", "night") else random.choice(["vui", "banh"]))
    sg = SONGS[name]; step = 60 / sg["bpm"] / 2; dur = len(sg["notes"]) * step
    p = make_song(name)
    if SOUND and nen.can_play():
        S["song_p"] = nen.play(p)
    S["song"] = dict(name=name, t0=time.time(), dur=dur, step=step); fx("note", int(dur * FPS)); set_mode("sing", int(dur * FPS))

def sing_step():
    sg = S.get("song")
    if not sg: set_mode("idle", 60); return
    el = time.time() - sg["t0"]; beat = int(el / sg["step"])
    lyr = SONGS[sg["name"]]["lyrics"]; li = min(len(lyr) - 1, int(el / (sg["dur"] / len(lyr))))
    if S["bubble"] != "♪ " + lyr[li]: S["bubble"] = "♪ " + lyr[li]; S["bubble_t"] = 999; S["stamp"] = None
    ph = (el / sg["step"]) % 1
    S["y"] = int(S["ground"] - abs(math.sin(math.pi * ph)) * (4 if sg["name"] == "ru" else 9))
    if beat % 8 == 0 and ph < .2: face_to(-S["dirx"])
    S["face"] = ("idle_001" if sg["name"] == "ru" else ["smile_000", "smile_001", "wink_000", "smile_002"][(beat // 2) % 4])
    if el > sg["dur"]:
        S["y"] = S["ground"]; S["song"] = None; S["bubble_t"] = 0
        talk(random.choice(["Hay hông anh?", "Vỗ tay đi~", "Bé hát hay nhất!"]), 60); fx("hearts", 60); set_mode("emote", 60)

def stop_song():
    p = S.get("song_p")
    if p and p.poll() is None: p.terminate()
    S["song"] = None; S["bubble_t"] = 0; S["y"] = S["ground"]

# ---------------- hát theo bài anh đang nghe ----------------
# Lời bài hát lấy lúc chạy từ LRCLIB (lrclib.net — kho lời có mốc thời gian, miễn phí), lưu tạm trong ~/.cache.
LYR = {"key": None, "lines": [], "roma": [], "jp": False, "pos": 0.0, "pos_t": 0.0, "playing": False, "idx": -1, "title": ""}
LYR_DIR = os.path.join(nen.CACHE, "lyrics")
JP_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af\u1100-\u11ff\u3130-\u318f]")   # chữ cần phiên âm
KANA_RE = re.compile(r"[\u3040-\u30ff]"); HANGUL_RE = re.compile(r"[\uac00-\ud7af\u1100-\u11ff\u3130-\u318f]")
HAN_RE = re.compile(r"[\u4e00-\u9fff]")
_ko = _zh = None
def romanize_ko(t):
    """Tiếng Hàn → phiên âm Latinh (Revised Romanization)."""
    global _ko
    if _ko is None:
        _venv_path()
        try: from korean_romanizer.romanizer import Romanizer; _ko = Romanizer
        except Exception as e: klog(f"thiếu korean-romanizer: {e}"); _ko = False
    if not _ko: return ""
    try:
        return re.sub(r"\s+", " ", " ".join(_ko(part).romanize() if HANGUL_RE.search(part) else part
                                          for part in re.split(r"(\s+)", t))).strip()
    except Exception: return ""
def romanize_zh(t):
    """Tiếng Trung → pinyin có dấu thanh."""
    global _zh
    if _zh is None:
        _venv_path()
        try: import pypinyin; _zh = pypinyin
        except Exception as e: klog(f"thiếu pypinyin: {e}"); _zh = False
    if not _zh: return ""
    try:
        out = []
        for seg in re.findall(r"[\u4e00-\u9fff]+|[^\u4e00-\u9fff]+", t):
            out.append(" ".join(x[0] for x in _zh.pinyin(seg, style=_zh.Style.TONE)) if HAN_RE.search(seg) else seg)
        return re.sub(r"\s+", " ", " ".join(out)).strip()
    except Exception: return ""
def romanize_lines(lines):
    """Phiên âm cả bài: có kana → Nhật (cutlet); có hangul → Hàn; chỉ có chữ Hán → Trung (pinyin)."""
    texts = [x for _, x in lines]
    if not any(JP_RE.search(x) for x in texts): return False, []
    jp_song = any(KANA_RE.search(x) for x in texts)
    out = []
    for x in texts:
        if HANGUL_RE.search(x): out.append(romanize_ko(x))
        elif HAN_RE.search(x) or KANA_RE.search(x): out.append(romaji(x) if jp_song else romanize_zh(x))
        else: out.append("")
    return True, out
_kks = None
def _venv_path():
    for pth in nen.venv_sites():
        if pth not in sys.path: sys.path.append(pth)

def romaji(t):
    """cutlet (đọc theo từ điển UniDic, chuẩn hơn nhiều) → pykakasi nếu thiếu."""
    global _kks
    if _kks is None:
        _venv_path()
        try:
            import cutlet; c = cutlet.Cutlet(); c.use_foreign_spelling = False; _kks = ("cutlet", c)
        except Exception as e:
            print("cutlet lỗi:", e)
            try: import pykakasi; _kks = ("kakasi", pykakasi.kakasi())
            except Exception: _kks = False
    if not _kks: return ""
    try:
        if _kks[0] == "cutlet": return _kks[1].romaji(t)
        return " ".join(x["hepburn"] for x in _kks[1].convert(t) if x["hepburn"].strip())
    except Exception: return ""

LABELS = re.compile(r"(?i)hybe|1thek|smtown|jyp|yg ?ent|stone music|mnet|m2|kbs|sbs|mbc|starship|cube|pledis|bighit|big hit|"
                    r"source music|adora|ador|belift|koz|rbw|woollim|wakeone|genie|kakao|warner|sony music|universal music|"
                    r"spinnin|ultra music|trapnation|proximity|topic music|lyrics?$|\bmusic$|records?$|entertainment")
def clean_song(artist, title):
    q = re.search(r"['‘’\"“”]([^'‘’\"“”]{1,60})['‘’\"“”]", title)    # MV Hàn/Nhật hay ghi: CORTIS 'REDRED' Official MV
    if q and not re.search(r"\s[-–—|]\s", title):
        before = re.sub(r"[\(\[（【][^\)\]）】]*[\)\]）】]", " ", title[:q.start()]).strip(" -|·_~:")
        a0 = before if before else (artist or "")
        if LABELS.search(artist or "") or not artist: artist = a0
        elif before: artist = before
        title = q.group(1)
    if LABELS.search(artist or ""): artist = ""                    # kênh của công ty/label hông phải ca sĩ
    t = re.sub(r"[\(\[【（][^\)\]】）]*[\)\]】）]", " ", title)
    t = re.sub(r"(?i)\b(official|music video|lyric video|lyrics?|mv|pv|audio|hd|4k|full ver\.?|cover)\b", " ", t)
    a = re.sub(r"(?i)\s*-\s*topic$|vevo$|official$|\s*channel$|チャンネル$|\s*公式$", "", artist or "").strip()
    for sep in (" - ", " – ", " — ", " / ", "／", " | "):
        if sep in t:
            l, r = [x.strip() for x in t.split(sep, 1)]
            ch = re.sub(r"[\s\W_]+", "", a.lower())
            nl, nr = re.sub(r"[\s\W_]+", "", l.lower()), re.sub(r"[\s\W_]+", "", r.lower())
            if ch and (ch in nr or nr in ch) and nr: a, t = r, l            # "Tên bài - Ca sĩ" (kiểu MV Việt)
            else: a, t = l, r                                            # "Ca sĩ - Tên bài"
            break
    a = re.split(r"\s*[|｜]\s*", a)[0]
    t = re.sub(r"^\s*\d{1,3}\s*[.\-_)]\s*", "", t)               # bỏ số thứ tự "06. "
    m = re.search(r"「([^」]+)」|『([^』]+)』", title)
    if m: t = m.group(1) or m.group(2)
    t = re.sub(r"(?i)\s+\b(feat|ft)\b\.?\s.*$", "", t)
    t = re.sub(r"(?i)\s*\(?\b(prod|produced)\b.*$", "", t)
    a = re.sub(r"(?i)\s+\b(feat|ft|x|&|with)\b\.?\s.*$", "", a)               # chỉ giữ ca sĩ chính
    return a.strip(" -·,"), re.sub(r"\s+", " ", t).strip(" -·'‘’\"“”")

def lrclib(params):
    req = urllib.request.Request("https://lrclib.net/api/search?" + urllib.parse.urlencode(params),
                                 headers={"User-Agent": "nso-desktop-pet (personal desktop pet)"})
    return json.load(urllib.request.urlopen(req, timeout=10))

def parse_lrc(txt):
    out = []; off = re.search(r"\[offset:\s*([+-]?\d+)\]", txt, re.I); off = int(off.group(1)) / 1000 if off else 0
    for ln in txt.splitlines():
        ts = re.findall(r"\[(\d+):(\d+(?:\.\d+)?)\]", ln); body = re.sub(r"\[[^\]]*\]", "", ln).strip()
        for mm, ss in ts: out.append((max(0, int(mm) * 60 + float(ss) - off), body))
    return sorted(out)

# Nhạc trong máy để tìm lời (file .lrc đi kèm hoặc lời gắn trong tag). Thêm thư mục khác vào đây nếu cần.
MUSIC_DIRS = CFG.get("music_dirs") or ["~/Music", "~/Nhạc"]                       # đổi trong config.json
LYRICS_DIRS = CFG.get("lyrics_dirs") or ["~/Lyrics", os.path.join(nen.CONF, "lyrics")]   # kho lời .lrc / .txt
LYR_EXT = (".lrc", ".txt", ".srt")
AUDIO_EXT = (".mp3", ".flac", ".m4a", ".ogg", ".opus", ".wav", ".aac", ".wma", ".alac", ".ape")
IDX_FILE = os.path.join(LYR_DIR, "_thu-vien.json")
LIB = {"ready": False, "songs": []}

def norm(x):
    x = re.sub(r"[\(\[【（][^\)\]】）]*[\)\]】）]", " ", (x or "").lower())
    return re.sub(r"[\s\W_]+", "", x)

def _mutagen():
    try: import mutagen; return mutagen
    except ImportError:
        sys.path += nen.venv_sites()
        try: import mutagen; return mutagen
        except ImportError: return None

def tags_of(path):
    mg = _mutagen(); title = artist = ""
    if mg:
        try:
            f = mg.File(path, easy=True)
            if f and f.tags:
                title = (f.tags.get("title") or [""])[0]; artist = (f.tags.get("artist") or [""])[0]
        except Exception: pass
    if not title:                                            # không có tag thì đoán từ tên file "Ca sĩ - Bài"
        base = re.sub(r"^\d+[\s.\-_]+", "", os.path.splitext(os.path.basename(path))[0])
        if " - " in base: artist, title = [x.strip() for x in base.split(" - ", 1)]
        else: title = base
    return title, artist

def build_library():
    os.makedirs(LYR_DIR, exist_ok=True)
    try: old = {s_["path"]: s_ for s_ in json.load(open(IDX_FILE))}
    except Exception: old = {}
    songs = []
    for d in MUSIC_DIRS:
        d = os.path.expanduser(d)
        if not os.path.isdir(d): continue
        for root, _dirs, files in os.walk(d):
            for fn in files:
                if not fn.lower().endswith(AUDIO_EXT): continue
                pth = os.path.join(root, fn)
                try: mt = os.path.getmtime(pth)
                except OSError: continue
                o = old.get(pth)
                if o and o.get("mt") == mt: songs.append(o); continue
                t, a = tags_of(pth); songs.append({"path": pth, "mt": mt, "t": norm(t), "a": norm(a), "f": norm(os.path.splitext(fn)[0])})
    lyr = []
    for d in LYRICS_DIRS:
        d = os.path.expanduser(d)
        if not os.path.isdir(d): continue
        for root, _dirs, files in os.walk(d):
            for fn in files:
                if not fn.lower().endswith(LYR_EXT) or re.search(r"\.(vi|vie|dich)\.", fn.lower()): continue
                pth = os.path.join(root, fn)
                try:
                    with open(pth, encoding="utf-8", errors="ignore") as fh: head = fh.read(1500)
                except OSError: continue
                ti = re.search(r"\[ti:([^\]]*)\]", head, re.I); ar = re.search(r"\[ar:([^\]]*)\]", head, re.I)
                base = os.path.splitext(fn)[0]; t, a = (ti.group(1) if ti else ""), (ar.group(1) if ar else "")
                if not t:
                    b2 = re.sub(r"^\d+[\s.\-_]+", "", base)
                    if " - " in b2: a2, t = [x.strip() for x in b2.split(" - ", 1)]; a = a or a2
                    else: t = b2
                lyr.append({"path": pth, "t": norm(t), "a": norm(a), "f": norm(base)})
    LIB["lyrics"] = lyr
    LIB["songs"] = songs; LIB["ready"] = True
    try: json.dump(songs, open(IDX_FILE, "w"), ensure_ascii=False)
    except Exception: pass
    print(f"karaoke: thư viện {len(songs)} bài, {len(lyr)} file lời")

def find_local(artist, title, pool="songs"):
    a, t = clean_song(artist, title); nt, na = norm(t), norm(a)
    if not nt: return None
    best = None
    for s_ in LIB.get(pool, []):
        sc = 0
        if s_["t"] == nt: sc = 3
        elif nt in s_["f"] or (s_["t"] and (nt in s_["t"] or s_["t"] in nt) and len(s_["t"]) > 2): sc = 2
        if not sc: continue
        a_ok = na and (na in s_["a"] or na in s_["f"] or (s_["a"] and s_["a"] in na))
        if na and not a_ok and (s_["a"] or len(s_["f"]) > len(nt) + 3): continue   # biết ca sĩ mà file của người khác → bỏ
        if a_ok: sc += 2
        if not best or sc > best[0]: best = (sc, s_["path"])
    return best[1] if best and best[0] >= 3 else None

def lyrics_from_file(path):
    """Lời từ file .lrc cùng tên, hoặc lời gắn sẵn trong tag (USLT/SYLT, LYRICS, ©lyr)."""
    base = os.path.splitext(path)[0]
    for ext in (".lrc", ".LRC", ".txt"):
        if os.path.exists(base + ext):
            try: return open(base + ext, encoding="utf-8", errors="ignore").read()
            except Exception: pass
    mg = _mutagen()
    if not mg: return None
    try:
        f = mg.File(path)
        if not f or not f.tags: return None
        tg = f.tags
        if hasattr(tg, "getall"):                            # ID3 (mp3)
            for fr in tg.getall("SYLT"):
                pts = [(ms / 1000, txt) for txt, ms in fr.text if fr.format == 2]
                if pts: return "\n".join(f"[{int(t // 60):02d}:{t % 60:05.2f}]{x.strip()}" for t, x in pts)
            for fr in tg.getall("USLT"):
                if str(fr.text).strip(): return str(fr.text)
            for fr in tg.getall("TXXX"):
                if "lyric" in fr.desc.lower(): return str(fr.text[0])
        for k in ("lyrics", "LYRICS", "unsyncedlyrics", "UNSYNCEDLYRICS", "\xa9lyr", "SYNCEDLYRICS", "syncedlyrics"):
            if k in tg:
                v = tg[k]; v = v[0] if isinstance(v, list) else v
                if str(v).strip(): return str(v)
    except Exception as e: print("tag lyrics:", e)
    return None

TRANS_DIR = os.path.join(nen.CONF, "loi-dich")      # anh tự để lời dịch: "<Ca sĩ> - <Tên bài>.lrc" (hoặc .txt)
def find_translation(artist, title, path=None):
    """Lời dịch tiếng Việt do anh tự có: file cạnh bài nhạc (*.vi.lrc / *.vi.txt) hoặc trong ~/.config/nso-desktop-pet/loi-dich/."""
    cands = []
    if path:
        b = os.path.splitext(path)[0]; cands += [b + e for e in (".vi.lrc", ".vi.txt", ".vie.lrc", ".dich.lrc", ".dich.txt")]
    a, t = clean_song(artist, title)
    if os.path.isdir(TRANS_DIR):
        na, nt = norm(a), norm(t)
        for fn in os.listdir(TRANS_DIR):
            n = norm(os.path.splitext(fn)[0])
            if nt and nt in n and (not na or na in n or len(nt) > 4): cands.append(os.path.join(TRANS_DIR, fn))
    for c in cands:
        if os.path.exists(c):
            try: return open(c, encoding="utf-8", errors="ignore").read()
            except Exception: pass
    return None

def align_trans(lines, text):
    """Ghép lời dịch vào từng câu: theo mốc giờ nếu có, không thì theo thứ tự dòng."""
    if not text: return []
    if re.search(r"\[\d+:\d+", text):
        tl = parse_lrc(text); out = []
        for t0, _ in lines:
            best = min(tl, key=lambda x: abs(x[0] - t0)) if tl else None
            out.append(best[1] if best and abs(best[0] - t0) < 1.5 else "")
        return out
    tl = [x.strip() for x in text.splitlines() if x.strip()]
    body = [i for i, (_, x) in enumerate(lines) if x.strip()]; out = [""] * len(lines)
    for k, i in enumerate(body):
        if k < len(tl): out[i] = tl[k]
    return out

def good_lyrics(lines):
    """Lọc lời rác (tên file, mô tả, ký tự lạ…): phải có đủ câu và ra dáng lời bài hát."""
    body = [re.sub(r"[\x00-\x1f\x7f-\x9f\ufffd]", "", x).strip() for _, x in lines]
    body = [x for x in body if x]
    if len(body) < 6: return False
    if len(set(body)) < 4: return False
    if sum(len(x) for x in body) / len(body) < 3: return False
    return True

def spread(text, dur):
    """Lời không có mốc giờ: rải đều theo độ dài bài (gần đúng)."""
    ls = [x.strip() for x in text.splitlines() if x.strip()]
    if not ls: return []
    dur = dur or 210; start, end = dur * .07, dur * .93
    w = [max(4, len(x)) for x in ls]; tot = sum(w); t = start; out = []
    for x, ww in zip(ls, w): out.append((t, x)); t += (end - start) * ww / tot
    return out

def to_lines(text, dur):
    if not text: return [], False
    if re.search(r"\[\d+:\d+(?:\.\d+)?\]", text): return parse_lrc(text), False
    return spread(text, dur), True

def fetch_lyrics(artist, title, dur, url=""):
    """Thứ tự: file đang phát → thư viện nhạc trong máy → LRCLIB (khớp chính xác → tìm kiếm) → lời không mốc giờ."""
    os.makedirs(LYR_DIR, exist_ok=True)
    f = os.path.join(LYR_DIR, f"v4_{PET.get('lrc_pick', {}).get(f'{artist}|{title}', 0)}_" + re.sub(r"[^\w]+", "_", f"{artist}_{title}")[:120] + ".json")
    if os.path.exists(f):
        try:
            c = json.load(open(f))
            if c.get("lines"): return [tuple(x) for x in c["lines"]], c.get("approx", False), c.get("src", "")
        except Exception: pass
    lines, approx, src = [], False, ""
    path = urllib.parse.unquote(url[7:]) if url.startswith("file://") else None
    if not path or not os.path.exists(path): path = find_local(artist, title) if LIB["ready"] else None
    LYR["path"] = path
    if path:
        lines, approx = to_lines(lyrics_from_file(path), dur); src = "nhạc trong máy"
        if lines and not good_lyrics(lines): klog(f"bỏ lời rác trong {os.path.basename(path)}"); lines = []
    if not lines and LIB["ready"]:                                   # kho lời anh tự làm
        lp = find_local(artist, title, "lyrics")
        if lp:
            try:
                txt = open(lp, encoding="utf-8", errors="ignore").read()
                if lp.lower().endswith(".srt"):                      # phụ đề .srt → đổi sang dạng lrc
                    txt = "\n".join(f"[{int(h) * 60 + int(m):02d}:{int(sec):02d}.{ms[:2]}]{body.strip()}" for h, m, sec, ms, body in
                                    re.findall(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->[^\n]*\n(.*?)(?:\n\n|\Z)", txt, re.S))
                lines, approx = to_lines(txt, dur); src = "kho lời của anh"
                if lines and not good_lyrics(lines): lines = []
            except Exception as e: print("kho lời:", e)
    local = (lines, approx, src) if lines and approx else None       # lời trong máy mà hông có mốc giờ → thử LRCLIB trước
    if local: lines = []
    if not lines:
        a, t = clean_song(artist, title); res = []; plain = None
        try:
            if a and t and dur:
                try:
                    q = urllib.parse.urlencode({"track_name": t, "artist_name": a, "duration": int(dur)})
                    r = json.load(urllib.request.urlopen(urllib.request.Request("https://lrclib.net/api/get?" + q,
                        headers={"User-Agent": "nso-desktop-pet (personal desktop pet)"}), timeout=10))
                    res = [r]
                except Exception: res = []
            if not any(x.get("syncedLyrics") for x in res):
                for prm in ({"track_name": t, "artist_name": a} if a else None, {"q": f"{a} {t}".strip()}, {"track_name": t}, {"q": t}):
                    if prm and t: res = lrclib(prm)
                    if any(x.get("syncedLyrics") for x in res): break
        except Exception as e: print("lrclib:", e)
        nt, na = norm(t), norm(a)
        def score(r):                                     # tên bài phải khớp; ca sĩ khớp thì được ưu tiên
            rt, ra = norm(r.get("trackName")), norm(r.get("artistName"))
            if not nt or not rt or not (nt in rt or rt in nt) or (r.get("duration") or 0) < 30: return -1
            return 2 if (not na or not ra or na in ra or ra in na or ra in nt) else 1
        res = [r for r in res if score(r) >= 0]
        if any(score(r) == 2 for r in res): res = [r for r in res if score(r) == 2]
        elif len({norm(r.get("artistName")) for r in res}) > 2: res = []   # tên bài trùng nhiều ca sĩ khác nhau → hông đoán bừa
        res.sort(key=lambda r: (abs((r.get("duration") or 0) - dur) if dur else 0))
        ok = res                                     # MV hay dài hơn bản gốc → hông loại theo độ dài nữa, Shazam lo phần khớp giờ
        syns = [r for r in ok if r.get("syncedLyrics")]
        pick = PET.get("lrc_pick", {}).get(f"{artist}|{title}", 0)
        syn = syns[pick % len(syns)] if syns else None
        LYR["alts"] = len(syns)
        if syn: lines = parse_lrc(syn["syncedLyrics"]); src = "LRCLIB"
        else:
            plain = next((r.get("plainLyrics") for r in ok if r.get("plainLyrics")), None)
            if plain: lines, approx, src = spread(plain, dur), True, "LRCLIB (không mốc giờ)"
    if lines and not good_lyrics(lines): lines = []
    if local and (not lines or approx): lines, approx, src = local    # LRCLIB cũng hông có mốc giờ → dùng lại lời trong máy
    if lines:
        try: json.dump({"lines": lines, "approx": approx, "src": src}, open(f, "w"), ensure_ascii=False)
        except Exception: pass
    return lines, approx, src

KLOG = os.path.join(nen.CACHE, "karaoke.log")
def klog(msg):
    try:
        os.makedirs(os.path.dirname(KLOG), exist_ok=True)
        with open(KLOG, "a") as f: f.write(time.strftime("%d/%m %H:%M:%S ") + str(msg)[:300] + "\n")
    except Exception: pass

def load_song(key, artist, title, dur, url):
    """Tìm lời ở luồng riêng để việc theo dõi nhạc hông bị khựng."""
    try:
        lines, approx, src = fetch_lyrics(artist, title, dur, url)
        if LYR["key"] != key: return
        try: trans = align_trans(lines, find_translation(artist, title, LYR.get("path")))
        except Exception: trans = []
        jp, roma = romanize_lines(lines)
        if LYR["key"] != key: return
        LYR.update(approx=approx, src=src, trans=trans, roma=roma, jp=jp, lines=lines, loading=False)
        if lines and PET.get("k_mood", True): song_mood(key, artist, title)
        klog(f"lời: {title} → {len(lines)} câu ({src or 'không có'})")
        GLib.idle_add(lyr_found, bool(lines), artist, title)
    except Exception as e: klog(f"tải lời lỗi: {e}"); LYR["loading"] = False

BROWSERS = re.compile(r"(?i)firefox|zen|chrom|vivaldi|brave|edge|opera|plasma-browser|epiphany|falkon|librewolf|floorp")
OK_SITES = re.compile(r"(?i)^https?://([a-z0-9-]+\.)*(youtube\.com|youtu\.be|music\.youtube\.com|spotify\.com)(/|$)")
def source_ok(player, url, title):
    """Chỉ hát theo YouTube, YouTube Music, Spotify và app nghe nhạc; Facebook/TikTok/web khác thì bỏ qua."""
    if not BROWSERS.search(player or ""): return True          # Spotify app, VLC, Rhythmbox, mpv… → luôn được
    if url: return bool(OK_SITES.match(url))
    try:                                                     # trình duyệt hông báo link → xem tiêu đề cửa sổ
        wins = nen.W().window_titles() if WIN else subprocess.run(["wmctrl", "-l"], capture_output=True, text=True, timeout=2).stdout
    except Exception: wins = ""
    t = (title or "")[:40].lower()
    for ln in wins.splitlines():
        low = ln.lower()
        if t and t in low: return bool(re.search(r"youtube|spotify", low))
    return bool(re.search(r"(?i)youtube|spotify", wins)) and not re.search(r"(?i)facebook|tiktok|instagram", wins)

def lyr_poll(gen=0):
    if gen == 0:
        try: build_library()
        except Exception as e: print("thư viện:", e)
    last_scan = time.time()
    while LYR.get("gen", 0) == gen:
        LYR["hb"] = time.time()
        if time.time() - last_scan > 1800:
            last_scan = time.time()
            try: build_library()
            except Exception: pass
        time.sleep(1.5)
        if not PET.get("karaoke", True) or not (nen.W().media_available() if WIN else shutil.which("playerctl")):
            LYR["playing"] = False; continue
        try:
            if WIN: rows = nen.W().media_rows()                     # Windows: GlobalSystemMediaTransportControls
            else:
                out = subprocess.run(["playerctl", "-a", "metadata", "--format",
                                      "{{playerName}}\t{{status}}\t{{artist}}\t{{title}}\t{{mpris:length}}\t{{xesam:url}}"],
                                     capture_output=True, text=True, timeout=3).stdout
                rows = [r.split("\t") for r in out.splitlines() if r.count("\t") >= 4]
            ok_rows = [r for r in rows if source_ok(r[0], r[5] if len(r) > 5 else "", r[3])]
            if rows and not ok_rows and any(r[1] == "Playing" for r in rows):
                if LYR.get("blocked") != rows[0][3]: LYR["blocked"] = rows[0][3]; klog(f"bỏ qua nguồn hông hỗ trợ: {rows[0][0]}")
            rows = ok_rows
            cur = next((r for r in rows if r[1] == "Playing"), None)
            if not cur:
                paused = any(r[1] == "Paused" and f"{r[2]}|{r[3]}" == LYR.get("key") for r in rows)
                LYR["missing"] = LYR.get("missing", 0) + 1
                if paused or LYR["missing"] >= 4: LYR["playing"] = False      # chỉ dừng khi thật sự tạm dừng
                continue
            name, _, artist, title, length = cur[:5]; url = cur[5] if len(cur) > 5 else ""
            p = nen.W().media_position(name) if WIN else \
                subprocess.run(["playerctl", "-p", name, "position"], capture_output=True, text=True, timeout=3).stdout.strip()
            now = time.time()
            if p:
                raw = float(p)
                # Trình duyệt (Zen/Firefox) hay báo vị trí đứng yên, có khi chỉ nhích vài phần triệu giây
                # → coi như số cũ, bỏ qua, bé tự đếm tiếp theo đồng hồ
                prev = LYR.get("raw")
                if prev is None or abs(raw - prev) >= .25:
                    LYR["raw"] = raw
                    if not LYR.get("pos_t"): LYR["pos"] = raw; LYR["pos_t"] = now
                    else:
                        pred = LYR["pos"] + (now - LYR["pos_t"]); diff = raw - pred
                        if abs(diff) > 2.5:
                            # Có thể anh tua bài, cũng có thể trình duyệt báo số rác.
                            # Tua thật thì lần đọc sau vị trí chạy tiếp đều từ chỗ mới → lúc đó mới tin.
                            c = LYR.get("seek_cand")
                            if c and abs(c[0] + (now - c[1]) - raw) < 1.0:
                                LYR["seek_cand"] = None
                                LYR["pos"] = raw; LYR["pos_t"] = now; LYR["resync_at"] = now + 2; LYR["seek_t"] = now
                                if LYR.get("anchor") and abs(diff) > 6:  # tua xa thật → dời mốc liền cho đỡ trễ
                                    a_pc, a_off, sk = LYR["anchor"]; LYR["anchor"] = (a_pc, a_off + diff, sk)
                                    klog(f"tua {diff:+.0f}s")
                            else:
                                if not c: klog(f"vị trí nhảy {diff:+.0f}s → chờ xác nhận / nhờ Shazam")
                                LYR["seek_cand"] = (raw, now); LYR["seek_t"] = now
                                LYR["resync_at"] = min(LYR.get("resync_at") or now + 2, now + 2)   # Shazam nghe lại cho chắc
                        else:
                            LYR["seek_cand"] = None
                            if abs(diff) > .35:                              # lệch vừa → kéo từ từ, hông giật
                                LYR["pos"] = pred + diff * .3; LYR["pos_t"] = now
                            # lệch < 0.35s: bỏ qua, cứ chạy theo đồng hồ cho mượt
            LYR["missing"] = 0
            LYR["playing"] = True
            key = f"{artist}|{title}"
            if key == LYR["key"]: LYR["cand"] = None; continue
            if LYR["key"] and clean_song(artist, title)[1].lower() == (LYR.get("title") or "").lower():
                LYR["key"] = key; continue                               # chỉ đổi tên hiển thị, vẫn bài cũ → giữ nguyên sync
            if LYR.get("cand") != key: LYR["cand"] = key; continue       # đợi thêm 1 lần đọc cho chắc là đổi bài thật
            LYR["cand"] = None; klog(f"đổi bài → {title}")
            LYR.update(anchor=None, nudge=0.0, corr=guess_corr(key, url), pc=0.0, pc_t=None, start_t=time.time(), recog_t=0, web=not url.startswith("file://"), synced=False, raw=None, pos=0.0, pos_t=0, seek_cand=None)
            LYR["mood"] = None; LYR["genre"] = ""
            LYR.update(key=key, lines=[], roma=[], trans=[], jp=False, idx=-1, title=clean_song(artist, title)[1], artist=clean_song(artist, title)[0])
            LYR["raw_title"] = title; LYR["shazam"] = None; LYR["fkey"] = fix_key(artist, title)
            fix = PET.get("song_fix", {}).get(LYR["fkey"])                       # anh từng chỉ bé "sai bài rồi, bài đúng là…"
            LYR.update(fixed=fix is not None, nolyr=fix == "")
            if fix == "": klog("anh dặn bài này hông có lời → bé chỉ nhún theo"); LYR["loading"] = False; continue
            if fix: artist, title = fix; LYR.update(artist=artist, title=title); klog(f"dùng tên anh sửa: {artist} - {title}")
            dur = int(length) / 1e6 if length.strip().isdigit() else None
            LYR.update(loading=True, load_t=time.time(), meta=(artist, title, dur, url))
            threading.Thread(target=load_song, args=(key, artist, title, dur, url), daemon=True).start()
        except Exception as e: klog(f"theo dõi nhạc lỗi: {e}")

def lyr_found(ok, artist, title):
    if S["mode"] not in ("idle", "dance", "hop"): return False
    if ok:
        talk("Bé biết bài này nè! Hát theo nha~" + (f" (lời từ {LYR.get('src')})" if LYR.get("src") in ("nhạc trong máy", "kho lời của anh") else "")
             + (" — lời hông có mốc giờ nên bé hát ước chừng á" if LYR.get("approx") else ""), 90)
        if LYR["jp"] and any(KANA_RE.search(x) for _, x in LYR["lines"]) and (not _kks or _kks[0] != "cutlet"):
            talk("Romaji đang dùng bản dự phòng (thiếu cutlet) nên có chỗ đọc sai á", 110)
        if PET.get("song_about", True) and api_key(): threading.Thread(target=song_about, args=(artist, title), daemon=True).start()
    else: S["face"] = "teach_001"; talk("Bài này bé chưa thuộc lời… nhún theo thôi~", 70)
    return False

def song_about(artist, title):
    a, t = clean_song(artist, title)
    body = json.dumps({"model": MODEL, "max_tokens": 120, "messages": [{"role": "user", "content":
        f"Bài hát \"{t}\" của {a or 'không rõ ca sĩ'}. Trong MỘT câu tiếng Việt ngắn (dưới 25 chữ), nói bài này nói về chủ đề gì, "
        "không trích dẫn lời bài hát. Nếu không chắc thì trả lời đúng một chữ: KHONG"}]}).encode()
    try:
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
            "x-api-key": api_key(), "anthropic-version": "2023-06-01", "content-type": "application/json"})
        txt = "".join(b.get("text", "") for b in json.load(urllib.request.urlopen(req, timeout=30)).get("content", [])).strip()
        if txt and "KHONG" not in txt.upper()[:8]:
            LYR["about"] = txt
            GLib.timeout_add(4000, lambda: (talk("Bài này nói về: " + txt[:110], 160) if S["mode"] in ("idle", "dance", "hop") else None, False)[1])
    except Exception: pass

KW, KH = 460, 140                                  # khung lời bài hát
kwin = None
# hai nút chỉnh lời ±0.5s ở góc phải trên khung karaoke: (x0, y0, x1, y1, bước)
KBTN = [(KW - 90, 1, KW - 72, 19, -.5), (KW - 34, 1, KW - 16, 19, .5)]     # viên nhỏ: [◀][+0.0][▶]
KQ = (KW - 116, 1, KW - 98, 19)                                                # nút ? : câu đang hát nghĩa gì
def explain_line():
    """Anh bấm ? → bé giải thích riêng câu đang hát (nghĩa + một điểm ngữ pháp). Chỉ câu này, chỉ khi anh hỏi."""
    i = LYR.get("idx", -1); lines = LYR.get("lines") or []
    if not (0 <= i < len(lines)) or not lines[i][1].strip(): talk("Đợi tới câu có lời rồi bấm nha~", 60); return
    bt.explain(lines[i][1].strip(), loud=True)
def k_input_region():
    r = cairo.Region(cairo.RectangleInt(KQ[0], 0, KBTN[1][2] - KQ[0], 20))   # chỉ chỗ nút bấm được, còn lại xuyên chuột
    return r
def k_set_input():
    if WIN: nen.input_shape(kwin, (KQ[0], 0, KBTN[1][2] - KQ[0], 20))
    else: kwin.input_shape_combine_region(k_input_region())
def k_click(_w, ev):
    if ev.type != Gdk.EventType.BUTTON_PRESS or ev.button != 1: return True   # bấm nhanh hai lần: GTK gửi thêm "nhấp đúp" → bỏ
    if KQ[0] <= ev.x < KQ[2] and KQ[1] <= ev.y < KQ[3]:
        LYR["_khit"] = ("?", time.time()); explain_line(); kwin and kwin.queue_draw(); return True
    for x0, y0, x1, y1, d in KBTN:
        if x0 <= ev.x < x1 and y0 <= ev.y < y1:
            nudge(d, quiet=True); LYR["_khit"] = (d, time.time()); kwin and kwin.queue_draw(); return True
    return True
def karaoke_active():
    return bool(PET.get("karaoke", True) and LYR["playing"] and LYR["lines"] and not S.get("song"))

# ---- dò khúc kiểu Shazam: nghe 9 giây âm thanh trên máy, biết đang ở giây thứ mấy của bản gốc ----
VENV_PY = nen.VENV_PY
NHAN_BAI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nhan-bai.py")
def recognize(loud=False):
    if LYR.get("recog_busy") or not (os.path.exists(VENV_PY) and os.path.exists(NHAN_BAI)):
        if loud and not os.path.exists(NHAN_BAI): talk("Thiếu nhan-bai.py, anh chạy cap-nhat-be.sh nha", 90)
        return
    LYR["recog_busy"] = True; key = LYR["key"]
    if loud: S["face"] = "teach_001"; talk("Để bé nghe thử 6 giây nha…", 200)
    def job():
        try:
            secs = "6" if LYR.get("synced") or loud else "4"            # lần đầu nghe 4s cho kịp, sau đó 6s cho chắc
            out = subprocess.run([VENV_PY, NHAN_BAI, secs], capture_output=True, text=True, timeout=40).stdout.strip().splitlines()
            r = json.loads(out[-1]) if out else {"ok": False, "why": "không chạy được"}
        except Exception as e: r = {"ok": False, "why": str(e)[:80]}
        LYR["recog_busy"] = False; LYR["recog_t"] = time.time()
        GLib.idle_add(recog_done, r, key, loud)
    threading.Thread(target=job, daemon=True).start()

def recog_done(r, key, loud):
    if not r.get("ok"):
        if loud: talk("Bé nghe hông ra bài… (" + r.get("why", "") + ")", 100)
        klog(f"dò khúc chưa được: {r.get('why', '')}")
        if key == LYR["key"] and "thiếu" not in r.get("why", ""): LYR["resync_at"] = time.time() + (8 if LYR.get("synced") else 3)    # chưa ra thì thử lại (chưa sync thì gấp hơn)
        return False
    pos_t0 = LYR["pos"] + (r["t0"] - LYR["pos_t"]) if LYR.get("pos_t") else LYR.get("pos", 0.0)   # vị trí video lúc bắt đầu nghe
    corr = r["offset"] - pos_t0
    if r.get("genre") and key == LYR["key"]: LYR["genre"] = r["genre"]
    pc_t0 = play_clock() - (time.time() - r["t0"])               # đồng hồ của bé lúc bắt đầu nghe
    klog(f"dò khúc: {r['title']} @ {r['offset']:.1f}s (lệch so với video {corr:+.1f}s, tốc độ {r.get('skew', 0):+.3f})")
    a, t = clean_song(LYR.get("artist", ""), LYR.get("title", ""))
    same = norm(r["title"])[:6] in norm(LYR.get("title", "")) or norm(LYR.get("title", ""))[:6] in norm(r["title"])
    if key == LYR["key"]: LYR["shazam"] = (r.get("artist", ""), r["title"])
    if key == LYR["key"] and LYR.get("fixed") and not same:         # anh đã chỉnh tên bài → tin anh, bỏ qua Shazam
        klog(f"Shazam nghe ra {r['title']} nhưng anh đã chỉnh bài → bỏ qua"); return False
    if key == LYR["key"] and (not LYR["lines"] or not same):        # tên video lộn xộn → tìm lời theo tên Shazam
        def refetch():
            lines, approx, src = fetch_lyrics(r["artist"], r["title"], None)
            if lines and key == LYR["key"]:
                jp, roma = romanize_lines(lines)
                LYR.update(lines=lines, approx=approx, src=src, jp=jp, title=r["title"], artist=r["artist"],
                           roma=roma,
                           trans=align_trans(lines, find_translation(r["artist"], r["title"], None)))
        threading.Thread(target=refetch, daemon=True).start()
    if key == LYR["key"]:
        old = LYR.get("corr", 0)
        # lần đầu nhận thẳng; các lần sau nếu chỉ lệch ít thì làm mượt để lời hông giật
        LYR["corr"] = corr if not LYR.get("synced") or abs(corr - old) > 1.5 else old * .4 + corr * .6
        sk = float(r.get("skew") or 0)
        if abs(sk) > .2: sk = 0                                       # số lạ thì bỏ
        new = (pc_t0, r["offset"], sk)
        if LYR.get("anchor") and LYR.get("synced"):
            pa = LYR["anchor"]; pred = pa[1] + (pc_t0 - pa[0]) * (1 + pa[2]); jump = r["offset"] - pred
            if abs(jump) < 1.5: new = (pc_t0, pred * .4 + r["offset"] * .6, sk)              # lệch ít → làm mượt
            elif time.time() - LYR.get("seek_t", 0) > 20:
                # lệch nhiều mà anh hông tua: có thể Shazam nhầm sang điệp khúc khác → đợi lần sau xác nhận
                prev = LYR.get("pending_jump")
                if not prev or abs(prev - jump) > 2:
                    LYR["pending_jump"] = jump; LYR["resync_at"] = time.time() + 5
                    klog(f"Shazam lệch {jump:+.1f}s — chờ xác nhận"); return False
                klog(f"xác nhận lệch {jump:+.1f}s → chỉnh")
        LYR["pending_jump"] = None
        LYR["anchor"] = new
        LYR["synced"] = True
        remember_corr(key, LYR["corr"])
    if loud: talk(f"Bài {r['title']} — lệch {corr:+.1f}s, bé chỉnh rồi nha~", 90)
    return False

def nudge(d, quiet=False):
    # nudge dương → lời hiện sớm hơn (chạy nhanh lên); âm → lời hiện trễ hơn (chậm lại)
    LYR["nudge"] = round(LYR.get("nudge", 0) + d, 2)
    if not quiet: talk(f"Lời {'nhanh lên' if d > 0 else 'chậm lại'} xíu ({LYR['nudge']:+.1f}s)", 40)

def guess_corr(key, url=""):
    """Độ lệch video ↔ bản gốc lúc đầu bài, trước khi Shazam kịp nghe: bài đã gặp thì nhớ, bài mới thì lấy trung vị mấy bài gần đây."""
    if url.startswith("file://"): return 0.0
    mem = PET.get("song_corr", {})
    if key in mem: klog(f"nhớ độ lệch bài này: {mem[key]:+.1f}s"); return mem[key]
    rec = sorted(PET.get("recent_corr", [])[-9:])
    return rec[len(rec) // 2] if len(rec) >= 3 else 0.0

def remember_corr(key, corr):
    if abs(corr) > 8: return                                          # số lạ (quảng cáo, tua) → hông nhớ
    mem = PET.setdefault("song_corr", {}); old = mem.get(key)
    if old is not None and abs(old - corr) < .2: return
    mem[key] = round(corr, 2)
    if len(mem) > 400: del mem[next(iter(mem))]
    if old is None: PET["recent_corr"] = (PET.get("recent_corr", []) + [round(corr, 2)])[-9:]
    save_pet()

def play_clock(now=None):
    """Đồng hồ riêng của bé: chỉ chạy khi nhạc đang phát (hông phụ thuộc số giây video báo, vì có extension làm tiếng trễ)."""
    now = now or time.time()
    if LYR.get("pc_t") is None: LYR["pc"] = 0.0; LYR["pc_t"] = now
    if LYR["playing"]: LYR["pc"] += now - LYR["pc_t"]
    LYR["pc_t"] = now
    return LYR["pc"]

def track_time(now=None):
    """Giây trong bản gốc (theo lời) = vị trí video, đổi qua mốc Shazam (có tính cả tốc độ lệch) + chỉnh tay."""
    now = now or time.time(); pc = play_clock(now)
    vp = LYR["pos"] + (now - LYR["pos_t"]) if LYR.get("pos_t") else LYR.get("pos", 0.0)   # chưa đọc được vị trí → đừng lấy đồng hồ máy ra tính
    a = LYR.get("anchor")
    if a:
        a_pc, a_off, skew = a
        t = a_off + (pc - a_pc) * (1 + skew)
    else: t = vp + LYR.get("corr", 0)
    return t + LYR.get("nudge", 0)

def next_version():
    k = f"{LYR.get('meta', ('', '', 0, ''))[0]}|{LYR.get('meta', ('', '', 0, ''))[1]}"
    PET.setdefault("lrc_pick", {})[k] = PET["lrc_pick"].get(k, 0) + 1; save_pet()
    talk("Bé thử bản lời khác nha~", 50); LYR["key"] = None

def karaoke_tick():
    global kwin
    if S.get("bedtime") or not karaoke_active() or S["mode"] in ("drag", "fly", "fall", "alarm", "chat", "hiding") or S.get("hidden_kw") or fixwin:
        if kwin and kwin.get_visible(): kwin.hide(); LYR["_kpos"] = None
        return
    if S["mode"] in ("dance", "hop", "laugh", "emote", "sleep"):   # đang hát thì đứng yên, hông nhảy lắc
        S["y"] = S["ground"]; set_mode("idle", 9999)
    if S["mode"] == "idle": S["until"] = 9999
    if PET.get("k_sway", False) and S["mode"] == "idle":                    # đung đưa nhẹ 1–2px theo câu hát
        S["y"] = S["ground"] - int(round(abs(math.sin(time.time() * 3.2)) * 2))
    faces = MOOD_FACES.get(LYR.get("mood")) if PET.get("k_mood", True) else None
    S["face"] = faces[max(0, LYR.get("idx", 0)) % len(faces)] if faces else "idle_000"
    S["fx"] = None; S["stamp"] = None
    if S["bubble"] and S["bubble_t"] > 0: S["bubble"] = None
    t = track_time() + .25
    due = time.time() - LYR.get("recog_t", 0) > (8 if not LYR.get("synced") else 20)
    if LYR.get("resync_at") and time.time() > LYR["resync_at"]: due = True; LYR["resync_at"] = 0
    if PET.get("autosync", True) and LYR.get("web") and due and time.time() - LYR.get("start_t", 0) > 1:
        LYR["recog_t"] = time.time(); recognize()
    lines = LYR["lines"]; lo, hi = 0, len(lines)
    while lo < hi:
        mid = (lo + hi) // 2
        if lines[mid][0] <= t: lo = mid + 1
        else: hi = mid
    LYR["idx"] = lo - 1; LYR["now"] = t
    if kwin is None:
        kwin = Gtk.Window(type=Gtk.WindowType.POPUP); kwin.set_app_paintable(True)
        v = kwin.get_screen().get_rgba_visual()
        if v: kwin.set_visual(v)
        kwin.set_default_size(KW, KH); kwin.connect("draw", draw_karaoke); kwin.set_keep_above(True)
        kwin.add_events(Gdk.EventMask.BUTTON_PRESS_MASK); kwin.connect("button-press-event", k_click)
        kwin.show_all(); k_set_input()
    if not kwin.get_visible(): kwin.show_all(); k_set_input()
    scr = win.get_screen()
    kx = int(S["x"] + WW / 2 - KW / 2); ky = int(S["y"] + TOP - 4 - KH)
    ky = int(S["y"] + TOP - 4 - LYR.get("kh", KH))
    kx = max(0, min(scr.get_width() - KW, kx)); ky = max(0, ky)
    if LYR.get("_kpos") != (kx, ky): LYR["_kpos"] = (kx, ky); kwin.move(kx, ky)
    kwin.queue_draw()

def _fit(cr, txt, mw):
    if cr.text_extents(txt).x_advance <= mw: return txt
    while txt and cr.text_extents(txt + "…").x_advance > mw: txt = txt[:-1]
    return txt + "…"

def draw_karaoke(_w, cr):
    cr.set_operator(cairo.OPERATOR_SOURCE); cr.set_source_rgba(0, 0, 0, 0); cr.paint(); cr.set_operator(cairo.OPERATOR_OVER)
    i = LYR.get("idx", -1); lines = LYR["lines"]
    cur = lines[i][1] if 0 <= i < len(lines) else ""
    rom = LYR["roma"][i] if LYR["jp"] and 0 <= i < len(LYR["roma"]) else ""
    tr = LYR["trans"][i] if 0 <= i < len(LYR.get("trans") or []) else ""
    nxt = next((x for _, x in lines[i + 1:i + 4] if x.strip()), "") if i + 1 < len(lines) else ""
    if i < 0: cur = "♪  ~  ♪"
    elif not cur.strip(): cur = "♪  ~  ♪"; rom = ""; tr = ""
    PU, PI, BG, INK = (.31, .13, .82), (.96, .6, .84), (.99, .94, .98), (.23, .12, .55)
    pixfont(cr, "Unifont", 16); mw = KW - 44
    ck = (LYR.get("key"), i, cur, rom, tr, nxt, LYR.get("title"), LYR.get("mood"))
    if LYR.get("_ck") != ck:                                                  # chỉ tính bố cục 1 lần mỗi câu
        rows = [(r, INK, 2) for r in pxwrap(cr, cur, mw)[:3]]                   # lời gốc: tối đa 3 dòng (2 = dòng chạy màu)
        if rom: rows += [(r, (.85, .3, .6), 1) for r in pxwrap(cr, rom, mw)[:3]]
        if tr: rows += [(r, (.42, .36, .5), 1) for r in pxwrap(cr, tr, mw)[:3]]
        if nxt: rows += [(_fit(cr, nxt, mw), INK, .35)]
        rows = [(r, col, al, cr.text_extents(r).x_advance) for r, col, al in rows]
        md = f"  · {MOOD_NAME[LYR['mood']]}" if LYR.get("mood") in MOOD_NAME else ""
        head = "♪ " + _fit(cr, (LYR.get("title") or "") + (f" — {LYR.get('artist')}" if LYR.get("artist") else ""), KW - 166 - (cr.text_extents(md).x_advance if md else 0)) + md
        LYR["_ck"] = ck; LYR["_rows"] = rows; LYR["_head"] = (head, cr.text_extents(head).x_advance)
    rows = LYR["_rows"]
    need = 14 + 8 + 12 + len(rows) * 19 + 32
    if need != LYR.get("kh"):                                                 # đổi chiều cao khung cho vừa chữ
        LYR["kh"] = need; GLib.idle_add(lambda: (kwin and kwin.resize(KW, need), False)[1])
    x, y, w, h = 4, 14, KW - 8, need - 18
    cr.set_source_rgba(*PU, .25); cr.rectangle(x + 4, y + 4, w - 4, h - 4); cr.fill()
    cr.set_source_rgb(*PU); cr.rectangle(x + 2, y, w - 6, h - 4); cr.rectangle(x, y + 2, w - 2, h - 8); cr.fill()
    cr.set_source_rgb(*PI); cr.rectangle(x + 3, y + 3, w - 8, h - 10); cr.fill()
    cr.set_source_rgba(*BG, .97); cr.rectangle(x + 5, y + 5, w - 12, h - 14); cr.fill()
    head, tw = LYR["_head"]
    cr.set_source_rgb(*PU); cr.rectangle(x + 12, 0, tw + 14, 22); cr.fill()
    cr.set_source_rgb(1, 1, 1); cr.move_to(x + 19, 16); cr.show_text(head)
    # viên chỉnh lời: [◀ chậm lại 0.5s][độ lệch][▶ nhanh lên 0.5s] — mũi tên vẽ bằng pixel cho nét
    hit = LYR.get("_khit"); gx0, gx1 = KBTN[0][0], KBTN[1][2]; gy0, gy1 = KBTN[0][1], KBTN[0][3]
    cr.set_source_rgb(*PU); cr.rectangle(gx0 - 2, gy0 - 1, gx1 - gx0 + 4, gy1 - gy0 + 2); cr.fill()      # viền tím
    cr.set_source_rgb(*BG); cr.rectangle(KBTN[0][2], gy0 + 1, KBTN[1][0] - KBTN[0][2], gy1 - gy0 - 2); cr.fill()
    for x0, y0, x1, y1, d in KBTN:
        on = hit and hit[0] == d and time.time() - hit[1] < .25
        cr.set_source_rgb(*(PI if on else PU)); cr.rectangle(x0, y0, x1 - x0, y1 - y0); cr.fill()
        cx, cy = (x0 + x1) // 2, (y0 + y1) // 2; cr.set_source_rgb(*(PU if on else (1, 1, 1)))
        for k in range(4):                                                   # tam giác 4 bậc
            hh = 7 - 2 * k; xx = cx - 2 + k if d > 0 else cx + 1 - k
            cr.rectangle(xx, cy - hh // 2, 1, hh); cr.fill()
    qon = hit and hit[0] == "?" and time.time() - hit[1] < .25                  # nút ? riêng, cách viên chỉnh lời 6px
    cr.set_source_rgb(*PU); cr.rectangle(KQ[0] - 2, KQ[1] - 1, KQ[2] - KQ[0] + 4, KQ[3] - KQ[1] + 2); cr.fill()
    cr.set_source_rgb(*(PI if qon else PU)); cr.rectangle(*KQ[:2], KQ[2] - KQ[0], KQ[3] - KQ[1]); cr.fill()
    pixfont(cr, "Unifont", 16); qw = cr.text_extents("?").x_advance
    cr.set_source_rgb(*(PU if qon else (1, 1, 1))); cr.move_to(KQ[0] + (KQ[2] - KQ[0] - qw) / 2, KQ[3] - 4); cr.show_text("?")
    nvv = LYR.get("nudge", 0); nv = f"{nvv:+.1f}" if nvv else "0.0"
    pixfont(cr, "Unifont", 16); mx0, mx1 = KBTN[0][2], KBTN[1][0]; nw = cr.text_extents(nv).x_advance
    cr.set_source_rgba(*PU, 1 if nvv else .45); cr.move_to(mx0 + (mx1 - mx0 - nw) / 2, gy1 - 4); cr.show_text(nv)
    now = time.time(); anim = PET.get("k_anim", True)
    if LYR.get("drawn_idx") != i: LYR["drawn_idx"] = i; LYR["chg_t"] = now           # vừa sang câu mới
    ph = min(1, (now - LYR.get("chg_t", 0)) / .28) if anim else 1                    # 0→1 trong 0.28s
    ease = 1 - (1 - ph) ** 3
    k = 0
    if 0 <= i < len(lines) - 1:
        a0, a1 = lines[i][0], lines[i + 1][0]; k = max(0, min(1, (LYR.get("now", 0) - a0) / max(.1, a1 - a0)))
    # lấp lánh nhỏ bay lên trong khung (vẽ trước chữ)
    if anim:
        for n in range(7):
            sp = (now * (14 + n * 3) + n * 37) % (h - 16)
            sx = x + 12 + (n * 61 + int(now * 7) * (n % 2)) % (w - 30); sy = y + h - 12 - sp
            a = .35 * math.sin(math.pi * sp / (h - 16))
            cr.set_source_rgba(*PI, a); cr.rectangle(sx, sy, 2, 2); cr.fill()
            if n % 3 == 0: cr.rectangle(sx - 2, sy, 1, 2); cr.rectangle(sx + 3, sy, 1, 2); cr.fill()
    ty = y + 28; slide = (1 - ease) * 8
    # tổng bề ngang các dòng lời gốc → chia phần "đã hát" cho từng dòng (kiểu karaoke tô màu dần)
    total = sum(rw for _, _, al, rw in rows if al == 2) or 1; done = total * k
    for i_, (r, col, al, rw) in enumerate(rows):
        if al < 1 and i_: ty += 6                                             # cách ra chút trước câu kế
        rx = x + w / 2 - rw / 2
        if al == 2:
            yy = ty + slide; fade = ease
            cr.set_source_rgba(*col, .75 * fade); cr.move_to(rx, yy); cr.show_text(r)      # phần chưa hát
            part = max(0, min(rw, done)); done -= rw
            if part > 0:
                cr.save(); cr.rectangle(rx - 1, yy - 16, part + 1, 22); cr.clip()
                cr.set_source_rgba(.93, .29, .6, fade); cr.move_to(rx, yy); cr.show_text(r)  # phần đã hát (hồng đậm)
                cr.restore()
                if anim and 0 < part < rw:                                       # đốm sáng chạy theo đầu chữ
                    cr.set_source_rgba(1, 1, 1, .8); cr.rectangle(rx + part - 1, yy - 13, 2, 15); cr.fill()
        else:
            a = al * (ease if al == 1 else 1)
            cr.set_source_rgba(*col, a); cr.move_to(rx, ty + (slide if al == 1 else 0)); cr.show_text(r)
        ty += 19
    if 0 <= i < len(lines) - 1:
        cr.set_source_rgba(*PU, .18); cr.rectangle(x + 14, y + h - 19, w - 32, 3); cr.fill()
        cr.set_source_rgb(*PI); cr.rectangle(x + 14, y + h - 19, (w - 32) * k, 3); cr.fill()
    if LYR.get("approx"):
        pixfont(cr, "Unifont", 12); cr.set_source_rgba(*INK, .4); cr.move_to(x + w - 80, y + h - 24); cr.show_text("(ước chừng)")
    return False

# ---- cảm xúc của bài: vui / buồn / chill / yêu / căng ----
MOOD_FACES = {"vui": ["smile_000", "smile_002", "smile_000", "wink_000"], "buon": ["cry_000", "idle_001", "cry_000"],
              "chill": ["idle_000", "idle_001"], "yeu": ["wink_000", "smile_001", "smile_000"], "cang": ["smile_003", "anger_000", "smile_003"]}
MOOD_NAME = {"vui": "vui", "buon": "buồn", "chill": "chill", "yeu": "yêu", "cang": "căng"}

def audio_feel(sec=4):
    """Nghe nhạc vài giây: đo độ mạnh (0–1) và nhịp (BPM) để đoán cảm xúc."""
    try:
        rate = 11025
        pr = subprocess.Popen(["parec", "--device=@DEFAULT_MONITOR@", "--format=s16le", f"--rate={rate}", "--channels=1"],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        buf = pr.stdout.read(rate * 2 * sec); pr.terminate()
        n = len(buf) // 2
        if n < rate: return None
        v = struct.unpack(f"<{n}h", buf[:n * 2]); hop = 256
        env = [sum(abs(x) for x in v[i:i + hop:4]) / (hop / 4) for i in range(0, n - hop, hop)]
        peak = max(env) or 1; loud = sum(env) / len(env) / 32768
        dyn = (sum(sorted(env)[-len(env) // 10:]) / max(1, len(env) // 10)) / (sum(env) / len(env) + 1)   # độ "đập" của nhạc
        on = [max(0, env[i] - env[i - 1]) for i in range(1, len(env))]
        fps = rate / hop; best, bpm = 0, 0
        for b in range(70, 181, 2):                     # tìm nhịp bằng tự tương quan
            lag = int(round(fps * 60 / b))
            if lag >= len(on): continue
            c = sum(on[i] * on[i - lag] for i in range(lag, len(on)))
            if c > best: best, bpm = c, b
        return {"loud": loud, "punch": dyn, "bpm": bpm}
    except Exception: return None

GENRE_MOOD = [   # thể loại → cảm xúc (khớp từ trên xuống)
    (r"rap|hip.?hop|trap|drill|grime|phonk|metal|hard ?rock|punk|edm|dubstep|drum|house|techno|hardstyle|electro|dance", "cang"),
    (r"lo.?fi|ambient|chill|jazz|bossa|acoustic|classical|piano|new age|instrumental|city ?pop", "chill"),
    (r"ballad|blues|sad|emo|soundtrack|ost|enka|bolero", "buon"),
    (r"r&b|soul|romance|love", "yeu"),
]
def local_genre(path):
    mg = _mutagen() if path else None
    if not mg: return ""
    try:
        f = mg.File(path, easy=True); return ((f.tags or {}).get("genre") or [""])[0] if f else ""
    except Exception: return ""

def song_mood(key, artist, title):
    PET.setdefault("moods", {})
    if key in PET["moods"]: LYR["mood"] = PET["moods"][key]; return
    a, t = clean_song(artist, title); mood = None; why = ""
    # 1) anh từng chỉnh bài khác của ca sĩ này → dùng luôn
    hint = PET.get("artist_mood", {}).get(norm(a)) if a else None
    # 2) thể loại: từ tag file trong máy, hoặc chờ Shazam (tối đa ~20s)
    genre = local_genre(LYR.get("path"))
    if not genre and LYR.get("web") and PET.get("autosync", True):
        for _ in range(40):
            if LYR.get("genre") or LYR["key"] != key: break
            time.sleep(.5)
        genre = LYR.get("genre", "") if LYR["key"] == key else ""
    gm = next((m for pat, m in GENRE_MOOD if re.search(pat, genre or "", re.I)), None)
    feel = audio_feel(6)
    fdesc = (f"Số đo âm thanh: nhịp ~{feel['bpm']} BPM, độ dồn dập {feel['punch']:.1f} (trên 2 là dồn dập). " if feel else "")
    if hint: mood, why = hint, "theo ca sĩ"
    elif gm == "cang": mood, why = "cang", f"thể loại {genre}"            # rap/EDM/rock: chắc ăn khỏi hỏi
    elif api_key():
        body = json.dumps({"model": MODEL, "max_tokens": 40, "messages": [{"role": "user", "content":
            f"Bài hát: \"{t}\" — ca sĩ: {a or 'không rõ'}. Tiêu đề gốc: {title[:120]}. "
            + (f"Thể loại (Shazam/tag): {genre}. " if genre else "") + fdesc +
            "Hãy chọn cảm giác KHI NGHE bài này (dựa trên giai điệu, nhịp, thể loại và những gì bạn biết về bài/ca sĩ). "
            "Nhãn: vui = tươi sáng, vui nhộn, pop sôi nổi; buon = buồn, ballad, tâm trạng, chia tay; "
            "chill = nhẹ nhàng, thư giãn, lofi, city pop; yeu = tình yêu ngọt ngào, lãng mạn; "
            "cang = rap/trap/hip-hop/drill, EDM, rock mạnh, hype, gắt. "
            "Lưu ý: nhịp nhanh + dồn dập mà là rap thì là cang chứ không phải vui; ballad chậm mới là buon. "
            "Nếu không biết bài, dựa vào thể loại và số đo âm thanh. Trả lời đúng một từ: vui, buon, chill, yeu, cang"}]}).encode()
        try:
            req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
                "x-api-key": api_key(), "anthropic-version": "2023-06-01", "content-type": "application/json"})
            txt = "".join(b.get("text", "") for b in json.load(urllib.request.urlopen(req, timeout=20)).get("content", [])).lower()
            mood = next((m for m in MOOD_FACES if re.search(rf"\b{m}\b", txt)), None); why = "AI"
        except Exception as e: klog(f"đoán cảm xúc lỗi: {e}")
    if not mood and gm: mood, why = gm, f"thể loại {genre}"
    if not mood and feel:                                # hông có AI/thể loại → đoán theo nhịp + độ dồn dập
        b, pu = feel["bpm"], feel["punch"]
        mood = "cang" if pu > 2.3 and b >= 120 else "vui" if b >= 115 else "buon" if b < 80 else "chill"; why = "nhịp"
    mood = mood or "chill"
    if LYR["key"] != key: return
    PET["moods"][key] = mood; save_pet(); LYR["mood"] = mood
    klog(f"cảm xúc: {t} → {mood} ({why}{', ' + genre if genre and why != 'thể loại ' + genre else ''})")

# ---- giường + chăn khi bé ngủ (đồ vật em tự vẽ) ----
FURN_MODES = ("idle", "emote", "sleep", "alarm", "chat", "sing")
def furniture():
    """Đồ đang hiện: 'bed' / 'chair' / None. auto = chỉ có giường lúc bé ngủ."""
    f = PET.get("furniture", "auto")
    if S["perch"] or S["mode"] not in FURN_MODES: return None
    if f == "auto": return "bed" if S["mode"] == "sleep" and PET.get("bed", True) else None
    return f if f in ("bed", "chair") else None
def sleeping(): return furniture() == "bed"
def seat_off(): return int(22 * SCALE) if furniture() == "chair" else 0      # ngồi ghế thì bé cao lên chút
def draw_chair_back(cr):
    """Lưng ghế (vẽ trước bé)."""
    cx, by = WW / 2, WH; W2 = int(58 * SCALE); H2 = int(84 * SCALE)                   # lưng ghế ló ra hai bên + trên đầu
    cr.set_source_rgb(.31, .13, .82); cr.rectangle(cx - W2, by - 22 - H2, W2 * 2, H2); cr.fill()
    cr.set_source_rgb(1, .72, .86); cr.rectangle(cx - W2 + 4, by - 18 - H2, W2 * 2 - 8, H2 - 8); cr.fill()
    for i in range(3): draw_heart(cr, cx - 24 + i * 22, by - 14 - H2, .9)
def draw_chair_front(cr):
    """Đệm ngồi + tay vịn + chân ghế (vẽ sau bé)."""
    cx, by = WW / 2, WH; W2 = 58
    cr.set_source_rgb(.31, .13, .82); cr.rectangle(cx - W2, by - 24, W2 * 2, 10); cr.fill()                # mép đệm
    cr.set_source_rgb(1, .85, .93); cr.rectangle(cx - W2 + 3, by - 22, W2 * 2 - 6, 5); cr.fill()
    cr.set_source_rgb(.31, .13, .82)
    cr.rectangle(cx - W2 - 4, by - 44, 8, 24); cr.rectangle(cx + W2 - 4, by - 44, 8, 24)                    # tay vịn
    cr.rectangle(cx - W2 + 4, by - 14, 6, 14); cr.rectangle(cx + W2 - 10, by - 14, 6, 14); cr.fill()        # chân ghế
    cr.set_source_rgb(1, .72, .86); cr.rectangle(cx - W2 - 2, by - 42, 4, 18); cr.rectangle(cx + W2 - 2, by - 42, 4, 18); cr.fill()
def draw_bed_back(cr):
    """Đầu giường + nệm + gối, vẽ trước bé."""
    cx, by = WW / 2, WH                                     # đáy cửa sổ = đáy bé
    W2 = 70
    cr.set_source_rgb(.55, .38, .6); cr.rectangle(cx - W2 - 6, by - 58, 10, 58); cr.fill()            # đầu giường
    cr.set_source_rgb(.72, .52, .78); cr.rectangle(cx - W2 - 4, by - 56, 6, 54); cr.fill()
    cr.set_source_rgb(.55, .38, .6); cr.rectangle(cx + W2 - 4, by - 30, 10, 30); cr.fill()            # chân giường
    cr.set_source_rgb(1, 1, 1); cr.rectangle(cx - W2 + 2, by - 34, 46, 18); cr.fill()                 # gối
    cr.set_source_rgb(.88, .86, .95); cr.rectangle(cx - W2 + 2, by - 18, 46, 2); cr.fill()
    cr.set_source_rgb(.95, .93, 1); cr.rectangle(cx - W2, by - 14, W2 * 2 + 4, 10); cr.fill()          # nệm
def draw_blanket(cr):
    """Chăn đắp ngang người bé, phập phồng theo nhịp thở."""
    cx, by = WW / 2, WH; W2 = 70
    br = int(round(math.sin(S["clock"] / 18) * 1)); top = by - int(17 * SCALE) + br     # chỉ đắp tới cằm, hông che mặt
    cr.set_source_rgb(.31, .13, .82); cr.rectangle(cx - W2 + 8, top - 2, W2 * 2 - 6, 2); cr.fill()        # viền chăn
    cr.set_source_rgb(1, .72, .86); cr.rectangle(cx - W2 + 8, top, W2 * 2 - 6, by - top - 4); cr.fill()
    cr.set_source_rgb(1, .88, .94)                                                                      # gấp mép chăn
    cr.rectangle(cx - W2 + 8, top, W2 * 2 - 6, 5); cr.fill()
    for i in range(5):                                                                                  # chấm tim trên chăn
        hx = cx - W2 + 22 + i * 25; hy = top + 6 + (i % 2) * 2
        draw_heart(cr, hx, hy, .9)
    cr.set_source_rgb(.55, .38, .6); cr.rectangle(cx - W2, by - 4, W2 * 2 + 4, 4); cr.fill()            # thành giường

def draw_bed_front_edge(cr):
    cx, by = WW / 2, WH; W2 = 70
    cr.set_source_rgb(.55, .38, .6); cr.rectangle(cx - W2, by - 4, W2 * 2 + 4, 4); cr.fill()

def wake_up():
    S["bedtime"] = False
    slept = time.time() - S.get("slept_at", time.time())
    S["fx"] = None; set_mode("emote", 70)
    if period() == "late" and slept < 3600: S["face"] = random.choice(["uhh_001", "pout_000"]); talk(line("wake_late"), 90)
    else: S["face"] = random.choice(["smile_000", "wink_000", "idle_000"]); talk(line("wake"), 90)

def bedtime(screen_off=False):
    if S.get("song"): stop_song()
    unperch(); S.update(ground=GROUND, y=GROUND, vy=0, vx=0)
    S["bedtime"] = False; set_mode("sleep", 10 ** 7)
    S["face"] = "idle_001"; talk(line("goodnight"), 110)
    fx("zzz", 10 ** 7); S["slept_at"] = time.time(); S["bedtime"] = True
    if screen_off:                                              # cả hai cùng ngủ: chúc xong thì tắt màn hình (đụng chuột là sáng lại)
        GLib.timeout_add_seconds(5, lambda: (nen.screen_off(), False)[1])

# ---- ký hiệu cảm xúc kiểu manga quanh đầu bé (em tự vẽ, không đụng vào hình bé) ----
EMO_OF = {"anger_000": "vein", "cry_000": "sweat", "teach_000": "bang", "teach_001": "bulb",
          "smile_002": "spark", "smile_003": "spark", "wink_000": "heart", "idle_001": "dots"}
def _px(cr, art, cols, x0, y0, p=2):
    for j, row in enumerate(art):
        for i, c in enumerate(row):
            if c != ".": cr.set_source_rgb(*cols[c]); cr.rectangle(x0 + i * p, y0 + j * p, p, p); cr.fill()
def draw_emote(cr, w, h):
    if not PET.get("emotes", True): return
    k = EMO_OF.get(S["face"])
    if not k or S["mode"] in ("drag", "fly"): return
    t = time.time(); cr.save(); cr.translate(-w / 2, -h)
    if k == "vein":                                       # dấu giận 💢
        pop = 1 + .15 * abs(math.sin(t * 8))
        cr.translate(80, 6); cr.scale(pop, pop)
        _px(cr, [".RR..RR.", "RRR..RRR", "RR....RR", "........", "RR....RR", "RRR..RRR", ".RR..RR."],
            {"R": (.9, .15, .25)}, -8, -7)
    elif k == "sweat":                                    # giọt mồ hôi trượt xuống
        dy = (t * 10) % 12
        _px(cr, ["..B..", ".BBB.", "BBWBB", "BBBBB", ".BBB."], {"B": (.45, .7, 1), "W": (.9, .97, 1)}, 82, 8 + dy)
    elif k == "bang":                                     # dấu chấm than
        if int(t * 3) % 2 == 0 or True:
            _px(cr, ["RR", "RR", "RR", "RR", "RR", "..", "RR"], {"R": (.95, .25, .4)}, 84, -10 + int(math.sin(t * 6) * 2))
    elif k == "bulb":                                     # bóng đèn ý tưởng
        _px(cr, [".YYY.", "YYWYY", "YYYYY", "YYYYY", ".YYY.", ".GGG.", ".GGG."],
            {"Y": (1, .88, .3), "W": (1, 1, .9), "G": (.55, .55, .62)}, 44, -20 + int(math.sin(t * 3) * 1.5))
        if int(t * 4) % 2: cr.set_source_rgb(1, .9, .4); cr.rectangle(40, -18, 2, 2); cr.rectangle(58, -18, 2, 2); cr.rectangle(49, -24, 2, 2); cr.fill()
    elif k == "spark":                                    # lấp lánh
        for i, (x0, y0) in enumerate(((84, 2), (6, 14))):
            a = .5 + .5 * math.sin(t * 5 + i * 2)
            cr.set_source_rgba(1, .85, .35, a); cr.rectangle(x0 + 2, y0, 2, 6); cr.rectangle(x0, y0 + 2, 6, 2); cr.fill()
    elif k == "heart":                                    # tim nhỏ nhấp nhô
        draw_heart(cr, 84, 4 + math.sin(t * 4) * 2, 1)
    elif k == "dots":                                     # ba chấm lơ mơ
        for i in range(3):
            if int(t * 2) % 4 > i: cr.set_source_rgb(.45, .35, .6); cr.rectangle(70 + i * 6, 4, 3, 3); cr.fill()
    cr.restore()

def draw_mood_fx(cr, w, h):
    """Hiệu ứng nhỏ quanh bé theo cảm xúc bài (vẽ trong toạ độ sprite)."""
    m = LYR.get("mood")
    if not m or not karaoke_active() or not PET.get("k_mood", True): return
    t = time.time(); cr.save(); cr.translate(-w / 2, -h)
    if m == "buon":                                      # đám mây mưa nhỏ trên đầu
        bob = int(math.sin(t * 1.5) * 1.5)
        cr.set_source_rgb(.62, .6, .72)
        for dx, dy, ww, hh in ((32, -20, 34, 8), (36, -24, 12, 6), (48, -27, 14, 9), (28, -16, 42, 6)):
            cr.rectangle(dx, dy + bob, ww, hh)
        cr.fill()
        cr.set_source_rgb(.74, .72, .84); cr.rectangle(38, -22 + bob, 8, 2); cr.rectangle(50, -25 + bob, 8, 2); cr.fill()
        for k in range(5):                               # giọt mưa rơi
            ph = (t * 1.6 + k * .37) % 1
            cr.set_source_rgba(.45, .62, .95, 1 - ph); cr.rectangle(33 + k * 8, -10 + bob + ph * 24, 2, 4); cr.fill()
    elif m == "vui":                                     # lấp lánh vàng hồng
        for k in range(4):
            ph = (t * .8 + k * .25) % 1; a = math.sin(math.pi * ph)
            px, py = [(6, 10), (84, 6), (2, 40), (90, 36)][k]
            cr.set_source_rgba(1, .85 if k % 2 else .55, .35 if k % 2 else .8, a)
            cr.rectangle(px + 2, py, 2, 6); cr.rectangle(px, py + 2, 6, 2); cr.fill()
    elif m == "yeu":                                     # tim bay lên
        for k in range(3):
            ph = (t * .45 + k / 3) % 1
            draw_heart(cr, 8 + k * 34 + math.sin(t * 2 + k) * 3, 20 - ph * 34, 1 - ph)
    elif m == "cang":                                    # tia sét + vạch tốc độ
        if int(t * 4) % 2:
            cr.set_source_rgb(1, .86, .2)
            for x0, y0 in ((4, 4), (86, 8)):
                for dx, dy in ((2, 0), (1, 2), (0, 4), (2, 4), (1, 6), (0, 8)): cr.rectangle(x0 + dx, y0 + dy, 2, 2)
            cr.fill()
        cr.set_source_rgba(.31, .13, .82, .5)
        for k in range(3):
            ph = (t * 3 + k * .33) % 1; cr.rectangle(-6 - ph * 8, 30 + k * 10, 6, 2); cr.rectangle(w + ph * 8, 30 + k * 10, 6, 2)
        cr.fill()
    elif m == "chill":                                   # nốt nhạc trôi lững lờ
        for k in range(2):
            ph = (t * .3 + k * .5) % 1
            x0, y0 = 80 + k * 6 + math.sin(t + k) * 4, 10 - ph * 26
            cr.set_source_rgba(.31, .13, .82, math.sin(math.pi * ph))
            cr.rectangle(x0, y0, 4, 3); cr.rectangle(x0 + 3, y0 - 7, 1, 8); cr.rectangle(x0 + 4, y0 - 7, 3, 1); cr.fill()
    cr.restore()

def karaoke_watchdog():
    """Tự kiểm tra mỗi 4 giây: luồng theo dõi nhạc còn sống hông, lời có bị kẹt hông."""
    if not PET.get("karaoke", True): return True
    now = time.time()
    if now - LYR.get("hb", now) > 8:                                     # luồng theo dõi đứng → chạy lại luồng mới
        LYR["gen"] = LYR.get("gen", 0) + 1; LYR["hb"] = now
        threading.Thread(target=lyr_poll, args=(LYR["gen"],), daemon=True).start(); klog("theo dõi nhạc bị đứng → khởi động lại")
    if LYR.get("loading") and now - LYR.get("load_t", now) > 45 and LYR.get("meta"):   # tìm lời quá lâu → thử lại
        a, t, d, u = LYR["meta"]; LYR["load_t"] = now; klog("tìm lời lâu quá → thử lại")
        threading.Thread(target=load_song, args=(LYR["key"], a, t, d, u), daemon=True).start()
    if (LYR["playing"] and not LYR["lines"] and not LYR.get("loading") and LYR.get("web") and not LYR.get("nolyr")
            and PET.get("autosync", True) and now - LYR.get("recog_t", 0) > 15):
        LYR["recog_t"] = now; recognize()                            # chưa có lời → nhờ Shazam nhận bài rồi tìm lời theo tên chuẩn
    if LYR["playing"] and LYR["lines"] and (LYR.get("pos_t") or LYR.get("anchor")):
        t = track_time(now)
        last = LYR["lines"][-1][0]
        if t > last + 90 or t < -30:                                     # vị trí vô lý (đổi bài mà tên hông đổi…) → tìm lại từ đầu
            if now - LYR.get("odd_t", 0) > 30:
                LYR["odd_t"] = now; LYR["resync_at"] = now; klog(f"vị trí lạ {t:.0f}s → dò lại (hông xoá sync)")
        if LYR.get("web") and PET.get("autosync", True) and now - LYR.get("recog_t", 0) > 45:
            LYR["resync_at"] = now                                       # lâu chưa dò → dò lại
    return True

# ---------------- nhắc việc ----------------
def parse_when(t):
    t = t.strip().lower().replace(" ", ""); now = time.time()
    m = re.fullmatch(r"(?:(\d+)(?:h|g|tiếng|tieng))?(?:(\d+)(?:p|ph|phut|phút|m))", t)
    if m: return now + int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60
    m = re.fullmatch(r"(\d+)(?:tiếng|tieng)", t)
    if m: return now + int(m.group(1)) * 3600
    m = re.fullmatch(r"(\d{1,2})[:h.](\d{2})", t) or re.fullmatch(r"(\d{1,2})h?", t)
    if m:
        hh, mm = int(m.group(1)), int(m.group(2)) if m.lastindex and m.lastindex > 1 else 0
        lt = time.localtime(); ts = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, hh, mm, 0, 0, 0, -1))
        return ts if ts > now else ts + 86400
    return None

def check_reminders():
    now = time.time()
    for r in list(PET["reminders"]):
        if r["at"] - 600 <= now < r["at"] and not r.get("warned") and S["mode"] in ("idle", "emote", "hop"):
            r["warned"] = True; save_pet(); S["face"] = "teach_000"
            talk(f"Còn 10 phút nữa là: {r['text']} đó nha!", 140); set_mode("emote", 120)
        if now >= r["at"]:
            fire_alarm(r)
            if r.get("daily"): r["at"] += 86400 * max(1, math.ceil((now - r["at"]) / 86400)); r["warned"] = False
            else: PET["reminders"].remove(r)
            save_pet()
    return True

def fire_alarm(r):
    stop_song(); S["alarm"] = r["text"]; S["alarm_n"] = 0; S["face"] = "teach_000"
    talk(f"{time.strftime('%H:%M')} rồi nè anh! {r['text']}!", 9999); set_mode("alarm", 9999)
    nen.notify("Bé KAngel", "Bé KAngel nhắc nè!", xung(r["text"]))

def alarm_step():
    if S["t"] % (FPS * 3) == 1 and S["alarm_n"] < 6: play("piporo"); S["alarm_n"] += 1
    ph = (S["t"] % 20) / 20; S["y"] = int(S["ground"] - abs(math.sin(math.pi * ph)) * 14)
    if S["t"] % 20 == 0: face_to(-S["dirx"])
    S["face"] = "teach_000" if (S["t"] // 10) % 2 else "anger_000"
    if S["t"] > FPS * 120: stop_alarm()                          # 2 phút không ai tắt thì thôi

def stop_alarm():
    S["alarm"] = None; S["y"] = S["ground"]; S["face"] = "wink_000"; say("sorena", 50); set_mode("emote", 50)

remwin = None
def open_reminders():
    global remwin
    if remwin: remwin.present(); return
    w = Gtk.Window(title="Nhắc việc — bé KAngel"); w.set_keep_above(True); w.set_default_size(380, 320)
    css = Gtk.CssProvider(); css.load_from_data(b"""
      window { background: #FFF4FA; } label { color: #3B1F8C; font-family: Unifont; font-size: 16px; }
      entry { background: #FFFFFF; color: #3B1F8C; font-family: Unifont; font-size: 16px; border: 2px solid #B89AF5; border-radius: 0; }
      button { font-family: Unifont; font-size: 16px; border-radius: 0; }""")
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); box.set_border_width(10)
    e_when = Gtk.Entry(); e_when.set_placeholder_text("Lúc nào? vd 15:00 · 30p · 1h30p")
    e_what = Gtk.Entry(); e_what.set_placeholder_text("Nhắc gì? vd Học bài 30 phút")
    daily = Gtk.CheckButton(label="Nhắc mỗi ngày"); btn = Gtk.Button(label="Thêm ♡")
    msg = Gtk.Label(label=""); lst = Gtk.ListBox(); sw = Gtk.ScrolledWindow(); sw.add(lst); sw.set_vexpand(True)
    for wdg in (Gtk.Label(label="Bé nhắc anh nè~", xalign=0), e_when, e_what, daily, btn, msg, sw): box.pack_start(wdg, wdg is sw, wdg is sw, 0)
    def refresh():
        for c in lst.get_children(): lst.remove(c)
        for r in sorted(PET["reminders"], key=lambda r: r["at"]):
            row = Gtk.Box(spacing=6)
            lab = Gtk.Label(label=time.strftime("%H:%M %d/%m", time.localtime(r["at"])) + ("  (mỗi ngày)" if r.get("daily") else "") + "  " + r["text"], xalign=0)
            b = Gtk.Button(label="✕")
            def rm(_b, r=r): PET["reminders"].remove(r); save_pet(); refresh()
            b.connect("clicked", rm); row.pack_start(lab, True, True, 0); row.pack_end(b, False, False, 0); lst.add(row)
        lst.show_all()
    def add(*_):
        at = parse_when(e_when.get_text()); txt = e_what.get_text().strip() or "Tới giờ rồi"
        if not at: msg.set_text("Bé hông hiểu giờ đó… ghi kiểu 15:00 hoặc 30p nha"); return
        PET["reminders"].append(dict(at=at, text=txt, daily=daily.get_active())); save_pet()
        msg.set_text("Bé nhớ rồi nha~ " + time.strftime("%H:%M", time.localtime(at))); e_when.set_text(""); e_what.set_text(""); refresh()
        S["face"] = "teach_000"; talk("Bé nhớ rồi! Tới giờ bé la lên nha~", 70); set_mode("emote", 60)
    btn.connect("clicked", add); e_what.connect("activate", add)
    def close(*_):
        global remwin
        remwin = None
    w.connect("destroy", close); w.add(box); w.show_all(); refresh(); remwin = w

def draw_fx(cr):
    k, t = S["fx"], S["fx_t"]
    if k == "zzz":
        pixfont(cr, "Press Start 2P", 8)
        for i in range(3):
            ph = (t / 30 + i * .7) % 2
            cr.set_font_size(8 + i * 4); cr.set_source_rgba(.48, .4, .9, max(0, 1 - ph / 2))
            cr.move_to(WW / 2 + 14 + i * 9 + ph * 4, TOP - 4 - i * 12 - ph * 8); cr.show_text("z")
    elif k == "note":
        pixfont(cr, "Unifont", 16)
        for i in range(2):
            ph = ((70 - t % 70) / 70 + i * .5) % 1
            cr.set_source_rgba(.96, .45, .75, 1 - ph)
            cr.move_to(WW / 2 + (24 if i else -36) + math.sin(ph * 6) * 5, TOP + 4 - ph * 40); cr.show_text("♪♫"[i])
    elif k == "hearts":
        for i in range(4):
            ph = ((60 - t) / 60 + i * .25) % 1
            draw_heart(cr, WW / 2 - 30 + i * 18 + math.sin(ph * 8 + i) * 4, TOP + 10 - ph * 50, 1 - ph)
    elif k == "sparkle":
        for i in range(6):
            ph = ((90 - t) / 30 + i / 6) % 1
            a = i * 1.05 + t * .05; rad = 30 + ph * 25
            x = WW / 2 + math.cos(a) * rad; y = TOP + 30 + math.sin(a) * rad * .7
            cr.set_source_rgba(*random.choice([(1, .85, .3), (.7, .9, 1), (1, .6, .9)]), 1 - ph)
            sz = 1 if ph > .6 else 2
            cr.rectangle(x - sz * 2, y, sz * 5, sz); cr.rectangle(x, y - sz * 2, sz, sz * 5); cr.fill()
    elif k == "sweat":
        cr.set_source_rgb(.55, .8, 1)
        y = TOP + 6 + (80 - t) % 20
        cr.rectangle(WW / 2 + 26, y, 4, 6); cr.rectangle(WW / 2 + 27, y - 2, 2, 2); cr.fill()

def on_draw(_w, cr):
    cr.set_operator(cairo.OPERATOR_SOURCE); cr.set_source_rgba(0, 0, 0, 0); cr.paint()
    cr.set_operator(cairo.OPERATOR_OVER)
    furn = furniture()
    if furn == "bed": draw_bed_back(cr)
    elif furn == "chair": draw_chair_back(cr)
    s = fr["giatminh_000"] if S.get("flinch", 0) > 0 and "giatminh_000" in fr else fr[S["face"]]
    sx = S["dirx"]
    if S["turning"]: sx = S["dirx"] * math.cos(math.pi * S["turning"] / 8)
    if S["spin"]: sx = S["dirx"] * math.cos(math.pi * 2 * S["spin"] / 20)
    if abs(sx) < .08: sx = .08 if sx >= 0 else -.08
    wp = S.get("warp") if S["mode"] == "act" else None
    cr.save(); cr.translate(WW / 2, WH - seat_off())
    if wp:
        dx, dy, rot, qx, qy = wp; ch = s.get_height() * SCALE / 2
        cr.translate(dx, dy)
        if rot: cr.translate(0, -ch); cr.rotate(rot); cr.translate(0, ch)
        cr.scale(qx, qy)
    cr.scale(SCALE * sx, SCALE)
    cr.set_source_surface(s, -s.get_width() / 2, -s.get_height())
    cr.get_source().set_filter(cairo.FILTER_NEAREST); cr.paint()
    draw_outfit(cr, s.get_width(), s.get_height())
    draw_mood_fx(cr, s.get_width(), s.get_height())
    draw_emote(cr, s.get_width(), s.get_height())
    cr.restore()
    if furn == "bed" and S["mode"] == "sleep": draw_blanket(cr)
    elif furn == "bed": draw_bed_front_edge(cr)
    elif furn == "chair": draw_chair_front(cr)
    if S["food"]:                                               # bánh rơi vào miệng bé
        fx_, fy = S["food"]; k = (fy + TOP) / (TOP + 20)
        draw_cake(cr, WW / 2 - 7 + fx_ * (1 - k), fy + TOP + 20)
    if S["fx"]: draw_fx(cr)
    bt.draw_timer(cr, WW, WH)
    if "bc" in globals(): bc.draw(cr, WW, WH)
    # bong bóng thoại / sticker vẽ sau cùng → luôn nằm trên dù, nón, hiệu ứng
    if S["bubble"]: draw_bubble(cr, S["bubble"])
    elif S["stamp"]:
        s = st[S["stamp"]]; age = 60 - S["stamp_t"]
        pop = min(1.0, .4 + age / 6) if 0 <= age < 6 else 1.0
        cr.save(); cr.translate(WW / 2, TOP - 2); cr.scale(pop, pop)
        cr.set_source_surface(s, -s.get_width() / 2, -s.get_height())
        cr.get_source().set_filter(cairo.FILTER_NEAREST); cr.paint(); cr.restore()
    return False

# ---------------- Ame ghé chơi ----------------
AW = 250
AH = (max(s.get_height() for s in am.values()) + TOP) if am else 0
ame = None
if am:
    ame = Gtk.Window(title="Ame visit")
    ame.set_decorated(False); ame.set_skip_taskbar_hint(True); ame.set_skip_pager_hint(True)
    ame.set_keep_above(True); ame.stick(); ame.set_resizable(False); ame.set_accept_focus(False)
    ame.set_type_hint(Gdk.WindowTypeHint.UTILITY)
    if vis: ame.set_visual(vis)
    ame.set_app_paintable(True); ame.set_default_size(AW, AH)
A = dict(x=0, y=0, face="neutral", bubble=None, phase=None, t=0, side=1)

def ame_draw(_w, cr):
    cr.set_operator(cairo.OPERATOR_SOURCE); cr.set_source_rgba(0, 0, 0, 0); cr.paint()
    cr.set_operator(cairo.OPERATOR_OVER)
    f = A["face"]
    if f == "neutral" and S["clock"] % 100 > 95: f = "blink"
    yk = ame_yk()
    s = (amy.get(AMY_OF.get(f, "normal")) or amy["normal"]) if yk else (am.get(f) or am["neutral"])
    cr.save(); cr.translate(AW / 2, AH); sx = -A["side"]
    cr.scale(sx, 1); cr.set_source_surface(s, -s.get_width() / 2, -s.get_height())
    cr.get_source().set_filter(cairo.FILTER_NEAREST); cr.paint(); cr.restore()
    if A["bubble"]:
        cr.save(); cr.translate((AW - WW) / 2, (AH - TOP - s.get_height() - 4) if yk else 0)   # yukkuri nhỏ → bong bóng hạ xuống sát đầu
        draw_bubble(cr, A["bubble"], dark=True); cr.restore()
    return False

def ame_yk(): return bool(amy) and PET.get("ame_yk", True)

def ame_pick(duo=False):
    d, mo, _ = today()
    if (d, mo) == BIRTHDAY and not S.get("bday_done"): S["bday_done"] = True; return BIRTHDAY_CHAT
    if ame_ai_ready() and random.random() < (.4 if duo else .6): return ame_ai_take()     # kịch bản AI viết sẵn
    if period() == "late": return random.choice(NIGHT_CHATS)
    if is_xmas() and random.random() < .3: return random.choice(XMAS_CHATS)
    if LYR.get("playing") and MUSIC_CHATS and random.random() < .4: return random.choice(MUSIC_CHATS)
    if period() == "morning" and MORNING_CHATS and random.random() < .4: return random.choice(MORNING_CHATS)
    if duo and DUO_CHATS and random.random() < .45: return random.choice(DUO_CHATS)
    if random.random() < .15: return rps_chat()
    return random.choice(CHATS)

def ame_visit(pick=None):
    if A["phase"] == "sit": ame_chat_now(pick); return                # đang ngồi chung → tám luôn
    if not am or A["phase"] or S["chat"] or S["mode"] in ("drag", "fly", "fall", "leap"): return
    S["ame_next"] = time.time() + random.randint(*AME_EVERY) * 60
    lo, hi = geo.x, geo.x + geo.width - AW
    cx = S["x"] + WW / 2
    side = 1 if cx - geo.x > geo.width / 2 else -1            # Ame ló lên phía có chỗ trống
    A["side"] = side
    A["x"] = int(max(lo, min(hi, cx - side * 190 - AW / 2)))
    A["y"] = geo.y + geo.height; A["phase"] = "up"; A["t"] = 0; A["face"] = "neutral"; A["bubble"] = None
    pick = pick or ame_pick()
    S["chat"] = list(pick); S["chat_t"] = 0
    face_to(-side); S["face"] = "idle_000"; S["bubble"] = None; S["stamp"] = None; set_mode("chat", 0)
    ame.move(A["x"], A["y"]); ame.show_all()
    nen.input_shape(ame, None)                                       # Ame không chặn chuột

# ---- Ame + bé tám bằng AI: viết sẵn 1 kịch bản trong nền, tới lúc Ame ghé thì diễn liền (khỏi chờ mạng) ----
AME_FACES = ["neutral", "smug", "smirk", "wink", "tongue", "hands", "phone", "fist", "shout", "anxious", "blink", "mad", "cry"]
CHO_FACES = ["smile_000", "smile_001", "wink_000", "teach_000", "teach_001", "idle_000", "idle_001", "anger_000", "pout_000",
             "rage_000", "rage_002", "uhh_000", "uhh_001", "cry_000", "bye_000"]
STICKERS = ["pien", "pien2", "gomen", "sorry", "idc", "imded", "saikou", "sorena", "heart", "love", "eien", "ok", "omg", "this", "hao"]
AME_AI = {"next": None, "t": 0, "busy": False, "seen": []}
AME_SYS = f"""Bạn viết kịch bản tiểu phẩm rất ngắn cho hai nhân vật game Needy Streamer Overload đang sống trên desktop của "anh" (người dùng), dạng hai bé yukkuri pixel tròn vo:
- Ame: u ám, lười, nghiện điện thoại và Twitter, nói cộc, mỉa mai, xưng "tao", gọi KAngel là "mày"; nhưng thật ra thương anh và KAngel, lâu lâu lộ ra.
- KAngel ("bé", "cho"): streamer tự tin quá đà, tsundere, làm nũng, xưng "bé", gọi Ame là "Ame", gọi người dùng là "anh".
Hai đứa là hai mặt của cùng một người nên hay cãi nhau kiểu chị em.

Viết 4–6 lượt thoại xen kẽ, Ame nói trước. Mỗi câu NGẮN (tối đa ~35 ký tự), tiếng Việt kiểu nhắn tin, không emoji, không markdown.
Có mở – thắt – kết (câu cuối là cú chốt hài hoặc dễ thương). Có thể nhắc tới anh, giờ giấc, bài anh đang nghe… khi hợp, đừng lúc nào cũng nhắc.
Mỗi lần một chủ đề mới, đừng lặp chủ đề/câu mở đầu đã cho.
Mặt Ame: {", ".join(AME_FACES)}. Mặt KAngel: {", ".join(CHO_FACES)}.
KAngel có thể gửi sticker thay câu nói bằng text ":tên" với tên trong: {", ".join(STICKERS)}.
Trả lời DUY NHẤT một mảng JSON: [["ame","câu","mặt"],["cho","câu","mặt"],...]"""

def gioi_note():
    g = goi()
    if PET.get("gioi") == "nu": return f'\nNgười dùng là nữ: luôn gọi là "{g}", khen thì khen xinh/dễ thương, đừng gọi "anh".'
    return f'\nLuôn gọi người dùng là "{g}".' if g != "anh" else ""

def ame_ai_ready():
    return bool(AME_AI["next"]) and PET.get("ame_ai", True) and time.time() - AME_AI["t"] < 1800

def ame_ai_take():
    pick = AME_AI["next"]; AME_AI["next"] = None
    GLib.timeout_add_seconds(5, lambda: (ame_ai_fetch(), False)[1])
    return pick

def ame_ai_fetch():
    """Nhờ AI viết sẵn 1 kịch bản Ame – bé (chạy nền)."""
    if AME_AI["busy"] or not PET.get("ame_ai", True) or not am: return
    key = api_key()
    if not key: return
    AME_AI["busy"] = True
    ctx = [time.strftime("%H:%M %A %d/%m"), {"late": "khuya", "morning": "sáng", "noon": "trưa", "evening": "chiều tối", "night": "tối"}[period()]]
    if LYR.get("playing") and LYR.get("title"): ctx.append(f"anh đang nghe {LYR.get('artist','')} - {LYR['title']}")
    if is_xmas(): ctx.append("mùa Giáng sinh, bé đang đội nón Noel")
    seen = "; ".join(AME_AI["seen"][-6:])
    msg = "Bối cảnh: " + ", ".join(ctx) + (f".\nĐã diễn rồi (tránh lặp): {seen}" if seen else "") + "\nViết một tiểu phẩm mới."
    body = json.dumps({"model": PET.get("chat_model", CHAT_MODEL), "max_tokens": 1024,
                       "thinking": {"type": "between_tools"}, "output_config": {"effort": "low"},
                       "system": xung(AME_SYS) + gioi_note(), "messages": [{"role": "user", "content": msg}]}).encode()
    def job():
        try:
            req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
                "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
            out = json.load(urllib.request.urlopen(req, timeout=40))
            raw = "".join(b.get("text", "") for b in out.get("content", []) if b.get("type") == "text")
            arr = json.loads(re.search(r"\[.*\]", raw, re.S).group(0))
            lines = []
            for who, text, face in arr[:8]:
                text = NO_EMOJI.sub("", str(text)).strip()[:60]
                if who == "ame": lines.append(("ame", text or "…", face if face in AME_FACES else "neutral"))
                elif who == "cho":
                    if text.startswith(":") and text[1:] not in STICKERS: text = text[1:] or "…"
                    lines.append(("cho", text or "…", face if face in CHO_FACES else "smile_000"))
            if len(lines) >= 3:
                AME_AI.update(next=lines, t=time.time()); AME_AI["seen"].append(lines[0][1])
        except Exception as e: klog(f"Ame AI lỗi: {e}")
        finally: AME_AI["busy"] = False
    threading.Thread(target=job, daemon=True).start()

def rps_chat():
    """oẳn tù tì với Ame"""
    hands = ["✊ Búa!", "✋ Bao!", "✌ Kéo!"]
    a, c = random.randrange(3), random.randrange(3)
    res = (c - a) % 3                    # 0 hòa, 1 bé thắng, 2 Ame thắng
    end = [[("ame", "Hòa. Chán.", "neutral"), ("cho", ":sorena", "wink_000")],
           [("ame", "Hông tính! Lại!", "shout"), ("cho", ":saikou", "smile_001")],
           [("ame", "Dễ ợt.", "smug"), ("cho", ":pien", "cry_000")]][res]
    return [("ame", "Oẳn tù tì nè!", "hands"), ("cho", "Ra cái gì~", "teach_000"),
            ("ame", hands[a], "fist"), ("cho", hands[c], "teach_001")] + end

# ---- Ame ở lại ngồi chung với bé: lết theo bé, lâu lâu tám, lẩm bẩm, ghen khi anh xoa bé, ngủ chung ----
def ame_stay(on):
    PET["ame_stay"] = bool(on); save_pet()
    if not am: return
    A["stay"] = bool(on)
    if on and not A["phase"]:
        if S["chat"] or S["mode"] in ("drag", "fly", "fall", "leap", "chat"):        # bé đang bận → lát nữa
            GLib.timeout_add_seconds(5, lambda: (ame_stay(True) if A.get("stay") and not A["phase"] else None, False)[1]); return
        ame_visit(random.choice(DUO_HELLO) if DUO_HELLO else None)
    elif not on and A["phase"] in ("sit", "talk"):
        if A["phase"] == "sit": ame_chat_now([("ame", "Thôi tao về đây.", "wink"), ("cho", "Bye Ame~ mai qua nữa nha!", "bye_000")])

def ame_sit():
    A["phase"] = "sit"; A["t"] = 0; A["bubble"] = None; S["chat"] = None
    A["next_chat"] = time.time() + random.randint(50, 130); A["next_solo"] = time.time() + random.randint(15, 35)
    A["next_face"] = 0; A["bub_until"] = 0
    if S["mode"] == "chat": set_mode("idle", FPS * 3)

def ame_chat_now(pick=None):
    if A["phase"] != "sit": return
    S["chat"] = list(pick or ame_pick(duo=True)); S["chat_t"] = 0
    face_to(-A["side"]); S["face"] = "idle_000"; S["bubble"] = None; S["stamp"] = None; set_mode("chat", 0)
    A["phase"] = "talk"; A["t"] = 0; A["bubble"] = None

def ame_say(text, face, frames=FPS * 4):
    A["face"] = face; A["bubble"] = xung(text); A["bub_until"] = A["t"] + frames

def ame_jealous():
    if A.get("phase") == "sit" and AME_JEALOUS and random.random() < .4:
        GLib.timeout_add(900, lambda: (ame_say(*random.choice(AME_JEALOUS)) if A.get("phase") == "sit" else None, False)[1])

def sit_step(top):
    now = time.time(); asleep = S.get("bedtime") or S["mode"] == "sleep"
    if A["bubble"] and A["t"] > A.get("bub_until", 0): A["bubble"] = None
    # lết theo bé (bé đang bị kéo, bay, rơi thì đứng chờ)
    if S["mode"] not in ("drag", "fly", "fall", "leap", "hiding") and not S.get("hidden_kw"):
        cx = S["x"] + WW / 2; gap = 66 if ame_yk() else 190
        lo, hi = geo.x, geo.x + geo.width - AW
        want = cx - A["side"] * gap - AW / 2
        if not lo <= want <= hi: A["side"] = -A["side"]; want = cx - A["side"] * gap - AW / 2   # sát mép → qua bên kia
        want = max(lo, min(hi, want)); d = want - A["x"]
        if abs(d) > 2: A["x"] += int(math.copysign(min(abs(d), 6 if abs(d) > 60 else 2), d))
        A["y"] += int((top - A["y"]) * .3) if abs(top - A["y"]) > 1 else top - A["y"]
    if asleep:                                                         # bé ngủ → Ame ngủ chung
        if not A.get("slept"):
            A["slept"] = True
            if AME_GOODNIGHT: ame_say(*random.choice(AME_GOODNIGHT), frames=FPS * 3)
        elif not A["bubble"]: A["face"] = "blink"
        A["next_chat"] = max(A.get("next_chat", 0), now + 60); return
    if A.get("slept"): A["slept"] = False; ame_say("Dậy rồi hả…", "blink", FPS * 3)
    if S["mode"] in ("drag", "fly", "fall"):
        if not A["bubble"]: A["face"] = "anxious"
        return
    if not A["bubble"] and now > A.get("next_face", 0):               # đổi mặt cho đỡ đứng im
        A["face"] = random.choice(["neutral", "neutral", "neutral", "phone", "phone", "blink", "smug", "hands"])
        A["next_face"] = now + random.uniform(5, 11)
    free = S["mode"] in ("idle", "emote") and not S["chat"] and not S["bubble"] and not karaoke_active()
    if free and now > A["next_chat"]: ame_chat_now(); return
    if now > A.get("next_solo", 0):
        A["next_solo"] = now + random.randint(25, 60)
        if not A["bubble"] and AME_SOLO and A["next_chat"] - now > 8 and not karaoke_active(): ame_say(*random.choice(AME_SOLO))

def ame_step():
    if A["phase"] is None: return True
    A["t"] += 1
    if ame_yk(): top = int(min(geo.y + geo.height, S["y"] + WH)) - AH    # yukkuri: đứng ngang hàng chân bé
    else: top = geo.y + geo.height - AH + 14
    if A["phase"] == "up":
        A["y"] = int(geo.y + geo.height - (geo.y + geo.height - top) * min(1, A["t"] / 18))
        if A["t"] >= 18: A["phase"] = "talk"; A["t"] = 0
    elif A["phase"] == "talk":
        if A["t"] % 75 == 1:
            if not S["chat"] and A.get("stay"): ame_sit(); return True
            if not S["chat"]: A["phase"] = "down"; A["t"] = 0; A["bubble"] = None
            else:
                who, text, face = S["chat"].pop(0)
                if who == "ame":
                    A["face"] = face; A["bubble"] = xung(text); S["bubble"] = None
                else:
                    A["bubble"] = None; S["face"] = face
                    if text.startswith(":"): say(text[1:], 70)
                    else: talk(text, 70)
                    if face == "anger_000": play("jine_send_stamp")
    elif A["phase"] == "sit":
        sit_step(top)
    elif A["phase"] == "down":
        A["y"] = int(top + (geo.y + geo.height - top) * min(1, A["t"] / 18))
        if A["t"] == 1: A["face"] = "wink2"
        if A["t"] >= 18:
            A["phase"] = None; ame.hide(); S["chat"] = None
            S["face"] = "bye_000"; set_mode("emote", 40)
    ame.move(A["x"], A["y"]); ame.queue_draw()
    return True

# ---------------- đọc thông báo ----------------
SKIP_APPS = ("xfce4", "notify-send", "power", "volume", "pulseaudio", "nso-notify")
def watch_notifications():
    if not NOTIFY or not shutil.which("dbus-monitor"): return
    try:
        pr = subprocess.Popen(["dbus-monitor", "interface='org.freedesktop.Notifications',member='Notify'"],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
    except Exception: return
    buf = {"strs": None}
    def on_line(src, cond):
        ln = src.readline()
        if not ln: return False
        if "member=Notify" in ln: buf["strs"] = []
        elif buf["strs"] is not None:
            m = re.match(r'\s*string "(.*)"', ln)
            if m: buf["strs"].append(m.group(1))
            if len(buf["strs"]) >= 3:
                app, _icon, summ = buf["strs"][:3]; buf["strs"] = None
                if app and not any(k in app.lower() for k in SKIP_APPS):
                    pretty = {"discord": "Discord", "vesktop": "Discord", "ctdozlite": "Zalo", "zalolite": "Zalo",
                              "zalo": "Zalo", "zen": "Zen", "thunderbird": "mail"}.get(app.lower(), app)
                    if len(summ) > 20: summ = summ[:19] + "…"
                    S["notes"].append((pretty, summ))
        return True
    GLib.io_add_watch(pr.stdout, GLib.IO_IN | GLib.IO_HUP, on_line)
    win._dbus = pr

# ---------------- nói chuyện bằng AI (Claude API) ----------------
import json, threading, urllib.request
CONF = nen.CONF; os.makedirs(CONF, exist_ok=True)
KEY_FILE = os.path.join(CONF, "api_key"); CHAT_FILE = os.path.join(CONF, "chat.json")
MODEL = "claude-haiku-5-5"           # việc vặt: kể về bài hát, đặt tên…
CHAT_MODEL = "claude-sonnet-5-5"     # chat: Sonnet nói chuyện đa dạng hơn (đổi "claude-haiku-5-5" nếu muốn rẻ)
FACE_OF = {"happy": "smile_000", "laugh": "smile_001", "wink": "wink_000", "teach": "teach_000", "think": "teach_001",
           "angry": "anger_000", "pout": "pout_000", "rage": "rage_000", "fume": "rage_001", "furious": "rage_002",
           "uhh": "uhh_000", "speechless": "uhh_001", "sad": "cry_000", "sleepy": "idle_001", "bye": "bye_000",
           "love": "wink_000", "calm": "idle_000", "normal": "smile_000"}
SYSTEM = """Bạn đóng vai KAngel (Internet Angel trong game Needy Streamer Overload), đang sống trên desktop Xubuntu của anh dưới dạng một bé yukkuri pixel tròn vo — anh hay gọi bé là "bé dưa hấu".

Tính cách: streamer lắm chiêu, tự tin quá đà, hơi tsundere, mau giận mau quên, thích được chú ý; nhưng cũng thông minh, tò mò, biết lắng nghe, đôi khi nói thật lòng. Có Ame (u ám, lười, nghiện điện thoại) là "nửa kia" hay ghé chơi.

Cách nói: tiếng Việt thân mật kiểu nhắn tin, xưng "bé", gọi "anh". Ngắn: 1–2 câu, tối đa khoảng 30 chữ (bong bóng nhỏ). Không emoji, không markdown.

QUAN TRỌNG — đừng nói một kiểu:
- Trả lời ĐÚNG vào điều anh nói. Anh hỏi thì trả lời thật, anh kể thì phản hồi chuyện đó, anh trêu thì đối đáp dí dỏm theo đúng câu trêu (chơi chữ, cãi lại, tự trào, giả vờ dỗi, phản đòn...).
- Không lặp câu mở đầu, câu cửa miệng hay ý của các câu trả lời trước. "hứ", "ehehe", "~", "xoa đầu bé", "streamer dễ thương nhất" chỉ dùng thỉnh thoảng, KHÔNG phải câu nào cũng có.
- Đổi nhịp: lúc hỏi lại anh, lúc kể chuyện của bé, lúc đùa, lúc nghiêm túc, lúc cạn lời.
- Tâm trạng đa dạng theo tình huống, không phải lúc nào cũng "angry" khi bị trêu.

Bối cảnh (giờ, bài anh đang nghe…) được ghi trong ngoặc vuông đầu tin nhắn; dùng khi hợp, đừng lúc nào cũng nhắc. Khuya thì có thể nhắc ngủ, nhưng không câu nào cũng nhắc.
Đây là AI đóng vai nhân vật hư cấu; anh hỏi thật thì nói thật. Nếu anh buồn thật sự hoặc gặp chuyện nặng nề, hãy dịu dàng quan tâm và khuyến khích anh chia sẻ với người thân hoặc người có chuyên môn.

Trả lời DUY NHẤT một object JSON: {"text": "...", "mood": "happy|laugh|wink|teach|think|angry|pout|rage|fume|furious|uhh|speechless|sad|sleepy|bye|love|calm|normal", "action": "none|spin|dance|laugh|jump|hearts|transform"}
mood: pout = dỗi bĩu môi, rage = giận hét, fume = giận nhắm mắt, furious = giận trợn trắng mắt, uhh = cạn lời/ngượng, speechless = cạn lời nhắm mắt, calm = mỉm cười im lặng.
Phần lớn action là "none"; "transform" chỉ khi anh rủ biến hình."""

def api_key():
    k = os.environ.get("ANTHROPIC_API_KEY")
    if not k and os.path.exists(KEY_FILE): k = open(KEY_FILE).read().strip()
    return k or None

try: HISTORY = json.load(open(CHAT_FILE))[-16:]
except Exception: HISTORY = []

def ask(msg):
    key = api_key()
    if not key: S["face"] = "cry_000"; talk(line("nokey"), 120); set_mode("emote", 120); return
    S["face"] = "teach_001"; talk(line("think"), 999); set_mode("chat", 0)
    ctx = [time.strftime("%H:%M %A %d/%m/%Y")]
    if LYR.get("playing") and LYR.get("title"): ctx.append(f"anh đang nghe: {LYR.get('artist','')} - {LYR['title']}")
    if S.get("pokes", 0) >= 3: ctx.append(f"anh vừa chọc bé {S['pokes']} lần")
    HISTORY.append({"role": "user", "content": f"[{' · '.join(ctx)}] {msg}"})
    def said(c):
        m = re.search(r'"text"\s*:\s*"((?:[^"\\]|\\.)*)"', c)
        return m.group(1) if m else c.strip()[:120]
    recent = [said(m["content"]) for m in HISTORY[-12:] if m["role"] == "assistant"][-4:]
    sysx = xung(SYSTEM) + gioi_note() + ("\n\nMấy câu bé vừa nói (đừng lặp lại kiểu mở đầu, câu cửa miệng hay ý này):\n- " + "\n- ".join(recent) if recent else "")
    body = json.dumps({"model": PET.get("chat_model", CHAT_MODEL), "max_tokens": 1024,
                       "thinking": {"type": "between_tools"}, "output_config": {"effort": "low"},   # câu ngắn: khỏi suy nghĩ lâu
                       "system": sysx, "messages": HISTORY[-12:]}).encode()
    def job():
        try:
            req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
                "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
            out = json.load(urllib.request.urlopen(req, timeout=40))
            raw = "".join(b.get("text", "") for b in out.get("content", []) if b.get("type") == "text")
            if out.get("stop_reason") == "refusal" or not raw.strip(): raise ValueError(out.get("stop_reason"))
            m = re.search(r"\{.*\}", raw, re.S)
            data = json.loads(m.group(0)) if m else {"text": raw, "mood": "normal", "action": "none"}
            HISTORY.append({"role": "assistant", "content": raw})
            try: json.dump(HISTORY[-30:], open(CHAT_FILE, "w"), ensure_ascii=False)
            except Exception: pass
            GLib.idle_add(lambda: (reply(data), False)[1])
        except Exception:
            HISTORY.pop()
            GLib.idle_add(lambda: (S.update(face="cry_000"), talk(line("neterr"), 90), set_mode("emote", 90), False)[3])
    threading.Thread(target=job, daemon=True).start()

def reply(d):
    text = str(d.get("text", "…")).strip()[:400]
    S["face"] = FACE_OF.get(d.get("mood"), "smile_000")
    talk(text, max(90, len(text) * 6)); play("jine_send_stamp")
    a = d.get("action")
    if a == "spin": S["spin"] = 20
    elif a == "dance": dance(150); return
    elif a == "laugh": laugh(False); S["bubble_t"] = S["bubble_t0"] = max(90, len(text) * 6); return
    elif a == "hearts": fx("hearts", 60)
    elif a == "jump" and not S["perch"]: S.update(vy=-14, vx=0); set_mode("fall", 0); return
    elif a == "transform": GLib.timeout_add(1500, lambda: (transform(), False)[1])
    set_mode("emote", max(90, len(text) * 6))

def set_gioi(k):
    PET["gioi"] = k; save_pet()
    S["face"] = "wink_000"; talk(f"Dạ, từ giờ bé gọi là {goi()} nha~", 90); set_mode("emote", 80)

def set_goi(name):
    PET["goi"] = name.strip()[:20]; save_pet(); g = goi()
    S["face"] = "smile_001"; talk(f"{g[:1].upper() + g[1:]} ơi~ bé nhớ rồi nha!", 90); set_mode("emote", 80)

def ask_goi():
    """ô nhỏ để gõ tên gọi riêng (vd: cậu, Mít, bà chủ)"""
    w = Gtk.Window(title="Bé gọi bạn là"); w.set_decorated(False); w.set_keep_above(True)
    w.set_skip_taskbar_hint(True); w.set_type_hint(Gdk.WindowTypeHint.UTILITY); w.set_accept_focus(True)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); box.set_border_width(8)
    lb = Gtk.Label(label="Bé gọi bạn là gì nè? (Enter để lưu, Esc để thôi)"); lb.set_xalign(0)
    e = Gtk.Entry(); e.set_width_chars(24); e.set_text(PET.get("goi", "")); e.set_placeholder_text("vd: cậu, Mít, bà chủ")
    box.pack_start(lb, False, False, 0); box.pack_start(e, False, False, 0); w.add(box)
    def done(_e): set_goi(e.get_text()); w.destroy()
    e.connect("activate", done)
    w.connect("key-press-event", lambda _w, ev: ev.keyval == Gdk.KEY_Escape and w.destroy())
    w.show_all(); w.move(int(min(geo.x + geo.width - 380, max(geo.x, S["x"] - 60))), int(max(geo.y, S["y"] - 60)))
    w.present(); e.grab_focus()

chatwin = None
def open_chat():
    global chatwin
    if chatwin: chatwin.present(); return
    w = Gtk.Window(title="Nói chuyện với bé"); w.set_decorated(False); w.set_keep_above(True)
    w.set_skip_taskbar_hint(True); w.set_type_hint(Gdk.WindowTypeHint.UTILITY); w.set_accept_focus(True)
    css = Gtk.CssProvider(); css.load_from_data(b"""
      window { background: #F3D3F2; border: 3px solid #5020D0; }
      entry { background: #FFF4FA; color: #3B1F8C; font-family: Unifont; font-size: 16px; border: 2px solid #B89AF5;
              border-radius: 0; box-shadow: none; padding: 4px 6px; caret-color: #F078C8; }
      label { color: #5020D0; font-family: Unifont; font-size: 16px; }""")
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); box.set_border_width(8)
    lb = Gtk.Label(label="Nói gì với bé nè~  (Esc để đóng)"); lb.set_xalign(0)
    e = Gtk.Entry(); e.set_width_chars(34)
    box.pack_start(lb, False, False, 0); box.pack_start(e, False, False, 0); w.add(box)
    def send(_e):
        t = e.get_text().strip()
        if t: e.set_text(""); ask(t)
    def key(_w, ev):
        if ev.keyval == Gdk.KEY_Escape: close()
    def close():
        global chatwin
        w.destroy(); chatwin = None
    e.connect("activate", send); w.connect("key-press-event", key); w.connect("delete-event", lambda *_: (close(), True)[1])
    w.show_all()
    x = int(min(geo.x + geo.width - 360, max(geo.x, S["x"] - 60))); y = int(max(geo.y, S["y"] - 70))
    w.move(x, y); w.present(); e.grab_focus(); chatwin = w

def fix_key(artist, title):
    """Khoá nhớ chỗ anh sửa bài: bỏ đuôi " - YouTube" mà Zen lúc có lúc hông → cùng video vẫn nhận ra."""
    t = re.sub(r"(?i)\s*[-–|]\s*youtube( music)?\s*$", "", title or "")
    return norm(artist or "") + "|" + norm(t)

fixwin = None
def open_fix():
    """Bé tìm sai bài → anh gõ "Ca sĩ - Tên bài" đúng, bé tìm lại lời và nhớ cho video/bài này."""
    global fixwin
    if fixwin: fixwin.present(); return
    key = LYR.get("fkey")
    if not LYR.get("key") or not key: talk("Anh đang hông nghe bài nào mà~", 50); return
    fixes = PET.setdefault("song_fix", {})
    w = Gtk.Window(title="Sai bài rồi"); w.set_decorated(False); w.set_keep_above(True)
    w.set_skip_taskbar_hint(True); w.set_type_hint(Gdk.WindowTypeHint.UTILITY); w.set_accept_focus(True)
    css = Gtk.CssProvider(); css.load_from_data(b"""
      #nsofix { background: #F3D3F2; border: 3px solid #5020D0; }
      #nsofix entry { background: #FFF4FA; color: #3B1F8C; font-family: Unifont; font-size: 16px; border: 2px solid #B89AF5;
              border-radius: 0; box-shadow: none; padding: 4px 6px; caret-color: #F078C8; }
      #nsofix label { color: #5020D0; font-family: Unifont; font-size: 16px; }
      #nsofix label.nho { color: #8A6CC8; }
      #nsofix button { background: #5020D0; color: #FFFFFF; font-family: Unifont; font-size: 16px; border: 0; border-radius: 0;
              box-shadow: none; padding: 2px 8px; min-height: 0; }
      #nsofix button:hover { background: #F078C8; color: #3B1F8C; }
      #nsofix button.phu { background: #FFF4FA; color: #5020D0; border: 2px solid #B89AF5; }
      #nsofix button.phu:hover { background: #F7C6E6; }
      #nsofix button label { color: #FFFFFF; }
      #nsofix button:hover label { color: #3B1F8C; }
      #nsofix button.phu label { color: #5020D0; }""")
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    w.set_name("nsofix")
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5); box.set_border_width(8)
    lb = Gtk.Label(label="Bé hát sai bài hả? Gõ đúng giúp bé nha~"); lb.set_xalign(0)
    raw = LYR.get("raw_title") or LYR.get("title") or ""
    vid = Gtk.Label(label="Đang phát: " + raw); vid.set_xalign(0); vid.get_style_context().add_class("nho")
    vid.set_ellipsize(3); vid.set_max_width_chars(40)                      # 3 = Pango.EllipsizeMode.END (tên dài → "…")
    hint = Gtk.Label(label="Dạng:  Ca sĩ - Tên bài   (Enter tìm · Esc đóng)"); hint.set_xalign(0); hint.get_style_context().add_class("nho")
    e = Gtk.Entry(); e.set_width_chars(40)
    cur = fixes.get(key) or [LYR.get("artist", ""), LYR.get("title", "")]
    e.set_text(" - ".join(x for x in cur if x))
    row = Gtk.Box(spacing=6)
    def btn(label, fn, phu=False):
        b = Gtk.Button(label=label); b.connect("clicked", lambda *_: fn())
        if phu: b.get_style_context().add_class("phu")
        row.pack_start(b, False, False, 0); return b
    def close():
        global fixwin
        w.destroy(); fixwin = None
    def reload(msg):
        save_pet(); talk(msg, 70); LYR["key"] = None; close()               # bé đọc lại bài đang phát → áp chỗ sửa
    def apply():
        t = e.get_text().strip()
        if not t: return
        a, _, ti = t.partition(" - ") if " - " in t else ("", "", t)
        fixes[key] = [a.strip(), ti.strip()]
        klog(f"anh sửa bài: {raw} → {a.strip()} - {ti.strip()}"); reload("Dạ, bé tìm lại lời bài này nha~")
    def no_lyrics():
        fixes[key] = ""; klog(f"anh dặn hông có lời: {raw}"); reload("Bài này hông có lời hả, bé nhún theo thôi~")
    def forget():
        fixes.pop(key, None); klog(f"anh bỏ chỗ sửa: {raw}"); reload("Bé quên chỗ sửa rồi, tự tìm lại nha~")
    btn("Tìm lại", apply)
    sz = LYR.get("shazam")
    if sz and sz[1]: btn("Shazam: " + (sz[1] if len(sz[1]) <= 16 else sz[1][:15] + "…"), lambda: (e.set_text(" - ".join(x for x in sz if x)), apply()), True)
    btn("Hông có lời", no_lyrics, True)
    if key in fixes: btn("Quên chỗ sửa", forget, True)
    for x in (lb, vid, e, hint, row): box.pack_start(x, False, False, 0)
    w.add(box)
    e.connect("activate", lambda *_: apply())
    w.connect("key-press-event", lambda _w, ev: (close(), True)[1] if ev.keyval == Gdk.KEY_Escape else False)
    w.connect("delete-event", lambda *_: (close(), True)[1])
    w.show_all()
    x = int(min(geo.x + geo.width - 440, max(geo.x, S["x"] - 110))); y = int(max(geo.y, S["y"] - 90))
    w.move(x, y); w.present(); e.grab_focus(); fixwin = w

# ---------------- biến hình (cảnh biến hình trong game) ----------------
TF_DIR = os.path.join(D, "..", "transform")
def transform():
    if not os.path.isdir(TF_DIR): talk("Bé chưa có cảnh biến hình á…", 60); return
    files = sorted(f for f in os.listdir(TF_DIR) if f.endswith(".png"))
    if not files: return
    talk(line("transform"), 40); S["face"] = "smile_001"; fx("sparkle", 60); play("piporo"); set_mode("emote", 40)
    sc = 1.6; fw, fh = 360, 270; W2, H2 = int(fw * sc) + 12, int(fh * sc) + 12
    tw = Gtk.Window(title="Biến hình"); tw.set_decorated(False); tw.set_keep_above(True)
    tw.set_skip_taskbar_hint(True); tw.set_type_hint(Gdk.WindowTypeHint.SPLASHSCREEN); tw.set_default_size(W2, H2)
    if vis: tw.set_visual(vis)
    tw.set_app_paintable(True)
    st_ = {"i": 0, "img": None}
    def load(i):
        try: return cairo.ImageSurface.create_from_png(os.path.join(TF_DIR, files[i]))
        except Exception: return None
    def draw(_w, cr):
        cr.set_source_rgb(*PURPLE); cr.paint()
        cr.set_source_rgb(*BUBBLE); cr.rectangle(3, 3, W2 - 6, H2 - 6); cr.fill()
        if st_["img"]:
            cr.save(); cr.translate(6, 6); cr.scale(sc, sc); cr.set_source_surface(st_["img"], 0, 0)
            cr.get_source().set_filter(cairo.FILTER_GOOD); cr.paint(); cr.restore()
        return False
    st_["img"] = load(0)
    tw.connect("draw", draw)
    tw.move(geo.x + (geo.width - W2) // 2, geo.y + (geo.height - H2) // 2); tw.show_all()
    music = {"p": None}
    def start_music():                                     # nhạc biến hình trong game (bank.wav)
        if SOUND and nen.can_play():
            try: music["p"] = nen.play(os.path.join(SFX, "bank.wav"))
            except Exception: pass
        return False
    def tick():
        i = st_["i"]
        if i >= len(files) + 30:                                   # giữ khung cuối 1 giây rồi tắt
            tw.destroy(); S["face"] = "smile_001"; talk("Internet Angel giáng trần~!", 90); fx("sparkle", 90)
            if music["p"] and music["p"].poll() is None: music["p"].terminate()
            laugh(False); S["bubble_t"] = 90; return False
        if i < len(files): st_["img"] = load(i)
        st_["i"] += 1; tw.queue_draw(); return True
    tw.connect("button-press-event", lambda *_: (st_.update(i=len(files) + 30), None)[1])
    tw.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
    GLib.timeout_add(500, start_music)
    GLib.timeout_add(500, lambda: (GLib.timeout_add(80, tick), False)[1])   # 80ms/khung cho khớp nhạc như bản Rainmeter

# ---------------- chuột ----------------
MENU_CSS = b"""
menu.nsomenu, .nsomenu menu, menu.nsomenu > arrow, window.nsomenu, window.nsomenu decoration { background-color: #FFF4FA; background-image: none; box-shadow: none; border: 3px solid #5020D0; padding: 4px 0; border-radius: 0; }
menu.nsomenu menuitem { background-image: none; text-shadow: none; color: #3B1F8C; padding: 5px 14px; font-family: Unifont, "Noto Color Emoji"; font-size: 16px; }
menu.nsomenu menuitem label, menu.nsomenu menuitem accellabel { color: #3B1F8C; text-shadow: none; }
menu.nsomenu > menuitem:hover { background-color: #F59AD5; background-image: none; }
menu.nsomenu > menuitem:not(:hover) { background-color: transparent; }
menu.nsomenu menuitem:hover > label, menu.nsomenu menuitem:hover > box > label { color: #FFFFFF; }
menu.nsomenu menuitem:disabled label { color: #A898B8; }
menu.nsomenu separator { background: #D8C4F5; min-height: 2px; margin: 4px 8px; }
menu.nsomenu check, menu.nsomenu radio { background: #FFFFFF; border: 2px solid #5020D0; color: #5020D0; min-width: 12px; min-height: 12px; border-radius: 0; -gtk-icon-shadow: none; }
menu.nsomenu check:checked, menu.nsomenu radio:checked { background: #5020D0; color: #FFFFFF; }
menu.nsomenu menuitem:hover > check, menu.nsomenu menuitem:hover > radio { border-color: #FFFFFF; }
menu.nsomenu arrow { color: #5020D0; }
"""
def style_menu(m):
    if not getattr(style_menu, "done", False):
        pr = Gtk.CssProvider(); pr.load_from_data(MENU_CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), pr, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
        style_menu.done = True
    m.get_style_context().add_class("nsomenu")
    tl = m.get_toplevel()
    if tl: tl.get_style_context().add_class("nsomenu")

def menu_popup(ev):
    """Menu chuột phải gọn: vài mục chính + menu con. Bấm ra ngoài là menu tắt."""
    old_m = getattr(win, "_menu", None)
    if old_m is not None and old_m.get_visible(): return          # menu đang mở thì hông mở thêm cái thứ hai
    if time.time() - getattr(win, "_menu_t", 0) < .4: return        # một cú bấm chỉ mở một menu
    win._menu_t = time.time()
    last = {"t": time.time()}; menus = []
    def mk():
        mm = Gtk.Menu(); style_menu(mm); menus.append(mm)
        mm.connect("motion-notify-event", lambda *_: last.update(t=time.time())); return mm
    def add(mm, label, fn):
        it = Gtk.MenuItem(label=xung(label)); it.connect("activate", lambda *_: (S.update(bedtime=False), fn())); mm.append(it)
        it.connect("select", lambda *_: last.update(t=time.time())); return it
    def sub(mm, label):
        s_ = mk(); it = Gtk.MenuItem(label=xung(label)); it.set_submenu(s_); mm.append(it)
        it.connect("select", lambda *_: last.update(t=time.time())); return s_
    def check(mm, label, on, fn):
        it = Gtk.CheckMenuItem(label=xung(label)); it.set_active(on); it.connect("toggled", lambda w: fn(w.get_active())); mm.append(it)
        it.connect("select", lambda *_: last.update(t=time.time()))
    def sep(mm): mm.append(Gtk.SeparatorMenuItem())
    def pset(k):
        def f(v): PET[k] = v; save_pet()
        return f
    def bye():
        S["face"] = "bye_000"; talk("Bye bye anh~", 60); set_mode("emote", 999); play("window_close")
        GLib.timeout_add(1400, Gtk.main_quit)
    def open_ai(*args):
        d = os.path.dirname(os.path.abspath(__file__)); py = os.path.join(d, "venv", "bin", "python")
        subprocess.Popen([py if os.path.exists(py) else "python3", os.path.join(d, "nso-ai.py"), *args], start_new_session=True)

    m = mk()
    add(m, "💬  Nói chuyện với bé", open_chat)
    if S["mode"] == "sleep": add(m, "☀  Đánh thức bé", wake_up)
    else:
        add(m, "😴  Bé ơi đi ngủ thôi", bedtime)
        add(m, "🌙  Cả hai cùng ngủ (tắt màn hình)", lambda: bedtime(True))
    # ---- Chơi ----
    c = sub(m, "🎮  Chơi với bé")
    tr = sub(c, "🤸  Bé làm trò")
    for k_, lb_ in [("roll", "Lăn tròn"), ("squish", "Nhún bẹp"), ("bigjump", "Nhảy lộn vòng"), ("wobble", "Lắc lư"),
                    ("melt", "Chảy ra"), ("stretch", "Vươn vai"), ("wiggle", "Làm nũng"), ("sneeze", "Hắt xì"),
                    ("look", "Ngó nghiêng"), ("lean", "Nghiêng qua coi"), ("yawn", "Ngáp"), ("shiver", "Run cầm cập")]:
        add(tr, lb_, (lambda k=k_: (unperch() if k in ("roll", "bigjump") and S["perch"] else None, act(k))))
    add(tr, "🎲  Ngẫu nhiên", lambda: act())
    sep(c)
    add(c, "💗  Bắt tim rơi", bt.game_hearts)
    add(c, "🔢  Đoán số", bt.game_guess)
    add(c, "📝  Đố từ vựng TOEIC", lambda: bt.game_quiz("toeic"))
    add(c, "🗾  Đố từ vựng tiếng Nhật N5", lambda: bt.game_quiz("n5"))
    sep(c)
    add(c, "🛏  Cho bé đi ngủ", bedtime)
    add(c, "🍰  Cho bé ăn bánh", feed)
    add(c, "🙈  Trốn tìm", lambda: (unperch(), hide()))
    if am: check(c, "🛋  Ame ở lại ngồi chung với bé", bool(A.get("stay")), ame_stay)
    if am: add(c, "✊  Oẳn tù tì với Ame", lambda: (ame_visit(), S.update(chat=rps_chat()) if A["phase"] else None))
    add(c, "💃  Nhảy", lambda: (talk(line("music")), dance(180)))
    add(c, "🌀  Xoay vòng", lambda: (S.update(spin=20, face="smile_000"), say("love"), set_mode("emote", 30)))
    add(c, "✨  Biến hình!", transform)
    # ---- Nhạc ----
    n = sub(m, "🎵  Nhạc")
    add(n, "🎤  Bé hát một bài", sing)
    if LYR.get("playing"):
        add(n, "🔎  Nghe nhận bài + dò khúc", lambda: recognize(True))
        add(n, "⏪  Lời chậm lại 0.5s", lambda: nudge(-.5))
        add(n, "⏩  Lời nhanh lên 0.5s", lambda: nudge(.5))
        if LYR.get("alts", 0) > 1: add(n, f"🔁  Thử bản lời khác ({LYR['alts']} bản)", next_version)
        add(n, "❌  Sai bài rồi…", open_fix)
        if LYR.get("lines"): add(n, "❓  Câu đang hát nghĩa gì?", explain_line)
        mo = sub(n, "🎭  Bài này là bài…")
        for mk_, ml in (("vui", "😊 Vui"), ("buon", "🌧 Buồn"), ("chill", "🎐 Chill"), ("yeu", "💗 Yêu"), ("cang", "⚡ Căng")):
            def pick(mk_=mk_):
                PET.setdefault("moods", {})[LYR["key"]] = mk_; LYR["mood"] = mk_
                if LYR.get("artist"): PET.setdefault("artist_mood", {})[norm(LYR["artist"])] = mk_   # nhớ gu theo ca sĩ
                save_pet()
                klog(f"anh sửa cảm xúc: {LYR.get('title')} → {mk_}"); talk(f"Dạ, bài này {MOOD_NAME[mk_]} nha~ bé nhớ rồi", 50)
            add(mo, ml, pick)
    add(n, "📊  Tổng kết nhạc tháng này", lambda: bc.show_wrap())
    if bc.month_rows(bc.prev_month()): add(n, "📊  Tổng kết tháng trước", lambda: bc.show_wrap(bc.prev_month()))
    sep(n)
    def set_karaoke(v):
        PET["karaoke"] = v; save_pet()
        if not v and S["bubble"] and S["bubble"].startswith("♪"): S["bubble"] = None
    def set_ksway(v):
        PET["k_sway"] = v; save_pet()
        if not v: S["y"] = S["ground"]
    check(n, "Hát theo bài anh đang nghe", PET.get("karaoke", True), set_karaoke)
    check(n, "Tự dò khúc (Shazam)", PET.get("autosync", True), pset("autosync"))
    check(n, "Biểu cảm theo cảm xúc bài", PET.get("k_mood", True), pset("k_mood"))
    check(n, "Hiệu ứng khung lời", PET.get("k_anim", True), pset("k_anim"))
    check(n, "Đung đưa nhẹ khi hát", PET.get("k_sway", False), set_ksway)
    check(n, "Kể bài hát nói về gì (API)", PET.get("song_about", True), pset("song_about"))
    # ---- Cú đêm ----
    ng = sub(m, "🌙  Cú đêm")
    left = bc.sleep_timer_left()
    if left: add(ng, f"⏹  Hủy hẹn giờ tắt nhạc (còn {left} phút)", bc.sleep_timer_cancel)
    for mins in (15, 30, 45, 60): add(ng, f"😴  Nghe thêm {mins} phút rồi ngủ", lambda mins=mins: bc.sleep_timer(mins))
    add(ng, "🛏  Bé đi ngủ trước", bedtime)
    add(ng, "📅  Tuần này anh thức khuya mấy đêm?", bc.night_report)
    sep(ng)
    check(ng, "Nhắc anh đi ngủ (sau 0h)", PET.get("night_on", True), pset("night_on"))
    # ---- Làm việc ----
    w_ = sub(m, "⏱  Làm việc")
    add(w_, "💻  Máy anh sao rồi?", bc.show_machine)
    if bt.POMO["on"]: add(w_, "⏹  Dừng Pomodoro", bt.pomo_stop)
    else:
        add(w_, "🍅  Pomodoro 25 / 5", lambda: bt.pomo_start(25, 5))
        add(w_, "🍅  Pomodoro 50 / 10", lambda: bt.pomo_start(50, 10))
    add(w_, "⏰  Nhắc việc…", open_reminders)
    add(w_, "📖  Giải thích chữ vừa copy", lambda: bt.explain(bt._clip_text(), loud=True))
    sep(w_)
    check(w_, "Tự giải thích khi copy (API)", PET.get("explain_auto", False), pset("explain_auto"))
    check(w_, "Nhắc uống nước (45 phút)", PET.get("water_on", True), pset("water_on"))
    check(w_, "Nhắc nghỉ mắt (30 phút)", PET.get("eyes_on", True), pset("eyes_on"))
    check(w_, "Ngủ khi anh rời máy", PET.get("afk_on", True), pset("afk_on"))
    # ---- Thay đồ ----
    o = sub(m, "👗  Thay đồ"); group = None
    for key, name in OUTFIT_NAMES:
        it = Gtk.RadioMenuItem.new_with_label_from_widget(group, name); group = it
        it.set_active(PET.get("outfit", "auto") == key)
        it.connect("toggled", lambda w, k=key: w.get_active() and set_outfit(k)); o.append(it)
    sep(o); fr_ = sub(o, "🪑  Giường / ghế"); g2 = None
    for key, name in (("auto", "Tự động (giường lúc ngủ)"), ("bed", "Luôn có giường"), ("chair", "Ngồi ghế"), ("none", "Không có gì")):
        it = Gtk.RadioMenuItem.new_with_label_from_widget(g2, name); g2 = it; it.set_active(PET.get("furniture", "auto") == key)
        def setf(w, k=key):
            if w.get_active():
                PET["furniture"] = k; save_pet()
                if k in ("bed", "chair"): unperch(); S.update(ground=GROUND, y=GROUND, vy=0, vx=0); set_mode("idle", 120)
                talk({"bed": "Giường của bé nè~ êm ghê", "chair": "Bé ngồi ghế ngoan nè 🪑", "none": "Dọn đi rồi nha", "auto": "Tối bé tự lên giường ngủ nha"}[k], 60)
        it.connect("toggled", setf); fr_.append(it)
    # ---- Ame / KAngel AI ----
    _has_ai = os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "nso-ai.py"))
    a_ = sub(m, "📞  Gọi Ame / KAngel") if (_has_ai or am) else Gtk.Menu()
    if _has_ai:
        add(a_, "☎  Mở cuộc gọi", open_ai)
        add(a_, "🎤  Nói qua mic", lambda: open_ai("--listen"))
        add(a_, "⌨  Gõ chữ", lambda: open_ai("--type"))
    if am: add(a_, "🖤  Gọi Ame ra chơi (bản nhỏ)", ame_visit)
    if am: check(a_, "🛋  Ame ở lại ngồi chung với bé", bool(A.get("stay")), ame_stay)
    # ---- Cài đặt ----
    st_ = sub(m, "⚙  Cài đặt")
    def set_sound(v):
        global SOUND; SOUND = v
    def set_talk(v):
        global TALK; TALK = v
    def set_notify(v):
        global NOTIFY; NOTIFY = v
    def set_climb(v):
        global CLIMB; CLIMB = v
        if not v and S["perch"]: unperch(); S.update(vy=-6, vx=0); set_mode("fall", 0)
    def set_grav(v):
        global GRAVITY; GRAVITY = v; PET["gravity"] = v; save_pet()
        if v and not S["perch"] and S["ground"] != GROUND:
            S.update(ground=GROUND, vy=-4, vx=0); talk("Áaa trọng lực!", 40); set_mode("fall", 0)
    def set_ame(v):
        global AME_ON; AME_ON = v
    check(st_, "Ký hiệu cảm xúc quanh bé (💢💧💡…)", PET.get("emotes", True), pset("emotes"))
    check(st_, "Có giường + chăn khi bé ngủ", PET.get("bed", True), pset("bed"))
    check(st_, "Tiếng kêu", SOUND, set_sound)
    check(st_, "Bé tự nói chuyện", TALK, set_talk)
    check(st_, "Báo tin nhắn", NOTIFY, set_notify)
    check(st_, "Leo cửa sổ", CLIMB, set_climb)
    check(st_, "Trọng lực", GRAVITY, set_grav)
    check(st_, "Trông máy (nóng, pin, ổ đĩa, Timeshift)", PET.get("watch_on", True), pset("watch_on"))
    check(st_, "Đeo tai nghe khi anh cắm tai nghe", PET.get("hp_on", True), pset("hp_on"))
    check(st_, "Ghi lại nhạc anh nghe (để tổng kết)", PET.get("stats_on", True), pset("stats_on"))
    if am: check(st_, "Ame ghé chơi", AME_ON, set_ame)
    add(st_, "🧙  Lấy lại tài nguyên…", lambda: open_wizard() or talk("Cần PySide6 để mở wizard á (xem README)", 90))
    gs = sub(st_, "💁  Bé gọi bạn là…"); g3 = None
    for key, name in (("nam", "Anh (nam)"), ("nu", "Chị (nữ)")):
        it = Gtk.RadioMenuItem.new_with_label_from_widget(g3, name); g3 = it
        it.set_active(PET.get("gioi", "nam") == key)
        it.connect("toggled", lambda w, k=key: w.get_active() and set_gioi(k)); gs.append(it)
    sep(gs)
    add(gs, "✏  Tự đặt tên gọi…" + (f"  (đang là: {PET['goi']})" if PET.get("goi") else ""), ask_goi)
    if PET.get("goi"): add(gs, "↺  Bỏ tên tự đặt", lambda: set_goi(""))
    if amy: check(st_, "Ame dạng yukkuri tròn vo", PET.get("ame_yk", True), pset("ame_yk"))
    if am: check(st_, "Ame với bé tám bằng AI", PET.get("ame_ai", True), pset("ame_ai"))
    sep(st_)
    add(st_, "🏠  Xuống đất", lambda: (unperch(), S.update(ground=GROUND, vy=-6, vx=0), set_mode("fall", 0)))
    add(st_, "🪟  Leo lên cửa sổ", lambda: try_climb() or talk("Hông có cửa sổ nào leo được á", 60))
    sep(m)
    add(m, "👋  Tạm biệt", bye)
    m.show_all(); m.popup_at_pointer(ev); win._menu = m

    # Bấm chuột ra ngoài menu → tắt (phòng khi menu hông giữ được chuột); hoặc để yên quá lâu → tự tắt
    seat = Gdk.Display.get_default().get_default_seat(); ptr = seat.get_pointer()
    root = Gdk.get_default_root_window(); was = {"down": True}
    BTN = Gdk.ModifierType.BUTTON1_MASK | Gdk.ModifierType.BUTTON2_MASK | Gdk.ModifierType.BUTTON3_MASK
    def inside(x, y):
        for mm in menus:
            tl = mm.get_toplevel()
            if not mm.get_visible() or not tl.get_window(): continue
            ox, oy = tl.get_window().get_origin()[1:]; ww, hh = tl.get_window().get_width(), tl.get_window().get_height()
            if ox <= x < ox + ww and oy <= y < oy + hh: return True
        return False
    def watch():
        if not m.get_visible(): return False
        _, x, y, mask = root.get_device_position(ptr); down = bool(mask & BTN)
        if inside(x, y): last["t"] = time.time()
        if down and not was["down"] and not inside(x, y): m.popdown(); return False
        was["down"] = down
        if time.time() - last["t"] > MENU_TIMEOUT + 2: m.popdown(); return False
        return True
    GLib.timeout_add(60, watch)

def press(_w, ev):
    if ev.type == getattr(Gdk.EventType, "DOUBLE_BUTTON_PRESS", None) and ev.button == 1:
        S["drag"] = None; unperch(); S["ground"] = GROUND; S["vy"] = -6; S["vx"] = 0; say("omg", 40); set_mode("fall", 0); return
    if ev.button == 3:
        if ev.type == Gdk.EventType.BUTTON_PRESS: menu_popup(ev)
        return True
    S["drag"] = (ev.x_root - S["x"], ev.y_root - S["y"], ev.x_root, ev.y_root, False); S["trail"] = []

def motion(_w, ev):
    if not S["drag"]:
        x = ev.x_root                                           # xoa đầu: rê chuột qua lại
        if S["last_px"] is not None and abs(x - S["last_px"]) > 3:
            d = 1 if x > S["last_px"] else -1
            if d != S["last_dir"]:
                now = time.time(); S["pat"] = [t for t in S["pat"] if now - t < 1.2] + [now]; S["last_dir"] = d
                if len(S["pat"]) >= 5 and S["mode"] not in ("drag", "fall", "fly"):
                    S["pat"] = []; S["pokes"] = 0
                    S["face"] = random.choice(["smile_000", "wink_000"]); fx("hearts", 60)
                    if random.random() < .5: say(random.choice(["heart", "love", "eien"]), 50)
                    else: talk(line("pat"), 60)
                    play(random.choice(["nadenade_1", "nadenade_2"])); set_mode("emote", 55); ame_jealous()
        S["last_px"] = x
        return
    ox, oy, sx, sy, moved = S["drag"]
    if moved or abs(ev.x_root - sx) + abs(ev.y_root - sy) > 6:
        if not moved: talk(line("carry"), 999); S["drag_fast"] = 0
        S["bedtime"] = False; S["drag"] = (ox, oy, sx, sy, True); set_mode("drag", 0); unperch(); S["hiding"] = False
        tr = S["trail"]
        if len(tr) >= 2:                                         # kéo nhanh quá thì bé mới sợ
            dt = max(1e-3, tr[-1][0] - tr[0][0]); sp = math.hypot(tr[-1][1] - tr[0][1], tr[-1][2] - tr[0][2]) / dt
            S["drag_fast"] = sp > 1500
        S["x"] = int(max(LEFT, min(RIGHT, ev.x_root - ox))); S["y"] = int(max(CEIL, min(GROUND, ev.y_root - oy)))
        S["trail"] = (S["trail"] + [(time.time(), ev.x_root, ev.y_root)])[-6:]

def release(_w, ev):
    if not S["drag"]: return
    moved = S["drag"][4]; S["drag"] = None
    if S["mode"] == "alarm" and not moved: stop_alarm(); return            # bấm vào bé để tắt báo thức
    if S["mode"] == "sleep" and not moved: wake_up(); return                # bấm vào là bé thức dậy
    if S["mode"] == "sing" and not moved:
        stop_song(); talk("Ủa, hông cho bé hát hả…", 60); S["face"] = "cry_000"; set_mode("emote", 50); return
    if moved:
        S["stamp"] = None; S["stamp_t"] = 0
        tr = S["trail"]; vx = vy = 0
        if len(tr) >= 2 and time.time() - tr[-1][0] < .1:
            dt = max(1e-3, tr[-1][0] - tr[0][0])
            vx = (tr[-1][1] - tr[0][1]) / dt / FPS; vy = (tr[-1][2] - tr[0][2]) / dt / FPS
        if math.hypot(vx, vy) > 12:                             # quăng mạnh: bé bay
            S["vx"] = max(-40, min(40, vx)); S["vy"] = max(-40, min(40, vy)); talk(line("throw"), 40)
            S["ground"] = GROUND; set_mode("fly", 0)
        elif GRAVITY:
            S["vx"] = 0; S["vy"] = 0; S["ground"] = GROUND; set_mode("fall", 0)
        else:
            S["ground"] = S["y"]; S["face"] = "wink_000"; talk(line("place"), 50); play("pop_tutorial"); set_mode("emote", 40)
        return
    if S.get("hiding"):
        S["hiding"] = False; talk(line("found"), 70); laugh(False); fx("sparkle", 60); play("piporo")
        S["target"] = random.randint(LEFT + 200, RIGHT - 200); return
    S["pokes"] += 1; play("jine_send_stamp"); S["flinch"] = 5                       # giật mình xíu rồi mới phản ứng
    r = random.random()
    if S["pokes"] >= 8:
        S["face"] = "rage_002"; talk(random.choice(["CHỌC NỮA LÀ BÉ BAN ANH KHỎI KÊNH!!", "Đủ rồi nha!!!", "Anh rảnh quá hen?!"]), 60)
    elif S["pokes"] >= 5:
        S["face"] = random.choice(["anger_000", "pout_000", "rage_000", "rage_001"])
        if r < .5: say(random.choice(["idc", "imded"]))
        else: talk(line("angry"), 60)
    elif S["pokes"] >= 3:
        if random.random() < .4: S["face"] = random.choice(["uhh_000", "uhh_001"]); talk(random.choice(["…anh đang làm gì vậy.", "Ờm… chọc hoài vậy…", "Bé cạn lời luôn á."]), 50)
        else: S["face"] = "cry_000"; say(random.choice(["pien", "pien2", "sorry", "gomen"]))
    elif r < .2:
        S["spin"] = 20; S["face"] = "smile_000"; say(random.choice(["love", "eien"]))
    elif r < .4:
        laugh(); return
    elif r < .6:
        S["face"] = "teach_000"; talk(line("poke"), 45)
    else:
        S["face"] = random.choice(["smile_000", "bye_000", "wink_000", "teach_001"])
        say(random.choice(["love", "heart", "ok", "this"]))
    set_mode("emote", 50)

def enter(_w, ev):
    if S["mode"] == "idle": face_to(1 if ev.x > WW / 2 else -1)

def realize(_w):
    nen.input_shape(win, (int((WW - SW) / 2), TOP, SW, SH))

win.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK |
               Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.ENTER_NOTIFY_MASK)
win.connect("draw", on_draw); win.connect("button-press-event", press)
win.connect("motion-notify-event", motion); win.connect("button-release-event", release)
win.connect("enter-notify-event", enter); win.connect("realize", realize); win.connect("destroy", Gtk.main_quit)
win.move(S["x"], S["y"]); win.show_all()
_sp = special_greeting()
if _sp:
    S["face"] = "smile_001"; talk(_sp, 150); fx("sparkle", 150); play("piporo"); set_mode("laugh", 90)
    if today()[:2] == BIRTHDAY: S["ame_next"] = time.time() + 20          # Ame cũng ra chúc
else:
    S["face"] = "bye_000"; talk(line(period()), 90); play("piporo"); set_mode("emote", 80)   # chào anh
GLib.timeout_add(int(1000 / FPS), step)
GLib.timeout_add(200, track)
GLib.timeout_add(15000, check_reminders)
import signal
import be_them as bt
bt.G = globals()
GLib.timeout_add(1000, bt.work_tick)
import be_canh as bc                                   # cú đêm · thống kê nhạc · tai nghe · trông máy
bc.G = globals()
GLib.timeout_add(1000, bc.tick)
weather_poll(); GLib.timeout_add(30 * 60 * 1000, weather_poll); GLib.timeout_add(5000, context_tick)
Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).connect("owner-change", bt.on_clip)
nen.signal_add("SIGUSR2", bt.explain_clip)                       # phím tắt: pkill -USR2 -f kangel-pet.py (chỉ Linux)
klog(f"bé khởi động — romaji: {'cutlet' if romaji('僕') and _kks and _kks[0] == 'cutlet' else 'dự phòng'}, "
     f"dò khúc: {'có' if os.path.exists(VENV_PY) and os.path.exists(NHAN_BAI) else 'thiếu'}")
threading.Thread(target=lyr_poll, args=(0,), daemon=True).start()
GLib.timeout_add(4000, karaoke_watchdog)
import signal
GLib.timeout_add_seconds(40, lambda: (ame_ai_fetch(), False)[1])
if am and PET.get("ame_stay"): GLib.timeout_add_seconds(12, lambda: (ame_stay(True), False)[1])           # viết sẵn kịch bản đầu tiên
GLib.timeout_add_seconds(1200, lambda: (ame_ai_fetch() if not ame_ai_ready() else None, True)[1])   # cũ quá thì viết lại
nen.signal_add("SIGUSR1", ame_visit)                             # bảng Desktop gọi Ame (chỉ Linux)
if ame:
    ame.connect("draw", ame_draw); GLib.timeout_add(int(1000 / FPS), ame_step)
watch_notifications()
Gtk.main()
