#!/usr/bin/env bash
# Cài NSO Desktop Pet (Linux X11: Xubuntu/Ubuntu/Debian…). Install script.
#   bash install.sh            → cài bé (cần sudo cho apt)
#   bash install.sh --extras   → thêm karaoke xịn: romaji/Hàn/Trung, dò khúc kiểu Shazam, đọc lời trong file nhạc
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
APP=~/.local/share/nso-desktop-pet; mkdir -p "$APP" ~/.local/bin ~/.config/nso-desktop-pet ~/.config/autostart ~/.local/share/applications

echo "→ Cài gói hệ thống / system packages"
sudo apt-get install -y python3 python3-gi python3-gi-cairo gir1.2-gtk-3.0 python3-cairo python3-pil \
  fonts-unifont playerctl pulseaudio-utils wmctrl libnotify-bin x11-utils libxss1 \
  python3-venv python3-pyside6.qtwidgets >/dev/null

echo "→ Chép bé vào $APP"
cp "$HERE"/nso_pet/*.py "$APP/"
[ -f ~/.config/nso-desktop-pet/config.json ] || cp "$HERE/config.example.json" ~/.config/nso-desktop-pet/config.json

echo "→ Chuẩn bị venv (UnityPy để đọc thẳng thư mục game)"
[ -x "$APP/venv/bin/python" ] || python3 -m venv --system-site-packages "$APP/venv"
"$APP/venv/bin/pip" install -q UnityPy || echo "⚠ Hông cài được UnityPy: wizard vẫn dùng được với thư mục đã xuất sẵn"

cat > ~/.local/bin/nso-desktop-pet <<EOT
#!/usr/bin/env bash
exec "$APP/venv/bin/python" "$APP/kangel-pet.py" "\$@"
EOT
cat > ~/.local/bin/nso-desktop-pet-setup <<EOT
#!/usr/bin/env bash
exec "$APP/venv/bin/python" "$APP/wizard.py" "\$@"
EOT
chmod +x ~/.local/bin/nso-desktop-pet ~/.local/bin/nso-desktop-pet-setup
cat > ~/.local/share/applications/nso-desktop-pet-setup.desktop <<EOT
[Desktop Entry]
Type=Application
Name=NSO Desktop Pet — lấy tài nguyên
Comment=Wizard lấy hình, âm thanh từ bản game của bạn
Exec=$HOME/.local/bin/nso-desktop-pet-setup
Icon=folder-pictures
Categories=Game;Amusement;
EOT
for f in ~/.local/share/applications/nso-desktop-pet.desktop ~/.config/autostart/nso-desktop-pet.desktop; do
cat > "$f" <<EOT
[Desktop Entry]
Type=Application
Name=NSO Desktop Pet
Comment=Bé KAngel yukkuri trên màn hình
Exec=$HOME/.local/bin/nso-desktop-pet
Icon=face-smile
Categories=Game;Amusement;
X-GNOME-Autostart-enabled=true
EOT
done

if [ "$1" = "--extras" ]; then
  echo "→ Cài phần karaoke nâng cao vào venv"
  for pk in mutagen shazamio pykakasi jaconv fugashi unidic-lite pypinyin korean-romanizer; do
    "$APP/venv/bin/pip" install -q "$pk" || echo "⚠ Hông cài được $pk"
  done
  "$APP/venv/bin/pip" install -q --no-deps cutlet || echo "⚠ Hông cài được cutlet"
  if ! "$APP/venv/bin/python" -c "import mojimoji" 2>/dev/null; then   # mojimoji hay lỗi build trên Python mới → bản thay thế nhỏ
    SP=$("$APP/venv/bin/python" -c "import site; print(site.getsitepackages()[0])")
    printf 'import jaconv\ndef zen_to_han(t, ascii=True, digit=True, kana=True): return jaconv.z2h(t, ascii=ascii, digit=digit, kana=kana)\ndef han_to_zen(t, ascii=True, digit=True, kana=True): return jaconv.h2z(t, ascii=ascii, digit=digit, kana=kana)\n' > "$SP/mojimoji.py"
  fi
fi

if [ ! -d ~/.local/share/nso-desktop-pet/assets/pet ] && ! grep -q asset_dir ~/.config/nso-desktop-pet/config.json 2>/dev/null; then
  echo; echo "→ Chưa có hình của bé: mở wizard lấy tài nguyên từ bản game của bạn…"
  (setsid ~/.local/bin/nso-desktop-pet-setup >/dev/null 2>&1 &)
  echo "  (hoặc dòng lệnh: python3 \"$HERE/lay-tai-nguyen.py\" <thư mục>; xem README → Lấy tài nguyên)"
else
  pkill -f "nso-desktop-pet/kangel-pet.py" 2>/dev/null || true
  (setsid ~/.local/bin/nso-desktop-pet >/dev/null 2>&1 &)
  echo "✓ Bé đã chạy! Bấm chuột phải vào bé để mở menu."
fi
