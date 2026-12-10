"""Welcome dialog shown on first start: where do the wallpapers come from?"""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtWidgets import (QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
                             QMessageBox, QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from ..config import CONFIG_FILE, save_json, xdg_pictures
from ..i18n import LANGUAGES, _
from .instance import restart_app
from .widgets import Card


def language_combo(parent, cfg: dict, restart_on_change: bool = False) -> QComboBox:
    combo = QComboBox(parent)
    for code, name in LANGUAGES.items():
        combo.addItem("🌐  " + name, code)
    combo.setCurrentIndex(max(0, combo.findData(cfg.get("language", "en"))))
    if restart_on_change:
        def changed(_i):
            cfg["language"] = combo.currentData()
            save_json(CONFIG_FILE, cfg)
            restart_app()
        combo.currentIndexChanged.connect(changed)
    return combo


class WelcomeDialog(QDialog):
    """Asks on first start where the wallpapers should come from."""

    def __init__(self, parent, cfg: dict):
        super().__init__(parent)
        self.cfg = cfg
        self.setWindowTitle(_("Welcome"))
        self.setMinimumWidth(600)
        self.choice = "skip"
        self.pages = QStackedWidget()

        # page 1: choose a source
        p1 = QWidget()
        l1 = QVBoxLayout(p1)
        l1.setContentsMargins(0, 0, 0, 0)
        l1.setSpacing(12)
        head1 = QHBoxLayout()
        head1.addWidget(QLabel(_("Welcome to Wallpicker 👋"), objectName="catTitle"), 1)
        head1.addWidget(language_combo(self, cfg, restart_on_change=True))
        l1.addLayout(head1)
        sub = QLabel(_("Where should your wallpapers come from? You can change this "
                       "any time under ⚙ Settings."), objectName="catSub")
        sub.setWordWrap(True)
        l1.addWidget(sub)
        l1.addSpacing(8)
        b_local = Card("📁", _("From this computer"),
                       _("Use images from a folder on this PC"))
        b_local.clicked.connect(lambda: self.pages.setCurrentIndex(1))
        b_cloud = Card("☁", _("From a cloud storage"),
                       "Proton Drive, Google Drive, Nextcloud, SFTP, OneDrive, …")
        b_cloud.clicked.connect(lambda: self.finish("cloud"))
        l1.addWidget(b_local)
        l1.addWidget(b_cloud)
        l1.addStretch(1)
        r1 = QHBoxLayout()
        r1.addStretch(1)
        skip = QPushButton(_("Skip"), objectName="ghost")
        skip.clicked.connect(lambda: self.finish("skip"))
        r1.addWidget(skip)
        l1.addLayout(r1)

        # page 2: local folder
        p2 = QWidget()
        l2 = QVBoxLayout(p2)
        l2.setContentsMargins(0, 0, 0, 0)
        l2.setSpacing(12)
        l2.addWidget(QLabel(_("Folder on this computer"), objectName="catTitle"))
        info = QLabel(_("Enter the path to the folder that contains your wallpapers. "
                        "Subfolders become categories in the picker."), objectName="catSub")
        info.setWordWrap(True)
        l2.addWidget(info)
        l2.addSpacing(8)
        self.path = QLineEdit()
        self.path.setPlaceholderText(str(xdg_pictures() / "Wallpapers"))
        self.path.returnPressed.connect(self.accept_local)
        browse = QPushButton(_("Browse …"))
        browse.clicked.connect(self.browse)
        row = QHBoxLayout()
        row.addWidget(self.path, 1)
        row.addWidget(browse)
        l2.addLayout(row)
        self.error = QLabel("", objectName="muted")
        self.error.setStyleSheet("color: #f87171;")
        l2.addWidget(self.error)
        l2.addStretch(1)
        r2 = QHBoxLayout()
        back = QPushButton(_("Back"), objectName="ghost")
        back.clicked.connect(lambda: self.pages.setCurrentIndex(0))
        done = QPushButton(_("Done"), objectName="primary")
        done.clicked.connect(self.accept_local)
        r2.addWidget(back)
        r2.addStretch(1)
        r2.addWidget(done)
        l2.addLayout(r2)

        self.pages.addWidget(p1)
        self.pages.addWidget(p2)
        self.pages.currentChanged.connect(
            lambda i: self.path.setFocus() if i == 1 else None)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(30, 26, 30, 22)
        lay.addWidget(self.pages)
        self.resize(640, 400)

    def browse(self):
        d = QFileDialog.getExistingDirectory(self, _("Choose wallpaper folder"),
                                             self.path.text() or str(Path.home()))
        if d:
            self.path.setText(d)
            self.error.clear()

    def accept_local(self):
        text = self.path.text().strip()
        if not text:
            self.error.setText(_("Please enter a path or pick one with “Browse …”."))
            return
        folder = Path(text).expanduser()
        if not folder.is_absolute():
            self.error.setText(_("Please enter a full path, e.g. {path}").format(
                path=xdg_pictures() / "Wallpapers"))
            return
        if folder.exists() and not folder.is_dir():
            self.error.setText(_("That is a file, not a folder."))
            return
        if not folder.exists():
            r = QMessageBox.question(self, _("Create folder?"),
                                     _("The folder\n{path}\ndoes not exist yet. Create it now?")
                                     .format(path=folder))
            if r != QMessageBox.StandardButton.Yes:
                return
            try:
                folder.mkdir(parents=True)
            except OSError as e:
                self.error.setText(_("Could not create the folder: {error}").format(error=e.strerror))
                return
        self.cfg["source"] = "local"
        self.cfg["wallpaper_dir"] = str(folder)
        self.finish("local")

    def finish(self, choice):
        self.choice = choice
        self.accept()
