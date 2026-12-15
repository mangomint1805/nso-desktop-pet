#!/usr/bin/env python3
"""Bé nghe thử 9 giây âm thanh đang phát trên máy rồi nhận bài (kiểu Shazam, dùng thư viện shazamio).
In ra JSON: {"ok", "title", "artist", "offset", "t0"} — offset = giây trong bản gốc lúc bắt đầu ghi, t0 = lúc bắt đầu ghi.
Chạy bằng python trong venv: ~/.local/share/nso-desktop-pet/venv/bin/python nhan-bai.py"""
import asyncio, json, os, subprocess, sys, tempfile, time, wave

SEC = float(sys.argv[1]) if len(sys.argv) > 1 else 9.0

def record():
    rate, ch = 44100, 2
    t0 = time.time()
    proc = subprocess.Popen(["parec", "--device=@DEFAULT_MONITOR@", "--format=s16le", f"--rate={rate}", f"--channels={ch}",
                             "--latency-msec=50"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    need = int(rate * ch * 2 * SEC); buf = bytearray()
    while len(buf) < need:
        chunk = proc.stdout.read(min(65536, need - len(buf)))
        if not chunk: break
        buf += chunk
    proc.terminate()
    f = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    with wave.open(f.name, "wb") as w:
        w.setnchannels(ch); w.setsampwidth(2); w.setframerate(rate); w.writeframes(bytes(buf))
    peak = max((abs(int.from_bytes(buf[i:i + 2], "little", signed=True)) for i in range(0, len(buf) - 1, 4000)), default=0)
    return f.name, t0, peak

async def main():
    try: from shazamio import Shazam
    except ImportError: print(json.dumps({"ok": False, "why": "thiếu shazamio"})); return
    path, t0, peak = record()
    try:
        if peak < 200: print(json.dumps({"ok": False, "why": "im lặng"})); return
        res = await Shazam().recognize(path)
        tr = res.get("track") or {}; m = (res.get("matches") or [{}])[0]
        if not tr: print(json.dumps({"ok": False, "why": "không nhận ra"})); return
        print(json.dumps({"ok": True, "title": tr.get("title", ""), "artist": tr.get("subtitle", ""),
                          "offset": float(m.get("offset") or 0), "skew": float(m.get("timeskew") or 0), "t0": t0,
                          "genre": (tr.get("genres") or {}).get("primary", "")}, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"ok": False, "why": f"{type(e).__name__}: {e}"[:200]}, ensure_ascii=False))
    finally:
        try: os.unlink(path)
        except OSError: pass

asyncio.run(main())
