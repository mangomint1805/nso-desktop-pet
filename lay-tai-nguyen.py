#!/usr/bin/env python3
"""Lấy tài nguyên cho bé từ bản game CỦA BẠN (repo này không kèm tài nguyên game).
Import the pet's sprites from YOUR OWN copy of the game (this repo ships none of them).

  python3 lay-tai-nguyen.py                 → tự tìm game Steam trên máy / auto-detect the Steam game
  python3 lay-tai-nguyen.py <thư mục>       → thư mục game, thư mục xuất bằng AssetRipper, hoặc thư mục hình có sẵn
  python3 lay-tai-nguyen.py <thư mục> --out <thư mục đích>

Thích bấm chuột hơn? Chạy wizard:  python3 nso_pet/wizard.py
"""
import argparse, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "nso_pet"))
import tainguyen as T

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", nargs="?"); ap.add_argument("--out", default=None)
    a = ap.parse_args()
    try: import PIL  # noqa: F401
    except ImportError: sys.exit("Cần Pillow / Pillow is required:  pip install pillow  (Ubuntu: sudo apt install python3-pil)")
    src = a.source
    if not src:
        games = T.find_games()
        if not games: sys.exit("Không tự tìm thấy game Steam. Chỉ thư mục giúp bé: python3 lay-tai-nguyen.py <thư mục>")
        src = games[0]; print(f"→ Thấy game ở / found game at: {src}")
    src = os.path.expanduser(src)
    s = T.scan(src, progress=lambda k, f: print(f"\r  đọc dữ liệu game {int(k * 100):3d}%  {f[:40]:40}", end="", flush=True))
    print()
    if not s.ok(): sys.exit(s.note or "Không tìm được hình mặt nào cho bé. Xem README.")
    done = T.install(s, a.out)
    print(f"✓ Xong {done}/{len(T.FACES)} mặt → {os.path.join(a.out or T.default_out(), 'pet')}\n  Done. Start the pet:  nso-desktop-pet")

if __name__ == "__main__": main()
