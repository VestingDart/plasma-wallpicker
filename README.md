# Plasma Wallpicker

**English** · [Deutsch](README.de.md)

![Plasma Wallpicker carousel view](docs/carousel.png)

![Plasma Wallpicker grid view](docs/screenshot.png)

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
   └─ Minimal/…                                   Meta+Alt+W → switcher → click
```

## Features

- **Runs like a normal app** from the application menu (the **grid**, below), and the
  shortcut **Meta+Alt+W** opens a fullscreen **switcher** on top: slanted cards, the selected
  wallpaper large in the middle and blurred as the background
- **Wallpaper Engine** live wallpapers from Steam, plus a button to get more from the Workshop
- Warns when an image is **smaller than your screen** (it would look blurry)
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

Carousel: `←` `→` or the mouse wheel browse · `Enter` or click sets · `F` favorite · `R` random · `L` lock screen too · `/` search · `G` grid · `Esc` close

Grid: `Ctrl+F` search · `Ctrl+D` favorite · `Ctrl+R` random · `Ctrl+,` settings · `F5` rescan · `Esc` close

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

## Wallpaper Engine (live wallpapers)

If you own [Wallpaper Engine](https://store.steampowered.com/app/431960/Wallpaper_Engine/)
in Steam, the picker also shows its wallpapers: the **● Wallpaper Engine** tab in the carousel (your images: **☁ Cloud**, or **▢ Images** without a cloud), or the
**Wallpaper Engine** section in the sidebar of the main window. Click one and it plays as your
desktop background.

**Sort them into folders:** click **＋ New folder …** at the end of the Wallpaper Engine section
(right-click a folder for a subfolder), then drag live wallpapers onto it. Or right-click a
wallpaper → **📁 Move to folder** (`Anime/Chill` makes a subfolder;
Ctrl/Shift+click selects several). Like folders on disk, each one shows only its own wallpapers: what you sort away disappears
from **Unsorted** and from the parent folder (all of them: **All**, or **● Wallpaper Engine** in the switcher).
Right-click a folder to rename or remove it. Steam's files
stay where they are; the folders are only remembered in `state.json`.

**What you need**

1. **Wallpaper Engine installed in Steam** (Steam for Linux is enough, it does not have to
   run). The KDE plugin needs its assets.
2. **The KDE plugin** [wallpaper-engine-kde-plugin](https://github.com/catsout/wallpaper-engine-kde-plugin),
   which plays the wallpapers on the desktop. On CachyOS / Arch it is in the AUR. Look for
   the exact package name first, then install it and log out and back in:

   ```bash
   paru -Ss wallpaper-engine
   ```

   (The plugin's author is moving it to a new project, “waywallen”. Check its page if the
   AUR package is outdated.)

**Crash protection:** some *scenes* make the KDE plugin crash, and with it plasmashell
(desktop and taskbar). Because Plasma stores the wallpaper, it would crash again on every
restart: black screen, no taskbar. The picker guards against that:

- Before setting a live wallpaper it saves how every desktop looks, then watches Plasma for
  15 seconds. If Plasma crashes, it puts the previous wallpaper back (while Plasma is stopped),
  restarts Plasma and shows a notification.
- The wallpaper is then **blocked**: it gets a red **⚠ CRASHES PLASMA** badge and moves to its
  own section **Wallpaper Engine → ⚠ Crashes Plasma** (grid and switcher). It is never set again,
  not by a click, not by **Random**, not by `--random`. Its folder is remembered (the card still
  shows it): right-click → **Unblock …** puts it right back there, for example after a plugin
  update. **⚙ Settings → Wallpaper Engine → Unblock all** does it for all of them.
- At login a small autostart entry (`plasma-wallpicker --guard`) checks that no blocked
  wallpaper is still set, and repairs a crash loop that systemd gave up on.

The list is `broken_scenes` in `config.json`.

⚙ **Settings → Wallpaper Engine** shows how many live wallpapers were found and whether the
plugin is missing. You can also hide them there.

**Getting more:** click **⬇ Workshop** (grid or carousel). A search window opens: search
by text, type (video / scene / web) and trending / popular / newest / top rated. Click a
result and its page opens in Steam: click **Subscribe** there. As soon as Steam has
downloaded it, the result is marked **✓ Installed** and a click sets it as your wallpaper.

The search needs your own free [Steam Web API key](https://steamcommunity.com/dev/apikey);
the window explains how to get it. It is stored only in your `config.json` (readable for
you only). Without a key, “Open in Steam” searches in Steam directly. Downloads always go
through your own Steam account; the picker does not download from anywhere else. Mature
content and “Application” wallpapers are left out of the search.

**Cloud?** Not needed for these: Workshop subscriptions belong to your Steam account, so
every PC where you are logged in to Steam downloads them by itself.

Notes:
- The plugin plays **video**, **scene** and **web** wallpapers. “Application” wallpapers
  (Windows programs) are left out.
- The **lock screen** can only show images, so it keeps its picture when you choose a live
  wallpaper.
- Steam libraries on other drives are found automatically (from `libraryfolders.vdf`),
  Flatpak Steam too.

## Installation (CachyOS / Arch)

**Full step-by-step guide, including how to connect each cloud storage: [DEPLOY.md](DEPLOY.md)**

```bash
git clone https://github.com/VestingDart/plasma-wallpicker.git
cd plasma-wallpicker
./install.sh
```

The script installs `python-pyqt6` and `rclone` if needed, adds an application menu
entry, binds the shortcut **Meta+Alt+W** to the switcher and sets up a sync timer that only runs when you
use a cloud storage. Different shortcut: `SHORTCUT="Meta+Shift+W" ./install.sh`

Then start **Plasma Wallpicker** from the application menu. On first start it asks where your
wallpapers come from. After that, **Meta+Alt+W** opens the switcher at any time (press it
again to close it).

## Command line

```bash
plasma-wallpicker --random   # set a random wallpaper without the window (e.g. for a second shortcut)
plasma-wallpicker --sync     # sync with the cloud storage right now
plasma-wallpicker --shortcut       # what the shortcut runs (the switcher by default)
plasma-wallpicker --rescue         # desktop/taskbar gone? back to an image, restart Plasma
plasma-wallpicker --guard          # at login: remove a blocked live wallpaper (autostart runs it)
plasma-wallpicker --view carousel  # open a specific view (grid or carousel)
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
| `shortcut_view`     | what the shortcut opens: `carousel` (switcher, default) or `grid` (main window) |
| `wallpaper_engine`  | `true` = also show Wallpaper Engine wallpapers from Steam |
| `broken_scenes`     | Workshop ids of live wallpapers that crashed Plasma; never set again |
| `steam_api_key`     | your Steam Web API key for the Workshop search (set in the Workshop window) |

