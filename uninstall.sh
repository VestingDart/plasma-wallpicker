#!/usr/bin/env bash
# Entfernt den Plasma Wallpicker. Deine Bilder und die rclone-Konfiguration bleiben erhalten.
set -uo pipefail
CFG="${XDG_CONFIG_HOME:-$HOME/.config}"

systemctl --user disable --now plasma-wallpicker-sync.timer 2>/dev/null
rm -f "$CFG/systemd/user/plasma-wallpicker-sync.service" "$CFG/systemd/user/plasma-wallpicker-sync.timer"
systemctl --user daemon-reload

kwriteconfig6 --file kglobalshortcutsrc --group services \
    --group plasma-wallpicker.desktop --key _launch --delete 2>/dev/null
rm -f "$HOME/.local/bin/plasma-wallpicker" "$HOME/.local/share/applications/plasma-wallpicker.desktop"
rm -rf "${XDG_CACHE_HOME:-$HOME/.cache}/plasma-wallpicker"
kbuildsycoca6 >/dev/null 2>&1

echo "Entfernt. Einstellungen/Favoriten liegen noch in $CFG/plasma-wallpicker (bei Bedarf löschen)."
