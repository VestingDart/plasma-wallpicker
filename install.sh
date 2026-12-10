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
Comment=Wallpaper aus einem lokalen Ordner oder Cloud-Speicher auswählen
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
Name=Mit Cloud-Speicher synchronisieren
Exec=$BIN --sync
EOF

# 3) Konfiguration: Die Einrichtung (lokaler Ordner oder Cloud) passiert beim
#    ersten Start im Willkommensfenster bzw. später unter ⚙ Einstellungen.
read_cfg() {
    [[ -f "$CFG_DIR/config.json" ]] || { echo ""; return; }
    python3 -c 'import json,sys
c=json.load(open(sys.argv[1]))
src=c.get("source") or ("rclone" if c.get("rclone_remote") else "local")
print(c.get("rclone_remote","") if src=="rclone" else "")' "$CFG_DIR/config.json"
}
remote="$(read_cfg)"

# 4) Automatische Synchronisierung (systemd user timer)
say "Richte Sync-Timer ein (alle $SYNC_MINUTES min)"
mkdir -p "$UNIT_DIR"
cat > "$UNIT_DIR/plasma-wallpicker-sync.service" <<EOF
[Unit]
Description=Wallpaper-Ordner mit dem Cloud-Speicher abgleichen
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=$BIN --sync
EOF
cat > "$UNIT_DIR/plasma-wallpicker-sync.timer" <<EOF
[Unit]
Description=Wallpaper regelmäßig aus dem Cloud-Speicher holen

[Timer]
OnBootSec=2min
OnUnitActiveSec=${SYNC_MINUTES}min
Persistent=true

[Install]
WantedBy=timers.target
EOF
systemctl --user daemon-reload

remote_name="${remote%%:*}"
if [[ -n "$remote" ]] && rclone listremotes 2>/dev/null | grep -qx "${remote_name}:"; then
    systemctl --user enable --now plasma-wallpicker-sync.timer
    say "Sync-Timer aktiv ($remote)."
else
    say "Sync-Timer wird automatisch eingeschaltet, sobald du einen Cloud-Speicher wählst."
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
  • Beim ersten Start fragt dich ein Fenster, woher die Wallpaper kommen sollen:
    Ordner auf diesem Computer oder Cloud-Speicher (Proton Drive, Google Drive,
    Nextcloud, SFTP, …). Später änderbar unter ⚙ Einstellungen.
  • Cloud-Speicher verbinden:  rclone config   (Anleitung: DEPLOY.md)
EOF
