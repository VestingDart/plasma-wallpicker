"""Cloud sync through rclone and the systemd timer that runs it."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from .config import APP
from .i18n import _

PROVIDERS = {
    "protondrive": "Proton Drive", "drive": "Google Drive", "onedrive": "OneDrive",
    "dropbox": "Dropbox", "webdav": "WebDAV / Nextcloud", "sftp": "SFTP", "s3": "S3",
    "smb": "SMB / NAS", "ftp": "FTP", "pcloud": "pCloud", "mega": "MEGA", "box": "Box",
    "seafile": "Seafile", "koofr": "Koofr", "jottacloud": "Jottacloud",
    "filefabric": "Enterprise File Fabric", "b2": "Backblaze B2", "local": "Local",
}


def is_cloud(cfg: dict) -> bool:
    return cfg.get("source") == "rclone" and bool(cfg.get("rclone_remote", "").strip())


def list_remotes() -> dict[str, str]:
    """Configured rclone remotes: name -> type."""
    if not shutil.which("rclone"):
        return {}
    try:
        out = subprocess.run(["rclone", "listremotes", "--long"], capture_output=True,
                             text=True, timeout=10).stdout
    except Exception:
        return {}
    remotes = {}
    for line in out.splitlines():
        name, _sep, typ = line.partition(":")
        if name.strip():
            remotes[name.strip()] = typ.strip()
    return remotes


def split_remote(spec: str) -> tuple[str, str]:
    name, _sep, path = spec.partition(":")
    return name.strip(), path.strip().strip("/")


def source_label(cfg: dict, remotes: dict[str, str] | None = None) -> str:
    if not is_cloud(cfg):
        return _("Local folder")
    name, path = split_remote(cfg["rclone_remote"])
    typ = (remotes if remotes is not None else list_remotes()).get(name, "")
    label = PROVIDERS.get(typ, name)
    return f"{label} · {path}" if path else label


def rclone_cmd(cfg: dict) -> list[str]:
    verb = "copy" if cfg.get("sync_mode") == "copy" else "sync"
    return ["rclone", verb, cfg["rclone_remote"], cfg["wallpaper_dir"],
            "--create-empty-src-dirs", "--stats-one-line", "-v"]


def cli_sync(cfg: dict) -> int:
    if not is_cloud(cfg):
        print(_("Local mode: no cloud storage configured, nothing to sync."))
        return 0
    if not shutil.which("rclone"):
        print(_("rclone is not installed (sudo pacman -S rclone)."), file=sys.stderr)
        return 1
    Path(cfg["wallpaper_dir"]).mkdir(parents=True, exist_ok=True)
    return subprocess.run(rclone_cmd(cfg)).returncode


def set_sync_timer(enabled: bool) -> None:
    """Enables or disables the systemd timer for automatic syncing."""
    unit = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "systemd" / "user" / \
        f"{APP}-sync.timer"
    if not unit.exists() or not shutil.which("systemctl"):
        return
    subprocess.run(["systemctl", "--user", "enable" if enabled else "disable", "--now", unit.name],
                   capture_output=True, timeout=15)
