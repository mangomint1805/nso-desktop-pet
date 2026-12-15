# 🍉 NSO Desktop Pet — bé KAngel yukkuri trên màn hình

*[English below](#english)*

<p align="center"><img src="docs/hero.png" alt="Bé KAngel và Ame tám chuyện trên desktop" width="570"></p>

Một bé thú cưng chạy trên desktop Linux và Windows, lấy cảm hứng từ **NEEDY STREAMER OVERLOAD**. Bé đi lại, leo lên cửa sổ, nói chuyện, hát theo bài bạn đang nghe, nhắc bạn uống nước, chơi mini game với bạn…

> ⚠️ **Dự án fan, phi lợi nhuận. Không liên quan tới WSS playground / xemono.**
> Repo này **chỉ có mã nguồn** và những thứ tác giả tự làm (đồ đội đầu, hiệu ứng, thoại, trò chơi).
> **Không kèm hình, âm thanh hay bất kỳ tài nguyên nào của game.** Bạn tự lấy tài nguyên từ bản game **của chính bạn** (xem [Lấy tài nguyên](#-lấy-tài-nguyên)).
> NEEDY STREAMER OVERLOAD, KAngel, Ame-chan © WSS playground / xemono. Khi chia sẻ ảnh, video về bé, hãy làm theo hướng dẫn chính thức của game về tác phẩm phái sinh.

## ✨ Tính năng

- **Sống trên màn hình:** đi lại, nhảy, leo lên cửa sổ (cửa sổ đóng thì rơi xuống), kéo thả, xoa đầu, ném nhẹ.
- **🤸 12 trò tròn vo:** lăn, nhún bẹp, nhảy lộn vòng, chảy ra vì mệt, vươn vai, hắt xì, ngáp, run cầm cập… tự làm khi rảnh hoặc chọn trong menu.

  <img src="docs/tricks.png" alt="Bé làm trò" width="690">

- **Nhiều biểu cảm** (dỗi, giận, cạn lời, khóc, nháy mắt…) + ký hiệu cảm xúc kiểu manga (💢💧💡✨…).

  <img src="docs/faces.png" alt="Biểu cảm" width="690">

- **💬 Nói chuyện với bé** bằng Claude API: bé trả lời đúng ý, có tâm trạng và hành động; câu dài thì bong bóng tự lật trang.
- **🖤 Ame ghé chơi:** Ame dạng yukkuri lăn ra đứng cạnh bé, hai đứa cãi nhau kiểu chị em. Hơn 200 kịch bản có sẵn (sáng, khuya, Giáng sinh, lúc nghe nhạc…) và **AI viết tiểu phẩm mới** theo giờ giấc, bài đang nghe.
- **🛋 Ame ở lại ngồi chung:** bật lên là Ame ngồi sát bên bé, bé đi đâu Ame lết theo đó, lâu lâu hai đứa tám chuyện, Ame lẩm bẩm một mình, ghen khi bạn xoa đầu bé, bé đi ngủ thì Ame ngủ chung.
- **💁 Gọi bạn là gì tuỳ bạn:** anh, chị hoặc tên tự đặt. Mọi câu thoại và AI đổi theo.
- **300+ câu thoại**, không lặp lại câu vừa nói.
- **👗 Thay đồ:** 20 món (nón Noel, vương miện, tai mèo, nón phù thuỷ, mũ len, dù…) và **tự đổi đồ theo ngữ cảnh**: ngày lễ, thời tiết, giờ giấc, đang tập trung, đang nghe nhạc.
- **🛏 Giường / 🪑 ghế**, bé đắp chăn ngủ khi bạn rời máy. Nút **"Bé ơi đi ngủ thôi"** / **"Cả hai cùng ngủ"** (tắt màn hình luôn): bé ngủ thật tới khi bạn bấm đánh thức.

  <img src="docs/cozy.png" alt="Bé đi ngủ và bong bóng lật trang" width="560">
- **🎵 Hát theo bài bạn đang nghe** (YouTube, YouTube Music, Spotify, app nhạc):
  - lời có mốc giờ từ file nhạc trong máy hoặc [LRCLIB](https://lrclib.net)
  - phiên âm romaji (Nhật), Hàn, pinyin (Trung)
  - dò khúc kiểu Shazam để lời luôn khớp
  - đoán bài vui / buồn / chill / yêu / căng để đổi biểu cảm

  <img src="docs/outfits.png" alt="Thay đồ cho bé" width="650">
- **⏱ Làm việc:** Pomodoro, nhắc việc, nhắc uống nước, nghỉ mắt; bé ngủ khi bạn rời máy, chào khi bạn quay lại.
- **📖 Giải thích chữ vừa copy** (Anh/Nhật/Hàn/Trung → tiếng Việt, cần Claude API key).
- **🎮 Mini game:** bắt tim rơi, đoán số, đố từ vựng TOEIC / tiếng Nhật N5.
- Menu chuột phải gọn, giao diện hồng tím kiểu NSO.

## 📦 Cài đặt

Cần Linux dùng **X11** (Xubuntu, Ubuntu Xorg, Linux Mint…).

```bash
git clone https://github.com/mangomint1805/nso-desktop-pet
cd nso-desktop-pet
bash install.sh              # bản cơ bản
bash install.sh --extras     # thêm karaoke xịn (romaji, Shazam, đọc lời trong file nhạc) — tải ~150MB
```

### 🪟 Cài trên Windows (10/11, 64-bit)

1. Tải `nso-desktop-pet-<phiên bản>-setup.exe` ở mục [Releases](https://github.com/mangomint1805/nso-desktop-pet/releases).
2. Chạy file đó, bấm **Next** từng bước: chọn thư mục cài, tạo lối tắt Desktop, cho bé tự chạy khi đăng nhập (tuỳ chọn). Không cần quyền admin. Bộ cài nói tiếng Việt nếu Windows của bạn dùng tiếng Việt.
3. Bước cuối mở **wizard lấy tài nguyên**: chỉ thư mục game Steam của bạn là xong (xem [Lấy tài nguyên](#-lấy-tài-nguyên)).
4. Gỡ: *Settings → Apps → NSO Desktop Pet → Uninstall*. Bộ cài sẽ hỏi có xoá luôn hình đã lấy và cài đặt của bé không.

Bộ cài **không chứa** hình hay âm thanh nào của game. Windows SmartScreen có thể cảnh báo vì file chưa ký: bấm *More info → Run anyway*.

Trên Windows bé đứng trên taskbar, leo lên cửa sổ đang dùng, hát theo bài đang phát (Spotify, trình duyệt… qua bảng điều khiển media của Windows), nhắc việc bằng thông báo Windows, biết khi bạn rời máy. Những phần chỉ có trên Linux, chưa có trên Windows: đọc thông báo của app khác, dò khúc kiểu Shazam, đoán cảm xúc bài qua âm thanh, nhỏ dần âm lượng khi hẹn giờ ngủ, nhận tai nghe, phím tắt `pkill -USR2`. Thiếu phần nào thì bé chỉ tắt phần đó, vẫn chạy bình thường.

Dữ liệu trên Windows: cấu hình ở `%APPDATA%\nso-desktop-pet\`, tài nguyên và bộ nhớ đệm ở `%LOCALAPPDATA%\nso-desktop-pet\`.

## 🎨 Lấy tài nguyên

Bé cần hình của chính game. Repo không kèm, bạn lấy từ **bản game của bạn**, không tải gì từ mạng.

### 🧙 Cách dễ: wizard

Lần đầu mở bé (hoặc chạy `nso-desktop-pet-setup`, hay **Cài đặt → Lấy lại tài nguyên…**) sẽ hiện wizard:

1. Bé **tự tìm game Steam** trên máy (cả thư viện Steam ở ổ khác). Không thấy thì bấm **Chọn thư mục…**
2. Nhận 3 kiểu thư mục:
   - **thư mục game Steam**: bé rút hình, âm thanh thẳng từ dữ liệu game (dùng [UnityPy](https://github.com/K0lb3/UnityPy), `install.sh` cài sẵn)
   - **thư mục đã xuất** bằng [AssetRipper](https://github.com/AssetRipper/AssetRipper)
   - **thư mục có sẵn hình** của bé (`idle_000.png`, `smile_000.png`…)
3. **Xem trước** các mặt tìm được, thiếu gì cũng báo rõ.
4. Bấm **Lấy tài nguyên** rồi **Gọi bé ra chơi**.

<p align="center"><img src="docs/wizard.png" alt="Wizard lấy tài nguyên" width="560"></p>

Wizard viết bằng Qt (PySide6) nên chạy được cả Linux lẫn Windows. Máy tiếng Việt thì wizard nói tiếng Việt, máy khác nói tiếng Anh (đổi bằng khoá `lang` trong config).

### ⌨️ Dòng lệnh

```bash
python3 lay-tai-nguyen.py                # tự tìm game Steam
python3 lay-tai-nguyen.py ~/nso-export   # hoặc chỉ thư mục
```

Hình được cắt lấy bé, tách nền và lưu vào `~/.local/share/nso-desktop-pet/assets/`.

**Tuỳ chọn:** nếu thư mục nguồn có thư mục con tên `stamp/` (sticker PNG), `sfx/` (âm thanh WAV), `ame/` (hình Ame), `ame_yk/` (Ame dạng yukkuri: `normal`, `eyes_close`, `happy`, `mad`, `really_mad`, `crying`, `ehhh`), `transform/` (khung hình biến hình) thì script chép sang luôn. Mặt thêm (`pout_000`, `rage_000…002`, `uhh_000/001`, `giatminh_000`) cũng được lấy nếu có; thiếu thì bé mượn mặt gần giống. Thiếu gì cũng không sao, bé chỉ tắt bớt tính năng đó.

## ⚙️ Cấu hình

Sửa `~/.config/nso-desktop-pet/config.json` (Windows: `%APPDATA%\nso-desktop-pet\config.json`):

| Khoá | Ý nghĩa |
|---|---|
| `city` | Thành phố để xem thời tiết (vd `"Ho Chi Minh"`). Để trống là tắt. |
| `birthday` | `[ngày, tháng]` để bé chúc sinh nhật. |
| `music_dirs` | Thư mục nhạc trong máy (để đọc lời có sẵn trong file). |
| `lyrics_dirs` | Thư mục chứa file `.lrc` / `.txt` / `.srt`. |
| `asset_dir` | Thư mục tài nguyên (script lấy tài nguyên tự điền). |

Claude API key (cho nói chuyện, giải thích chữ, đoán cảm xúc bài): lưu vào `~/.config/nso-desktop-pet/api_key`. Không có key thì các phần khác vẫn chạy bình thường.

**Phím tắt giải thích chữ vừa copy:** gán lệnh `pkill -USR2 -f kangel-pet.py` cho một phím tắt trong cài đặt bàn phím.

## 🙏 Cảm ơn

- Game gốc: NEEDY STREAMER OVERLOAD — WSS playground / xemono.
- Lời bài hát: [LRCLIB](https://lrclib.net). Nhận bài: [shazamio](https://github.com/shazamio/ShazamIO).
- Phiên âm: [cutlet](https://github.com/polm/cutlet), [pykakasi](https://codeberg.org/miurahr/pykakasi), [korean-romanizer](https://github.com/osori/korean-romanizer), [pypinyin](https://github.com/mozillazg/python-pinyin).
- Font: [GNU Unifont](https://unifoundry.com/unifont/).

Mã nguồn: **MIT** (xem `LICENSE`). Giấy phép này **không** áp dụng cho tài nguyên của game.

---

## English

🍉 **A tiny KAngel yukkuri who lives on your Linux or Windows desktop.** Inspired by *NEEDY STREAMER OVERLOAD*.

She hops around, climbs onto your windows, sings along to whatever you're playing, nags you to drink water, and gets a little grumpy if you poke her too much. Sometimes Ame rolls in to bicker with her.

> ⚠️ **A non-commercial fan project, not affiliated with WSS playground / xemono.**
> This repo has **code only**, plus things the author made from scratch (hats, effects, dialogue, mini games).
> **No game sprites, sounds or other game assets are included.** You bring them from **your own copy** of the game (see below).
> NEEDY STREAMER OVERLOAD, KAngel and Ame-chan © WSS playground / xemono. If you share screenshots or videos, please follow the game's official fan-work guidelines.

<p align="center"><img src="docs/outfits.png" alt="Outfits" width="560"></p>

### ✨ What she does

- **Lives on your screen:** walks, hops, climbs windows (and falls when you close them), lets you drag her around, loves head pats.
- **🤸 12 squishy tricks:** rolling, squashing, melting into a puddle, stretching, sneezing, yawning, shivering… on her own or from the menu.
- **Lots of faces:** pouty, angry, speechless, crying, winking, plus little manga symbols (💢💧💡✨).
- **💬 Chat with her** through the Claude API. Long replies flip through the speech bubble page by page.
- **🖤 Ame drops by** as a yukkuri and the two squabble like sisters: over 200 handwritten skits (mornings, late nights, Christmas, while you listen to music…) plus **fresh skits written by AI** based on the time and what you're playing.
- **🛋 Ame can stay over:** she sits right next to KAngel and shuffles along wherever she goes. Now and then the two chat, Ame mutters to herself, gets jealous when you pat KAngel, and falls asleep with her at bedtime.
- **💁 Your choice of how she calls you:** big brother, big sister, or any name you like. Every line and the AI follow along.
- **300+ lines**, and she won't repeat what she just said.
- **🛏 A real bedtime:** tuck her in and she stays asleep until you wake her. *"Both of us sleep"* turns off your screen too.
- **👗 20 hats and accessories**, picked automatically by holiday, weather, time of day, focus mode or music.
- **🎵 Karaoke** for YouTube, YouTube Music, Spotify and music players: synced lyrics from your files or [LRCLIB](https://lrclib.net), romaji / Korean / pinyin, Shazam-style sync, and she guesses the song's mood.
- **⏱ Focus helpers:** Pomodoro, reminders, water and eye breaks; she naps when you step away and cheers when you're back.
- **📖 Explain copied text** (needs a Claude API key) and **🎮 mini games**.

Her menus and lines are in Vietnamese for now, but she's cute in any language.

### 📦 Install (Linux, X11)

```bash
git clone https://github.com/mangomint1805/nso-desktop-pet && cd nso-desktop-pet
bash install.sh            # the basics
bash install.sh --extras   # fancy karaoke: romaji, Shazam sync, lyrics inside music files (~150 MB)
```

### 🪟 Install on Windows (10/11, 64-bit)

1. Grab `nso-desktop-pet-<version>-setup.exe` from [Releases](https://github.com/mangomint1805/nso-desktop-pet/releases).
2. Run it and click **Next** through the steps: pick a folder, add a Desktop shortcut, start her when you sign in (optional). No admin rights needed. The installer speaks Vietnamese or English, depending on your Windows language.
3. The last step opens the **asset wizard**: point it at your Steam copy of the game and you're done (see below).
4. To remove her: *Settings → Apps → NSO Desktop Pet → Uninstall*. You'll be asked whether to delete her imported sprites and settings too.

The installer **contains no sprites or sounds from the game**. SmartScreen may warn you because the file isn't signed: click *More info → Run anyway*.

On Windows she stands on your taskbar, climbs the window you're using, sings along to whatever is playing (Spotify, browsers… through Windows' media controls), sends reminders as Windows notifications, and notices when you step away. Linux-only for now: reading other apps' notifications, Shazam-style sync, mood guessing from audio, volume fade on the sleep timer, headphone detection and the `pkill -USR2` hotkey. Anything missing just switches itself off.

Windows paths: settings in `%APPDATA%\nso-desktop-pet\`, assets and cache in `%LOCALAPPDATA%\nso-desktop-pet\`.

### 🎨 Bring your own assets

The first time you start her, a **setup wizard** pops up (you can also run `nso-desktop-pet-setup`, or pick *Settings → Re-import assets* from her right-click menu):

1. It looks for your **Steam copy** of NEEDY STREAMER OVERLOAD, including Steam libraries on other drives. If it can't find one, just point it to a folder.
2. It understands three kinds of folders:
   - **the Steam game folder**: sprites and sounds are read straight from the game data with [UnityPy](https://github.com/K0lb3/UnityPy)
   - **a folder exported with** [AssetRipper](https://github.com/AssetRipper/AssetRipper)
   - **a folder of ready-made faces** (`idle_000.png`, `smile_000.png`…)
3. You get a **preview** of every face it found before anything is copied.
4. Click **Import**, then **Bring her out**. Done!

<p align="center"><img src="docs/wizard-en.png" alt="Setup wizard" width="560"></p>

The wizard speaks English, or Vietnamese on a Vietnamese system.

Nothing is downloaded from the internet. The wizard is built with Qt (PySide6), so it runs on Linux and Windows.

Prefer the terminal? `python3 lay-tai-nguyen.py [folder]` (leave out the folder to find the Steam game).

Optional sub-folders `stamp/`, `sfx/`, `ame/`, `ame_yk/` and `transform/` are copied as they are. Missing ones just switch those features off.

### ⚙️ Settings

Edit `~/.config/nso-desktop-pet/config.json` (Windows: `%APPDATA%\nso-desktop-pet\config.json`):

| Key | What it does |
|---|---|
| `city` | Your city for weather (e.g. `"Ho Chi Minh"`). Leave empty to turn weather off. |
| `birthday` | `[day, month]` so she can wish you happy birthday. |
| `music_dirs` | Music folders, for lyrics embedded in your files. |
| `lyrics_dirs` | Folders with `.lrc` / `.txt` / `.srt` lyrics. |
| `asset_dir` | Where her assets live (the wizard fills this in). |
| `lang` | `"en"` or `"vi"` for the wizard (default: your system language). |

Put a Claude API key in `~/.config/nso-desktop-pet/api_key` to chat with her. Without one, everything else still works.

### 📜 License

The source code is **MIT**. The license does **not** cover any game assets.
