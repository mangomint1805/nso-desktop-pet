"""Lấy tài nguyên cho bé từ bản game CỦA NGƯỜI DÙNG (repo không kèm tài nguyên game nào).
Dùng chung cho wizard (wizard.py) và dòng lệnh (lay-tai-nguyen.py). Chạy được trên Linux và Windows.

Nhận 3 kiểu nguồn:
  • "game"   – thư mục game Unity (bản Steam): rút hình/âm thanh thẳng từ file dữ liệu (cần thư viện UnityPy)
  • "export" – thư mục đã xuất bằng công cụ như AssetRipper: có khung hình stream_cho_yukkuri_<mặt>_000.png
  • "ready"  – thư mục đã có sẵn hình mặt bé đúng tên (idle_000.png …, 98×74, nền trong suốt)
"""
import json, os, re, shutil, sys, tempfile
from collections import deque

APP = "nso-desktop-pet"
FACES = ["idle_000", "idle_001", "smile_000", "smile_001", "smile_002", "smile_003", "anger_000", "cry_000",
         "teach_000", "teach_001", "wink_000", "bye_000"]
EXTRA = ["pout_000", "rage_000", "rage_001", "rage_002", "uhh_000", "uhh_001", "giatminh_000"]   # không bắt buộc
FRAME = "stream_cho_yukkuri_{}.png"             # khung hình stream 348×227 của game
FLINCH = "stream_cho_reaction_yukkuri1_001.png"  # khung giật mình
CROP = (250, 132, 348, 206)                     # vùng bé yukkuri trong khung hình stream
SUBDIRS = {"stamp": ("pet", "stamp"), "sfx": ("pet", "sfx"), "ame": ("ame",), "ame_yk": ("ame_yk",), "transform": ("transform",)}
SFX = ["piporo", "pop_tutorial", "jine_send_stamp", "nadenade_1", "nadenade_2", "kirakira", "gaan"]   # âm thanh bé dùng
STAMPS = ["eien", "gomen", "hao", "heart", "idc", "imded", "love", "ok", "omg", "pien", "pien2", "pienface",
          "saikou", "sorena", "sorry", "this"]
GAME_NAMES = ("NEEDY STREAMER OVERLOAD", "NEEDY GIRL OVERDOSE", "Needy Streamer Overload", "NEEDY GIRL OVERDOSE (Steam)")

# ---------------- đường dẫn theo hệ điều hành ----------------
WIN = sys.platform.startswith("win")
def data_dir():
    if WIN: return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~\\AppData\\Local"), APP)
    return os.path.expanduser(f"~/.local/share/{APP}")
def config_dir():
    if WIN: return os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~\\AppData\\Roaming"), APP)
    return os.path.expanduser(f"~/.config/{APP}")
def default_out(): return os.path.join(data_dir(), "assets")
def config_path(): return os.path.join(config_dir(), "config.json")

def load_config():
    try: return json.load(open(config_path(), encoding="utf-8"))
    except Exception: return {}
