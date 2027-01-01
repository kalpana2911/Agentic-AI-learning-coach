"""Centralized Registry for MCP Servers and Service Instances."""
from typing import Dict, Optional
from mcp_layer.config import MCPSettings, MCPServerConfig, get_default_mcp_settings
from mcp_layer.client import MCPService


class MCPRegistry:
    """
    Registry managing configured MCP servers and active MCPService instances.
    """

    def __init__(self, settings: Optional[MCPSettings] = None):
        self.settings = settings or get_default_mcp_settings()
        self._service: Optional[MCPService] = None

    def register_server(self, config: MCPServerConfig) -> None:
        """Register a new MCP server configuration."""
        self.settings.servers[config.name] = config
        # Reset cached service to pick up new server
        self._service = None

    def unregister_server(self, server_name: str) -> None:
        """Unregister an MCP server by name."""
        if server_name in self.settings.servers:
            del self.settings.servers[server_name]
            self._service = None

    def get_service(self) -> MCPService:
        """Get or initialize the shared MCPService instance."""
        if self._service is None:
            self._service = MCPService(self.settings)
        return self._service

    def reset(self) -> None:
        """Reset registry to default state."""
        self.settings = get_default_mcp_settings()
        self._service = None


# Global singleton registry
_GLOBAL_REGISTRY = MCPRegistry()


def get_mcp_service() -> MCPService:
    """Convenience function to get the global MCP service instance."""
    return _GLOBAL_REGISTRY.get_service()


def get_mcp_registry() -> MCPRegistry:
    """Convenience function to access the global MCP registry."""
    return _GLOBAL_REGISTRY
