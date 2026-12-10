#!/usr/bin/env bash
# Entfernt den Wallpaper Picker. Deine Bilder und die rclone-Konfiguration bleiben erhalten.
set -uo pipefail
CFG="${XDG_CONFIG_HOME:-$HOME/.config}"

systemctl --user disable --now wallpaper-sync.timer 2>/dev/null
rm -f "$CFG/systemd/user/wallpaper-sync.service" "$CFG/systemd/user/wallpaper-sync.timer"
systemctl --user daemon-reload

kwriteconfig6 --file kglobalshortcutsrc --group services \
    --group wallpaper-picker.desktop --key _launch --delete 2>/dev/null
rm -f "$HOME/.local/bin/wallpaper-picker" "$HOME/.local/share/applications/wallpaper-picker.desktop"
rm -rf "${XDG_CACHE_HOME:-$HOME/.cache}/wallpaper-picker"
kbuildsycoca6 >/dev/null 2>&1

echo "Entfernt. Einstellungen/Favoriten liegen noch in $CFG/wallpaper-picker (bei Bedarf löschen)."
