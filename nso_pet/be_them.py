"""Tính năng thêm cho bé dưa hấu: canh giờ làm việc, giải thích chữ vừa copy, mini game.
kangel-pet.py gắn G = globals() của nó vào đây (để dùng talk, set_mode, S, PET…)."""
import ctypes, ctypes.util, json, math, os, random, re, subprocess, time, urllib.request
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib
import cairo

G = {}
PU, PI, BG, INK = (.31, .13, .82), (.96, .6, .84), (.99, .94, .98), (.23, .12, .55)

def _g(n): return G[n]
def talk(t, f=100): G["talk"](t, f)
def notify(title, body):
    body = G["xung"](body) if "xung" in G else body
    import nen; nen.notify("Bé KAngel", title, body)

# ======================= 1. CANH GIỜ LÀM VIỆC =======================
POMO = {"on": False}
def pomo_start(work=25, brk=5):
    POMO.update(on=True, phase="work", work=work, brk=brk, end=time.time() + work * 60, n=0)
    S = _g("S"); S["face"] = "teach_000"; talk(f"Bắt đầu {work} phút tập trung nha anh! Bé canh giờ cho~", 90)
    _g("set_mode")("emote", 60)
def pomo_stop():
    if POMO["on"]: talk(f"Dừng rồi nè. Hôm nay anh xong {POMO['n']} hiệp đó~", 80)
    POMO["on"] = False

def _xidle():
    """Số giây anh không đụng chuột/phím (qua XScreenSaver; Windows: GetLastInputInfo)."""
    import nen
    if nen.WIN:
        try: return nen.W().idle_seconds()
        except Exception: return 0
    if not hasattr(_xidle, "lib"):
        try:
            x11 = ctypes.cdll.LoadLibrary(ctypes.util.find_library("X11")); xss = ctypes.cdll.LoadLibrary(ctypes.util.find_library("Xss"))
            class Info(ctypes.Structure):
                _fields_ = [("window", ctypes.c_ulong), ("state", ctypes.c_int), ("kind", ctypes.c_int),
                            ("since", ctypes.c_ulong), ("idle", ctypes.c_ulong), ("event_mask", ctypes.c_ulong)]
            x11.XOpenDisplay.restype = ctypes.c_void_p; x11.XDefaultRootWindow.restype = ctypes.c_ulong
            x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
            xss.XScreenSaverAllocInfo.restype = ctypes.POINTER(Info)
            xss.XScreenSaverQueryInfo.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(Info)]
            dpy = x11.XOpenDisplay(None); _xidle.lib = (xss, dpy, x11.XDefaultRootWindow(dpy), xss.XScreenSaverAllocInfo())
        except Exception: _xidle.lib = None
    if not _xidle.lib: return 0
    xss, dpy, root, info = _xidle.lib
    xss.XScreenSaverQueryInfo(dpy, root, info); return info.contents.idle / 1000

