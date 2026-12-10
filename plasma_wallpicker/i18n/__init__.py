"""Translations. English is the source language, German is optional.

UI texts are wrapped in ``_()``. The lookup happens when ``_()`` is called,
so the language has to be set (``set_language``) before any widget is built.
"""
from __future__ import annotations

from .de import DE

LANGUAGES = {"en": "English", "de": "Deutsch"}
_TABLES = {"de": DE}
_lang = "en"


def set_language(code: str) -> None:
    global _lang
    _lang = code if code in LANGUAGES else "en"


def current_language() -> str:
    return _lang


def _(text: str) -> str:
    """Translates a UI text."""
    table = _TABLES.get(_lang)
    return table.get(text, text) if table else text