def save_config(cfg):
    os.makedirs(config_dir(), exist_ok=True)
    json.dump(cfg, open(config_path(), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def have_pet(out=None):
    """Đã có đủ hình mặt cơ bản chưa?"""
    out = out or load_config().get("asset_dir") or default_out()
    return os.path.isfile(os.path.join(os.path.expanduser(out), "pet", "idle_000.png"))

# ---------------- tìm game Steam ----------------
def _steam_roots():
    roots = []
    if WIN:
        try:
            import winreg
            for hive, key in ((winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
                              (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam")):
                try:
                    with winreg.OpenKey(hive, key) as k:
                        for name in ("SteamPath", "InstallPath"):
                            try: roots.append(winreg.QueryValueEx(k, name)[0])
                            except OSError: pass
                except OSError: pass
        except ImportError: pass
        for pf in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")):
            if pf: roots.append(os.path.join(pf, "Steam"))
    else:
        roots += [os.path.expanduser(p) for p in ("~/.steam/steam", "~/.steam/root", "~/.local/share/Steam",
                                                    "~/.var/app/com.valvesoftware.Steam/.local/share/Steam",
                                                    "~/snap/steam/common/.local/share/Steam")]
    libs = []
    for r in roots:
        if not os.path.isdir(r): continue
        libs.append(r)
        vdf = os.path.join(r, "steamapps", "libraryfolders.vdf")          # các ổ thư viện Steam khác
        try:
            for p in re.findall(r'"path"\s+"([^"]+)"', open(vdf, encoding="utf-8", errors="ignore").read()):
                libs.append(p.replace("\\\\", "\\"))
        except OSError: pass
    seen, out = set(), []
    for l in libs:
        k = os.path.normcase(os.path.realpath(l))
        if k not in seen: seen.add(k); out.append(l)
    return out

def find_games():
    """Danh sách thư mục game NSO cài qua Steam tìm được trên máy."""
    found = []
    for lib in _steam_roots():
        common = os.path.join(lib, "steamapps", "common")
        if not os.path.isdir(common): continue
        for d in os.listdir(common):
            if d.upper().startswith(("NEEDY STREAMER", "NEEDY GIRL")) and os.path.isdir(os.path.join(common, d)):
                found.append(os.path.join(common, d))
    return found

def unity_data_dir(path):
    """Thư mục *_Data của game Unity (hoặc chính nó), None nếu không phải game Unity."""
    cands = [path] + [os.path.join(path, d) for d in (os.listdir(path) if os.path.isdir(path) else []) if d.endswith("_Data")]
    for c in cands:
        if os.path.isfile(os.path.join(c, "globalgamemanagers")) or os.path.isfile(os.path.join(c, "data.unity3d")) \
           or os.path.isfile(os.path.join(c, "resources.assets")):
            return c
    return None

def have_unitypy():
    try:
        import UnityPy  # noqa: F401
        return True
    except ImportError: return False

# ---------------- xử lý hình ----------------
def key_out(img):
    """Tách nền: điểm ảnh nối liền mép khung và cùng màu mép → trong suốt."""
    im = img.convert("RGBA"); W, H = im.size; px = im.load()
    edge = {px[x, y][:3] for x in range(W) for y in (0, H - 1)} | {px[x, y][:3] for y in range(H) for x in (0, W - 1)}
    seen = set(); q = deque([(x, y) for x in range(W) for y in (0, H - 1)] + [(x, y) for y in range(H) for x in (0, W - 1)])
    while q:
        x, y = q.popleft()
        if (x, y) in seen or not (0 <= x < W and 0 <= y < H) or px[x, y][:3] not in edge: continue
        seen.add((x, y)); px[x, y] = (0, 0, 0, 0)
        q.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    return im

def _find(root, names):
    want = {n.lower(): n for n in names}; out = {}
    for r, _d, fs in os.walk(root):
        for f in fs:
            k = f.lower()
            if k in want and want[k] not in out: out[want[k]] = os.path.join(r, f)
    return out

def _find_dir(root, name):
    for r, ds, _f in os.walk(root):
        for d in ds:
            if d.lower() == name: return os.path.join(r, d)
    return None

# ---------------- rút từ game Unity ----------------
def extract_unity(game_dir, tmp, progress=None):
    """Rút các hình/âm thanh bé cần từ file dữ liệu game vào thư mục tmp (dạng "export")."""
    import UnityPy
    data = unity_data_dir(game_dir)
    if not data: raise RuntimeError("Không thấy dữ liệu game Unity trong thư mục này.")
    files = [os.path.join(r, f) for r, _d, fs in os.walk(data) for f in fs
             if f.endswith((".assets", ".unity3d", ".bundle", ".resource")) or f in ("globalgamemanagers",) or f.startswith("level")]
    want_png = {FRAME.format(f)[:-4] for f in FACES + EXTRA} | {FLINCH[:-4]}
    want_stamp = {s.lower() for s in STAMPS}; want_sfx = {s.lower() for s in SFX}
    got = 0
    for i, fp in enumerate(files):
        if progress: progress(i / max(1, len(files)), os.path.basename(fp))
        try: env = UnityPy.load(fp)
        except Exception: continue
        for obj in env.objects:
            t = obj.type.name
            if t not in ("Sprite", "Texture2D", "AudioClip"): continue
            try: d = obj.read()
            except Exception: continue
            name = (getattr(d, "m_Name", None) or getattr(d, "name", "") or "").strip()
            low = name.lower()
            try:
                if t in ("Sprite", "Texture2D") and (low in want_png or low.startswith("stamp_") and low[6:] in want_stamp):
                    sub = "stamp" if low.startswith("stamp_") else ""
                    dst = os.path.join(tmp, sub, (low[6:] if sub else name) + ".png")
                    if not os.path.exists(dst):
                        os.makedirs(os.path.dirname(dst), exist_ok=True); d.image.save(dst); got += 1
                elif t == "AudioClip" and low in want_sfx:
                    for _n, raw in d.samples.items():
                        dst = os.path.join(tmp, "sfx", low + ".wav")
                        if not os.path.exists(dst):
                            os.makedirs(os.path.dirname(dst), exist_ok=True); open(dst, "wb").write(raw); got += 1
                        break
            except Exception: continue
    if progress: progress(1.0, "xong")
    return got

# ---------------- dò nguồn ----------------
def _lang():
    """vi hay en: NSO_PET_LANG → "lang" trong config → ngôn ngữ của máy (Windows: ngôn ngữ giao diện)."""
    v = os.environ.get("NSO_PET_LANG") or load_config().get("lang")
    if v: return "vi" if v.lower().startswith("vi") else "en"
    for k in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        if os.environ.get(k): return "vi" if os.environ[k].lower().startswith("vi") else "en"
    if WIN:
        try:
            import ctypes
            return "vi" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x2A else "en"
        except Exception: pass
    try:
        import locale
        return "vi" if (locale.getlocale()[0] or "").lower().startswith(("vi", "vietnam")) else "en"
    except Exception: return "en"
LANG = _lang()
def L(vi, en):
    return vi if LANG == "vi" else en

class Scan:
    """Kết quả dò một thư mục nguồn: biết lấy được gì trước khi chép."""
    def __init__(self, src):
        self.src = src; self.kind = None; self.faces = {}; self.extra = {}; self.flinch = None; self.subdirs = {}; self.note = ""

    def ok(self): return bool(self.faces)
    def missing(self): return [f for f in FACES if f not in self.faces]

    def image(self, name):
        """Hình (PIL, RGBA, 98×74) của một mặt để xem trước / lưu."""
        from PIL import Image
        kind, path = (self.faces.get(name) or self.extra.get(name) or (None, None))
        if name == "giatminh_000" and not path and self.flinch: kind, path = "frame", self.flinch
        if not path: return None
        im = Image.open(path)
        if kind == "frame":
            if im.size != (348, 227): return None
            return key_out(im.crop(CROP))
        return im.convert("RGBA")

def scan(src, progress=None, tmp=None):
    s = Scan(src)
    if not os.path.isdir(src): s.note = L("Không thấy thư mục.", "Folder not found."); return s
    if unity_data_dir(src) and not _find(src, [FRAME.format(FACES[0]), FACES[0] + ".png"]):
        if not have_unitypy():
            s.kind = "game"; s.note = L("Đây là thư mục game, nhưng máy chưa có thư viện UnityPy để rút hình (pip install UnityPy).",
                                     "This is the game folder, but UnityPy isn't installed, so the sprites can't be read (pip install UnityPy).")
            return s
        tmp = tmp or tempfile.mkdtemp(prefix="nso-pet-")
        n = extract_unity(src, tmp, progress)
        s2 = scan(tmp); s2.src = tmp; s2.kind = "game"; s2.game = src
        if not s2.ok(): s2.note = L(f"Đã đọc dữ liệu game ({n} mục) nhưng không thấy khung hình của bé.", f"Read the game data ({n} items) but found none of her frames.")
        return s2
    ready = _find(src, [f + ".png" for f in FACES + EXTRA])
    frames = _find(src, [FRAME.format(f) for f in FACES + EXTRA] + [FLINCH])
    for f in FACES + EXTRA:
        tgt = s.faces if f in FACES else s.extra
        if f + ".png" in ready: tgt[f] = ("ready", ready[f + ".png"])
        elif FRAME.format(f) in frames: tgt[f] = ("frame", frames[FRAME.format(f)])
    s.flinch = frames.get(FLINCH)
    s.kind = s.kind or ("ready" if any(k == "ready" for k, _ in s.faces.values()) else "export")
    for sub in SUBDIRS:
        d = _find_dir(src, sub)
        if d:
            n = len([f for f in os.listdir(d) if f.lower().endswith((".png", ".wav"))])
            if n: s.subdirs[sub] = (d, n)
    if not s.ok(): s.note = L("Không thấy hình mặt nào của bé trong thư mục này.", "No faces found in this folder.")
    return s

# ---------------- chép vào chỗ của bé ----------------
def install(s, out=None, log=print):
    """Lưu hình/âm thanh từ kết quả dò vào thư mục tài nguyên của bé, ghi config. Trả về số mặt đã lưu."""
    out = os.path.expanduser(out or default_out()); pet = os.path.join(out, "pet"); os.makedirs(pet, exist_ok=True)
    done = 0
    for f in FACES + EXTRA:
        if f in FACES and f not in s.faces: log(f"  · thiếu / missing: {f}"); continue
        im = s.image(f)
        if im is None: continue
        im.save(os.path.join(pet, f + ".png"))
        if f in FACES: done += 1
        else: log(f"  ✓ thêm mặt {f}")
    for sub, (d, _n) in s.subdirs.items():
        dest = os.path.join(out, *SUBDIRS[sub]); os.makedirs(dest, exist_ok=True); n = 0
        if os.path.realpath(d) == os.path.realpath(dest): continue
        for f in os.listdir(d):
            if f.lower().endswith((".png", ".wav")): shutil.copy(os.path.join(d, f), dest); n += 1
        if n: log(f"  ✓ {sub}: {n} file")
    if done:
        cfg = load_config(); cfg["asset_dir"] = out; save_config(cfg)
    return done
