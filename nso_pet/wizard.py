#!/usr/bin/env python3
"""Wizard lấy tài nguyên cho bé (Qt / PySide6, chạy được trên Linux và Windows).
   python3 wizard.py            → mở wizard
   python3 wizard.py --shot DIR → (cho người làm) chụp từng trang ra PNG, không hiện cửa sổ
"""
import os, subprocess, sys, tempfile, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tainguyen as T
from PySide6.QtCore import Qt, Signal, QObject, QTimer
from PySide6.QtGui import QFont, QFontDatabase, QImage, QPixmap, QIcon
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QGridLayout,
                               QStackedWidget, QListWidget, QListWidgetItem, QFileDialog, QProgressBar, QFrame)

PINK, PURPLE, INK, SOFT, LILAC = "#F3D3F2", "#5020D0", "#3B1F8C", "#FFF4FA", "#B89AF5"
CSS = f"""
QWidget#root {{ background: {PINK}; }}
QFrame#card {{ background: {SOFT}; border: 3px solid {PURPLE}; }}
QLabel {{ color: {INK}; }}
QLabel#title {{ color: white; background: {PURPLE}; padding: 6px 12px; }}
QLabel#hint {{ color: #8A6CC8; }}
QLabel#cap {{ color: #8A6CC8; font-size: 12px; }}
QLabel#bad {{ color: #C0306A; }}
QPushButton {{ background: {PURPLE}; color: white; border: 0; padding: 8px 18px; }}
QPushButton:hover {{ background: #F078C8; color: {INK}; }}
QPushButton:disabled {{ background: {LILAC}; color: #EEE; }}
QPushButton#ghost {{ background: {SOFT}; color: {PURPLE}; border: 2px solid {LILAC}; }}
QPushButton#ghost:hover {{ background: #F7C6E6; }}
QListWidget {{ background: white; border: 2px solid {LILAC}; color: {INK}; padding: 4px; }}
QListWidget::item {{ padding: 8px 6px; }}
QListWidget::item:selected {{ background: {PURPLE}; color: white; }}
QProgressBar {{ border: 2px solid {PURPLE}; background: white; height: 18px; text-align: center; color: {INK}; }}
QProgressBar::chunk {{ background: #F078C8; }}
"""

def pixfont(size=12):
    fams = set(QFontDatabase.families())
    for name in ("Unifont", "GNU Unifont", "Unifont Upper"):
        if name in fams:
            f = QFont(name); f.setPixelSize(int(size * 1.34)); f.setStyleStrategy(QFont.NoAntialias); return f
    f = QFont("Consolas" if T.WIN else "monospace"); f.setPointSize(size); return f

def to_pix(im, scale=2):
    im = im.convert("RGBA"); data = im.tobytes("raw", "RGBA")
    q = QImage(data, im.width, im.height, QImage.Format_RGBA8888).copy()
    return QPixmap.fromImage(q.scaled(im.width * scale, im.height * scale, Qt.KeepAspectRatio, Qt.FastTransformation))

class Bus(QObject):
    progress = Signal(float, str)
    scanned = Signal(object)
    installed = Signal(int, str)

