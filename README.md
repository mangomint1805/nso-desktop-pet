# 🍉 NSO Desktop Pet — bé KAngel yukkuri trên màn hình

*[English below](#english)*

<p align="center"><img src="docs/hero.png" alt="Bé KAngel và Ame tám chuyện trên desktop" width="570"></p>

Một bé thú cưng chạy trên desktop Linux, lấy cảm hứng từ **NEEDY STREAMER OVERLOAD**. Bé đi lại, leo lên cửa sổ, nói chuyện, hát theo bài bạn đang nghe, nhắc bạn uống nước, chơi mini game với bạn…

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
- **🖤 Ame ghé chơi:** Ame dạng yukkuri lăn ra đứng cạnh bé, hai đứa cãi nhau kiểu chị em. Gần 100 kịch bản có sẵn (sáng, khuya, Giáng sinh, lúc nghe nhạc…) và **AI viết tiểu phẩm mới** theo giờ giấc, bài đang nghe.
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

## 🎨 Lấy tài nguyên

Bé cần hình của chính game. Repo không kèm, bạn lấy từ bản game bạn đã mua:

1. Có **NEEDY STREAMER OVERLOAD** (Steam).
2. Dùng công cụ xuất tài nguyên game Unity (ví dụ [AssetRipper](https://github.com/AssetRipper/AssetRipper)) mở thư mục game, xuất **Sprite / Texture2D** ra PNG vào một thư mục, ví dụ `~/nso-export`.
3. Chạy:
   ```bash
   python3 lay-tai-nguyen.py ~/nso-export
   ```
   Script tự tìm các khung hình `stream_cho_yukkuri_<mặt>_000.png`, cắt lấy bé, tách nền, lưu vào `~/.local/share/nso-desktop-pet/assets/pet/`.
4. Mở bé: `nso-desktop-pet` (hoặc tìm **NSO Desktop Pet** trong menu ứng dụng).

**Tuỳ chọn:** nếu thư mục nguồn có thư mục con tên `stamp/` (sticker PNG), `sfx/` (âm thanh WAV), `ame/` (hình Ame), `ame_yk/` (Ame dạng yukkuri: `normal`, `eyes_close`, `happy`, `mad`, `really_mad`, `crying`, `ehhh`), `transform/` (khung hình biến hình) thì script chép sang luôn. Mặt thêm (`pout_000`, `rage_000…002`, `uhh_000/001`, `giatminh_000`) cũng được lấy nếu có; thiếu thì bé mượn mặt gần giống. Thiếu gì cũng không sao, bé chỉ tắt bớt tính năng đó.

## ⚙️ Cấu hình

Sửa `~/.config/nso-desktop-pet/config.json`:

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

A Linux desktop pet inspired by **NEEDY STREAMER OVERLOAD**. She walks around, climbs your windows, chats, sings along to the song you're playing, reminds you to drink water, and plays mini games with you.

> ⚠️ **Non-commercial fan project, not affiliated with WSS playground / xemono.**
> This repository contains **source code only**, plus things made by the author (hats, effects, dialogue, games).
> **No game sprites, sounds or other game assets are included.** Import them from **your own copy** of the game (see below).
> NEEDY STREAMER OVERLOAD, KAngel and Ame-chan © WSS playground / xemono. Please follow the game's official guidelines for derivative works when sharing.

<p align="center"><img src="docs/outfits.png" alt="Outfits" width="560"></p>

### Features
Desktop life (walk, hop, climb windows, drag, head pats) · 12 squishy tricks (roll, squash, melt, sneeze, yawn…) · many expressions + manga emote symbols · chat with her via the Claude API (long replies page through the bubble) · **Ame visits** as a yukkuri, with ~100 scripted skits plus **AI-written skits** · choose how she addresses you (anh / chị / a custom name) · 300+ lines with no recent repeats · a real "go to sleep" button · 20 hats/accessories with **automatic outfits by context** (holidays, weather, time of day, focus mode, music) · bed/chair · **karaoke** for YouTube / YouTube Music / Spotify / music players (synced lyrics from local files or LRCLIB, romaji / Korean / pinyin, Shazam-style position sync, song mood detection) · Pomodoro, reminders, water & eye-break nudges, AFK sleep · explain copied text (needs a Claude API key) · mini games · cute right-click menu. UI text is Vietnamese.

### Install (Linux, X11)
```bash
git clone https://github.com/mangomint1805/nso-desktop-pet && cd nso-desktop-pet
bash install.sh            # basic
bash install.sh --extras   # advanced karaoke (romaji, Shazam sync, embedded lyrics), ~150MB
```

### Import assets
1. Own **NEEDY STREAMER OVERLOAD** (Steam).
2. Export the game's Sprites/Texture2D as PNG with a Unity asset tool such as [AssetRipper](https://github.com/AssetRipper/AssetRipper), e.g. into `~/nso-export`.
3. `python3 lay-tai-nguyen.py ~/nso-export`. It finds `stream_cho_yukkuri_<face>_000.png`, crops the pet and removes the background.
4. Run `nso-desktop-pet`.

Optional sub-folders named `stamp/`, `sfx/`, `ame/`, `transform/` are copied as-is; missing ones just disable those features.

### Config
`~/.config/nso-desktop-pet/config.json`: `city`, `birthday` `[day, month]`, `music_dirs`, `lyrics_dirs`, `asset_dir`. Claude API key goes in `~/.config/nso-desktop-pet/api_key` (optional).

### License
Source code: **MIT**. The license does **not** cover any game assets.
