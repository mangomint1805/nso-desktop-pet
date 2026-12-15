# Bản Windows: cách port và ghi chú đồng bộ

## Cách làm

Lớp nền tảng nằm ở `nso_pet/nen.py` (phần chung) và `nso_pet/nen_win.py` (Win32/WinRT). Giao diện **vẫn là GTK3 + cairo trên cả hai hệ**:
trên Windows dùng GTK3 dựng sẵn của [gvsbuild](https://github.com/wingtk/gvsbuild), gói vào `.exe` bằng PyInstaller.
Linux giữ y cách cũ: `nen.py` trả về đúng đường dẫn và lệnh trước đây (paplay, notify-send, X11…).

Phương án khác là chuyển hẳn sang PySide6 cho cả hai hệ. Hiện chưa làm vì phải viết lại khoảng 2800 dòng GTK/cairo.

| Chỗ chỉ chạy trên Linux | Bản Windows |
|---|---|
| `fcntl.flock` (chỉ một bé) | `msvcrt.locking` (`nen.single_instance`) |
| `~/.config`, `~/.local/share`, `~/.cache` | `%APPDATA%\nso-desktop-pet`, `%LOCALAPPDATA%\nso-desktop-pet[\cache]` (trùng `tainguyen.py`) |
| `paplay` | MCI (`winmm`), dự phòng `winsound` |
| `notify-send` | toast WinRT (`winrt-Windows.UI.Notifications`); AUMID đăng ký qua lối tắt Start Menu |
| `playerctl` / MPRIS (karaoke, `music_on`, tạm dừng nhạc) | GlobalSystemMediaTransportControls (`winrt-Windows.Media.Control`) |
| `xwininfo` / `xprop` (leo cửa sổ) | `GetForegroundWindow` + `DwmGetWindowAttribute(EXTENDED_FRAME_BOUNDS)` |
| `wmctrl -l` (xem tab YouTube/Spotify) | `EnumWindows` + `GetWindowTextW` |
| XScreenSaver (thời gian rảnh) | `GetLastInputInfo` |
| `/proc/loadavg`, `/proc/meminfo`, `/proc/uptime` | `GetSystemTimes`, `GlobalMemoryStatusEx`, `GetTickCount64` |
| `xset dpms force off` | `SC_MONITORPOWER` |
| `input_shape_combine_region` (click xuyên) | canh chuột, bật tắt `WS_EX_TRANSPARENT` (GDK win32 biến input shape thành window shape, cắt luôn phần vẽ) |
| đáy màn hình − `DOCK_OFFSET` | vùng làm việc (`get_workarea`) → đứng trên taskbar |
| `GLib.unix_signal_add` (SIGUSR1/2) | bỏ qua |
| `dbus-monitor` (đọc thông báo), `parec` (Shazam, đoán cảm xúc), `pactl` (âm lượng, tai nghe), `/sys` (nhiệt độ), Timeshift | chưa có: tắt êm |

## Rủi ro cần thử trên máy Windows thật

- GTK3 win32 có vẽ nền trong suốt (layered window) không. Nếu cửa sổ không phải layered thì `nen_win.click_through` để yên, không click xuyên được.
- Toạ độ khi Windows scale 125% hoặc 150%: GDK3 chỉ scale số nguyên, `nen_win.SCALE = mon.get_scale_factor()`.
- Tên app trong SMTC: Firefox báo AUMID dạng mã băm, đã map vài mã trong `_AUMID_NAMES`.
- Font Unifont không có sẵn trên Windows, cairo dùng font thay thế.

## Chạy thử không cần đóng gói (Windows)

```powershell
# giải nén GTK3_Gvsbuild_*.zip vào C:\gtk (hoặc đặt NSO_GTK_DIR)
py -3.X -m venv venv; venv\Scripts\pip install C:\gtk\wheels\*.whl psutil mutagen winrt-runtime winrt-Windows.Foundation winrt-Windows.Foundation.Collections winrt-Windows.Media.Control winrt-Windows.UI.Notifications winrt-Windows.Data.Xml.Dom
venv\Scripts\python tests\smoke_windows.py
venv\Scripts\python nso_pet\kangel-pet.py      # nen.py tự chạy lại với -X utf8 và thêm C:\gtk\bin vào đường tìm DLL
```
Python phải khớp với bản trong tên wheel (`cp315` → 3.15).

## Đóng gói

`.github/workflows/windows.yml` (windows-latest): `installer/pet.spec` (bé, Python khớp gvsbuild) và `installer/wizard.spec` (wizard, Python 3.13)
→ gộp vào `build\app` → kiểm tra không lọt tài nguyên game → `installer/nso-desktop-pet.iss` (Inno Setup, Việt/Anh).
Đẩy tag `v*` thì `.exe` được đính kèm vào Release. `installer/Vietnamese.isl` là bản dịch không chính thức lấy từ jrsoftware/issrc (thêm BOM UTF-8).

## ⚠️ Ghi chú đồng bộ với ~/Downloads/nso-widgets

`nso_pet/` từng được sinh lại từ `~/Downloads/nso-widgets/` bằng `make_repo.py`. **Phần Windows chỉ có trong repo này**:
- file mới: `nso_pet/nen.py`, `nso_pet/nen_win.py`, `tests/smoke_windows.py`, `installer/*`, `.github/workflows/windows.yml`
- chỗ sửa trong file cũ: tìm `nen.` và `WIN` trong `kangel-pet.py`, `be_them.py`, `be_canh.py`, `wizard.py`

Khi chép bản mới từ nso-widgets sang, đừng chép đè cả file: gộp thay đổi (vd `git diff`, `git merge-file`) để giữ các chỗ `nen.`.