WORK = {"afk": False, "afk_t": 0, "water": time.time(), "eyes": time.time()}
def work_tick():
    """Gọi mỗi giây."""
    S, PET = _g("S"), _g("PET"); now = time.time(); idle = _xidle()
    if S.get("bedtime"): WORK["afk"] = False; WORK["water"] = WORK["eyes"] = now; return True   # bé đang ngủ thật
    # ---- anh rời máy / quay lại ----
    if PET.get("afk_on", True):
        if not WORK["afk"] and idle > 300 and S["mode"] in ("idle", "emote", "hop"):
            WORK.update(afk=True, afk_t=now - idle); S["face"] = "idle_001"; talk("Anh đi đâu rồi… bé ngủ xíu nha… zzz", 90)
            _g("set_mode")("sleep", 10 ** 7)
        elif WORK["afk"] and idle < 2:
            WORK["afk"] = False; gone = (now - WORK["afk_t"]) / 60
            msg = ("Anh về rồi! Nhớ anh ghê~" if gone < 30 else "Đi lâu quá trời… bé tưởng anh bỏ bé luôn rồi 😤"
                   if gone < 180 else "Anh đi cả buổi luôn á!? Bé chờ muốn mọc rễ luôn rồi nè")
            S["face"] = "smile_001"; _g("set_mode")("emote", 80); talk(msg, 110); G["play"]("piporo")
            WORK["water"] = WORK["eyes"] = now                  # vừa nghỉ xong thì khỏi nhắc liền
    if WORK["afk"]: return True
    # ---- pomodoro ----
    if POMO["on"] and now >= POMO["end"]:
        if POMO["phase"] == "work":
            POMO["n"] += 1; POMO.update(phase="break", end=now + POMO["brk"] * 60)
            msg = f"Xong hiệp {POMO['n']} rồi! Nghỉ {POMO['brk']} phút đi anh, đứng dậy vươn vai nè~"
        else:
            POMO.update(phase="work", end=now + POMO["work"] * 60); msg = "Hết giờ nghỉ! Quay lại làm tiếp nha, cố lên~"
        S["face"] = "teach_000"; _g("set_mode")("emote", 120); talk(msg, 160); G["play"]("piporo"); notify("Pomodoro", msg)
    # ---- nhắc uống nước / nghỉ mắt (chỉ khi anh đang ngồi máy, không trong giờ nghỉ pomodoro) ----
    busy = S["mode"] not in ("idle", "hop", "emote") or (POMO["on"] and POMO["phase"] == "break")
    if PET.get("water_on", True) and now - WORK["water"] > 45 * 60 and not busy:
        WORK["water"] = now; S["face"] = "teach_001"; _g("set_mode")("emote", 90)
        talk(random.choice(["Uống nước đi anh! Một ly thôi cũng được 💧", "Anh uống nước chưa? Bé khát giùm anh luôn rồi nè",
                            "Nhắc nhỏ: uống nước~ Da đẹp, đầu tỉnh!"]), 130)
    if PET.get("eyes_on", True) and now - WORK["eyes"] > 30 * 60 and not busy:
        WORK["eyes"] = now; S["face"] = "teach_000"; _g("set_mode")("emote", 90)
        talk("Nghỉ mắt 20 giây nha: nhìn ra xa tầm 6 mét đi anh 👀", 140)
    return True

def draw_timer(cr, WW, WH):
    """Đồng hồ nhỏ cạnh bé khi đang pomodoro."""
    if not POMO["on"]: return
    left = max(0, int(POMO["end"] - time.time())); txt = f"{left // 60:02d}:{left % 60:02d}"
    work = POMO["phase"] == "work"
    G["pixfont"](cr, "Unifont", 16); tw = cr.text_extents(txt).x_advance
    x, y = WW - tw - 14, WH - 24
    cr.set_source_rgb(*((.86, .2, .35) if work else (.2, .6, .4))); cr.rectangle(x - 4, y - 2, tw + 12, 22); cr.fill()
    cr.set_source_rgb(1, 1, 1); cr.rectangle(x - 2, y, tw + 8, 18); cr.fill()
    cr.set_source_rgb(*((.86, .2, .35) if work else (.2, .6, .4))); cr.move_to(x + 2, y + 14); cr.show_text(txt)

# ======================= 2. GIẢI THÍCH CHỮ VỪA COPY =======================
EXP = {"last": "", "win": None, "busy": False}
def _clip_text():
    try: return (Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text() or "").strip()
    except Exception: return ""

def explain_clip(*_):
    explain(_clip_text(), loud=True); return False

def _ok_text(t):
    if not t or len(t) > 220 or len(t) < 1: return False
    if re.match(r"^(https?://|www\.|/|~|\$|[A-Za-z]:\\)", t) or t.count("\n") > 3: return False
    if re.search(r"[{};=<>]|\b(def|import|sudo|function|return)\b", t): return False   # trông giống code
    return bool(re.search(r"[A-Za-z぀-ヿ一-鿿가-힯]", t))

def on_clip(*_):
    if not G["PET"].get("explain_auto", False): return
    t = _clip_text()
    if t != EXP["last"] and _ok_text(t) and not re.search(r"[ăâđêôơưáàảãạéèẻẽẹíìỉĩịóòỏõọúùủũụýỳỷỹỵ]", t.lower()):
        GLib.timeout_add(400, lambda: (explain(t), False)[1])

