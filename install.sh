#!/bin/sh
set -eu
cd "$(dirname "$0")"
if ! /usr/bin/python3 -c 'from PySide6 import QtWidgets, QtPdf, QtPdfWidgets, QtMultimedia, QtMultimediaWidgets' >/dev/null 2>&1; then
    echo "Brakuje wymaganych modułów Qt. Na Arch Linux wykonaj:"
    echo "sudo pacman -Syu --needed python pyside6 qt6-webengine qt6-multimedia qt6-multimedia-ffmpeg qt6-svg"
    exit 1
fi
appdir="${XDG_DATA_HOME:-$HOME/.local/share}/zemos-pda"
target="$HOME/.local/bin/zemos-pda"
desktopdir="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
install -Dm755 zemos.py "$appdir/zemos.py"
install -Dm644 viewer.py "$appdir/viewer.py"
install -Dm644 zemos-pda.svg "$appdir/zemos-pda.svg"
mkdir -p "$(dirname "$target")" "$desktopdir"
ln -sfn "$appdir/zemos.py" "$target"
cat > "$desktopdir/zemos-pda.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=ZEMOS PDA
Comment=Terenowy pulpit i wbudowane przeglądarki plików
Exec="$target" %f
Icon=$appdir/zemos-pda.svg
Categories=System;FileTools;FileManager;
Terminal=false
StartupNotify=true
MimeType=text/plain;application/pdf;application/vnd.oasis.opendocument.graphics;audio/mpeg;video/mp4;image/png;image/jpeg;
EOF
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$desktopdir" || :
fi
echo "ZEMOS PDA zainstalowano. Uruchom z menu aplikacji (bez terminala)."
