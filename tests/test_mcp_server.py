"""Unit tests for Learning Resource MCP Server (FastMCP)."""
import unittest
import asyncio
from mcp_layer.servers.learning_resources.server import mcp_server, get_server_instance


class TestMCPLearningResourceServer(unittest.TestCase):
    """Test suite for the FastMCP Learning Resource Server."""

    def setUp(self):
        self.server = get_server_instance()

    def test_01_tool_discovery(self):
        """Verify all 4 required MCP tools are registered and discoverable."""
        tools = asyncio.run(self.server.list_tools())
        tool_names = [t.name for t in tools]
        self.assertIn("search_learning_resources", tool_names)
        self.assertIn("get_exercises", tool_names)
        self.assertIn("get_project_ideas", tool_names)
        self.assertIn("get_resource_details", tool_names)

    def test_02_search_learning_resources(self):
        """Verify search_learning_resources returns verified items with valid URLs."""
        res = asyncio.run(
            self.server.call_tool(
                "search_learning_resources",
                {"skill": "Python", "level": "Fresher", "max_results": 3},
            )
        )
        items = res[1]["result"]
        self.assertTrue(len(items) > 0)
        first = items[0]
        self.assertIn("Python", first["skill"])
        self.assertTrue(first["url"].startswith("http"))
        self.assertIn("resource_id", first)

    def test_03_get_exercises(self):
        """Verify get_exercises returns practice/tutorial resources."""
        res = asyncio.run(
            self.server.call_tool(
                "get_exercises",
                {"skill": "SQL", "difficulty": "Easy", "max_results": 2},
            )
        )
        items = res[1]["result"]
        self.assertTrue(len(items) > 0)
        self.assertTrue(items[0]["url"].startswith("http"))
        self.assertIn("learning_objectives", items[0])

    def test_04_get_project_ideas(self):
        """Verify get_project_ideas returns structured capstone/project specifications."""
        res = asyncio.run(
            self.server.call_tool(
                "get_project_ideas",
                {"skill": "Apache Spark", "max_results": 2},
            )
        )
        items = res[1]["result"]
        self.assertTrue(len(items) > 0)
        self.assertTrue(items[0]["url"].startswith("http"))

    def test_05_get_resource_details_found(self):
        """Verify get_resource_details retrieves full metadata for an existing resource ID."""
        res = asyncio.run(
            self.server.call_tool(
                "get_resource_details",
                {"resource_id": "python_001"},
            )
        )
        detail = res[1]["result"]
        self.assertTrue(detail.get("found"))
        self.assertEqual(detail["resource_id"], "python_001")
        self.assertEqual(detail["skill"], "Python")
        self.assertTrue(detail["url"].startswith("https://docs.python.org"))

    def test_06_get_resource_details_not_found(self):
        """Verify get_resource_details handles missing ID gracefully without crashing."""
        res = asyncio.run(
            self.server.call_tool(
                "get_resource_details",
                {"resource_id": "nonexistent_id_999"},
            )
        )
        detail = res[1]["result"]
        self.assertFalse(detail.get("found"))
        self.assertIn("error", detail)

    def test_07_empty_inputs_handled(self):
        """Verify empty skill inputs return empty list without errors."""
        res = asyncio.run(
            self.server.call_tool(
                "search_learning_resources",
                {"skill": ""},
            )
        )
        self.assertEqual(res[1]["result"], [])


if __name__ == "__main__":
    unittest.main()
