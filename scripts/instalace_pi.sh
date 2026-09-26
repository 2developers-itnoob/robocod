#!/usr/bin/env bash
# Instalace nebo aktualizace Robocodu na Raspberry Pi.
#
# Použití (na Raspberry Pi, ve složce s Robocodem):
#     bash scripts/instalace_pi.sh
#
# Vyžaduje 64bitový Raspberry Pi OS s grafickým prostředím založený
# na Debianu 13 „Trixie“ nebo novějším (kvůli PySide6 / Qt 6).

set -euo pipefail

SLOZKA="$(cd "$(dirname "$0")/.." && pwd)"
cd "$SLOZKA"

echo "== Robocod: instalace do $SLOZKA"

if [ "$(uname -m)" != "aarch64" ]; then
    echo "!! Tohle není 64bitový systém ($(uname -m))."
    echo "   PySide6 existuje jen pro 64bitový Raspberry Pi OS. Nainstaluj 64bitovou verzi systému."
    exit 1
fi

GLIBC="$(ldd --version | head -n1 | grep -oE '[0-9]+\.[0-9]+$')"
if [ "$(printf '%s\n2.39\n' "$GLIBC" | sort -V | head -n1)" != "2.39" ]; then
    echo "!! Systém je moc starý (glibc $GLIBC, potřeba aspoň 2.39)."
    echo "   Robocod potřebuje Raspberry Pi OS založený na Debianu 13 (Trixie) nebo novějším."
    exit 1
fi

echo "== Systémové balíčky (bude potřeba heslo pro sudo)"
sudo apt-get update
sudo apt-get install -y python3-venv python3-pip git \
    libegl1 libgl1 libxkbcommon0 libxkbcommon-x11-0 libxcb-cursor0 libfontconfig1 libdbus-1-3 fonts-dejavu

if [ -d .git ]; then
    echo "== Stahuji nejnovější verzi"
    git pull --ff-only || echo "   (git pull se nepovedl – pokračuji s tím, co je ve složce)"
fi

echo "== Virtuální prostředí a knihovny"
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -e .

echo "== Zástupce v nabídce a na ploše"
mkdir -p "$HOME/.local/share/applications" "$HOME/.local/share/icons"
IKONA="$HOME/.local/share/icons/robocod.png"
QT_QPA_PLATFORM=offscreen .venv/bin/robocod --ulozit-ikonu "$IKONA"
ZASTUPCE="$HOME/.local/share/applications/robocod.desktop"
cat > "$ZASTUPCE" <<EOF
[Desktop Entry]
Type=Application
Name=Robocod
Comment=Hra, která učí programovat v Pythonu
Exec=$SLOZKA/.venv/bin/robocod
Icon=$IKONA
Terminal=false
Categories=Education;Game;
EOF
if [ -d "$HOME/Desktop" ]; then
    cp "$ZASTUPCE" "$HOME/Desktop/robocod.desktop"
    chmod +x "$HOME/Desktop/robocod.desktop"
fi

echo
echo "== Hotovo! Robocod spustíš z nabídky (Vzdělávání / Hry), z plochy, nebo příkazem:"
echo "   $SLOZKA/.venv/bin/robocod"