class Wizard(QWidget):
    def __init__(self):
        super().__init__(); self.setObjectName("root"); self.setWindowTitle("NSO Desktop Pet — lấy tài nguyên")
        f = pixfont(12); self.setFont(f)
        fam = f"QWidget {{ font-family: '{f.family()}'; font-size: {f.pixelSize() if f.pixelSize() > 0 else 16}px; }}\n"
        self.setStyleSheet(fam + CSS); self.resize(660, 540)
        self.bus = Bus(); self.bus.progress.connect(self.on_progress); self.bus.scanned.connect(self.on_scanned)
        self.bus.installed.connect(self.on_installed)
        self.scan = None; self.tmp = None
        outer = QVBoxLayout(self); outer.setContentsMargins(14, 14, 14, 14)
        self.title = QLabel(); self.title.setObjectName("title"); outer.addWidget(self.title)
        card = QFrame(); card.setObjectName("card"); outer.addWidget(card, 1)
        cl = QVBoxLayout(card); cl.setContentsMargins(18, 16, 18, 16)
        self.pages = QStackedWidget(); cl.addWidget(self.pages, 1)
        self.p_hello = self.page_hello(); self.p_src = self.page_source(); self.p_work = self.page_work()
        self.p_look = self.page_look(); self.p_done = self.page_done()
        for p in (self.p_hello, self.p_src, self.p_work, self.p_look, self.p_done): self.pages.addWidget(p)
        self.go(self.p_hello)

    # ---------- khung chung ----------
    def go(self, page):
        self.pages.setCurrentWidget(page)
        self.title.setText({self.p_hello: "♡ Chào bạn!  1/4", self.p_src: "♡ Tài nguyên ở đâu?  2/4",
                            self.p_work: "♡ Bé đang đọc…  2/4", self.p_look: "♡ Xem trước  3/4",
                            self.p_done: "♡ Xong rồi!  4/4"}[page])

    def text(self, s, kind=None, wrap=True):
        l = QLabel(s); l.setWordWrap(wrap); l.setTextFormat(Qt.RichText)
        if kind: l.setObjectName(kind)
        return l

    def buttons(self, *items):
        row = QHBoxLayout(); row.addStretch(1)
        for label, fn, ghost in items:
            b = QPushButton(label); b.clicked.connect(fn)
            if ghost: b.setObjectName("ghost")
            row.addWidget(b)
        return row

    # ---------- 1. chào ----------
    def page_hello(self):
        w = QWidget(); l = QVBoxLayout(w); l.setSpacing(12)
        l.addWidget(self.text("<b>Bé KAngel yukkuri</b> sắp ra chơi trên màn hình của bạn nè~"))
        l.addWidget(self.text("Repo này <b>không kèm hình, âm thanh của game</b> NEEDY STREAMER OVERLOAD. "
                              "Bé sẽ lấy chúng từ <b>bản game của chính bạn</b> trên máy này, không tải gì từ mạng."))
        l.addWidget(self.text("Bé nhận được:<br>• thư mục game cài qua Steam<br>• thư mục đã xuất bằng AssetRipper<br>"
                              "• thư mục đã có sẵn hình của bé (idle_000.png, smile_000.png…)"))
        l.addWidget(self.text("NEEDY STREAMER OVERLOAD, KAngel, Ame-chan © WSS playground / xemono. Dự án fan, phi lợi nhuận.", "hint"))
        l.addStretch(1); l.addLayout(self.buttons(("Thôi để sau", self.close, True), ("Bắt đầu ▸", self.start_source, False)))
        return w

    # ---------- 2. chọn nguồn ----------
    def page_source(self):
        w = QWidget(); l = QVBoxLayout(w); l.setSpacing(10)
        self.src_info = self.text(""); l.addWidget(self.src_info)
        self.src_list = QListWidget(); self.src_list.itemDoubleClicked.connect(lambda *_: self.use_selected()); l.addWidget(self.src_list, 1)
        self.src_note = self.text("", "hint"); l.addWidget(self.src_note)
        l.addLayout(self.buttons(("◂ Quay lại", lambda: self.go(self.p_hello), True), ("Chọn thư mục…", self.browse, True),
                                 ("Dùng chỗ này ▸", self.use_selected, False)))
        return w

    def start_source(self):
        self.src_list.clear(); games = T.find_games()
        for g in games:
            it = QListWidgetItem("🎮  Game Steam: " + g); it.setData(Qt.UserRole, g); self.src_list.addItem(it)
        if games:
            self.src_list.setCurrentRow(0)
            self.src_info.setText("Bé tìm thấy game trên máy nè! Chọn rồi bấm <b>Dùng chỗ này</b>, hoặc chỉ bé thư mục khác.")
        else:
            self.src_info.setText("Bé chưa tự tìm thấy game Steam. Bấm <b>Chọn thư mục…</b> rồi chỉ bé chỗ để tài nguyên nha.")
        self.src_note.setText("" if T.have_unitypy() else
                              "Lưu ý: để đọc thẳng thư mục game cần thư viện UnityPy (pip install UnityPy). "
                              "Thư mục xuất sẵn / hình sẵn thì không cần.")
        self.go(self.p_src)

    def browse(self):
        d = QFileDialog.getExistingDirectory(self, "Chọn thư mục tài nguyên / thư mục game", os.path.expanduser("~"))
        if d:
            it = QListWidgetItem("📁  " + d); it.setData(Qt.UserRole, d); self.src_list.addItem(it)
            self.src_list.setCurrentItem(it); self.use_selected()

    def use_selected(self):
        it = self.src_list.currentItem()
        if not it: self.src_note.setText("Chọn một chỗ trong danh sách, hoặc bấm Chọn thư mục… nha."); return
        self.run_scan(it.data(Qt.UserRole))

    # ---------- 2b. đang đọc ----------
    def page_work(self):
        w = QWidget(); l = QVBoxLayout(w); l.addStretch(1)
        self.work_lbl = self.text("Bé đang đọc thư mục…"); self.work_lbl.setAlignment(Qt.AlignCenter); l.addWidget(self.work_lbl)
        self.bar = QProgressBar(); self.bar.setRange(0, 100); l.addWidget(self.bar)
        self.work_file = self.text("", "hint"); self.work_file.setAlignment(Qt.AlignCenter); l.addWidget(self.work_file)
        l.addStretch(1); return w

    def run_scan(self, src):
        self.bar.setValue(0); self.work_lbl.setText("Bé đang đọc thư mục…"); self.work_file.setText(src); self.go(self.p_work)
        self.tmp = tempfile.mkdtemp(prefix="nso-pet-")
        def job():
            try: s = T.scan(src, progress=lambda k, f: self.bus.progress.emit(k, f), tmp=self.tmp)
            except Exception as e:
                s = T.Scan(src); s.note = f"Lỗi khi đọc: {e}"
            self.bus.scanned.emit(s)
        threading.Thread(target=job, daemon=True).start()

    def on_progress(self, k, f):
        self.bar.setValue(int(k * 100)); self.work_lbl.setText("Bé đang đọc dữ liệu game…"); self.work_file.setText(f)

    def on_scanned(self, s):
        self.scan = s
        if not s.ok():
            self.src_note.setText(s.note or "Không thấy hình của bé ở đây. Thử thư mục khác nha.")
            self.src_note.setObjectName("bad"); self.src_note.setStyleSheet(""); self.go(self.p_src); return
        self.fill_look(s); self.go(self.p_look)

    # ---------- 3. xem trước ----------
    def page_look(self):
        w = QWidget(); l = QVBoxLayout(w); l.setSpacing(8)
        self.look_head = self.text(""); l.addWidget(self.look_head)
        self.grid_box = QWidget(); self.grid = QGridLayout(self.grid_box); self.grid.setSpacing(6); l.addWidget(self.grid_box)
        self.look_more = self.text("", "hint"); l.addWidget(self.look_more)
        l.addStretch(1)
        self.save_btn_row = self.buttons(("◂ Chọn chỗ khác", lambda: self.go(self.p_src), True), ("Lấy tài nguyên ♡", self.do_install, False))
        l.addLayout(self.save_btn_row); return w

    def fill_look(self, s):
        while self.grid.count():
            it = self.grid.takeAt(0); it.widget() and it.widget().deleteLater()
        kind = {"game": "thư mục game", "export": "thư mục xuất từ game", "ready": "thư mục hình có sẵn"}.get(s.kind, "thư mục")
        n = len(s.faces); miss = s.missing()
        self.look_head.setText(f"Bé đọc {kind}: thấy <b>{n}/{len(T.FACES)}</b> mặt cơ bản" + (" ✓" if not miss else "") + ".")
        for i, f in enumerate(T.FACES):
            cell = QWidget(); v = QVBoxLayout(cell); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(0)
            pic = QLabel(); pic.setAlignment(Qt.AlignCenter); pic.setFixedSize(98, 76)
            im = s.image(f) if f in s.faces else None
            if im is not None: pic.setPixmap(to_pix(im, 1))
            else: pic.setText("✗"); pic.setObjectName("bad")
            cap = QLabel(("✓ " if im is not None else "✗ ") + f); cap.setAlignment(Qt.AlignCenter); cap.setObjectName("cap")
            v.addWidget(pic); v.addWidget(cap); self.grid.addWidget(cell, i // 6, i % 6)
        extra = [f for f in T.EXTRA if f in s.extra or (f == "giatminh_000" and s.flinch)]
        subs = {"stamp": "sticker", "sfx": "âm thanh", "ame": "Ame", "ame_yk": "Ame yukkuri", "transform": "biến hình"}
        have = [f"{subs[k]} ({v[1]})" for k, v in s.subdirs.items()]
        lack = [subs[k] for k in subs if k not in s.subdirs]
        msg = []
        if miss: msg.append("Thiếu mặt nào thì bé mượn mặt thường, vẫn chạy được.")
        if extra: msg.append(f"Mặt thêm: {len(extra)} ✓")
        if have: msg.append("Có thêm: " + ", ".join(have) + ".")
        if lack: msg.append("Không có: " + ", ".join(lack) + " (bé tắt bớt phần đó).")
        self.look_more.setText("<br>".join(msg))

    def do_install(self):
        self.bar.setValue(0); self.work_lbl.setText("Bé đang cất tài nguyên…"); self.work_file.setText(T.default_out()); self.go(self.p_work)
        def job():
            log = []
            try: n = T.install(self.scan, log=log.append)
            except Exception as e: n = 0; log.append(f"Lỗi: {e}")
            self.bus.installed.emit(n, "\n".join(log))
        threading.Thread(target=job, daemon=True).start()

    def on_installed(self, n, log):
        if not n:
            self.look_more.setText("Bé cất hông được: " + (log or "lỗi lạ") ); self.go(self.p_look); return
        self.done_lbl.setText(f"Bé đã cất <b>{n}/{len(T.FACES)}</b> mặt vào<br><span style='color:#8A6CC8'>{T.default_out()}</span>")
        self.go(self.p_done)

    # ---------- 4. xong ----------
    def page_done(self):
        w = QWidget(); l = QVBoxLayout(w); l.setSpacing(12); l.addStretch(1)
        self.done_lbl = self.text(""); self.done_lbl.setAlignment(Qt.AlignCenter); l.addWidget(self.done_lbl)
        tip = self.text("Bấm chuột phải vào bé để mở menu. Muốn đổi tài nguyên thì vào Cài đặt → Lấy lại tài nguyên.", "hint")
        tip.setAlignment(Qt.AlignCenter); l.addWidget(tip); l.addStretch(1)
        l.addLayout(self.buttons(("Đóng", self.close, True), ("Gọi bé ra chơi ♡", self.launch, False))); return w

    def launch(self):
        pet = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kangel-pet.py")
        if not T.WIN and os.path.exists(pet):
            subprocess.Popen([sys.executable, pet], start_new_session=True)
        self.close()

def main():
    app = QApplication(sys.argv); app.setApplicationName("NSO Desktop Pet")
    w = Wizard()
    if "--shot" in sys.argv:                                   # chụp từng trang (để làm README / kiểm tra)
        out = sys.argv[sys.argv.index("--shot") + 1]; os.makedirs(out, exist_ok=True)
        src = sys.argv[sys.argv.index("--src") + 1] if "--src" in sys.argv else None
        w.show(); app.processEvents(); w.grab().save(os.path.join(out, "1_hello.png"))
        w.start_source()
        if src:
            it = QListWidgetItem("📁  " + src); it.setData(Qt.UserRole, src); w.src_list.addItem(it); w.src_list.setCurrentItem(it)
        app.processEvents(); w.grab().save(os.path.join(out, "2_source.png"))
        if src:
            w.scan = T.scan(src); w.fill_look(w.scan); w.go(w.p_look); app.processEvents(); w.grab().save(os.path.join(out, "3_look.png"))
            w.done_lbl.setText(f"Bé đã cất <b>12/12</b> mặt vào<br><span style='color:#8A6CC8'>{T.default_out()}</span>")
            w.go(w.p_done); app.processEvents(); w.grab().save(os.path.join(out, "4_done.png"))
        return
    w.show(); sys.exit(app.exec())

if __name__ == "__main__": main()