def explain(text, loud=False):
    if not _ok_text(text):
        if loud: talk("Anh copy chữ nào trước đã nha (dưới 220 ký tự, hông phải link hay code)", 90)
        return
    if not G["api_key"]():
        if loud: talk("Cần API key mới giải thích được á", 80)
        return
    if EXP["busy"]: return
    EXP.update(last=text, busy=True); S = G["S"]; S["face"] = "teach_001"; talk("Để bé xem nào…", 300)
    prompt = (f"Giải thích ngắn gọn bằng tiếng Việt cho người Việt cho đoạn sau: «{text}»\n"
              "- Nếu là từ/cụm từ: dòng 1 ghi từ + phiên âm (IPA cho tiếng Anh; romaji cho tiếng Nhật; romanization cho tiếng Hàn; pinyin cho tiếng Trung) + loại từ; "
              "dòng 2 nghĩa tiếng Việt; dòng 3 một ví dụ ngắn kèm nghĩa.\n"
              "- Nếu là câu: dòng 1 bản dịch tiếng Việt tự nhiên; dòng 2 một điểm ngữ pháp/từ đáng chú ý.\n"
              "Tối đa 4 dòng, không markdown, không lời mở đầu.")
    body = json.dumps({"model": G["MODEL"], "max_tokens": 220, "messages": [{"role": "user", "content": prompt}]}).encode()
    def job():
        try:
            req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
                "x-api-key": G["api_key"](), "anthropic-version": "2023-06-01", "content-type": "application/json"})
            out = "".join(b.get("text", "") for b in json.load(urllib.request.urlopen(req, timeout=30)).get("content", [])).strip()
        except Exception as e: out = f"Lỗi rồi… ({type(e).__name__})"
        GLib.idle_add(show_card, text, out)
    import threading; threading.Thread(target=job, daemon=True).start()

def show_card(src, body):
    EXP["busy"] = False; S = G["S"]; S["bubble"] = None; S["face"] = "smile_000"
    if EXP["win"]: EXP["win"].destroy()
    w = Gtk.Window(type=Gtk.WindowType.POPUP); w.set_app_paintable(True)
    v = w.get_screen().get_rgba_visual()
    if v: w.set_visual(v)
    CW = 380; tmp = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1)); G["pixfont"](tmp, "Unifont", 16)
    rows = []
    for ln in body.splitlines():
        if ln.strip(): rows += G["pxwrap"](tmp, ln.strip(), CW - 30)
    rows = rows[:10]; head = G["_fit"](tmp, "» " + src.replace("\n", " "), CW - 40)
    CH = 34 + len(rows) * 19 + 22
    w.set_default_size(CW, CH)
    def draw(_w, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE); cr.set_source_rgba(0, 0, 0, 0); cr.paint(); cr.set_operator(cairo.OPERATOR_OVER)
        G["pixfont"](cr, "Unifont", 16)
        cr.set_source_rgb(*PU); cr.rectangle(2, 12, CW - 4, CH - 14); cr.fill()
        cr.set_source_rgb(*PI); cr.rectangle(5, 15, CW - 10, CH - 20); cr.fill()
        cr.set_source_rgb(*BG); cr.rectangle(7, 17, CW - 14, CH - 24); cr.fill()
        tw = cr.text_extents(head).x_advance; cr.set_source_rgb(*PU); cr.rectangle(14, 0, tw + 14, 22); cr.fill()
        cr.set_source_rgb(1, 1, 1); cr.move_to(21, 16); cr.show_text(head)
        for i, r in enumerate(rows):
            cr.set_source_rgb(*(INK if i else (.85, .3, .6))); cr.move_to(16, 46 + i * 19); cr.show_text(r)
        return False
    w.connect("draw", draw); w.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
    w.connect("button-press-event", lambda *_: (w.destroy(), EXP.update(win=None)))
    scr = w.get_screen(); x = int(S["x"] + G["WW"] / 2 - CW / 2); y = int(S["y"] + G["TOP"] - CH - 8)
    w.move(max(0, min(scr.get_width() - CW, x)), max(0, y)); w.show_all(); EXP["win"] = w
    GLib.timeout_add(25000, lambda: (w.get_visible() and (w.destroy(), EXP.update(win=None)), False)[-1])
    return False

