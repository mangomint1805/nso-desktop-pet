"""Bé canh cho anh: cú đêm (nhắc ngủ, hẹn giờ tắt nhạc, đếm đêm thức khuya),
nhạc (tổng kết tháng, đeo tai nghe theo tai nghe thật), trông máy (nhiệt độ, pin, ổ đĩa, Timeshift).
kangel-pet.py gắn G = globals() của nó vào đây (dùng talk, set_mode, S, PET, LYR…)."""
import glob, json, math, os, random, re, shutil, subprocess, threading, time
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib
import cairo

G = {}
PU, PI, BG, INK = (.31, .13, .82), (.96, .6, .84), (.99, .94, .98), (.23, .12, .55)
import nen                                             # lớp nền tảng Linux/Windows
CONF = nen.CONF
STATS_FILE = os.path.join(CONF, "nghe-nhac.json")


def _g(n): return G[n]


def notify(title, body):
    body = G["xung"](body) if "xung" in G else body
    nen.notify("Bé dưa hấu", title, body)


def say(text, face="teach_000", frames=140, loud=False):
    """Bé nói một câu. Đang hát karaoke thì bong bóng bị khung lời che → gửi thông báo hệ thống thay."""
    S = _g("S")
    if _g("karaoke_active")():
        notify("Bé dưa hấu", text); return
    if S["mode"] == "sleep":
        _g("talk")(text, frames); return                         # đang ngủ thì nói mớ thôi, hông dậy
    if S["mode"] in ("drag", "fly", "fall", "alarm", "chat", "hiding"):
        if loud: notify("Bé dưa hấu", text)
        return
    S["face"] = face; _g("talk")(text, frames); _g("set_mode")("emote", min(frames, 120))
    if loud: notify("Bé dưa hấu", text)


def _idle():
    try: return _g("bt")._xidle()
    except Exception: return 0


# ======================= 1. CÚ ĐÊM =======================
NIGHT = {"nag": 0, "bed": None, "saved": 0}
NAGS = {
    0: ["Qua ngày mới rồi đó anh… làm nốt rồi ngủ nha 🌙", "12 giờ rồi á. Bé hông có lo đâu… chỉ nhắc thôi 😤",
        "Ngày mới rồi nè, anh tính thức tới chừng nào?"],
    1: ["1 giờ rồi… mắt bé díp lại luôn rồi nè 😪", "Anh ơi 1 giờ sáng rồi đó… mai còn dậy nữa mà",
        "Bé ngáp ba lần rồi… anh đi ngủ chưa?"],
    2: ["2 giờ rồi!! Anh hông ngủ thì bé ngủ trước á 😤", "2 giờ sáng… thức nữa là mai thành gấu trúc đó 🐼",
        "Bé buồn ngủ muốn xỉu luôn rồi… anh cũng ngủ đi mà"],
    3: ["3 giờ sáng!? Anh là cú thiệt hả 🦉", "Trời ơi 3 giờ rồi… bé giận anh 5 phút đó 😤"],
}


def _night_key(now):
    """Đêm tính theo buổi tối bắt đầu: 1h sáng ngày 13 thuộc đêm 12."""
    return time.strftime("%Y-%m-%d", time.localtime(now - 6 * 3600))


def night_tick(now, idle):
    PET = _g("PET")
    if not PET.get("night_on", True): return
    lt = time.localtime(now); h = lt.tm_hour
    if h >= 5 or idle > 180: return                               # chỉ tính lúc 0–5h khi anh còn ngồi máy
    nights = PET.setdefault("nights", {}); k = _night_key(now)
    m = h * 60 + lt.tm_min
    if m > nights.get(k, -1):
        nights[k] = m
        if now - NIGHT["saved"] > 300:
            NIGHT["saved"] = now
            for old in sorted(nights)[:-60]: nights.pop(old, None)  # giữ 60 đêm gần nhất
            _g("save_pet")()
    if now - NIGHT["nag"] > 30 * 60:                               # nhắc nhẹ mỗi 30 phút
        NIGHT["nag"] = now
        say(random.choice(NAGS[min(h, 3)]), ["idle_001", "pout_000", "uhh_000", "uhh_001"][min(h, 3)], 160)
        G["S"]["fx"] = "zzz"; G["S"]["fx_t"] = 120
    S = _g("S")
    if h >= 2 and NIGHT["bed"] != k and S["mode"] in ("idle", "hop", "emote") and not _g("karaoke_active")():
        NIGHT["bed"] = k; _g("bedtime")()                          # 2 giờ rồi → bé lên giường trước


