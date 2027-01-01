"""Model Context Protocol (MCP) integration package for Agentic Learning Coach."""
from mcp_layer.config import MCPSettings, MCPServerConfig, get_default_mcp_settings
from mcp_layer.client import (
    MCPClient,
    MCPService,
    MCPError,
    MCPConnectionError,
    MCPTimeoutError,
    MCPToolExecutionError,
    MCPToolCallLog,
)
from mcp_layer.registry import MCPRegistry, get_mcp_service, get_mcp_registry

__version__ = "1.0.0"

__all__ = [
    "MCPSettings",
    "MCPServerConfig",
    "get_default_mcp_settings",
    "MCPClient",
    "MCPService",
    "MCPError",
    "MCPConnectionError",
    "MCPTimeoutError",
    "MCPToolExecutionError",
    "MCPToolCallLog",
    "MCPRegistry",
    "get_mcp_service",
    "get_mcp_registry",
]
