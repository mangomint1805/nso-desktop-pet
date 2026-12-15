#!/usr/bin/env python3
"""Lấy tài nguyên cho bé từ bộ hình/âm thanh game CỦA BẠN (repo này không kèm tài nguyên của game).
Import sprites for the pet from YOUR OWN copy of the game's assets (this repo ships none of them).

  python3 lay-tai-nguyen.py <thư mục nguồn / source folder> [--out <thư mục đích>]

Nguồn có thể là:
  • Thư mục bạn xuất từ game (vd. bằng AssetRipper) — script tự tìm các khung hình stream
    tên dạng  stream_cho_yukkuri_<mặt>_000.png  (348×227), cắt lấy bé yukkuri và tách nền.
  • Hoặc thư mục đã có sẵn hình mặt bé tên  idle_000.png, smile_000.png… (98×74, nền trong suốt).
  • Mặt thêm (tuỳ chọn, 98×74): pout_000, rage_000…rage_002, uhh_000, uhh_001, giatminh_000 — thiếu thì bé mượn mặt gần giống.
    Khung giật mình  stream_cho_reaction_yukkuri1_001.png  (nếu có) được cắt ra làm giatminh_000.
  • Tuỳ chọn: thư mục con  stamp/  sfx/  ame/  ame_yk/  transform/  sẽ được chép sang nguyên vậy.
"""
import argparse, json, os, shutil, sys
from collections import deque

FACES = ["idle_000", "idle_001", "smile_000", "smile_001", "smile_002", "smile_003", "anger_000", "cry_000",
         "teach_000", "teach_001", "wink_000", "bye_000"]
EXTRA = ["pout_000", "rage_000", "rage_001", "rage_002", "uhh_000", "uhh_001", "giatminh_000"]   # không bắt buộc
CROP = (250, 132, 348, 206)                     # vùng bé yukkuri trong khung hình stream 348×227

def need_pillow():
    try:
        from PIL import Image  # noqa: F401
    except ImportError:
        sys.exit("Cần Pillow / Pillow is required:  sudo apt install python3-pil   (hoặc pip install pillow)")

def key_out(img):
    """Tách nền: các điểm ảnh nối liền với mép khung và có màu giống mép → trong suốt."""
    from PIL import Image
    im = img.convert("RGBA"); W, H = im.size; px = im.load()
    edge = {px[x, y][:3] for x in range(W) for y in (0, H - 1)} | {px[x, y][:3] for y in range(H) for x in (0, W - 1)}
    seen = set(); q = deque([(x, y) for x in range(W) for y in (0, H - 1)] + [(x, y) for y in range(H) for x in (0, W - 1)])
    while q:
        x, y = q.popleft()
        if (x, y) in seen or not (0 <= x < W and 0 <= y < H) or px[x, y][:3] not in edge: continue
        seen.add((x, y)); px[x, y] = (0, 0, 0, 0)
        q.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    return im

def find(root, names):
    """Tìm file theo tên (không phân biệt hoa thường) ở mọi thư mục con."""
    want = {n.lower(): n for n in names}; out = {}
    for r, _d, fs in os.walk(root):
        for f in fs:
            if f.lower() in want and want[f.lower()] not in out: out[want[f.lower()]] = os.path.join(r, f)
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source"); ap.add_argument("--out", default=os.path.expanduser("~/.local/share/nso-desktop-pet/assets"))
    a = ap.parse_args(); need_pillow()
    from PIL import Image
    src = os.path.expanduser(a.source)
    if not os.path.isdir(src): sys.exit(f"Không thấy thư mục / folder not found: {src}")
    pet = os.path.join(a.out, "pet"); os.makedirs(pet, exist_ok=True)
    done = 0
    # 1) hình mặt có sẵn đúng tên
    ready = find(src, [f + ".png" for f in FACES])
    # 2) khung hình stream của game
    frames = find(src, [f"stream_cho_yukkuri_{f}.png" for f in FACES])
    for f in FACES:
        out = os.path.join(pet, f + ".png")
        if f + ".png" in ready:
            shutil.copy(ready[f + ".png"], out); done += 1
        elif f"stream_cho_yukkuri_{f}.png" in frames:
            im = Image.open(frames[f"stream_cho_yukkuri_{f}.png"])
            if im.size != (348, 227): print(f"  ⚠ {f}: kích thước lạ {im.size}, bỏ qua"); continue
            key_out(im.crop(CROP)).save(out); done += 1
        else: print(f"  · thiếu / missing: {f}")
    extra = find(src, [f + ".png" for f in EXTRA] + ["stream_cho_reaction_yukkuri1_001.png"])
    for f in EXTRA:
        if f + ".png" in extra: shutil.copy(extra[f + ".png"], os.path.join(pet, f + ".png")); print(f"  ✓ thêm mặt {f}")
    g = extra.get("stream_cho_reaction_yukkuri1_001.png")
    if g and "giatminh_000.png" not in extra:
        im = Image.open(g)
        if im.size == (348, 227): key_out(im.crop(CROP)).save(os.path.join(pet, "giatminh_000.png")); print("  ✓ thêm mặt giatminh_000")
    # 3) thư mục tuỳ chọn
    for sub, dest in (("stamp", os.path.join(pet, "stamp")), ("sfx", os.path.join(pet, "sfx")),
                      ("ame", os.path.join(a.out, "ame")), ("ame_yk", os.path.join(a.out, "ame_yk")), ("transform", os.path.join(a.out, "transform"))):
        for r, ds, _fs in os.walk(src):
            if os.path.basename(r).lower() == sub and r != dest:
                os.makedirs(dest, exist_ok=True)
                n = 0
                for f in os.listdir(r):
                    if f.lower().endswith((".png", ".wav")): shutil.copy(os.path.join(r, f), dest); n += 1
                if n: print(f"  ✓ {sub}: {n} file")
                break
    if not done: sys.exit("Không tìm được hình mặt nào cho bé / no face sprites found. Xem README.")
    cfg_p = os.path.expanduser("~/.config/nso-desktop-pet/config.json"); os.makedirs(os.path.dirname(cfg_p), exist_ok=True)
    try: cfg = json.load(open(cfg_p))
    except Exception: cfg = {}
    cfg["asset_dir"] = a.out; json.dump(cfg, open(cfg_p, "w"), ensure_ascii=False, indent=2)
    print(f"✓ Xong {done}/{len(FACES)} mặt → {pet}\n  Done. Start the pet:  nso-desktop-pet")

if __name__ == "__main__": main()
