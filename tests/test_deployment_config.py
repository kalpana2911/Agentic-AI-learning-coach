"""Production deployment and cloud readiness verification tests."""
import os
import re
import tempfile
import sqlite3
import pytest
from typing import Dict, Any

from utils.version import APP_NAME, APP_VERSION
from utils.health import get_application_health
from utils.helpers import get_project_root, get_env_or_secret, load_roles_data, load_learning_resources
from database.database import initialize_database, get_connection, DEFAULT_DB_PATH
from tools.skill_tools import get_role_requirements
from agent.router import select_agent_action
from models.schemas import UserProfile


class TestCloudDeploymentReadiness:
    """Test suite ensuring repository compatibility with Streamlit Community Cloud."""

    def test_project_root_resolution_is_portable(self):
        """Verify get_project_root resolves correctly without assuming specific host paths."""
        root = get_project_root()
        assert os.path.isabs(root)
        assert os.path.exists(os.path.join(root, "app.py"))
        assert os.path.exists(os.path.join(root, "requirements.txt"))
        assert os.path.exists(os.path.join(root, "data", "roles.json"))

    def test_get_env_or_secret_fallback_order(self, monkeypatch):
        """Verify get_env_or_secret resolves from environment variables and falls back cleanly."""
        monkeypatch.delenv("TEST_DEPLOY_KEY", raising=False)
        assert get_env_or_secret("TEST_DEPLOY_KEY", "default_val") == "default_val"

        monkeypatch.setenv("TEST_DEPLOY_KEY", "env_val")
        assert get_env_or_secret("TEST_DEPLOY_KEY", "default_val") == "env_val"

    def test_database_directory_created_automatically(self):
        """Verify get_connection automatically creates database parent directory if missing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            nested_db = os.path.join(temp_dir, "nested", "subfolder", "test.db")
            assert not os.path.exists(os.path.dirname(nested_db))

            initialize_database(nested_db)
            assert os.path.exists(nested_db)
            assert os.path.exists(os.path.dirname(nested_db))

    def test_deterministic_offline_functionality_without_api_key(self, monkeypatch):
        """Verify core deterministic systems (role lookup, routing) function without OpenRouter API key."""
        monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
        monkeypatch.delenv("OPENROUTER_MODEL", raising=False)

        # 1. Role requirements
        reqs = get_role_requirements("Data Engineer")
        assert reqs is not None
        assert "Python" in reqs["core_skills"]

        # 2. Deterministic routing
        prof = UserProfile(
            name="Cloud Learner",
            current_skills=["Python"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )
        state: Dict[str, Any] = {
            "user_profile": prof,
            "role_requirements": reqs,
            "progress": [],
            "skill_validations": [],
            "current_topic": "SQL",
        }
        action = select_agent_action(state)
        assert action is not None
        assert action.action_type in ["learn", "revise", "practice", "advance", "complete"]

    def test_requirements_contains_all_core_frameworks(self):
        """Verify requirements.txt contains all critical runtime frameworks."""
        req_path = os.path.join(get_project_root(), "requirements.txt")
        with open(req_path, "r", encoding="utf-8") as f:
            reqs = f.read().lower()

        assert "streamlit" in reqs
        assert "langgraph" in reqs
        assert "langchain" in reqs
        assert "pydantic" in reqs
        assert "python-dotenv" in reqs

    def test_zero_hardcoded_credentials_in_deployment_configs(self):
        """Verify all config, docker, and toml files are free of secrets."""
        key_regex = re.compile(r"sk-or-v1-[a-zA-Z0-9]{32,}")
        configs_to_check = [
            "Dockerfile",
            "docker-compose.yml",
            ".dockerignore",
            ".env.example",
            ".streamlit/config.toml",
        ]
        root = get_project_root()
        for cfg in configs_to_check:
            path = os.path.join(root, cfg)
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                    assert not key_regex.search(content), f"Secret found in {cfg}"