# ======================= 3. MINI GAME =======================
def _game_win(title, w, h):
    win = Gtk.Window(title=title); win.set_keep_above(True); win.set_resizable(False); win.set_default_size(w, h)
    css = Gtk.CssProvider(); css.load_from_data(b"""
      .nsogame { background: #FFF4FA; } .nsogame label { color: #3B1F8C; font-family: Unifont; font-size: 16px; }
      .nsogame button { font-family: Unifont; font-size: 16px; border-radius: 0; border: 2px solid #B89AF5; background: #FDE4F5; color: #3B1F8C; padding: 8px; }
      .nsogame button:hover { background: #F59AD5; color: #FFFFFF; }
      .nsogame entry { font-family: Unifont; font-size: 18px; border-radius: 0; border: 2px solid #5020D0; background: #FFFFFF; color: #3B1F8C; }
      .nsogame .big { font-size: 28px; } .nsogame .ok { color: #2E8B57; } .nsogame .bad { color: #C4245E; }""")
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    win.get_style_context().add_class("nsogame"); return win

def _react(score_good, msg_good, msg_bad):
    S = G["S"]
    if score_good: S["face"] = "smile_002"; talk(msg_good, 120); G["say"]("love")
    else: S["face"] = "cry_000"; talk(msg_bad, 120)
    G["set_mode"]("emote", 90)

# ---- 3a. Bắt tim rơi ----
def game_hearts():
    W, H, DUR = 360, 460, 30
    win = _game_win("Bắt tim với bé", W, H); da = Gtk.DrawingArea(); da.set_size_request(W, H); win.add(da)
    st = {"x": W / 2, "items": [], "score": 0, "miss": 0, "t0": time.time(), "last": time.time(), "over": False}
    def spawn():
        bad = random.random() < .18                        # đám mây xám: bắt trúng bị trừ điểm
        st["items"].append({"x": random.randint(20, W - 20), "y": -10, "v": random.uniform(110, 190 + st["score"] * 4), "bad": bad})
    def tick():
        if st["over"] or not win.get_visible(): return False
        now = time.time(); dt = now - st["last"]; st["last"] = now
        if random.random() < dt * (1.4 + (now - st["t0"]) / 15): spawn()
        for it in st["items"][:]:
            it["y"] += it["v"] * dt
            if H - 52 < it["y"] < H - 30 and abs(it["x"] - st["x"]) < 34:
                st["items"].remove(it); st["score"] += -2 if it["bad"] else 1
                if not it["bad"]: G["play"]("pop_tutorial")
            elif it["y"] > H:
                st["items"].remove(it); st["miss"] += 0 if it["bad"] else 1
        if now - st["t0"] >= DUR:
            st["over"] = True; best = G["PET"].get("best_hearts", 0)
            if st["score"] > best: G["PET"]["best_hearts"] = st["score"]; G["save_pet"]()
            _react(st["score"] >= 15, f"{st['score']} tim! Anh giỏi quá đi~" + (" Kỷ lục mới luôn!" if st["score"] > best else ""),
                   f"Có {st['score']} tim à… chơi lại đi anh, bé tin anh làm được mà!")
        da.queue_draw(); return not st["over"]
    def draw(_w, cr):
        cr.set_source_rgb(*BG); cr.paint(); G["pixfont"](cr, "Unifont", 16)
        for it in st["items"]:
            x, y = int(it["x"]), int(it["y"])
            if it["bad"]:
                cr.set_source_rgb(.55, .55, .62)
                for dx, dy, ww, hh in ((-9, 2, 18, 6), (-6, -1, 8, 4), (0, -3, 7, 6)): cr.rectangle(x + dx, y + dy, ww, hh)
                cr.fill()
            else:
                cr.set_source_rgb(.97, .42, .7)
                for dx, dy, ww in ((1, 0, 2), (4, 0, 2), (0, 1, 7), (0, 2, 7), (1, 3, 5), (2, 4, 3), (3, 5, 1)):
                    cr.rectangle(x - 7 + dx * 2, y + dy * 2, ww * 2, 2)
                cr.fill()
        bx = int(st["x"])                                   # giỏ pixel
        cr.set_source_rgb(*PU); cr.rectangle(bx - 30, H - 40, 60, 4); cr.rectangle(bx - 30, H - 40, 4, 22)
        cr.rectangle(bx + 26, H - 40, 4, 22); cr.rectangle(bx - 26, H - 22, 52, 4); cr.fill()
        cr.set_source_rgb(*PI); cr.rectangle(bx - 26, H - 36, 52, 14); cr.fill()
        left = max(0, DUR - int(time.time() - st["t0"]))
        cr.set_source_rgb(*INK); cr.move_to(10, 22); cr.show_text(f"♥ {st['score']}    ⏱ {left}s    kỷ lục {G['PET'].get('best_hearts', 0)}")
        if st["over"]:
            cr.set_source_rgba(*PU, .9); cr.rectangle(40, H / 2 - 50, W - 80, 90); cr.fill()
            cr.set_source_rgb(1, 1, 1); G["pixfont"](cr, "Unifont", 24)
            t = f"{st['score']} tim!"; cr.move_to(W / 2 - cr.text_extents(t).x_advance / 2, H / 2 - 12); cr.show_text(t)
            G["pixfont"](cr, "Unifont", 16); t = "bấm để chơi lại"
            cr.move_to(W / 2 - cr.text_extents(t).x_advance / 2, H / 2 + 20); cr.show_text(t)
        return False
    def motion(_w, ev): st["x"] = max(30, min(W - 30, ev.x))
    def click(_w, ev):
        if st["over"]: win.destroy(); game_hearts()
    da.add_events(Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.BUTTON_PRESS_MASK)
    da.connect("draw", draw); da.connect("motion-notify-event", motion); da.connect("button-press-event", click)
    win.show_all(); GLib.timeout_add(16, tick); talk("Bắt tim rơi nha! Né mấy đám mây xám ra~", 90)

