"""Deterministic application health and configuration status utility."""
import os
import json
import sqlite3
from typing import Optional, Dict, Any, List

from utils.version import APP_VERSION, APP_NAME
from utils.helpers import get_project_root, load_roles_data, load_learning_resources


REQUIRED_TABLES = [
    "users",
    "user_skills",
    "learning_plans",
    "quiz_attempts",
    "assessment_results",
    "progress",
    "adaptive_decisions",
    "readiness_results",
    "resource_recommendations",
    "agent_actions",
    "autonomous_runs",
    "agent_evaluations",
]


def get_application_health(db_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Perform a lightweight, deterministic health check on the application state,
    database availability, curated data assets, and environment configuration.

    NOTE: Does NOT make external API calls (e.g. to OpenRouter).
    NOTE: Never exposes API keys or raw secrets in output.

    Args:
        db_path: Optional override for SQLite database path.

    Returns:
        Dict[str, Any]: Comprehensive health summary dictionary.
    """
    health_status = "healthy"
    issues: List[str] = []

    from database.database import get_connection, DEFAULT_DB_PATH

    # 1. Database Health Check
    db_health: Dict[str, Any] = {
        "status": "connected",
        "path": db_path if db_path is not None else DEFAULT_DB_PATH,
        "tables_present": [],
        "missing_tables": [],
    }

    try:
        conn = get_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        existing_tables = {row[0] for row in cursor.fetchall()}
        conn.close()

        db_health["tables_present"] = sorted(list(existing_tables))
        missing = [t for t in REQUIRED_TABLES if t not in existing_tables]
        db_health["missing_tables"] = missing

        if missing:
            db_health["status"] = "degraded"
            issues.append(f"Database missing {len(missing)} required tables: {', '.join(missing)}")
            health_status = "degraded"

    except Exception as db_err:
        db_health["status"] = "error"
        db_health["error"] = str(db_err)
        issues.append(f"Database connection error: {str(db_err)}")
        health_status = "degraded"

    # 2. Curated Data Assets Check
    data_health: Dict[str, Any] = {
        "roles_data": False,
        "roles_count": 0,
        "learning_resources": False,
        "resources_count": 0,
    }

    try:
        roles = load_roles_data()
        data_health["roles_data"] = True
        data_health["roles_count"] = len(roles)
    except Exception as e:
        issues.append(f"Roles data load failed: {str(e)}")
        health_status = "degraded"

    try:
        resources = load_learning_resources()
        data_health["learning_resources"] = True
        data_health["resources_count"] = len(resources)
    except Exception as e:
        issues.append(f"Learning resources data load failed: {str(e)}")
        health_status = "degraded"

    # 3. Environment & LLM Configuration Check (Zero secret leakage)
    from utils.helpers import get_env_or_secret

    api_key = get_env_or_secret("OPENROUTER_API_KEY", "")
    is_api_key_set = bool(
        api_key
        and api_key.strip() != ""
        and api_key.strip() != "your_openrouter_api_key"
    )

    model_name = get_env_or_secret("OPENROUTER_MODEL", "")
    is_model_set = bool(
        model_name
        and model_name.strip() != ""
        and model_name.strip() != "your_model_name"
    )

    config_health: Dict[str, Any] = {
        "api_key_configured": is_api_key_set,
        "model_configured": is_model_set,
        "model_name": model_name.strip() if is_model_set else "unconfigured",
    }

    if not is_api_key_set:
        issues.append("OPENROUTER_API_KEY is not configured or using default placeholder.")
    if not is_model_set:
        issues.append("OPENROUTER_MODEL is not configured or using default placeholder.")

    # 4. Final Output Payload
    return {
        "status": health_status,
        "app_name": APP_NAME,
        "version": APP_VERSION,
        "database": db_health,
        "data_assets": data_health,
        "configuration": config_health,
        "issues": issues,
    }
