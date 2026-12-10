"""Dark theme: colors, palette, stylesheet and a painting helper."""
from __future__ import annotations

from PyQt6.QtCore import QRectF
from PyQt6.QtGui import QColor, QPainterPath, QPalette
from PyQt6.QtWidgets import QApplication

from ..config import CACHE_DIR

BG = "#0d0e12"
SIDE = "#13151b"
SURF = "#1a1d25"
SURF2 = "#232733"
BORDER = "#2a2f3c"
TEXT = "#e8eaf0"
MUTED = "#8a90a2"
ACCENT = "#8b5cf6"
ACCENT_HI = "#a78bfa"


def apply_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    pal = QPalette()
    for role, col in [(QPalette.ColorRole.Window, BG), (QPalette.ColorRole.WindowText, TEXT),
                      (QPalette.ColorRole.Base, SURF), (QPalette.ColorRole.AlternateBase, SURF2),
                      (QPalette.ColorRole.Text, TEXT), (QPalette.ColorRole.Button, SURF2),
                      (QPalette.ColorRole.ButtonText, TEXT), (QPalette.ColorRole.Highlight, ACCENT),
                      (QPalette.ColorRole.HighlightedText, "#ffffff"),
                      (QPalette.ColorRole.ToolTipBase, SURF2), (QPalette.ColorRole.ToolTipText, TEXT),
                      (QPalette.ColorRole.PlaceholderText, MUTED), (QPalette.ColorRole.Link, ACCENT_HI)]:
        pal.setColor(role, QColor(col))
    app.setPalette(pal)
    app.setStyleSheet(stylesheet())


def stylesheet() -> str:
    arrow = CACHE_DIR.parent / "arrow.svg"
    arrow.parent.mkdir(parents=True, exist_ok=True)
    arrow.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 12 12">'
                     f'<path d="M2.5 4.5 6 8l3.5-3.5" fill="none" stroke="{MUTED}" '
                     'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    return (f"""
        QWidget {{ color: {TEXT}; font-size: 10pt; }}
        QMainWindow, #main {{ background: {BG}; }}
        #side {{ background: {SIDE}; border-right: 1px solid {BORDER}; }}
        #appTitle {{ font-size: 15pt; font-weight: 700; }}
        #appSub, #muted, #footer {{ color: {MUTED}; }}
        #catTitle {{ font-size: 19pt; font-weight: 700; }}
        #catSub {{ color: {MUTED}; font-size: 10pt; }}
        QListWidget {{ background: transparent; border: none; outline: none; }}
        QLineEdit {{
            background: {SURF}; border: 1px solid {BORDER}; border-radius: 10px;
            padding: 8px 12px; selection-background-color: {ACCENT};
        }}
        QLineEdit:focus {{ border-color: {ACCENT}; }}
        QComboBox {{
            background: {SURF}; border: 1px solid {BORDER}; border-radius: 10px;
            padding: 7px 12px; min-width: 130px;
        }}
        QComboBox:hover {{ border-color: #3a4152; }}
        QComboBox::drop-down {{ border: none; width: 26px; }}
        QComboBox::down-arrow {{ image: url("{arrow.as_posix()}"); width: 12px; height: 12px; }}
        QComboBox QAbstractItemView {{
            background: {SURF2}; border: 1px solid {BORDER}; border-radius: 8px;
            padding: 4px; selection-background-color: {ACCENT}; outline: none;
        }}
        QPushButton {{
            background: {SURF}; border: 1px solid {BORDER}; border-radius: 10px;
            padding: 8px 16px; font-weight: 600;
        }}
        QPushButton:hover {{ background: {SURF2}; border-color: #3a4152; }}
        QPushButton:pressed {{ background: {BORDER}; }}
        QPushButton:disabled {{ color: {MUTED}; }}
        QPushButton#primary {{ background: {ACCENT}; border-color: {ACCENT}; color: white; }}
        QPushButton#primary:hover {{ background: {ACCENT_HI}; border-color: {ACCENT_HI}; }}
        QPushButton#ghost {{ background: transparent; border: none; color: {MUTED};
                             text-align: left; padding: 6px 4px; font-weight: 500; }}
        QPushButton#ghost:hover {{ color: {TEXT}; }}
        QPushButton#card {{
            background: {SURF2}; border: 1px solid {BORDER}; border-radius: 14px;
            text-align: left;
        }}
        QPushButton#card:hover {{ border-color: {ACCENT}; background: #2a2440; }}
        QScrollBar:vertical {{ background: transparent; width: 10px; margin: 4px 2px; }}
        QScrollBar::handle:vertical {{ background: #343a49; border-radius: 3px; min-height: 40px; }}
        QScrollBar::handle:vertical:hover {{ background: #4a5266; }}
        QScrollBar::add-line, QScrollBar::sub-line,
        QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; background: none; }}
        QMenu {{ background: {SURF2}; border: 1px solid {BORDER}; border-radius: 10px; padding: 6px; }}
        QMenu::item {{ padding: 7px 18px; border-radius: 6px; }}
        QMenu::item:selected {{ background: {ACCENT}; color: white; }}
        QMenu::separator {{ height: 1px; background: {BORDER}; margin: 5px 8px; }}
        QToolTip {{ background: {SURF2}; color: {TEXT}; border: 1px solid {BORDER};
                    border-radius: 6px; padding: 6px; }}
        QMessageBox, QDialog {{ background: {SURF}; }}
        QFileDialog QWidget {{ font-size: 10pt; }}
    """)


def rounded(r: QRectF, radius: float) -> QPainterPath:
    path = QPainterPath()
    path.addRoundedRect(r, radius, radius)
    return path
