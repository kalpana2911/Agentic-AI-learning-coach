"""Utilities package initialization."""
from .helpers import (
    load_roles_data,
    load_learning_resources,
    get_role_by_name,
    get_project_root,
    get_env_or_secret,
)
from .llm import get_llm
from .version import APP_NAME, APP_VERSION, APP_DESCRIPTION
from .health import get_application_health

from .theme import (
    THEME_DARK,
    THEME_LIGHT,
    AVAILABLE_THEMES,
    get_theme_palette,
    get_theme_css,
    normalize_theme,
)

__all__ = [
    "load_roles_data",
    "load_learning_resources",
    "get_role_by_name",
    "get_project_root",
    "get_env_or_secret",
    "get_llm",
    "APP_NAME",
    "APP_VERSION",
    "APP_DESCRIPTION",
    "get_application_health",
    "THEME_DARK",
    "THEME_LIGHT",
    "AVAILABLE_THEMES",
    "get_theme_palette",
    "get_theme_css",
    "normalize_theme",
]
