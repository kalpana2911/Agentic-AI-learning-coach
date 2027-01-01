"""Configuration and settings for Model Context Protocol (MCP) layer."""
import os
import sys
from typing import Dict, Any, List, Optional, Literal
from pydantic import BaseModel, Field


APPROVED_MCP_TOOLS: Dict[str, List[str]] = {
    "learning_resources": [
        "search_learning_resources",
        "get_exercises",
        "get_project_ideas",
        "get_resource_details",
    ],
    "github_project_review": [
        "get_repository_metadata",
        "get_repository_structure",
        "get_file_content",
        "get_project_evidence",
    ],
}


class MCPServerConfig(BaseModel):
    """Configuration schema for a single MCP server connection."""
    name: str = Field(..., description="Unique name/identifier of the MCP server")
    transport: Literal["in_process", "stdio"] = Field(
        default="in_process",
        description="Transport type: 'in_process' for direct FastMCP dispatch or 'stdio' for subprocess JSON-RPC"
    )
    command: Optional[str] = Field(default=None, description="Executable for stdio transport (defaults to sys.executable)")
    args: List[str] = Field(default_factory=list, description="Command-line arguments for stdio transport")
    env: Dict[str, str] = Field(default_factory=dict, description="Environment variables passed to the server")
    timeout: float = Field(default=10.0, gt=0, description="Timeout in seconds for MCP tool calls")
    enabled: bool = Field(default=True, description="Whether this server is enabled")
    approved_tools: List[str] = Field(
        default_factory=list,
        description="List of explicitly approved and callable tool names for this server"
    )


class MCPSettings(BaseModel):
    """Global configuration settings for the MCP integration layer."""
    enabled: bool = Field(
        default_factory=lambda: os.getenv("MCP_ENABLED", "true").lower() in ("true", "1", "yes"),
        description="Master switch to enable or disable MCP layer"
    )
    fallback_to_local: bool = Field(
        default=True,
        description="Whether to fall back to internal verified catalog if MCP call fails"
    )
    log_tool_calls: bool = Field(
        default=True,
        description="Whether to log all tool calls, arguments, and latency"
    )
    default_timeout: float = Field(default=10.0, gt=0, description="Default timeout in seconds")
    servers: Dict[str, MCPServerConfig] = Field(default_factory=dict, description="Configured MCP servers")


def get_default_mcp_settings() -> MCPSettings:
    """
    Construct default MCP configuration with learning_resources and github_project_review servers registered.
    """
    learning_resources_cfg = MCPServerConfig(
        name="learning_resources",
        transport="in_process",
        command=sys.executable,
        args=["-m", "mcp_layer.servers.learning_resources.server"],
        timeout=10.0,
        enabled=True,
        approved_tools=list(APPROVED_MCP_TOOLS["learning_resources"]),
    )
    github_project_review_cfg = MCPServerConfig(
        name="github_project_review",
        transport="in_process",
        command=sys.executable,
        args=["-m", "mcp_layer.servers.github_project_review.server"],
        timeout=15.0,
        enabled=True,
        approved_tools=list(APPROVED_MCP_TOOLS["github_project_review"]),
    )
    return MCPSettings(
        enabled=os.getenv("MCP_ENABLED", "true").lower() in ("true", "1", "yes"),
        fallback_to_local=True,
        log_tool_calls=True,
        default_timeout=15.0,
        servers={
            "learning_resources": learning_resources_cfg,
            "github_project_review": github_project_review_cfg,
        },
    )