## Project structure

```
plasma-wallpicker            launcher script (symlinked to ~/.local/bin)
plasma_wallpicker/
├── cli.py                   command line: GUI, --random, --sync
├── config.py                paths, config.json and state.json
├── library.py               finding images in the folder
├── wallpaper.py             setting the wallpaper through Plasma
├── plasma.py                talks to plasmashell: waits while it restarts, --rescue
├── guard.py                 crash guard: rollback after a crash, block list, --guard
├── sync.py                  rclone sync and the systemd timer
├── wallpaper_engine.py      Wallpaper Engine (Steam) support
├── workshop.py              Workshop search through the Steam Web API
├── i18n/                    translations (English source, de.py = German)
└── gui/                     PyQt6 interface
    ├── app.py               starts Qt, wires everything together
    ├── instance.py          single instance and restart
    ├── theme.py             dark theme: colors, palette, stylesheet
    ├── main_window.py       sidebar, grid, sync, actions
    ├── carousel.py          fullscreen switcher (carousel)
    ├── quality.py           warning for low-resolution images
    ├── workshop.py          Workshop search window
    ├── live_folders.py      folders for Wallpaper Engine wallpapers
    ├── live_guard.py        blocked live wallpapers: badge, never set, unblock
    ├── screens.py           finds the screen you are on (for the switcher)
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
