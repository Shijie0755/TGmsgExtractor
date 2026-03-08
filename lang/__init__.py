# -*- coding: utf-8 -*-
"""Load UI strings from lang/zh.json and lang/en.json."""
import os
import json

_LANG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)))


def _load_lang(code: str) -> dict:
    path = os.path.join(_LANG_DIR, f"{code}.json")
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def get_texts():
    """Return dict: {"zh": {...}, "en": {...}}."""
    return {
        "zh": _load_lang("zh"),
        "en": _load_lang("en"),
    }


TEXTS = get_texts()
