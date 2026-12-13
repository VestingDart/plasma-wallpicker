# Guide: install, choose a source and use it

**English** · [Deutsch](DEPLOY.de.md)

This guide walks you through everything once: from a fresh system to the shortcut that
shows your wallpapers.

**Requirements**

- CachyOS (or another Arch-based system) with **KDE Plasma 6**
- `git` (preinstalled on CachyOS)
- Optional: a cloud storage (Proton Drive, Google Drive, Nextcloud, …)

**Contents**

1. [Install](#step-1-install)
2. [First start: choose a source](#step-2-first-start-choose-a-source)
3. [Option A: folder on this computer](#option-a-folder-on-this-computer)
4. [Option B: connect a cloud storage](#option-b-connect-a-cloud-storage)
   - [Proton Drive](#proton-drive) · [Google Drive](#google-drive) ·
     [Nextcloud / WebDAV](#nextcloud--webdav-self-hosted) ·
     [SFTP / own server / NAS](#sftp--own-server--nas-self-hosted) ·
     [Other providers](#other-providers)
5. [Use it](#step-3-use-it) · [Switcher](#switcher-carousel) · [Wallpaper Engine](#wallpaper-engine-live-wallpapers)
6. [Update](#update) · [Troubleshooting](#troubleshooting) · [Uninstall](#uninstall)

---

## Step 1: Install

```bash
git clone https://github.com/VestingDart/plasma-wallpicker.git ~/plasma-wallpicker
```

```bash
cd ~/plasma-wallpicker
```

```bash
./install.sh
```

The script

- installs `python-pyqt6` and `rclone` if needed (asks for your sudo password),
- copies the program to `~/.local/share/plasma-wallpicker/` and links it as `~/.local/bin/plasma-wallpicker`,
- adds **“Plasma Wallpicker”** to the application menu,
- adds **“Wallpaper Switcher”** and binds the keyboard shortcut **Meta+Alt+W** to it (Meta = Windows key),
- sets up a timer for the automatic cloud sync. It only runs when you use a cloud storage.

> Different shortcut or sync interval:
> `SHORTCUT="Meta+Shift+W" SYNC_MINUTES=5 ./install.sh`

---

## Step 2: First start: choose a source

Start **“Plasma Wallpicker”** from the application menu (or press **Meta+Alt+W**). On first
start a welcome dialog appears:

<img src="docs/welcome.png" alt="Welcome dialog" width="560">

| Choice | What happens |
|---|---|
| **📁 From this computer** | Enter the path to a folder, done. → [Option A](#option-a-folder-on-this-computer) |
| **☁ From a cloud storage** | The settings open and you pick your rclone remote. → [Option B](#option-b-connect-a-cloud-storage) |
| **Skip** | The picker uses `~/Pictures/Wallpapers`. You can set it up any time later. |

> **Language:** The picker starts in English. Use the 🌐 menu at the top right of the
> welcome dialog to switch to **Deutsch** (German); the window restarts briefly.
> Later you find it under ⚙ Settings → Language.

Everything can be changed later under **⚙ Settings** (bottom left in the picker, or `Ctrl+,`).

---

## Option A: folder on this computer

1. Choose **“From this computer”** in the welcome dialog.
2. Enter the **path** to your wallpaper folder, e.g. `/home/YOURNAME/Pictures/Wallpapers`,
   or pick it with **“Browse …”**. `~/Pictures/Wallpapers` works too.
3. Click **Done**. If the folder does not exist yet, the picker asks whether to create it.

<img src="docs/local-folder.png" alt="Enter a path" width="560">

Subfolders become categories:

```
~/Pictures/Wallpapers/
├── Anime/
├── Minimal/
└── Nature/
    ├── Mountains/
    └── Ocean/
```

Just copy new images into the folder. They show up in the picker right away, even while
it is open.

> **Tip for self-hosters:** the local folder can also be a mounted NAS
> (`/mnt/nas/Wallpapers`) or a **Syncthing** folder. That way you sync wallpapers between
> your devices without any cloud provider.

---

## Option B: connect a cloud storage

The picker syncs a folder in your cloud storage with a local folder using **rclone**. It
takes three steps:

1. Create a folder **`Wallpapers`** in your cloud (subfolders = categories) and upload a
   few images.
2. **Connect the cloud storage to rclone once**: `rclone config`, see below for your
   provider.
3. In the picker, open **⚙ Settings**, set the source to **“Cloud storage via rclone”**,
   pick the remote, click **“Test connection”** and **Save**.

<img src="docs/settings.png" alt="Settings" width="560">

When you save, the picker switches on the automatic sync (every 15 minutes).
**“⟳ Sync now”** fetches new images immediately.

**Sync mode** (in the settings):

| Mode | Behavior |
|---|---|
| **Mirror** (default) | Local = cloud. Whatever you delete in the cloud is removed locally too. Images you only put into the local folder are removed on the next sync. |
| **Add only** | New images from the cloud are added, nothing is ever deleted locally. |

The name you give in `rclone config` (e.g. `proton`, `gdrive`, `nextcloud`) is the one you
pick as **Remote** in the settings later.

`rclone config` asks a lot of questions. For anything not listed in the tables below,
just press **Enter** (default). Always start with:

```bash
rclone config
```

and choose `n` (New remote).

### Proton Drive

| rclone asks | You answer |
|---|---|
| `name>` | `proton` |
| `Storage>` | `protondrive` |
| `username>` | your Proton address, e.g. `name@proton.me` |
| `password` → `y) Yes, type in my own password` | `y`, then your Proton password twice |
| `2fa>` | the current 6-digit code from your authenticator app (empty if you don't use 2FA) |
| `mailbox_password` | leave empty (only for the old two-password mode) |
| `Edit advanced config?` | `n` |
| `Keep this "proton" remote?` | `y`, then `q` |

rclone needs the 2FA code only during setup.

### Google Drive

| rclone asks | You answer |
|---|---|
| `name>` | `gdrive` |
| `Storage>` | `drive` |
| `client_id>` / `client_secret>` | leave empty |
| `scope>` | `1` (full access) or `2` (read-only, enough for the picker) |
| `service_account_file>` | leave empty |
| `Edit advanced config?` | `n` |
| `Use web browser to automatically authenticate?` | `y`: your browser opens, sign in to Google and allow access |
| `Configure this as a Shared Drive?` | `n` |
| `Keep this "gdrive" remote?` | `y`, then `q` |

### Nextcloud / WebDAV (self-hosted)

First create an **app password** in Nextcloud: Settings → Security →
“Create new app password”.

| rclone asks | You answer |
|---|---|
| `name>` | `nextcloud` |
| `Storage>` | `webdav` |
| `url>` | `https://YOUR-CLOUD/remote.php/dav/files/USERNAME/` |
| `vendor>` | `nextcloud` (for ownCloud: `owncloud`, otherwise `other`) |
| `user>` | your Nextcloud username |
| `password` → `y` | the app password |
| `bearer_token>` | leave empty |
| `Keep this "nextcloud" remote?` | `y`, then `q` |

### SFTP / own server / NAS (self-hosted)

Works with any Linux server, Raspberry Pi or NAS with SSH access.

| rclone asks | You answer |
|---|---|
| `name>` | `server` |
| `Storage>` | `sftp` |
| `host>` | the server address, e.g. `192.168.1.10` or `nas.example.com` |
| `user>` | your SSH user |
| `port>` | empty (22) |
| `password` | leave empty if you log in with an SSH key, otherwise `y` and the password |
| `key_file>` | e.g. `~/.ssh/id_ed25519` (for key-based login) |
| `Keep this "server" remote?` | `y`, then `q` |

In the settings, enter the path on the server as **Folder in the cloud**, e.g.
`/srv/wallpapers` or `Pictures/Wallpapers` (relative to the home directory).

> A NAS via **SMB** works the same way with type `smb`, a **MinIO**/S3 server with type `s3`.

### Other providers

rclone supports more than 70 storage systems, including OneDrive (`onedrive`),
Dropbox (`dropbox`), pCloud, MEGA, Box, Koofr, Seafile and Backblaze B2. Setup always
goes through `rclone config`. Guides per provider: <https://rclone.org/docs/>.

### Check the connection

You can also test in a terminal whether rclone sees your storage (adjust the name):

```bash
rclone lsd proton:
```

```bash
rclone ls proton:Wallpapers
```

Whether the automatic sync is running:

```bash
systemctl --user list-timers plasma-wallpicker-sync.timer
```

---

## Step 3: Use it

- Start **Plasma Wallpicker** from the application menu like any program. The main window
  (grid) opens.
- Press **Meta+Alt+W** to open the **switcher** on top, also while the main window is open.
  It opens on the screen you are working on. Press it again to close it; after **Enter** it
  closes by itself.
- Choose a **category** on the left, then **click** an image. It is set on all screens
  immediately.
- **Right-click** an image: also set it on the lock screen, favorite it, show it in the
  file manager.
- Bottom left:
  - **Lock screen too**: every image you choose is also set on the lock screen.
  - **Close after choosing**: the window closes by itself after a click.
  - **⟳ Sync now** (cloud only): sync immediately.
  - **📂 Open folder** and **⚙ Settings**.

| Key | Action |
|---|---|
| `Ctrl+F` | Search |
| `Ctrl+D` | Mark the selected image as favorite |
| `Ctrl+R` | Random wallpaper from the current view |
| `Ctrl+,` | Settings |
| `F5` | Rescan the folder |
| `Esc` | Close |

**New wallpaper on the go (cloud):** upload an image to `Wallpapers` in your cloud app.
It shows up in the picker within 15 minutes, or immediately with “Sync now”.

**Random wallpaper without the window**, e.g. for a second shortcut under
System Settings → Keyboard → Shortcuts:

```bash
~/.local/bin/plasma-wallpicker --random
```

---

## Switcher (carousel)

**Meta+Alt+W** opens the switcher in fullscreen, or click **◧ Carousel** at the top of the main
window. **▦ Grid** at the bottom brings you to the main window. Want the shortcut to open the
main window instead? ⚙ Settings → **Shortcut opens**.

| Key | Action |
|---|---|
| `←` `→` / mouse wheel | Browse |
| `Enter` / click the middle card | Set as wallpaper and close the switcher |
| Click a side card | Jump to it |
| `F` | Favorite |
| `R` | Random wallpaper (stays open, press again for another) |
| `L` | Also set the lock screen |
| `/` | Search |
| `G` | Grid view |
| `Esc` | Close |

The top bar shows the name, folder, **resolution** and file size. If the resolution turns
**yellow**, the image is smaller than your screen and will look blurry.

---

## Wallpaper Engine (live wallpapers)

1. Own **Wallpaper Engine** in Steam and install it (Steam for Linux, Proton is not needed
   for the wallpapers themselves).
2. Install the KDE plugin **wallpaper-engine-kde-plugin** from the AUR. Find the exact package
   name first:

   ```bash
   paru -Ss wallpaper-engine
   ```

   Install the matching package, then **log out and back in**.
3. Open the picker: your subscribed wallpapers appear in the **● Wallpaper Engine** tab (carousel) or the
   **Wallpaper Engine** section of the sidebar (main window). ⚙ Settings → Wallpaper Engine
   shows what was found.
4. Optional: sort them into folders. Click **＋ New folder …** at the end of that section, then
   drag wallpapers onto it (or right-click a wallpaper → **📁 Move to folder**). Right-click a
   folder for a subfolder, to rename it or to remove it. A sorted wallpaper disappears from
   **Unsorted** and from the parent folder.

The picker remembers where you left off: window size, folder, sort order and the switcher's tab.

**Getting new ones (search inside the picker):**

1. Click **⬇ Workshop** (in the grid at the top, in the carousel at the bottom).
2. The first time, the window asks for a **Steam Web API key**. Click **Open key page**, log in
   to Steam, enter any domain (e.g. `localhost`), copy the key, paste it and click
   **Save and search**.
3. Search, filter by type and sort. **Click a result**: its page opens in Steam. Click
   **Subscribe** there.
4. The result shows **⏳ Waiting for Steam**, then **✓ Installed** as soon as Steam has
   downloaded it. Click it once more and it is your wallpaper.

Without a key, **Open in Steam** searches in Steam itself. Subscriptions belong to your Steam
account, so they arrive on every PC where you use Steam; no cloud folder is needed for them.

Supported: video, scene and web wallpapers. The lock screen keeps its image for live ones.

**If a live wallpaper crashes Plasma** (black screen, taskbar gone; this happens with some
*scenes*), the picker puts the previous wallpaper back by itself within about 15 seconds,
restarts Plasma and blocks that wallpaper: red **⚠ CRASHES PLASMA** badge, moved to
**Wallpaper Engine → ⚠ Crashes Plasma**, never set again. Its folder is remembered:
right-click → **Unblock …** puts it back there. At login, an autostart entry makes sure
no blocked wallpaper is still set. Video wallpapers are the safer choice.

---

## Update

```bash
cd ~/plasma-wallpicker && git pull && ./install.sh
```

Settings, favorites and rclone connections are kept.

---

## Troubleshooting

| Problem | Solution |
|---|---|
| Shortcut does nothing | Run `./install.sh` again inside your Plasma session (it sets the shortcut in the running session and says “Shortcut active”). Otherwise: System Settings → Keyboard → Shortcuts → search “Wallpaper Switcher” and set the shortcut there. Make sure “Plasma Wallpicker” does not also have Meta+Alt+W |
| “Cannot find 'org.kde.PlasmaShell.evaluateScript'” or the taskbar is gone | plasmashell (desktop and taskbar) crashed, usually inside the Wallpaper Engine plugin. The picker now waits for it to restart. If the taskbar stays gone: open a terminal with Ctrl+Alt+T (or Alt+Space → “Repair desktop and taskbar”) and run `plasma-wallpicker --rescue`. It switches back to your last image and restarts Plasma. Normally the crash guard does this by itself within ~15 s and blocks the wallpaper that caused it; after a reboot the login check does it. A blocked wallpaper waits in **⚠ Crashes Plasma** and is never set again. Crash details: `coredumpctl list plasmashell` |
| Shortcut is already taken | `SHORTCUT="Meta+Shift+W" ./install.sh`, or change it in System Settings |
| Show the welcome dialog again | Set `"setup_done": false` in `~/.config/plasma-wallpicker/config.json` |
| Switch the language | ⚙ Settings → Language, or set `"language": "de"` / `"en"` in the config file |
| Remote missing in the settings | Run `rclone config` first, then reopen the settings |
| “Test connection” fails | Run `rclone lsd NAME:` in a terminal and read the error |
| “rclone exited with code 3” | The folder does not exist in the cloud (names are case-sensitive: `wallpapers` ≠ `Wallpapers`). Run `rclone lsd NAME:` to see the real folder names, then fix ⚙ Settings → Folder in the cloud |
| Login expired (Proton, Google, …) | `rclone config reconnect NAME:` |
| Picker says “Folder missing” | Cloud: click “Sync now”. Local: choose the correct folder in the settings |
| Timer runs but nothing arrives | Check the log: `journalctl --user -u plasma-wallpicker-sync.service -n 50` |
| Outdated thumbnails | `rm -rf ~/.cache/plasma-wallpicker` and reopen the picker |
| Wallpaper looks blurry, but sharp in the picker | The image is smaller than your screen; the small thumbnails hide that. Check with `file IMAGE.jpg`, or look at the resolution in the carousel (yellow = too small). Use a larger version of the image |
| Live wallpaper: “plugin is not installed” | Install wallpaper-engine-kde-plugin (AUR), then log out and back in |
| Workshop search: “Steam rejected the API key” | Get a new key on steamcommunity.com/dev/apikey and enter it under **API key** in the Workshop window |
| Live wallpaper stays black | Wallpaper Engine itself must be installed in Steam (the plugin needs its files) |

What a sync would do, without changing anything (adjust name and path):

```bash
rclone sync proton:Wallpapers ~/Pictures/Wallpapers -v --dry-run
```

---

## Uninstall

```bash
cd ~/plasma-wallpicker && ./uninstall.sh
```

This removes the program, the shortcut, the menu entry and the timer. Your images,
settings and rclone connections are kept. To also delete an rclone connection (adjust
the name):

```bash
rclone config delete proton
```
