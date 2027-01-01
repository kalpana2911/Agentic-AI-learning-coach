"""Helper utility functions for Agentic Learning Coach."""
import json
import os
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

load_dotenv()


def get_project_root() -> str:
    """Return the absolute path to the project root directory."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def get_env_or_secret(key: str, default: Optional[str] = None) -> Optional[str]:
    """
    Retrieve configuration value prioritizing Streamlit Secrets if available,
    falling back to os.environ and .env variables.

    Args:
        key: The configuration key name (e.g. 'OPENROUTER_API_KEY').
        default: Optional fallback value if key is not found or empty.

    Returns:
        Optional[str]: The resolved configuration value or default.
    """
    # 1. Try Streamlit Secrets (for Streamlit Community Cloud)
    try:
        import streamlit as st
        if hasattr(st, "secrets") and st.secrets is not None and key in st.secrets:
            val = str(st.secrets[key]).strip()
            if val:
                return val
    except Exception:
        pass

    # 2. Fall back to OS environment variable / .env
    env_val = os.getenv(key)
    if env_val is not None and env_val.strip() != "":
        return env_val.strip()

    return default


def load_roles_data(filepath: Optional[str] = None) -> Dict[str, Any]:
    """Load curated role requirements dictionary from JSON."""
    if filepath is None:
        filepath = os.path.join(get_project_root(), "data", "roles.json")
    if not os.path.exists(filepath):
        return {}
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
        if isinstance(data, dict):
            if "roles" in data and isinstance(data["roles"], list):
                return {r.get("role_name", ""): r for r in data["roles"]}
            return data
        return {}


def get_role_by_name(role_name: str, filepath: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Find a role requirement definition by its name (case-insensitive)."""
    roles = load_roles_data(filepath)
    target = role_name.strip().lower()
    for name, data in roles.items():
        if name.strip().lower() == target:
            return data
    return None


def load_learning_resources(filepath: Optional[str] = None) -> List[Dict[str, Any]]:
    """Load curated learning resources from JSON."""
    if filepath is None:
        filepath = os.path.join(get_project_root(), "data", "learning_resources.json")
    if not os.path.exists(filepath):
        return []
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
        return data.get("resources", [])


def get_resource_for_skill(skill_name: str, filepath: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Find a learning resource matching a skill."""
    resources = load_learning_resources(filepath)
    skill_clean = skill_name.strip().lower()
    for res in resources:
        res_skill = res.get("skill", "").strip().lower()
        if res_skill == skill_clean or res_skill in skill_clean or skill_clean in res_skill:
            item = dict(res)
            if "topics" not in item and "learning_objectives" in item:
                item["topics"] = item["learning_objectives"]
            return item
    return None