# ---- 3b. Đoán số ----
def game_guess():
    n = random.randint(1, 100); st = {"tries": 0, "done": False}
    win = _game_win("Đoán số với bé", 340, 220)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10); box.set_border_width(16); win.add(box)
    lab = Gtk.Label(label="Bé nghĩ một số từ 1 tới 100.\nAnh đoán thử đi~"); lab.set_justify(Gtk.Justification.CENTER)
    ent = Gtk.Entry(); ent.set_placeholder_text("Gõ số rồi Enter"); btn = Gtk.Button(label="Đoán!")
    for wdg in (lab, ent, btn): box.pack_start(wdg, False, False, 0)
    def go(*_):
        if st["done"]: win.destroy(); game_guess(); return
        try: g = int(ent.get_text().strip())
        except ValueError: lab.set_text("Số thôi nha anh 😤"); return
        st["tries"] += 1; ent.set_text("")
        if g == n:
            st["done"] = True; lab.set_text(f"Đúng rồi!! Là {n} nè~\nAnh đoán {st['tries']} lần."); btn.set_label("Chơi lại")
            _react(st["tries"] <= 7, f"Đoán {st['tries']} lần là ra! Anh đọc được suy nghĩ bé hả?", f"{st['tries']} lần mới ra… bé giấu giỏi ghê ha~")
        else:
            hint = "lớn hơn" if g < n else "nhỏ hơn"; near = abs(g - n) <= 5
            lab.set_text(f"{g}? Số của bé {hint} nha!" + ("\nGần lắm rồi đó!!" if near else ""))
            talk(f"{hint.capitalize()}!" + (" Gần lắm rồi~" if near else ""), 50)
    ent.connect("activate", go); btn.connect("clicked", go); win.show_all(); talk("Đoán số bé đang nghĩ nè~", 70)

