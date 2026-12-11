#!/usr/bin/env bash
# Removes Plasma Wallpicker. Your images and your rclone configuration are kept.
set -uo pipefail
CFG="${XDG_CONFIG_HOME:-$HOME/.config}"

systemctl --user disable --now plasma-wallpicker-sync.timer 2>/dev/null
rm -f "$CFG/systemd/user/plasma-wallpicker-sync.service" "$CFG/systemd/user/plasma-wallpicker-sync.timer"
systemctl --user daemon-reload

for entry in plasma-wallpicker.desktop plasma-wallpicker-switcher.desktop; do
    kwriteconfig6 --file kglobalshortcutsrc --group services \
        --group "$entry" --key _launch --delete 2>/dev/null
    # and in the running session (Plasma 6 keeps shortcuts in memory)
    busctl --user call org.kde.kglobalaccel /kglobalaccel org.kde.KGlobalAccel \
        setForeignShortcutKeys 'asa(ai)' 4 "$entry" _launch "" "" 0 >/dev/null 2>&1
done
rm -f "$HOME/.local/bin/plasma-wallpicker" "$HOME/.local/share/applications/plasma-wallpicker.desktop" \
      "$HOME/.local/share/applications/plasma-wallpicker-switcher.desktop"
rm -f "$CFG/autostart/plasma-wallpicker-guard.desktop"
rm -rf "$HOME/.local/share/plasma-wallpicker" "${XDG_CACHE_HOME:-$HOME/.cache}/plasma-wallpicker"
kbuildsycoca6 >/dev/null 2>&1

echo "Removed. Settings and favorites are still in $CFG/plasma-wallpicker (delete it if you like)."
