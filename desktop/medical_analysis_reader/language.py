"""Automatic Arabic/English selection from the operating-system language."""

from __future__ import annotations

import ctypes
import locale
import sys


def language_from_name(name: str | None) -> str:
    """Use Arabic only for Arabic locales; default every other locale to English."""
    language = (name or "").split("_", maxsplit=1)[0].split("-", maxsplit=1)[0]
    return "ar" if language.lower() == "ar" else "en"


def detect_language() -> str:
    """Read Windows' display language, with the system locale as a fallback."""
    if sys.platform == "win32":
        try:
            language_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            if language_id & 0x03FF == 0x01:
                return "ar"
            return "en"
        except (AttributeError, OSError):
            pass
    try:
        return language_from_name(locale.getlocale()[0])
    except (ValueError, TypeError):
        return "en"