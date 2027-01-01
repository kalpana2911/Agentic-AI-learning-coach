"""Comprehensive tests for MCP Observability, Allowlisting, History, and Telemetry."""
import asyncio
import os
import unittest
from datetime import datetime

from mcp_layer.config import (
    MCPServerConfig,
    MCPSettings,
    APPROVED_MCP_TOOLS,
    get_default_mcp_settings,
)
from mcp_layer.client import (
    MCPClient,
    MCPService,
    MCPToolCallLog,
    MCPToolExecutionError,
    sanitize_arguments,
)
from database.database import (
    save_mcp_tool_log,
    get_mcp_tool_logs,
    get_latest_mcp_log,
    initialize_database,
)
from models.schemas import UserProfile
from tools.resource_tools import recommend_learning_resources


class TestMCPObservabilityAndSecurity(unittest.TestCase):
    """Test suite verifying MCP tool call logging, allowlisting, and telemetry."""

    @classmethod
    def setUpClass(cls):
        initialize_database()

    def setUp(self):
        self.settings = get_default_mcp_settings()
        self.service = MCPService(self.settings)
        self.client = self.service.get_client("learning_resources")

    def test_1_approved_tool_registry(self):
        """Verify expected tools are present in approved tool registry."""
        expected = [
            "search_learning_resources",
            "get_exercises",
            "get_project_ideas",
            "get_resource_details",
        ]
        self.assertEqual(APPROVED_MCP_TOOLS["learning_resources"], expected)
        self.assertEqual(self.client.config.approved_tools, expected)

    def test_2_tool_discovery_filters_unapproved(self):
        """Verify tool discovery filters out unapproved tools."""
        tools = asyncio.run(self.client.list_tools())
        tool_names = [t["name"] for t in tools]
        self.assertIn("search_learning_resources", tool_names)
        self.assertIn("get_exercises", tool_names)
        self.assertIn("get_project_ideas", tool_names)
        self.assertIn("get_resource_details", tool_names)
        self.assertEqual(len(tool_names), 4)

    def test_3_unknown_tool_rejection(self):
        """Verify unauthorized/unknown tool execution is rejected."""
        with self.assertRaises(MCPToolExecutionError) as ctx:
            asyncio.run(self.client.call_tool("unauthorized_system_command", {"arg": "val"}))
        self.assertIn("not in the approved tool registry", str(ctx.exception))

        # Verify rejection is logged as a failed call
        latest = self.client.call_history[-1]
        self.assertEqual(latest.tool_name, "unauthorized_system_command")
        self.assertFalse(latest.success)
        self.assertEqual(latest.status, "Failed")

    def test_4_successful_tool_call_logging_and_latency(self):
        """Verify successful tool invocation records latency, skill, and Success status."""
        result = asyncio.run(
            self.client.call_tool(
                "get_exercises",
                {"skill": "ETL", "difficulty": "Easy", "max_results": 2},
            )
        )
        self.assertIsInstance(result, list)
        self.assertTrue(len(result) > 0)

        # Check in-memory history log
        latest = self.client.call_history[-1]
        self.assertEqual(latest.server_name, "learning_resources")
        self.assertEqual(latest.tool_name, "get_exercises")
        self.assertEqual(latest.skill, "ETL")
        self.assertEqual(latest.difficulty, "Easy")
        self.assertTrue(latest.success)
        self.assertEqual(latest.status, "Success")
        self.assertFalse(latest.fallback_used)
        self.assertGreaterEqual(latest.latency_ms, 0.0)
        self.assertIsNone(latest.error)

    def test_5_input_sanitization(self):
        """Verify sensitive credentials, keys, and tokens are redacted from tool arguments."""
        sensitive_args = {
            "skill": "SQL",
            "api_key": "secret-12345",
            "auth_token": "token-abcde",
            "password": "supersecretpassword",
            "db_credential": "user:pass",
            "nested": {
                "secret_key": "nested-secret",
                "normal_field": "visible",
            },
        }
        sanitized = sanitize_arguments(sensitive_args)
        self.assertEqual(sanitized["skill"], "SQL")
        self.assertEqual(sanitized["api_key"], "[REDACTED]")
        self.assertEqual(sanitized["auth_token"], "[REDACTED]")
        self.assertEqual(sanitized["password"], "[REDACTED]")
        self.assertEqual(sanitized["db_credential"], "[REDACTED]")
        self.assertEqual(sanitized["nested"]["secret_key"], "[REDACTED]")
        self.assertEqual(sanitized["nested"]["normal_field"], "visible")

    def test_6_sqlite_execution_history_persistence(self):
        """Verify MCP execution records are saved to SQLite and retrievable."""
        log_entry = MCPToolCallLog(
            server_name="learning_resources",
            tool_name="get_project_ideas",
            skill="Apache Spark",
            difficulty="Medium",
            sanitized_input={"skill": "Apache Spark"},
            arguments={"skill": "Apache Spark"},
            latency_ms=134.5,
            status="Success",
            result_source="Learning Resource MCP",
            fallback_used=False,
        )
        row_id = save_mcp_tool_log(log_entry)
        self.assertIsInstance(row_id, int)

        # Retrieve latest log
        latest_db_log = get_latest_mcp_log(server_name="learning_resources")
        self.assertIsNotNone(latest_db_log)
        self.assertEqual(latest_db_log["tool_name"], "get_project_ideas")
        self.assertEqual(latest_db_log["skill"], "Apache Spark")
        self.assertEqual(latest_db_log["status"], "Success")
        self.assertAlmostEqual(latest_db_log["latency_ms"], 134.5, places=1)

        # Retrieve log list
        logs = get_mcp_tool_logs(limit=5)
        self.assertTrue(len(logs) >= 1)

    def test_7_fallback_logging_when_mcp_disabled(self):
        """Verify fallback is logged when MCP layer is disabled."""
        disabled_settings = get_default_mcp_settings()
        disabled_settings.enabled = False
        disabled_service = MCPService(disabled_settings)

        def mock_fallback(skill, difficulty=None, max_results=2):
            return [{"title": "Fallback SQL Exercise", "skill": skill}]

        result, is_fallback = disabled_service.call_tool_sync(
            server_name="learning_resources",
            tool_name="get_exercises",
            arguments={"skill": "SQL", "difficulty": "Easy", "max_results": 2},
            fallback_fn=mock_fallback,
        )
        self.assertTrue(is_fallback)
        self.assertEqual(disabled_service.last_call_source, "Local Catalog")
        self.assertTrue(disabled_service.last_call_fallback)
        self.assertEqual(result[0]["title"], "Fallback SQL Exercise")

    def test_8_streamlit_mcp_status_summary(self):
        """Verify get_status_summary helper returns structured UI metadata."""
        # Execute a call first to establish last tool
        self.service.get_exercises(skill="ETL", difficulty="Easy", max_results=1)

        summary = self.service.get_status_summary()
        self.assertIn("mcp_layer", summary)
        self.assertIn("server", summary)
        self.assertIn("available_tools", summary)
        self.assertIn("last_tool", summary)
        self.assertIn("last_skill", summary)
        self.assertIn("status", summary)
        self.assertIn("fallback", summary)
        self.assertIn("latency_ms", summary)

        self.assertEqual(summary["server"], "Learning Resource MCP")
        self.assertEqual(summary["available_tools"], 4)
        self.assertEqual(summary["last_tool"], "get_exercises")
        self.assertEqual(summary["last_skill"], "ETL")
        self.assertEqual(summary["status"], "Success")
        self.assertEqual(summary["fallback"], "No")

    def test_9_resource_source_tracking(self):
        """Verify ResourceRecommendation tracks source as MCP or Local Catalog."""
        profile = UserProfile(
            name="Test Learner",
            experience="Fresher",
            target_role="Data Engineer",
            current_skills=["Python"],
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )

        # 1. With active MCP
        rec_mcp = recommend_learning_resources(
            topic="ETL",
            user_profile=profile,
        )
        self.assertEqual(rec_mcp.source, "Learning Resource MCP")

        # 2. With disabled MCP
        os.environ["MCP_ENABLED"] = "false"
        try:
            from mcp_layer.registry import get_mcp_registry
            get_mcp_registry().reset()

            rec_fallback = recommend_learning_resources(
                topic="ETL",
                user_profile=profile,
            )
            self.assertEqual(rec_fallback.source, "Local Catalog")
        finally:
            os.environ["MCP_ENABLED"] = "true"
            from mcp_layer.registry import get_mcp_registry
            get_mcp_registry().reset()


if __name__ == "__main__":
    unittest.main()
