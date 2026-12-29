"""
AgriSense - Internationalization (i18n) Service
Provides English/Hindi translation support using local JSON dictionaries.
NO external translation APIs or LLMs.
"""
import os
import json

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import config

_translations = {}
_translations_mtime = {}


def _load_translations(lang):
    filepath = os.path.join(config.TRANSLATIONS_DIR, f'{lang}.json')
    try:
        mtime = os.path.getmtime(filepath)
        if lang in _translations and _translations_mtime.get(lang) == mtime:
            return _translations[lang]
        with open(filepath, 'r', encoding='utf-8') as f:
            _translations[lang] = json.load(f)
            _translations_mtime[lang] = mtime
    except Exception:
        _translations[lang] = {}
    return _translations[lang]


def get_translations(lang='en'):
    """Get the full translation dictionary for a language."""
    if lang not in ('en', 'hi'):
        lang = 'en'
    return _load_translations(lang)


def translate(key, lang='en'):
    """
    Translate a dot-separated key (e.g., 'nav.dashboard').

    Args:
        key: dot-separated key string
        lang: 'en' or 'hi'

    Returns:
        translated string or the key itself if not found
    """
    data = get_translations(lang)
    parts = key.split('.')
    current = data
    for part in parts:
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return key  # Return key as fallback
    return current if isinstance(current, str) else key
