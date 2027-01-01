"""Production deployment, Dockerization, health check, and security verification tests."""
import os
import re
import tempfile
import sqlite3
import pytest
from typing import Dict, Any

from utils.version import APP_NAME, APP_VERSION, APP_DESCRIPTION
from utils.health import get_application_health, REQUIRED_TABLES
from utils.helpers import get_project_root
from database.database import initialize_database, get_connection


class TestProductionVersionAndHealth:
    """Test suite for application versioning and deterministic health checks."""

    def test_version_constants_defined(self):
        """Verify centralized application version and metadata constants exist."""
        assert APP_VERSION == "1.0.0"
        assert "Agentic" in APP_NAME
        assert isinstance(APP_DESCRIPTION, str) and len(APP_DESCRIPTION) > 10

    def test_health_check_structure(self):
        """Verify health check returns expected schema and keys."""
        health = get_application_health()
        assert isinstance(health, dict)
        assert "status" in health
        assert health["status"] in ["healthy", "degraded"]
        assert health["version"] == APP_VERSION
        assert health["app_name"] == APP_NAME
        assert "database" in health
        assert "data_assets" in health
        assert "configuration" in health
        assert "issues" in health

    def test_health_check_data_assets(self):
        """Verify health check validates roles.json and learning_resources.json."""
        health = get_application_health()
        data_assets = health["data_assets"]
        assert data_assets["roles_data"] is True
        assert data_assets["roles_count"] >= 5
        assert data_assets["learning_resources"] is True
        assert data_assets["resources_count"] >= 10

    def test_health_check_database_connectivity(self):
        """Verify health check confirms database presence and required tables."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tf:
            temp_db = tf.name

        try:
            initialize_database(temp_db)
            health = get_application_health(db_path=temp_db)
            assert health["database"]["status"] == "connected"
            assert health["database"]["missing_tables"] == []
            for tbl in REQUIRED_TABLES:
                assert tbl in health["database"]["tables_present"]
        finally:
            if os.path.exists(temp_db):
                os.remove(temp_db)

    def test_health_check_detects_missing_tables(self):
        """Verify health check flags degraded status if required tables are missing."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tf:
            empty_db = tf.name

        try:
            # Create empty database without initializing schema
            conn = sqlite3.connect(empty_db)
            conn.close()

            health = get_application_health(db_path=empty_db)
            assert health["status"] == "degraded"
            assert health["database"]["status"] == "degraded"
            assert len(health["database"]["missing_tables"]) > 0
        finally:
            if os.path.exists(empty_db):
                os.remove(empty_db)

    def test_health_check_never_exposes_raw_api_keys(self, monkeypatch):
        """Verify health check masks/obscures API keys and never returns raw secret values."""
        fake_secret = "test-secret-key-never-expose-in-production-12345"
        monkeypatch.setenv("OPENROUTER_API_KEY", fake_secret)
        monkeypatch.setenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")

        health = get_application_health()
        health_str = str(health)

        # Health payload must never contain the raw secret key
        assert fake_secret not in health_str
        assert health["configuration"]["api_key_configured"] is True
        assert health["configuration"]["model_configured"] is True
        assert health["configuration"]["model_name"] == "openai/gpt-4o-mini"


class TestDockerAndDeploymentArtifacts:
    """Test suite verifying Dockerfile, .dockerignore, and docker-compose.yml configurations."""

    @pytest.fixture
    def project_root(self) -> str:
        return get_project_root()

    def test_dockerfile_exists_and_valid(self, project_root):
        """Verify Dockerfile contains essential production directives and security practices."""
        dockerfile_path = os.path.join(project_root, "Dockerfile")
        assert os.path.exists(dockerfile_path), "Dockerfile must exist at project root."

        with open(dockerfile_path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "FROM python:" in content
        assert "WORKDIR /app" in content
        assert "COPY requirements.txt" in content
        assert "pip install" in content
        assert "EXPOSE 8501" in content
        assert "HEALTHCHECK" in content
        assert "CMD" in content
        assert "streamlit" in content
        assert "run" in content

    def test_dockerignore_excludes_sensitive_files(self, project_root):
        """Verify .dockerignore explicitly excludes .env, databases, caches, and venv."""
        dockerignore_path = os.path.join(project_root, ".dockerignore")
        assert os.path.exists(dockerignore_path), ".dockerignore must exist at project root."

        with open(dockerignore_path, "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip() and not line.startswith("#")]

        assert ".env" in lines
        assert any("venv" in line for line in lines)
        assert any("__pycache__" in line for line in lines)
        assert any("database/*.db" in line or "*.db" in line for line in lines)
        assert any(".pytest_cache" in line for line in lines)

    def test_docker_compose_configuration(self, project_root):
        """Verify docker-compose.yml maps port 8501, mounts volume, and avoids hardcoded secrets."""
        compose_path = os.path.join(project_root, "docker-compose.yml")
        assert os.path.exists(compose_path), "docker-compose.yml must exist at project root."

        with open(compose_path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "8501:8501" in content
        assert "${OPENROUTER_API_KEY}" in content
        assert "./database:/app/database" in content
        # Ensure no raw hardcoded API key is inside docker-compose
        assert "sk-or-v1-" not in content

    def test_streamlit_config_toml_exists(self, project_root):
        """Verify .streamlit/config.toml exists and configures production settings."""
        config_path = os.path.join(project_root, ".streamlit", "config.toml")
        assert os.path.exists(config_path), ".streamlit/config.toml must exist."

        with open(config_path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "headless = true" in content
        assert "port = 8501" in content
        assert "address = \"0.0.0.0\"" in content


class TestSecurityAndDataIntegrity:
    """Test suite ensuring repository security, parameterized SQL, and secret hygiene."""

    @pytest.fixture
    def project_root(self) -> str:
        return get_project_root()

    def test_no_hardcoded_openrouter_api_keys_in_codebase(self, project_root):
        """Scan all source code files to verify zero hardcoded OpenRouter API keys (sk-or-v1-...)."""
        key_pattern = re.compile(r"sk-or-v1-[a-zA-Z0-9]{32,}")
        scanned_extensions = (".py", ".json", ".md", ".yml", ".yaml", ".toml", "Dockerfile")

        violations = []
        for root, dirs, files in os.walk(project_root):
            # Skip git and cache directories
            if any(p in root for p in [".git", "__pycache__", ".pytest_cache", "venv", ".venv"]):
                continue

            for file in files:
                if file.endswith(scanned_extensions) and file != ".env":
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                            content = f.read()
                            if key_pattern.search(content):
                                violations.append(file_path)
                    except Exception:
                        pass

        assert len(violations) == 0, f"Hardcoded API keys detected in files: {violations}"

    def test_database_initialization_idempotency(self):
        """Verify initialize_database can be executed repeatedly without errors or data loss."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tf:
            test_db = tf.name

        try:
            initialize_database(test_db)
            initialize_database(test_db)
            initialize_database(test_db)

            conn = get_connection(test_db)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = [r[0] for r in cursor.fetchall()]
            conn.close()

            for req in REQUIRED_TABLES:
                assert req in tables
        finally:
            if os.path.exists(test_db):
                os.remove(test_db)