def night_report(loud=True):
    """Đếm số đêm trong 7 ngày qua anh còn thức sau 1 giờ sáng."""
    nights = _g("PET").get("nights", {}); now = time.time()
    days = [_night_key(now - 86400 * i) for i in range(1, 8)]
    late = [d for d in days if nights.get(d, -1) >= 60]
    worst = max((nights[d] for d in late), default=None)
    if not late: msg = "Tuần này anh hông thức quá 1 giờ đêm nào hết! Giỏi ghê, bé thưởng tim nè 💕"
    else:
        msg = f"7 ngày qua anh thức quá 1 giờ sáng {len(late)} đêm"
        if worst is not None: msg += f", trễ nhất tới {worst // 60}:{worst % 60:02d}"
        msg += "… 😤 Tuần này bớt lại nha anh."
    say(msg, "teach_001" if late else "smile_001", 220)
    if not late: G["S"]["fx"] = "hearts"; G["S"]["fx_t"] = 90
    return msg


def weekly_tick(now, idle):
    """Tối Chủ nhật bé tự kể tuần qua anh thức khuya mấy đêm."""
    PET = _g("PET"); lt = time.localtime(now)
    wk = time.strftime("%G-%V", lt)
    if lt.tm_wday == 6 and 20 <= lt.tm_hour < 23 and idle < 60 and PET.get("night_week") != wk and PET.get("night_on", True):
        if _g("S")["mode"] in ("idle", "hop"):
            PET["night_week"] = wk; _g("save_pet")(); night_report()


# ---- hẹn giờ tắt nhạc ----
TIMER = {"end": None, "warned": False, "fading": False}


def sleep_timer(minutes):
    TIMER.update(end=time.time() + minutes * 60, warned=False)
    say(f"Ừa, {minutes} phút nữa bé tắt nhạc rồi mình đi ngủ nha~ 🌙", "smile_000", 120)


def sleep_timer_cancel():
    TIMER["end"] = None; say("Hủy hẹn giờ rồi… mà đừng thức khuya quá đó 😤", "teach_001", 100)