# ---- 3c. Đố từ vựng ----
VOCAB = {
 "toeic": [("revenue", "doanh thu"), ("invoice", "hoá đơn"), ("deadline", "hạn chót"), ("colleague", "đồng nghiệp"),
           ("applicant", "người nộp đơn"), ("refund", "tiền hoàn lại"), ("warehouse", "nhà kho"), ("itinerary", "lịch trình"),
           ("supervisor", "người giám sát"), ("budget", "ngân sách"), ("shipment", "lô hàng"), ("inventory", "hàng tồn kho"),
           ("brochure", "tờ quảng cáo"), ("reimburse", "hoàn tiền (chi phí)"), ("postpone", "hoãn lại"), ("attendee", "người tham dự"),
           ("merger", "sự sáp nhập"), ("subscription", "gói đăng ký"), ("warranty", "bảo hành"), ("venue", "địa điểm tổ chức"),
           ("quarterly", "hằng quý"), ("expense", "chi phí"), ("headquarters", "trụ sở chính"), ("agenda", "chương trình họp"),
           ("candidate", "ứng viên"), ("renovation", "sự cải tạo"), ("commute", "đi lại (đi làm)"), ("estimate", "ước tính / báo giá"),
           ("vendor", "nhà cung cấp"), ("receipt", "biên lai")],
 "n5": [("みず (水)", "nước"), ("たべる (食べる)", "ăn"), ("のむ (飲む)", "uống"), ("いく (行く)", "đi"), ("くる (来る)", "đến"),
        ("みる (見る)", "nhìn, xem"), ("ねこ (猫)", "con mèo"), ("いぬ (犬)", "con chó"), ("ほん (本)", "quyển sách"),
        ("がっこう (学校)", "trường học"), ("せんせい (先生)", "giáo viên"), ("ともだち (友達)", "bạn bè"), ("あさ (朝)", "buổi sáng"),
        ("よる (夜)", "buổi tối"), ("あめ (雨)", "mưa"), ("たかい (高い)", "cao, đắt"), ("やすい (安い)", "rẻ"),
        ("おおきい (大きい)", "to, lớn"), ("ちいさい (小さい)", "nhỏ"), ("あたらしい (新しい)", "mới"), ("かいしゃ (会社)", "công ty"),
        ("でんしゃ (電車)", "tàu điện"), ("やま (山)", "núi"), ("かわ (川)", "sông"), ("はな (花)", "hoa"),
        ("ねる (寝る)", "ngủ"), ("おきる (起きる)", "thức dậy"), ("かう (買う)", "mua"), ("よむ (読む)", "đọc"), ("きく (聞く)", "nghe, hỏi")],
}
def game_quiz(kind="toeic"):
    words = VOCAB[kind]; qs = random.sample(words, 10); st = {"i": 0, "score": 0}
    win = _game_win("Đố từ vựng với bé", 380, 380)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8); box.set_border_width(16); win.add(box)
    prog = Gtk.Label(); word = Gtk.Label(); word.get_style_context().add_class("big"); res = Gtk.Label()
    box.pack_start(prog, False, False, 0); box.pack_start(word, False, False, 6)
    btns = [Gtk.Button() for _ in range(4)]
    for b in btns: box.pack_start(b, False, False, 0)
    box.pack_start(res, False, False, 4)
    def show():
        if st["i"] >= len(qs):
            word.set_text(f"{st['score']}/10"); prog.set_text("Xong rồi nè!"); res.set_text("")
            for b in btns: b.hide()
            _react(st["score"] >= 7, f"{st['score']}/10! Anh giỏi quá trời~", f"{st['score']}/10… ôn thêm với bé nha!")
            return
        w, m = qs[st["i"]]; opts = [m] + random.sample([x[1] for x in words if x[1] != m], 3); random.shuffle(opts)
        prog.set_text(f"Câu {st['i'] + 1}/10   ·   đúng {st['score']}"); word.set_text(w)
        for b, o in zip(btns, opts): b.set_label(o); b.show(); b._ans = (o == m)
    def pick(b):
        rc = res.get_style_context()
        for c in ("ok", "bad"): rc.remove_class(c)
        if b._ans: st["score"] += 1; res.set_text("Đúng rồi~ ✓"); rc.add_class("ok"); G["play"]("pop_tutorial")
        else: res.set_text(f"Sai mất… nghĩa đúng: {qs[st['i']][1]}"); rc.add_class("bad")
        st["i"] += 1; GLib.timeout_add(700, lambda: (show(), False)[1])
    for b in btns: b.connect("clicked", pick)
    win.show_all(); show(); talk("Đố anh nè! 10 câu nha~", 70)
