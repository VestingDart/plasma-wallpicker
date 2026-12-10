# Plasma Wallpicker

**English** · [Deutsch](README.de.md)

![Plasma Wallpicker in dark mode](docs/screenshot.png)

_A wallpaper picker for KDE Plasma: use a local folder or keep it in sync with your cloud storage._

Press a shortcut and a window opens with all your wallpapers as thumbnails, sorted by
folder. One click, and the image is your desktop background.

You decide on first start where the images come from:

- **From this computer**: any folder on your PC (a mounted NAS or a Syncthing folder works
  too). Just copy new images into it and they show up right away.
- **From a cloud storage**: via [rclone](https://rclone.org) with **Proton Drive,
  Google Drive, Nextcloud/WebDAV, OneDrive, Dropbox, SFTP, S3/MinIO, SMB** and
  [many more](https://rclone.org/overview/). Upload images from anywhere and your PC
  fetches them automatically.

```
Cloud: /Wallpapers/         ──rclone (every 15 min)──►   ~/Pictures/Wallpapers/
   ├─ Nature/Mountains/…                                          │   ◄── or locally only
   ├─ Anime/…                                                     ▼
   └─ Minimal/…                                   Meta+Alt+W → picker → click
```

## Features

- **Welcome dialog** on first start: local folder, cloud storage, or skip
- **⚙ Settings** inside the picker: language, source, folder, test the cloud connection
- **English and German** UI (English by default)
- Dark, modern design: rounded thumbnail cards, a badge for the active wallpaper, favorite stars
- Sidebar with **All**, **★ Favorites**, **Recently used** and every subfolder
  (nested too). Subfolders = categories.
- New or deleted images show up **automatically**, no reload needed
- Search, sorting (name / newest / random) and a “Random” button
- Right-click: wallpaper + lock screen, favorite, show in file manager
- Press the shortcut again to close the window
- Sets the image on **all screens**

Keys inside the window: `Ctrl+F` search · `Ctrl+D` favorite · `Ctrl+R` random · `Ctrl+,` settings · `F5` rescan · `Esc` close

## First start

<table>
<tr>
<td width="50%"><img src="docs/welcome.png" alt="Welcome dialog"></td>
<td width="50%"><img src="docs/settings.png" alt="Settings"></td>
</tr>
<tr>
<td>Choose where your wallpapers come from, and the language.</td>
<td>Change everything later in the settings, including a connection test for the cloud.</td>
</tr>
</table>

## Installation (CachyOS / Arch)

**Full step-by-step guide, including how to connect each cloud storage: [DEPLOY.md](DEPLOY.md)**

```bash
git clone https://github.com/VestingDart/plasma-wallpicker.git
cd plasma-wallpicker
./install.sh
```

The script installs `python-pyqt6` and `rclone` if needed, adds an application menu
entry, sets the shortcut **Meta+Alt+W** and sets up a sync timer that only runs when you
use a cloud storage. Different shortcut: `SHORTCUT="Meta+Shift+W" ./install.sh`

Then press **Meta+Alt+W**. On first start the picker asks where your wallpapers come from.

## Command line

```bash
plasma-wallpicker --random   # set a random wallpaper without the window (e.g. for a second shortcut)
plasma-wallpicker --sync     # sync with the cloud storage right now
```

## Configuration

The easiest way is **⚙ Settings** inside the picker. Everything is stored in
`~/.config/plasma-wallpicker/config.json`:

| Key                 | Meaning |
|---------------------|---------|
| `language`          | `en` (English) or `de` (German) |
| `source`            | `local` = local folder only, `rclone` = cloud storage |
| `wallpaper_dir`     | local folder with the images |
| `rclone_remote`     | remote and folder, e.g. `proton:Wallpapers`, `gdrive:Wallpapers`, `nextcloud:Pictures/Wallpapers` |
| `sync_mode`         | `mirror` = local = cloud, `copy` = only add new images, never delete locally |
| `close_after_apply` | close the window after choosing |
| `also_lockscreen`   | always change the lock screen too |

## Project structure

```
plasma-wallpicker            launcher script (symlinked to ~/.local/bin)
plasma_wallpicker/
├── cli.py                   command line: GUI, --random, --sync
├── config.py                paths, config.json and state.json
├── library.py               finding images in the folder
├── wallpaper.py             setting the wallpaper through Plasma
├── sync.py                  rclone sync and the systemd timer
├── i18n/                    translations (English source, de.py = German)
└── gui/                     PyQt6 interface
    ├── app.py               starts Qt, wires everything together
    ├── instance.py          single instance and restart
    ├── theme.py             dark theme: colors, palette, stylesheet
    ├── main_window.py       sidebar, grid, sync, actions
    ├── welcome.py           first start dialog
    ├── settings.py          settings dialog
    ├── widgets.py           custom painted cards, sidebar, toggle
    ├── thumbnails.py        thumbnails in background threads + cache
    └── roles.py             item data roles
tests/                       tests without Qt (scan, config, translations)
```

Run the program straight from the repo and run the tests:

```bash
python -m plasma_wallpicker
python -m unittest discover -s tests
```

## Uninstall

```bash
./uninstall.sh
```
