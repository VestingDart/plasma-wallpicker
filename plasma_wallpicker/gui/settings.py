"""Settings dialog: language, source, local folder and rclone remote."""
from __future__ import annotations

import shutil
from pathlib import Path

from PyQt6.QtCore import QProcess, Qt, QTimer
from PyQt6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
                             QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
                             QVBoxLayout)

from ..config import broken_scenes, save_config, unblock_scenes
from ..i18n import _
from ..library import EXTS
from ..sync import PROVIDERS, describe_rclone_error, is_cloud, list_remotes, set_sync_timer, split_remote
from ..wallpaper_engine import find_wallpapers, plugin_installed, steam_libraries
from .welcome import language_combo
from .widgets import Toggle


def we_status_text() -> str:
    """One line about what was found: Steam, wallpapers, KDE plugin."""
    libs = steam_libraries()
    if not libs:
        return _("Steam not found.")
    n = len(find_wallpapers(libs))
    text = _("{n} live wallpapers found in Steam.").format(n=n)
    if not plugin_installed():
        text += "<br>" + _("To play them, install the KDE plugin <b>wallpaper-engine-kde-plugin</b> "
                           "(AUR). See DEPLOY.md.")
    return text


class SettingsDialog(QDialog):
    def __init__(self, parent, cfg: dict, preset_source: str | None = None):
        super().__init__(parent)
        self.cfg = cfg
        self.setWindowTitle(_("Settings"))
        self.setMinimumWidth(640)
        self.remotes = list_remotes()
        self.test_proc: QProcess | None = None

        title = QLabel(_("Settings"), objectName="catTitle")
        sub = QLabel(_("Where should the wallpapers come from?"), objectName="catSub")

        self.source = QComboBox()
        self.source.addItem(_("Local folder only"), "local")
        self.source.addItem(_("Cloud storage via rclone"), "rclone")
        self.source.setCurrentIndex(
            1 if (preset_source or ("rclone" if is_cloud(self.cfg) else "local")) == "rclone" else 0)

        self.folder = QLineEdit(self.cfg["wallpaper_dir"])
        pick = QPushButton(_("Choose …"))
        pick.clicked.connect(self.pick_folder)
        frow = QHBoxLayout()
        frow.addWidget(self.folder, 1)
        frow.addWidget(pick)

        name, path = split_remote(self.cfg.get("rclone_remote", ""))
        self.remote = QComboBox()
        self.remote.setEditable(True)
        for rn, typ in sorted(self.remotes.items()):
            self.remote.addItem(f"{rn}", rn)
            self.remote.setItemData(self.remote.count() - 1,
                                    PROVIDERS.get(typ, typ), Qt.ItemDataRole.ToolTipRole)
        self.remote.setCurrentText(name or (next(iter(self.remotes), "")))
        self.remote_type = QLabel("", objectName="muted")
        self.remote.currentTextChanged.connect(self.update_type)
        rrow = QHBoxLayout()
        rrow.setSpacing(12)
        rrow.addWidget(self.remote, 1)
        rrow.addWidget(self.remote_type)

        self.rpath = QLineEdit(path or "Wallpapers")
        self.rpath.setPlaceholderText(_("Folder in the cloud storage, e.g. Wallpapers"))
        self.mode = QComboBox()
        self.mode.addItem(_("Mirror (local = cloud)"), "mirror")
        self.mode.addItem(_("Add only (never delete locally)"), "copy")
        self.mode.setItemData(0, _("Whatever you delete in the cloud is removed locally too."),
                              Qt.ItemDataRole.ToolTipRole)
        self.mode.setItemData(1, _("New images are added, nothing is ever deleted locally."),
                              Qt.ItemDataRole.ToolTipRole)
        self.mode.setCurrentIndex(1 if self.cfg.get("sync_mode") == "copy" else 0)

        self.test_btn = QPushButton(_("Test connection"))
        self.test_btn.clicked.connect(self.test_remote)
        self.test_result = QLabel("", objectName="muted")
        self.test_result.setWordWrap(True)
        trow = QHBoxLayout()
        trow.addWidget(self.test_btn)
        trow.addWidget(self.test_result, 1)

        hint = QLabel(
            _("To connect a new cloud storage (Proton Drive, Google Drive, Nextcloud, SFTP, …) "
              "run <b>rclone config</b> in a terminal, then reopen this dialog. "
              "See DEPLOY.md for details.") if self.remotes else
            _("No cloud storage configured yet. Run <b>rclone config</b> in a terminal "
              "(Proton Drive, Google Drive, Nextcloud, SFTP, …), then reopen this dialog."),
            objectName="muted")
        hint.setWordWrap(True)

        self.form = form = QFormLayout()
        form.setVerticalSpacing(12)
        form.setHorizontalSpacing(18)
        self.lang = language_combo(self, cfg)
        form.addRow(_("Language"), self.lang)
        self.view = QComboBox()
        self.view.addItem("◧  " + _("Switcher (carousel)"), "carousel")
        self.view.addItem("▦  " + _("Main window (grid)"), "grid")
        self.view.setCurrentIndex(1 if self.cfg.get("shortcut_view") == "grid" else 0)
        self.view.setToolTip(_("Opening the app normally always shows the main window."))
        form.addRow(_("Shortcut opens"), self.view)
        self.we = Toggle(_("Show live wallpapers from Steam"))
        self.we.setChecked(self.cfg.get("wallpaper_engine", True))
        we_row = QVBoxLayout()
        we_row.setSpacing(4)
        we_row.addWidget(self.we)
        we_status = QLabel(we_status_text(), objectName="muted")
        we_status.setWordWrap(True)
        we_status.setTextFormat(Qt.TextFormat.RichText)
        we_row.addWidget(we_status)
        self.add_hidden_row(we_row)
        form.addRow("Wallpaper Engine", we_row)
        form.addRow(_("Source"), self.source)
        form.addRow(_("Local folder"), frow)
        self.cloud_from = form.rowCount()  # rows from here on only matter for the cloud
        form.addRow(_("Remote"), rrow)
        form.addRow(_("Folder in the cloud"), self.rpath)
        form.addRow(_("Sync"), self.mode)
        form.addRow("", trow)
        form.addRow("", hint)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText(_("Save"))
        buttons.button(QDialogButtonBox.StandardButton.Save).setObjectName("primary")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(_("Cancel"))
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(26, 22, 26, 20)
        lay.setSpacing(14)
        lay.addWidget(title)
        lay.addWidget(sub)
        lay.addSpacing(6)
        lay.addLayout(form)
        lay.addStretch(1)
        lay.addWidget(buttons)

        self.source.currentIndexChanged.connect(self.update_visibility)
        self.update_visibility()
        self.update_type(self.remote.currentText())

    def add_hidden_row(self, layout):
        """Live wallpapers that crashed Plasma are blocked: say how many, offer to unblock them."""
        installed = {w.workshop_id for w in find_wallpapers()} if steam_libraries() else set()
        hidden = installed & broken_scenes()
        if not hidden:
            return
        row = QHBoxLayout()
        label = QLabel(_("{n} blocked because they crash Plasma.").format(n=len(hidden)),
                       objectName="muted")
        btn = QPushButton(_("Unblock all"))
        btn.setToolTip(_("They go back to their folders. They will most likely crash Plasma "
                         "again; then the previous wallpaper comes back by itself and they are "
                         "blocked again."))

        def show_again():
            unblock_scenes(self.cfg, hidden)
            label.setText(_("Unblocked – back in their folders."))
            btn.hide()
        btn.clicked.connect(show_again)
        row.addWidget(label)
        row.addWidget(btn)
        row.addStretch(1)
        layout.addLayout(row)

    def update_visibility(self, *_args):
        cloud = self.source.currentData() == "rclone"
        for row in range(self.cloud_from, self.form.rowCount()):
            self.form.setRowVisible(row, cloud)
        QTimer.singleShot(0, self.fit_height)

    def fit_height(self):
        # grow with wrapped text so nothing gets cut off
        lay = self.layout()
        h = lay.heightForWidth(self.width()) if lay.hasHeightForWidth() else lay.sizeHint().height()
        self.setMinimumHeight(max(h, lay.minimumSize().height()))
        self.resize(self.width(), self.minimumHeight())

    def update_type(self, name):
        typ = self.remotes.get(name.strip(), "")
        self.remote_type.setText(PROVIDERS.get(typ, typ) if typ else
                                 (_("not configured") if name.strip() else ""))

    def pick_folder(self):
        d = QFileDialog.getExistingDirectory(self, _("Choose wallpaper folder"), self.folder.text())
        if d:
            self.folder.setText(d)

    def remote_spec(self) -> str:
        name = self.remote.currentText().strip().rstrip(":")
        return f"{name}:{self.rpath.text().strip().strip('/')}" if name else ""

    def test_remote(self):
        spec = self.remote_spec()
        if not shutil.which("rclone"):
            self.test_result.setText(_("rclone is not installed (sudo pacman -S rclone)."))
            return
        if not spec:
            self.test_result.setText(_("Please choose a remote first."))
            return
        self.test_btn.setEnabled(False)
        self.test_result.setText(_("Testing …"))
        self.test_proc = QProcess(self)
        self.test_proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.test_proc.finished.connect(self.on_test_done)
        self.test_proc.start("rclone", ["lsf", spec, "--recursive", "--files-only",
                                        "--contimeout", "15s"])

    def on_test_done(self, code, _status):
        out = bytes(self.test_proc.readAllStandardOutput()).decode(errors="replace")
        self.test_proc = None
        self.test_btn.setEnabled(True)
        if code == 0:
            n = sum(1 for l in out.splitlines() if Path(l).suffix.lower() in EXTS)
            self.test_result.setText(_("✓  Connected – {n} images found").format(n=n))
        else:
            self.test_result.setText("✗  " + describe_rclone_error(code, self.remote_spec(), out))
            self.fit_height()

    def save(self):
        folder = self.folder.text().strip()
        if not folder:
            QMessageBox.warning(self, _("Folder missing"), _("Please enter a local folder."))
            return
        src = self.source.currentData()
        if src == "rclone" and not self.remote_spec():
            QMessageBox.warning(self, _("Remote missing"), _("Please choose an rclone remote."))
            return
        self.cfg["language"] = self.lang.currentData()
        self.cfg["shortcut_view"] = self.view.currentData()
        self.cfg["wallpaper_engine"] = self.we.isChecked()
        self.cfg["wallpaper_dir"] = str(Path(folder).expanduser())
        self.cfg["source"] = src
        if src == "rclone":
            self.cfg["rclone_remote"] = self.remote_spec()
            self.cfg["sync_mode"] = self.mode.currentData()
        save_config(self.cfg)
        set_sync_timer(is_cloud(self.cfg) and split_remote(self.cfg["rclone_remote"])[0] in self.remotes)
        self.accept()
