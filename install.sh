#!/usr/bin/env bash
# Installiert den Plasma Wallpicker für KDE Plasma (CachyOS / Arch).
#   ./install.sh
# Optionen per Umgebungsvariable:
#   SHORTCUT="Meta+Alt+W"   Tastenkürzel für die GUI
#   SYNC_MINUTES=15         Abstand der automatischen Synchronisierung
set -euo pipefail

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SHORTCUT="${SHORTCUT:-Meta+Alt+W}"
SYNC_MINUTES="${SYNC_MINUTES:-15}"
BIN="$HOME/.local/bin/plasma-wallpicker"
DESKTOP="$HOME/.local/share/applications/plasma-wallpicker.desktop"
CFG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/plasma-wallpicker"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"

say() { printf '\e[1;34m==>\e[0m %s\n' "$*"; }

# 1) Abhängigkeiten
missing=()
python3 -c 'import PyQt6.QtWidgets' 2>/dev/null || missing+=(python-pyqt6)
command -v rclone >/dev/null || missing+=(rclone)
if ((${#missing[@]})); then
    say "Installiere: ${missing[*]}"
    sudo pacman -S --needed --noconfirm "${missing[@]}"
fi

# 2) Programm + Startmenü-Eintrag
say "Installiere Programm nach $BIN"
install -Dm755 "$SRC_DIR/plasma-wallpicker.py" "$BIN"

mkdir -p "$(dirname "$DESKTOP")"
cat > "$DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=Plasma Wallpicker
GenericName=Hintergrundbild wählen
Comment=Wallpaper aus dem Proton-Drive-Ordner auswählen
Exec=$BIN
Icon=preferences-desktop-wallpaper
Terminal=false
Categories=Utility;Settings;DesktopSettings;
StartupWMClass=plasma-wallpicker
Actions=random;sync;

[Desktop Action random]
Name=Zufälliges Wallpaper
Exec=$BIN --random

[Desktop Action sync]
Name=Mit Proton Drive synchronisieren
Exec=$BIN --sync
EOF

# 3) Konfiguration (nur beim ersten Mal abfragen)
if [[ ! -f "$CFG_DIR/config.json" ]]; then
    pics="$(xdg-user-dir PICTURES 2>/dev/null || echo "$HOME/Pictures")"
    read -rp "Lokaler Wallpaper-Ordner [$pics/Wallpapers]: " wdir
    wdir="${wdir:-$pics/Wallpapers}"
    read -rp "rclone-Remote und Ordner in Proton Drive [proton:Wallpapers]: " remote
    remote="${remote:-proton:Wallpapers}"
    mkdir -p "$CFG_DIR" "$wdir"
    WDIR="$wdir" REMOTE="$remote" python3 - "$CFG_DIR/config.json" <<'PY'
import json, os, sys
json.dump({"wallpaper_dir": os.environ["WDIR"], "rclone_remote": os.environ["REMOTE"],
           "close_after_apply": False, "also_lockscreen": False},
          open(sys.argv[1], "w"), indent=2, ensure_ascii=False)
PY
fi
remote="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["rclone_remote"])' "$CFG_DIR/config.json")"

# 4) Automatische Synchronisierung (systemd user timer)
say "Richte Sync-Timer ein (alle $SYNC_MINUTES min)"
mkdir -p "$UNIT_DIR"
cat > "$UNIT_DIR/plasma-wallpicker-sync.service" <<EOF
[Unit]
Description=Wallpaper-Ordner mit Proton Drive abgleichen
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=$BIN --sync
EOF
cat > "$UNIT_DIR/plasma-wallpicker-sync.timer" <<EOF
[Unit]
Description=Wallpaper regelmäßig von Proton Drive holen

[Timer]
OnBootSec=2min
OnUnitActiveSec=${SYNC_MINUTES}min
Persistent=true

[Install]
WantedBy=timers.target
EOF
systemctl --user daemon-reload

remote_name="${remote%%:*}"
if rclone listremotes 2>/dev/null | grep -qx "${remote_name}:"; then
    systemctl --user enable --now plasma-wallpicker-sync.timer
    say "Sync-Timer aktiv."
else
    printf '\n\e[1;33m!!\e[0m rclone-Remote "%s" existiert noch nicht.\n' "$remote_name"
    echo "   Einrichten mit:   rclone config   (n → Name: $remote_name → Typ: protondrive)"
    echo "   Danach:           systemctl --user enable --now plasma-wallpicker-sync.timer"
    echo
fi

# 5) Tastenkürzel
say "Setze Tastenkürzel $SHORTCUT"
kbuildsycoca6 >/dev/null 2>&1 || true
if command -v kwriteconfig6 >/dev/null; then
    kwriteconfig6 --file kglobalshortcutsrc --group services \
        --group plasma-wallpicker.desktop --key _launch "$SHORTCUT"
    systemctl --user restart plasma-kglobalaccel.service 2>/dev/null || true
fi

cat <<EOF

Fertig!
  • GUI öffnen:  $SHORTCUT  (oder „Plasma Wallpicker“ im Startmenü)
  • Funktioniert das Kürzel nicht: einmal ab- und anmelden, oder
    Systemeinstellungen → Tastatur → Kurzbefehle → „Neu hinzufügen“ → Anwendung
    → „Plasma Wallpicker“ wählen und Kürzel setzen.
  • Einmal sofort synchronisieren:  $BIN --sync
EOF
