"""Item data roles shared by the list widgets and their delegates."""
from PyQt6.QtCore import Qt

ROLE_PATH = Qt.ItemDataRole.UserRole
ROLE_PIX = Qt.ItemDataRole.UserRole + 1
ROLE_NAME = Qt.ItemDataRole.UserRole + 2
ROLE_FOLDER = Qt.ItemDataRole.UserRole + 3
ROLE_FAV = Qt.ItemDataRole.UserRole + 4
ROLE_CUR = Qt.ItemDataRole.UserRole + 5
ROLE_COUNT = Qt.ItemDataRole.UserRole + 6
ROLE_DEPTH = Qt.ItemDataRole.UserRole + 7
ROLE_HEADER = Qt.ItemDataRole.UserRole + 8
ROLE_GLYPH = Qt.ItemDataRole.UserRole + 9
ROLE_BADGE = Qt.ItemDataRole.UserRole + 10  # optional (text, color) badge, e.g. in the Workshop
ROLE_DROP = Qt.ItemDataRole.UserRole + 11   # sidebar entry under a drag (drop target)
