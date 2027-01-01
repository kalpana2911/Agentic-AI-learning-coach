"""Unit tests for Theme Management Utility."""
import pytest
from utils.theme import (
    THEME_DARK,
    THEME_LIGHT,
    AVAILABLE_THEMES,
    normalize_theme,
    get_theme_palette,
    get_theme_css,
)
from tools.voice_tools import generate_voice_avatar_html


def test_theme_constants():
    assert THEME_DARK == "dark"
    assert THEME_LIGHT == "light"
    assert "dark" in AVAILABLE_THEMES
    assert "light" in AVAILABLE_THEMES


def test_normalize_theme():
    assert normalize_theme("dark") == "dark"
    assert normalize_theme("DARK") == "dark"
    assert normalize_theme("🌙 Dark Mode") == "dark"
    assert normalize_theme("light") == "light"
    assert normalize_theme("LIGHT") == "light"
    assert normalize_theme("☀️ Light Mode") == "light"
    assert normalize_theme("") == "dark"
    assert normalize_theme(None) == "dark"


def test_get_theme_palette_keys():
    required_keys = [
        "bg_primary",
        "bg_secondary",
        "sidebar_bg",
        "card_bg",
        "card_border",
        "text_primary",
        "text_secondary",
        "text_muted",
        "accent",
        "accent_hover",
        "badge_bg",
        "card_shadow",
    ]
    for t in [THEME_DARK, THEME_LIGHT]:
        p = get_theme_palette(t)
        for k in required_keys:
            assert k in p, f"Missing key {k} in theme palette {t}"
            assert p[k].startswith("#") or p[k].startswith("rgba") or p[k].startswith("0 ")


def test_get_theme_css_content():
    for t in [THEME_DARK, THEME_LIGHT]:
        css = get_theme_css(t)
        assert "<style" in css
        assert "</style>" in css
        assert "--app-bg-primary" in css
        assert ".stApp" in css
        assert "[data-testid=\"stSidebar\"]" in css


def test_voice_avatar_theme_adaptation():
    dark_html = generate_voice_avatar_html(theme="dark")
    assert "ACTIVE VOICE" in dark_html
    assert "#1e293b" in dark_html or "#3b82f6" in dark_html

    light_html = generate_voice_avatar_html(theme="light")
    assert "ACTIVE VOICE" in light_html
    assert "#ffffff" in light_html or "#2563eb" in light_html
