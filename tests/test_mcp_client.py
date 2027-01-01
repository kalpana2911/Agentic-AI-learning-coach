"""Unit tests for MCP Client and Service layer."""
import unittest
import asyncio
from mcp_layer.config import MCPServerConfig, MCPSettings
from mcp_layer.client import (
    MCPClient,
    MCPService,
    MCPTimeoutError,
    MCPConnectionError,
)
from mcp_layer.registry import get_mcp_service, get_mcp_registry


class TestMCPClientAndService(unittest.TestCase):
    """Test suite for MCPClient and MCPService abstractions."""

    def setUp(self):
        self.server_cfg = MCPServerConfig(
            name="learning_resources",
            transport="in_process",
            timeout=5.0,
            enabled=True,
        )
        self.client = MCPClient(self.server_cfg)
        self.service = get_mcp_service()

    def test_01_client_tool_discovery(self):
        """Verify MCPClient discovers tools from the server."""
        tools = asyncio.run(self.client.list_tools())
        self.assertTrue(len(tools) >= 4)
        names = [t["name"] for t in tools]
        self.assertIn("search_learning_resources", names)

    def test_02_client_call_tool_and_logging(self):
        """Verify MCPClient invokes tool and logs execution telemetry."""
        result = asyncio.run(
            self.client.call_tool(
                "search_learning_resources",
                {"skill": "SQL", "max_results": 2},
            )
        )
        self.assertTrue(len(result) > 0)
        self.assertTrue(len(self.client.call_history) > 0)
        last_log = self.client.call_history[-1]
        self.assertEqual(last_log.tool_name, "search_learning_resources")
        self.assertTrue(last_log.success)
        self.assertTrue(last_log.latency_ms > 0)

    def test_03_client_timeout_handling(self):
        """Verify MCPClient enforces call timeouts properly."""
        server = self.client._get_in_process_server()
        original_call = server.call_tool

        async def slow_call(*args, **kwargs):
            await asyncio.sleep(0.05)
            return await original_call(*args, **kwargs)

        server.call_tool = slow_call
        try:
            with self.assertRaises(MCPTimeoutError):
                asyncio.run(
                    self.client.call_tool(
                        "search_learning_resources",
                        {"skill": "Python"},
                        timeout=0.005,
                    )
                )
        finally:
            server.call_tool = original_call

    def test_04_client_disabled_error(self):
        """Verify disabled client raises MCPConnectionError."""
        disabled_cfg = MCPServerConfig(
            name="disabled_server",
            transport="in_process",
            enabled=False,
        )
        disabled_client = MCPClient(disabled_cfg)
        with self.assertRaises(MCPConnectionError):
            asyncio.run(disabled_client.call_tool("any_tool", {}))

    def test_05_service_fallback_on_error(self):
        """Verify MCPService automatically falls back to local function when MCP call fails."""
        settings = MCPSettings(
            enabled=False,  # MCP disabled, forcing fallback
            fallback_to_local=True,
        )
        service = MCPService(settings)

        def mock_local_fallback(skill, max_results=5):
            return [{"mock": True, "skill": skill}]

        result, is_fallback = service.call_tool_sync(
            server_name="learning_resources",
            tool_name="search_learning_resources",
            arguments={"skill": "ETL", "max_results": 2},
            fallback_fn=mock_local_fallback,
        )
        self.assertTrue(is_fallback)
        self.assertEqual(result[0]["mock"], True)
        self.assertEqual(result[0]["skill"], "ETL")

    def test_06_service_health_check(self):
        """Verify MCPService.is_healthy returns True for configured server."""
        self.assertTrue(self.service.is_healthy("learning_resources"))
        self.assertFalse(self.service.is_healthy("nonexistent_server_123"))

    def test_07_service_facades(self):
        """Verify typed facade methods on MCPService work seamlessly."""
        res = self.service.search_learning_resources("Python", level="Fresher", max_results=2)
        self.assertTrue(len(res) > 0)
        self.assertIn("Python", res[0]["skill"])

        ex = self.service.get_exercises("SQL", difficulty="Easy", max_results=2)
        self.assertTrue(len(ex) > 0)

        proj = self.service.get_project_ideas("Apache Spark", max_results=2)
        self.assertTrue(len(proj) > 0)

        det = self.service.get_resource_details("python_001")
        self.assertTrue(det.get("found"))


if __name__ == "__main__":
    unittest.main()