def sleep_timer_left():
    return None if not TIMER["end"] else max(0, int((TIMER["end"] - time.time()) // 60) + 1)


def _sink_volume():
    if nen.WIN: return None                                     # Windows: chưa chỉnh âm lượng, chỉ tạm dừng nhạc
    try:
        out = subprocess.run(["pactl", "get-sink-volume", "@DEFAULT_SINK@"], capture_output=True, text=True, timeout=3).stdout
        m = re.search(r"(\d+)%", out); return int(m.group(1)) if m else None
    except Exception: return None


def _fade_and_pause():
    """Nhỏ tiếng dần trong ~20 giây → tạm dừng mọi trình phát → trả âm lượng như cũ cho lần sau."""
    TIMER["fading"] = True
    vol = _sink_volume()
    try:
        if vol:
            for i in range(1, 21):
                subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{int(vol * (1 - i / 20))}%"], timeout=3)
                time.sleep(1)
        if nen.WIN: nen.W().media_pause_all()
        else: subprocess.run(["playerctl", "-a", "pause"], timeout=5)
        time.sleep(.6)
    except Exception: pass
    finally:
        if vol: subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{vol}%"], timeout=3)
        TIMER["fading"] = False
        GLib.idle_add(lambda: (_g("bedtime")(), False)[1])


def timer_tick(now):
    if not TIMER["end"] or TIMER["fading"]: return
    left = TIMER["end"] - now
    if left <= 60 and not TIMER["warned"]:
        TIMER["warned"] = True; say("Còn 1 phút nữa là bé tắt nhạc đó~ chuẩn bị ngủ nha 😪", "idle_001", 140)
    if left <= 0:
        TIMER["end"] = None; notify("Bé dưa hấu", "Tới giờ rồi, bé tắt nhạc nè. Ngủ ngon nha anh 🌙")
        threading.Thread(target=_fade_and_pause, daemon=True).start()


# ======================= 2. NHẠC =======================
ST = {"data": None, "cur": None, "secs": 0, "counted": False, "saved": 0}


def _stats():
    if ST["data"] is None:
        try: ST["data"] = json.load(open(STATS_FILE))
        except Exception: ST["data"] = {}
    return ST["data"]


def _save_stats():
    try:
        tmp = STATS_FILE + ".tmp"; json.dump(_stats(), open(tmp, "w"), ensure_ascii=False); os.replace(tmp, STATS_FILE)
    except Exception: pass


def music_tick(now):
    LYR = _g("LYR")
    if not _g("PET").get("stats_on", True) or not LYR.get("playing") or not LYR.get("key"): return
    title = (LYR.get("title") or "").strip()
    if not title: return
    artist = (LYR.get("artist") or "").strip()
    name = f"{artist} - {title}" if artist else title
    if ST["cur"] != LYR["key"]: ST.update(cur=LYR["key"], secs=0, counted=False)
    ST["secs"] += 1
    mon = _stats().setdefault(time.strftime("%Y-%m"), {"songs": {}, "artists": {}, "late": {}, "secs": 0})
    s = mon["songs"].setdefault(name, [0, 0]); s[0] += 1; mon["secs"] += 1
    if artist: mon["artists"][artist] = mon["artists"].get(artist, 0) + 1
    if time.localtime(now).tm_hour < 5: mon["late"][name] = mon["late"].get(name, 0) + 1
    if ST["secs"] >= 30 and not ST["counted"]: ST["counted"] = True; s[1] += 1     # nghe ≥30 giây mới tính 1 lượt
    if now - ST["saved"] > 60: ST["saved"] = now; _save_stats()


def _fmt_dur(sec):
    h, m = divmod(int(sec) // 60, 60)
    return f"{h} giờ {m} phút" if h else f"{m} phút"


def month_rows(ym):
    mon = _stats().get(ym)
    if not mon or not mon.get("songs"): return None
    songs = sorted(mon["songs"].items(), key=lambda kv: (kv[1][1], kv[1][0]), reverse=True)
    plays = sum(v[1] for v in mon["songs"].values())
    rows = [("head", f"Tổng {_fmt_dur(mon['secs'])} · {plays} lượt · {len(songs)} bài")]
    rows.append(("sec", "♫ Nghe nhiều nhất"))
    for i, (n, (sec, p)) in enumerate(songs[:5], 1): rows.append(("row", f"{i}. {n}  ({p} lượt)"))
    arts = sorted(mon["artists"].items(), key=lambda kv: kv[1], reverse=True)[:3]
    if arts:
        rows.append(("sec", "★ Ca sĩ ruột"))
        for i, (a, sec) in enumerate(arts, 1): rows.append(("row", f"{i}. {a}  ({_fmt_dur(sec)})"))
    if mon.get("late"):
        n, sec = max(mon["late"].items(), key=lambda kv: kv[1])
        rows.append(("sec", "☾ Bài ru anh thức khuya")); rows.append(("row", f"{n}  ({_fmt_dur(sec)} sau 0h)"))
    return rows


def show_wrap(ym=None, auto=False):
    ym = ym or time.strftime("%Y-%m")
    rows = month_rows(ym)
    y, m = ym.split("-")
    if not rows:
        if not auto: say(f"Tháng {int(m)} bé chưa ghi được bài nào hết á~", "teach_001", 90)
        return
    card(f"♪ Tổng kết nghe nhạc tháng {int(m)}/{y}", rows)
    say("Tổng kết nhạc của anh nè~ 📊", "smile_001", 90)


def prev_month():
    lt = time.localtime(); y, m = lt.tm_year, lt.tm_mon - 1
    if m == 0: y, m = y - 1, 12
    return f"{y}-{m:02d}"


def wrap_tick(now, idle):
    """Ngày 1 hằng tháng, lần đầu anh ngồi máy (9h–23h) → bé đưa tổng kết tháng trước."""
    PET = _g("PET"); lt = time.localtime(now)
    if lt.tm_mday != 1 or not (9 <= lt.tm_hour < 23) or idle > 60: return
    pm = prev_month()
    if PET.get("wrap_said") == pm or _g("S")["mode"] not in ("idle", "hop"): return
    PET["wrap_said"] = pm; _g("save_pet")()
    if month_rows(pm): show_wrap(pm, auto=True)


# ---- tai nghe thật (Chu2 / cổng tai nghe) → bé đeo tai nghe ----
HP = {"on": None, "t": 0}


def _headphones():
    if nen.WIN: return False
    try:
        d = subprocess.run(["pactl", "get-default-sink"], capture_output=True, text=True, timeout=3).stdout.strip()
        if not d: return False
        sinks = json.loads(subprocess.run(["pactl", "-f", "json", "list", "sinks"], capture_output=True, text=True, timeout=3).stdout or "[]")
        for s in sinks:
            if s.get("name") == d:
                port = (s.get("active_port") or "").lower(); desc = (s.get("description") or "").lower()
                return "usb" in d.lower() or "bluez" in d.lower() or "headphone" in port or "headset" in desc or "chu2" in desc
    except Exception: pass
    return False


def hp_tick(now):
    if now - HP["t"] < 5: return
    HP["t"] = now
    def job():
        on = _headphones()
        def apply():
            prev = HP["on"]; HP["on"] = on
            if prev is None or prev == on or not _g("PET").get("hp_on", True): return False
            if on: say("Đeo tai nghe vô rồi nè~ 🎧 nghe gì cho bé nghe ké với", "smile_000", 110)
            else: say("Tháo tai nghe rồi á, tiếng ra loa đó nha 🔊", "teach_000", 110)
            return False
        GLib.idle_add(apply)
    threading.Thread(target=job, daemon=True).start()


def headphones_on():
    return bool(HP["on"]) and _g("PET").get("hp_on", True)


# ======================= 3. TRÔNG MÁY =======================
MC = {"temp": None, "hot_n": 0, "fan": False, "hot_said": 0, "bat10": False, "disk_t": 0, "disk_said": {},
      "ts_t": 0, "t5": 0}


def cpu_temp():
    """Nhiệt độ CPU (°C): ưu tiên x86_pkg_temp / coretemp, hông có thì lấy cao nhất."""
    best = None
    for z in glob.glob("/sys/class/thermal/thermal_zone*"):
        try:
            typ = open(z + "/type").read().strip(); t = int(open(z + "/temp").read()) / 1000
            if typ == "x86_pkg_temp": return t
            if 0 < t < 125: best = max(best or 0, t)
        except Exception: pass
    for h in glob.glob("/sys/class/hwmon/hwmon*"):
        try:
            if open(h + "/name").read().strip() in ("coretemp", "k10temp", "zenpower"):
                return int(open(h + "/temp1_input").read()) / 1000
        except Exception: pass
    return best


def snapshots_age():
    """Số ngày từ bản lưu Timeshift mới nhất (None nếu hông thấy thư mục nào)."""
    found = []
    for base in ("/data/timeshift/snapshots", "/timeshift/snapshots"):
        try: found += [n for n in os.listdir(base) if re.match(r"\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d", n)]
        except Exception: pass
    if not found: return None
    t = time.mktime(time.strptime(max(found)[:19], "%Y-%m-%d_%H-%M-%S"))
    return (time.time() - t) / 86400


def machine_tick(now):
    PET = _g("PET")
    if not PET.get("watch_on", True): MC["fan"] = False; return
    if now - MC["t5"] >= 5:                                        # nhiệt độ: mỗi 5 giây
        MC["t5"] = now; t = cpu_temp(); MC["temp"] = t
        if t is not None:
            MC["hot_n"] = MC["hot_n"] + 1 if t >= 88 else 0
            if MC["hot_n"] >= 3 and not MC["fan"]:                   # nóng ≥88°C suốt 15 giây
                MC["fan"] = True
                if now - MC["hot_said"] > 600:
                    MC["hot_said"] = now
                    say(f"Máy nóng quá trời… {t:.0f}°C lận! Bé quạt cho nè 🪭", "cry_000", 160)
                    G["S"]["fx"] = "sweat"; G["S"]["fx_t"] = 150
            elif MC["fan"] and t < 78: MC["fan"] = False
    b = _g("battery")()                                            # pin ≤10% (≤20% bé đã nhắc sẵn)
    if b:
        pct, plug = b
        if not plug and pct <= 10 and not MC["bat10"]:
            MC["bat10"] = True
            say(f"Pin còn {int(pct)}% thôi… bé xỉu tới nơi rồi 😵 cắm sạc lẹ đi anh!", "cry_000", 200, loud=True)
        if plug or pct > 12: MC["bat10"] = False
    if now - MC["disk_t"] >= 600:                                  # ổ đĩa: mỗi 10 phút
        MC["disk_t"] = now
        for mnt, name in (("/", "ổ hệ thống /"), ("/data", "ổ /data")):
            try: u = shutil.disk_usage(mnt)
            except Exception: continue
            free_g = u.free / 2 ** 30
            if (free_g < 5 or u.free / u.total < .08) and now - MC["disk_said"].get(mnt, 0) > 12 * 3600:
                MC["disk_said"][mnt] = now
                say(f"{name} sắp đầy rồi á, còn {free_g:.1f} GB thôi! Chạy don-rac.sh dọn bớt nha 🧹", "teach_000", 200, loud=True)
    if now - MC["ts_t"] >= 6 * 3600:                               # Timeshift: mỗi 6 tiếng
        MC["ts_t"] = now; age = snapshots_age()
        if (age is None or age > 10) and now - PET.get("ts_said", 0) > 3 * 86400:
            PET["ts_said"] = now; _g("save_pet")()
            say("Lâu rồi chưa có bản lưu Timeshift mới á" + (f" ({age:.0f} ngày)" if age else "") +
                ". Anh mở Timeshift bấm Create giùm bé nha 💾", "teach_001", 200, loud=True)


def machine_rows():
    rows = []
    t = cpu_temp(); rows.append(("row", f"♨  CPU: {t:.0f}°C" + (" — nóng đó!" if t and t >= 85 else "") if t else "♨  CPU: hông đọc được"))
    b = _g("battery")()
    if b: rows.append(("row", f"⚡  Pin: {int(b[0])}%" + (" (đang sạc)" if b[1] else "")))
    for mnt in ("/", "/data"):
        try:
            u = shutil.disk_usage(mnt)
            rows.append(("row", f"▤  {mnt}: còn {u.free / 2 ** 30:.1f} / {u.total / 2 ** 30:.0f} GB ({u.used * 100 // u.total}% đã dùng)"))
        except Exception: pass
    try:
        if nen.WIN: tot, av = (x // 1024 for x in nen.W().mem_info())
        else:
            mem = dict(l.split(":", 1) for l in open("/proc/meminfo"))
            tot = int(mem["MemTotal"].split()[0]); av = int(mem["MemAvailable"].split()[0])
        rows.append(("row", f"◈  RAM: dùng {(tot - av) / 2 ** 20:.1f} / {tot / 2 ** 20:.1f} GB"))
    except Exception: pass
    age = None if nen.WIN else snapshots_age()                  # Timeshift chỉ có trên Linux
    if not nen.WIN: rows.append(("row", "⟲  Timeshift: " + ("hông thấy bản lưu nào" if age is None else
                                            f"bản mới nhất cách đây {age:.0f} ngày" if age >= 1 else "có bản lưu trong hôm nay")))
    try:
        up = nen.W().uptime() if nen.WIN else float(open("/proc/uptime").read().split()[0]); rows.append(("row", f"⏱  Mở máy được {_fmt_dur(up)}"))
    except Exception: pass
    return rows


def show_machine():
    card("▣ Máy anh sao rồi?", machine_rows()); say("Bé kiểm máy cho anh rồi nè~", "teach_000", 80)


# ---- vẽ: cây quạt cầm tay khi máy nóng ----
def draw(cr, WW, WH):
    if not MC["fan"] or not _g("PET").get("watch_on", True): return
    S = _g("S")
    if S["mode"] in ("sleep", "drag", "fly", "fall", "hiding"): return
    t = time.time(); sw = G["SW"]
    cx = WW / 2 + sw / 2 + 12 + math.sin(t * 9) * 1.5; cy = WH - G["SH"] * .6
    cr.set_source_rgb(*PU); cr.rectangle(int(cx) - 1, int(cy) + 13, 3, 16); cr.fill()            # cán
    cr.set_source_rgb(*PI); cr.rectangle(int(cx) - 1, int(cy) + 25, 3, 4); cr.fill()
    for a in range(0, 360, 20):                                                                # vành quạt
        x = int(cx + math.cos(math.radians(a)) * 13); y = int(cy + math.sin(math.radians(a)) * 13)
        cr.set_source_rgb(*PU); cr.rectangle(x - 1, y - 1, 2, 2); cr.fill()
    ang = t * 25
    for k in range(3):                                                                         # cánh quạt quay
        for r in range(2, 12, 2):
            a = ang + k * 2.094
            x = int(cx + math.cos(a) * r); y = int(cy + math.sin(a) * r)
            cr.set_source_rgba(*PI, .95); cr.rectangle(x - 1, y - 1, 3, 3); cr.fill()
    cr.set_source_rgb(1, 1, 1); cr.rectangle(int(cx) - 1, int(cy) - 1, 2, 2); cr.fill()
    for i in range(3):                                                                         # gió thổi
        ph = (t * 1.6 + i / 3) % 1
        cr.set_source_rgba(.7, .85, 1, 1 - ph)
        cr.rectangle(int(cx - 18 - ph * 18), int(cy - 6 + i * 6), 6, 1); cr.fill()


# ---- thẻ thông tin kiểu pixel (dùng chung cho tổng kết nhạc + tình trạng máy) ----
CARD = {"win": None}


def card(title, rows):
    if CARD["win"]: CARD["win"].destroy()
    w = Gtk.Window(type=Gtk.WindowType.POPUP); w.set_app_paintable(True)
    v = w.get_screen().get_rgba_visual()
    if v: w.set_visual(v)
    CW = 440
    tmp = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 1, 1)); _g("pixfont")(tmp, "Unifont", 16)
    lines = []
    for kind, txt in rows:
        for i, r in enumerate(_g("pxwrap")(tmp, txt, CW - 40)[:2]): lines.append((kind if i == 0 else "row", r))
    lines = lines[:18]; head = _g("_fit")(tmp, title, CW - 40)
    CH = 40 + sum(24 if k == "sec" else 19 for k, _ in lines) + 34
    w.set_default_size(CW, CH)

    def paint(_w, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE); cr.set_source_rgba(0, 0, 0, 0); cr.paint(); cr.set_operator(cairo.OPERATOR_OVER)
        _g("pixfont")(cr, "Unifont", 16)
        cr.set_source_rgba(*PU, .25); cr.rectangle(6, 16, CW - 6, CH - 16); cr.fill()
        cr.set_source_rgb(*PU); cr.rectangle(2, 12, CW - 6, CH - 16); cr.fill()
        cr.set_source_rgb(*PI); cr.rectangle(5, 15, CW - 12, CH - 22); cr.fill()
        cr.set_source_rgb(*BG); cr.rectangle(7, 17, CW - 16, CH - 26); cr.fill()
        tw = cr.text_extents(head).x_advance; cr.set_source_rgb(*PU); cr.rectangle(14, 0, tw + 14, 22); cr.fill()
        cr.set_source_rgb(1, 1, 1); cr.move_to(21, 16); cr.show_text(head)
        y = 46
        for kind, r in lines:
            if kind == "sec":
                y += 5; cr.set_source_rgb(.85, .3, .6); cr.move_to(16, y); cr.show_text(r); y += 19
            elif kind == "head":
                cr.set_source_rgb(*PU); cr.move_to(16, y); cr.show_text(r); y += 19
            else:
                cr.set_source_rgb(*INK); cr.move_to(22, y); cr.show_text(r); y += 19
        _g("pixfont")(cr, "Unifont", 12); cr.set_source_rgba(*INK, .45); cr.move_to(CW - 104, CH - 14); cr.show_text("bấm để đóng")
        return False
    w.connect("draw", paint); w.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
    w.connect("button-press-event", lambda *_: (w.destroy(), CARD.update(win=None)))
    S = _g("S"); scr = w.get_screen()
    x = int(S["x"] + G["WW"] / 2 - CW / 2); y = int(S["y"] + G["TOP"] - CH - 8)
    w.move(max(0, min(scr.get_width() - CW, x)), max(0, y)); w.show_all(); CARD["win"] = w
    GLib.timeout_add(45000, lambda: (CARD["win"] is w and (w.destroy(), CARD.update(win=None)), False)[-1])


# ======================= vòng lặp mỗi giây =======================
def tick():
    now = time.time()
    try:
        idle = _idle()
        night_tick(now, idle); weekly_tick(now, idle); timer_tick(now)
        music_tick(now); wrap_tick(now, idle); hp_tick(now)
        machine_tick(now)
    except Exception as e:
        try: _g("klog")(f"be_canh lỗi: {type(e).__name__}: {e}")
        except Exception: pass
    return True
