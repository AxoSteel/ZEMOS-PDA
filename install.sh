#!/bin/sh
set -eu
cd "$(dirname "$0")"
target="$HOME/.local/bin/zemos-pda"
install -Dm755 zemos.py "$target"
mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/zemos-pda.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=ZEMOS PDA
Exec="$target"
Icon=utilities-system-monitor
Categories=Utility;
Terminal=false
EOF
echo "Zainstalowano ZEMOS PDA w menu aplikacji."
