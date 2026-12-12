#!/usr/bin/env bash
# Installs Plasma Wallpicker for KDE Plasma (CachyOS / Arch).
#   ./install.sh
# Options via environment variables:
#   SHORTCUT="Meta+Alt+W"   keyboard shortcut that opens the picker
#   SYNC_MINUTES=15         interval of the automatic cloud sync
set -euo pipefail

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SHORTCUT="${SHORTCUT:-Meta+Alt+W}"
SYNC_MINUTES="${SYNC_MINUTES:-15}"
BIN="$HOME/.local/bin/plasma-wallpicker"
APP_DIR="$HOME/.local/share/plasma-wallpicker"
DESKTOP="$HOME/.local/share/applications/plasma-wallpicker.desktop"
SWITCHER="$HOME/.local/share/applications/plasma-wallpicker-switcher.desktop"
CFG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/plasma-wallpicker"
UNIT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"

say() { printf '\e[1;34m==>\e[0m %s\n' "$*"; }

# 1) Dependencies
missing=()
python3 -c 'import PyQt6.QtWidgets' 2>/dev/null || missing+=(python-pyqt6)
command -v rclone >/dev/null || missing+=(rclone)
if ((${#missing[@]})); then
    say "Installing: ${missing[*]}"
    sudo pacman -S --needed --noconfirm "${missing[@]}"
fi

# 2) Program + application menu entry (English, with German translations)
# a window that is still open would keep running the old version: close it (not a running sync)
for pid in $(pgrep -f "plasma-wallpicker" 2>/dev/null); do
    args="$({ tr '\0' ' ' < "/proc/$pid/cmdline"; } 2>/dev/null || true)"
    case "$args" in
        *python*plasma-wallpicker*) [[ "$args" == *--sync* ]] || kill "$pid" 2>/dev/null || true ;;
    esac
done
say "Installing program to $APP_DIR"
rm -rf "$APP_DIR/plasma_wallpicker"
mkdir -p "$APP_DIR" "$(dirname "$BIN")"
cp -r "$SRC_DIR/plasma_wallpicker" "$APP_DIR/"
find "$APP_DIR/plasma_wallpicker" -name __pycache__ -type d -prune -exec rm -rf {} +
install -m755 "$SRC_DIR/plasma-wallpicker" "$APP_DIR/plasma-wallpicker"
rm -f "$BIN"   # older versions installed a single file here
ln -s "$APP_DIR/plasma-wallpicker" "$BIN"

mkdir -p "$(dirname "$DESKTOP")"
cat > "$DESKTOP" <<EOF
[Desktop Entry]
Type=Application
Name=Plasma Wallpicker
GenericName=Wallpaper Picker
GenericName[de]=Hintergrundbild wählen
Comment=Pick a wallpaper from a local folder or a cloud storage
Comment[de]=Wallpaper aus einem lokalen Ordner oder Cloud-Speicher auswählen
Exec=$BIN
Icon=preferences-desktop-wallpaper
Terminal=false
Categories=Utility;Settings;DesktopSettings;
StartupWMClass=plasma-wallpicker
Actions=switcher;random;sync;rescue;

[Desktop Action switcher]
Name=Wallpaper switcher
Name[de]=Wallpaper-Wechsler
Exec=$BIN --view carousel

[Desktop Action random]
Name=Random wallpaper
Name[de]=Zufälliges Wallpaper
Exec=$BIN --random

[Desktop Action sync]
Name=Sync with cloud storage
Name[de]=Mit Cloud-Speicher synchronisieren
Exec=$BIN --sync

[Desktop Action rescue]
Name=Repair desktop and taskbar
Name[de]=Desktop und Taskleiste reparieren
Exec=$BIN --rescue
EOF

# what the keyboard shortcut starts: the switcher (or the view chosen in the settings)
cat > "$SWITCHER" <<EOF
[Desktop Entry]
Type=Application
Name=Wallpaper Switcher
Name[de]=Wallpaper-Wechsler
Comment=Quickly switch the wallpaper (Plasma Wallpicker)
Comment[de]=Schnell das Wallpaper wechseln (Plasma Wallpicker)
Exec=$BIN --shortcut
Icon=preferences-desktop-wallpaper
Terminal=false
Categories=Utility;DesktopSettings;
StartupWMClass=plasma-wallpicker
X-KDE-Shortcuts=$SHORTCUT
EOF

# crash guard at login: if a live wallpaper that crashed Plasma is still set (plasmashell would
# crash on every start: black screen, no taskbar), switch it back to an image. Started by the
# session's autostart, so it also runs when plasmashell does not.
AUTOSTART="${XDG_CONFIG_HOME:-$HOME/.config}/autostart/plasma-wallpicker-guard.desktop"
mkdir -p "$(dirname "$AUTOSTART")"
cat > "$AUTOSTART" <<EOF
[Desktop Entry]
Type=Application
Name=Plasma Wallpicker crash guard
Name[de]=Plasma Wallpicker Absturzschutz
Comment=Removes a live wallpaper that crashes Plasma
Comment[de]=Entfernt ein Live-Wallpaper, das Plasma abstürzen lässt
Exec=$BIN --guard
Icon=preferences-desktop-wallpaper
Terminal=false
NoDisplay=true
X-KDE-autostart-phase=1
EOF

# 3) Configuration: the source (local folder or cloud) and the language are chosen
#    in the welcome dialog on first start, later under ⚙ Settings.
read_cfg() {
    [[ -f "$CFG_DIR/config.json" ]] || { echo ""; return; }
    python3 -c 'import json,sys
c=json.load(open(sys.argv[1]))
src=c.get("source") or ("rclone" if c.get("rclone_remote") else "local")
print(c.get("rclone_remote","") if src=="rclone" else "")' "$CFG_DIR/config.json"
}
remote="$(read_cfg)"

# 4) Automatic sync (systemd user timer)
say "Setting up sync timer (every $SYNC_MINUTES min)"
mkdir -p "$UNIT_DIR"
cat > "$UNIT_DIR/plasma-wallpicker-sync.service" <<EOF
[Unit]
Description=Sync the wallpaper folder with the cloud storage
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=$BIN --sync
EOF
cat > "$UNIT_DIR/plasma-wallpicker-sync.timer" <<EOF
[Unit]
Description=Fetch new wallpapers from the cloud storage regularly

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
    say "Sync timer active ($remote)."
else
    say "The sync timer is switched on automatically once you choose a cloud storage."
fi

# 5) Keyboard shortcut
# Plasma 6 keeps global shortcuts in memory (kglobalaccel inside KWin) and writes them back to
# kglobalshortcutsrc itself, so editing that file alone does nothing until the next login and
# can be overwritten. Change them in the running session over D-Bus, like System Settings does.
say "Setting keyboard shortcut $SHORTCUT"
OLD_ID=(plasma-wallpicker.desktop _launch "Plasma Wallpicker" "Plasma Wallpicker")
NEW_ID=(plasma-wallpicker-switcher.desktop _launch "Wallpaper Switcher" "Wallpaper Switcher")
kga() {
    busctl --user call org.kde.kglobalaccel /kglobalaccel org.kde.KGlobalAccel "$@" 2>/dev/null
}
key="$(python3 -c 'import sys
from PyQt6.QtGui import QKeySequence
s = QKeySequence.fromString(sys.argv[1], QKeySequence.SequenceFormat.PortableText)
print(s[0].toCombined() if s.count() == 1 else "")' "$SHORTCUT" 2>/dev/null || true)"

# for the next login (and when D-Bus is not reachable, e.g. installing from a TTY)
if command -v kwriteconfig6 >/dev/null; then
    # older versions put the shortcut on the main entry: move it to the switcher
    kwriteconfig6 --file kglobalshortcutsrc --group services \
        --group plasma-wallpicker.desktop --key _launch --delete 2>/dev/null || true
    kwriteconfig6 --file kglobalshortcutsrc --group services \
        --group plasma-wallpicker-switcher.desktop --key _launch "$SHORTCUT"
fi
kbuildsycoca6 >/dev/null 2>&1 || true

shortcut_ok=no
if command -v busctl >/dev/null && [[ -n "$key" ]] && kga allMainComponents >/dev/null; then
    COMP=/component/plasma_wallpicker_switcher_desktop
    kgc() {
        busctl --user call org.kde.kglobalaccel "$COMP" org.kde.kglobalaccel.Component "$@" 2>/dev/null
    }
    # free the key from the main entry first, otherwise the switcher cannot get it
    kga setForeignShortcutKeys 'asa(ai)' 4 "${OLD_ID[@]}" 0 >/dev/null || true
    # Drop the switcher's entry from the running session (also a broken one from an earlier
    # install) and let KDE load it again from the .desktop file, which carries the shortcut
    # (X-KDE-Shortcuts). Never create it with doRegister: that adds a copy that never activates.
    kgc cleanUp >/dev/null || true
    mv "$SWITCHER" "$SWITCHER.tmp" && mv "$SWITCHER.tmp" "$SWITCHER"  # make sure KDE re-reads it
    kbuildsycoca6 >/dev/null 2>&1 || true
    for _ in $(seq 20); do
        if kgc isActive | grep -q true; then
            if ! kga shortcutKeys as 4 "${NEW_ID[@]}" | grep -qw -- "$key"; then
                kga setForeignShortcutKeys 'asa(ai)' 4 "${NEW_ID[@]}" 1 4 "$key" 0 0 0 >/dev/null || true
            fi
            if kga shortcutKeys as 4 "${NEW_ID[@]}" | grep -qw -- "$key"; then
                shortcut_ok=yes
                say "Shortcut active: $SHORTCUT opens the switcher."
            fi
            break
        fi
        sleep 0.5
    done
fi
[[ $shortcut_ok == yes ]] || say "Shortcut saved; it becomes active after logging out and back in."

path_hint=""
case ":$PATH:" in
    *":$(dirname "$BIN"):"*) ;;
    *) path_hint="  • $(dirname "$BIN") is not in your PATH, so the terminal does not know
    \"plasma-wallpicker\" (menu and shortcut still work). fish: fish_add_path ~/.local/bin
    bash/zsh: add  export PATH=\"\$HOME/.local/bin:\$PATH\"  to ~/.bashrc or ~/.zshrc
" ;;
esac

cat <<EOF

Done!
  • The app:  "Plasma Wallpicker" in the application menu (opens like any program)
  • Quick switcher:  $SHORTCUT  (press again to close it)
  • Shortcut not working? Log out and back in. Still nothing: System Settings
    → Keyboard → Shortcuts → search "Wallpaper Switcher" and set a shortcut there
    (or "Add New" → Application → "Wallpaper Switcher").
  • On first start a welcome dialog asks where your wallpapers come from:
    a folder on this computer or a cloud storage (Proton Drive, Google Drive,
    Nextcloud, SFTP, …). The language (English/Deutsch) can be switched there too.
  • Connect a cloud storage:  rclone config   (guide: DEPLOY.md)
EOF
printf '%s' "$path_hint"
