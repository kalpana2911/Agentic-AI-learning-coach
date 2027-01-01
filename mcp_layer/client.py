"""Reusable Model Context Protocol (MCP) Client and Service abstraction."""
import asyncio
import logging
import time
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
from pydantic import BaseModel, Field

from mcp_layer.config import MCPServerConfig, MCPSettings, get_default_mcp_settings
from tools.resource_tools import (
    get_learning_resources as local_get_learning_resources,
    load_all_learning_resources as local_load_all_resources,
)

logger = logging.getLogger("mcp_layer")
if not logger.handlers:
    logging.basicConfig(level=logging.INFO)


# ============================================================================
# Exceptions
# ============================================================================
class MCPError(Exception):
    """Base exception for MCP errors."""
    pass


class MCPConnectionError(MCPError):
    """Raised when connection to an MCP server fails."""
    pass


class MCPTimeoutError(MCPError):
    """Raised when an MCP tool call times out."""
    pass


class MCPToolExecutionError(MCPError):
    """Raised when tool execution returns an error."""
    pass


SENSITIVE_KEY_PATTERNS = {"key", "token", "secret", "auth", "password", "credential", "api_key"}


def sanitize_arguments(arguments: Any) -> Any:
    """
    Recursively redact sensitive keys from tool arguments dictionary or list.
    Ensures passwords, tokens, API keys, and credentials are never logged.
    """
    if isinstance(arguments, dict):
        sanitized = {}
        for k, v in arguments.items():
            k_lower = str(k).lower()
            if any(pattern in k_lower for pattern in SENSITIVE_KEY_PATTERNS):
                sanitized[k] = "[REDACTED]"
            else:
                sanitized[k] = sanitize_arguments(v)
        return sanitized
    elif isinstance(arguments, list):
        return [sanitize_arguments(item) for item in arguments]
    return arguments


# ============================================================================
# Audit and Logging Models
# ============================================================================
class MCPToolCallLog(BaseModel):
    """Structured audit log record for an individual MCP tool execution."""
    id: Optional[int] = None
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    server_name: str
    tool_name: str
    skill: str = "N/A"
    difficulty: str = "N/A"
    sanitized_input: Dict[str, Any] = Field(default_factory=dict)
    arguments: Dict[str, Any] = Field(default_factory=dict)
    status: str = "Success"
    success: bool = True
    latency_ms: float
    result_source: str = "Learning Resource MCP"
    fallback_used: bool = False
    error: Optional[str] = None


# ============================================================================
# MCP Client
# ============================================================================
class MCPClient:
    """
    Standardized client connecting to an MCP server, discovering tools,
    enforcing approved tool allowlists, handling timeouts, and logging calls.
    """

    def __init__(self, config: MCPServerConfig):
        self.config = config
        self.call_history: List[MCPToolCallLog] = []
        self._server_instance = None
        self._tools_cache: Optional[Dict[str, Any]] = None

    def _get_in_process_server(self):
        """Retrieve FastMCP server instance for direct dispatch."""
        if self._server_instance is None:
            if self.config.name == "learning_resources":
                from mcp_layer.servers.learning_resources.server import get_server_instance
                self._server_instance = get_server_instance()
            elif self.config.name == "github_project_review":
                from mcp_layer.servers.github_project_review.server import get_server_instance
                self._server_instance = get_server_instance()
            else:
                raise MCPConnectionError(f"Unknown server '{self.config.name}'.")
        return self._server_instance

    async def list_tools(self) -> List[Dict[str, Any]]:
        """
        Discover tools exposed by the MCP server and filter against the approved tool registry.

        Returns:
            List of authorized tool schema dictionaries.
        """
        if not self.config.enabled:
            return []

        try:
            if self.config.transport == "in_process":
                server = self._get_in_process_server()
                tools = await server.list_tools()
                raw_tools = [
                    {
                        "name": t.name,
                        "description": t.description,
                        "inputSchema": getattr(t, "inputSchema", {}),
                    }
                    for t in tools
                ]

                # Enforce Approved Tool Allowlist
                approved = set(self.config.approved_tools or [])
                authorized_tools = []
                for t in raw_tools:
                    if not approved or t["name"] in approved:
                        authorized_tools.append(t)
                    else:
                        logger.warning(
                            f"Unapproved tool '{t['name']}' discovered on MCP server '{self.config.name}'. Rejecting tool authorization."
                        )

                self._tools_cache = {t["name"]: t for t in authorized_tools}
                return authorized_tools
            else:
                # stdio transport placeholder
                return []
        except Exception as e:
            logger.error(f"Failed to list tools from MCP server '{self.config.name}': {e}")
            raise MCPConnectionError(f"Could not connect to MCP server '{self.config.name}': {e}") from e

    async def call_tool(
        self,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None,
        timeout: Optional[float] = None,
    ) -> Any:
        """
        Execute an MCP tool with tool allowlisting, timeout enforcement, and structured call logging.

        Args:
            tool_name: Name of the registered MCP tool.
            arguments: Dictionary of arguments matching the tool's schema.
            timeout: Optional per-call timeout override (seconds).

        Returns:
            Structured output from the MCP tool.
        """
        args = arguments or {}
        call_timeout = timeout or self.config.timeout
        start_time = time.perf_counter()

        if not self.config.enabled:
            raise MCPConnectionError(f"MCP server '{self.config.name}' is disabled in configuration.")

        # Tool Allowlisting: Reject unknown/unapproved tools
        if self.config.approved_tools and tool_name not in self.config.approved_tools:
            latency = (time.perf_counter() - start_time) * 1000
            err_msg = (
                f"Unauthorized tool call: '{tool_name}' is not in the approved tool registry "
                f"for server '{self.config.name}'."
            )
            self._log_call(tool_name, args, latency, success=False, error=err_msg)
            raise MCPToolExecutionError(err_msg)

        try:
            if self.config.transport == "in_process":
                server = self._get_in_process_server()

                # Direct in-process dispatch avoids FastMCP session wait deadlocks
                tool = getattr(server, "_tool_manager", None) and server._tool_manager.get_tool(tool_name)
                if tool is not None:
                    if getattr(tool, "is_async", False):
                        output = await tool.fn(**args)
                    else:
                        output = tool.fn(**args)
                else:
                    # Execute with strict timeout if tool not found in tool_manager
                    try:
                        result = await asyncio.wait_for(
                            server.call_tool(tool_name, args),
                            timeout=call_timeout,
                        )
                    except asyncio.TimeoutError as te:
                        latency = (time.perf_counter() - start_time) * 1000
                        self._log_call(tool_name, args, latency, success=False, error=f"Timeout after {call_timeout}s")
                        raise MCPTimeoutError(f"Tool '{tool_name}' timed out after {call_timeout}s") from te

                    if isinstance(result, tuple) and len(result) == 2:
                        _, dict_result = result
                        output = dict_result.get("result") if isinstance(dict_result, dict) and "result" in dict_result else dict_result
                    else:
                        output = result

                latency = (time.perf_counter() - start_time) * 1000
                self._log_call(tool_name, args, latency, success=True)
                return output

            else:
                raise NotImplementedError(f"Transport '{self.config.transport}' not implemented.")

        except (MCPTimeoutError, MCPConnectionError, MCPToolExecutionError):
            raise
        except Exception as e:
            latency = (time.perf_counter() - start_time) * 1000
            self._log_call(tool_name, args, latency, success=False, error=str(e))
            raise MCPToolExecutionError(f"Error executing MCP tool '{tool_name}': {e}") from e

    def _log_call(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        latency_ms: float,
        success: bool,
        error: Optional[str] = None,
        fallback_used: bool = False,
    ):
        """Append to in-memory call history, structured logger, and SQLite persistence."""
        sanitized = sanitize_arguments(arguments or {})
        skill = str(
            sanitized.get("skill")
            or sanitized.get("topic")
            or sanitized.get("target_skill")
            or sanitized.get("resource_id")
            or "N/A"
        )
        difficulty = str(
            sanitized.get("difficulty")
            or sanitized.get("level")
            or "N/A"
        )
        status_str = "Success" if success else "Failed"
        if fallback_used:
            result_source = "Local Fallback"
        elif "github" in self.config.name.lower():
            result_source = "GitHub Project Review MCP"
        else:
            result_source = "Learning Resource MCP"

        entry = MCPToolCallLog(
            server_name="GitHub Project Review MCP" if "github" in self.config.name.lower() else self.config.name,
            tool_name=tool_name,
            skill=skill,
            difficulty=difficulty,
            sanitized_input=sanitized,
            arguments=sanitized,
            latency_ms=round(latency_ms, 2),
            status=status_str,
            result_source=result_source,
            success=success,
            fallback_used=fallback_used,
            error=error,
        )
        self.call_history.append(entry)

        # Structured Observability Output
        log_block = (
            f"\n--- MCP TOOL CALL ---\n"
            f"Server:     {entry.server_name}\n"
            f"Tool:       {entry.tool_name}\n"
            f"Skill:      {entry.skill}\n"
            f"Difficulty: {entry.difficulty}\n"
            f"Status:     {entry.status}\n"
            f"Latency:    {entry.latency_ms:.1f} ms\n"
            f"Fallback:   {entry.fallback_used}\n"
            + (f"Error:      {error}\n" if error else "")
            + f"---------------------"
        )
        if error:
            logger.warning(log_block)
        else:
            logger.info(log_block)

        # Persistent SQLite storage
        try:
            from database.database import save_mcp_tool_log
            save_mcp_tool_log(entry)
        except Exception as db_err:
            logger.debug(f"Could not persist MCP log to database: {db_err}")


# ============================================================================
# High-Level MCP Service (With Resilient Fallback & Observability)
# ============================================================================
class MCPService:
    """
    High-level facade providing safe, resilient access to MCP tools
    with automatic fallback to local resource recommendation logic and telemetry.
    """

    def __init__(self, settings: Optional[MCPSettings] = None):
        self.settings = settings or get_default_mcp_settings()
        self.clients: Dict[str, MCPClient] = {}
        self._last_call_fallback: bool = False
        self._last_call_source: str = "Learning Resource MCP"
        for name, cfg in self.settings.servers.items():
            self.clients[name] = MCPClient(cfg)

    def is_enabled(self) -> bool:
        """Check if MCP layer is globally enabled."""
        return self.settings.enabled

    @property
    def last_call_fallback(self) -> bool:
        """Indicates whether fallback was used in the most recent tool execution."""
        return self._last_call_fallback

    @property
    def last_call_source(self) -> str:
        """Returns 'Learning Resource MCP' or 'Local Catalog' for the most recent execution."""
        return self._last_call_source

    def get_client(self, server_name: str = "learning_resources") -> Optional[MCPClient]:
        """Get the client instance for a server."""
        return self.clients.get(server_name)

    def is_healthy(self, server_name: str = "learning_resources") -> bool:
        """Check if server is reachable and responsive."""
        if not self.is_enabled():
            return False
        client = self.get_client(server_name)
        if not client:
            return False
        try:
            tools = asyncio.run(client.list_tools())
            return len(tools) > 0
        except Exception:
            return False

    def get_status_summary(self, server_name: str = "learning_resources") -> Dict[str, Any]:
        """
        Generate user-friendly structured MCP status for Streamlit UI or diagnostics.
        """
        client = self.get_client(server_name)
        is_healthy = self.is_healthy(server_name)

        latest_log = None
        try:
            from database.database import get_latest_mcp_log
            latest_log = get_latest_mcp_log(server_name=server_name)
        except Exception:
            pass

        if not latest_log and client and client.call_history:
            latest = client.call_history[-1]
            latest_log = latest.model_dump()

        available_tools = []
        if client:
            available_tools = list(client.config.approved_tools)

        layer_status = "Active" if (self.is_enabled() and is_healthy) else "Unavailable"

        last_tool = latest_log.get("tool_name") if latest_log else "None"
        last_skill = latest_log.get("skill") if latest_log else "None"
        last_status = latest_log.get("status") if (self.is_enabled() and is_healthy and latest_log) else ("Fallback" if not self.is_enabled() else "N/A")
        fallback_flag = "Yes" if (not self.is_enabled() or not is_healthy or self.last_call_fallback or (latest_log and latest_log.get("fallback_used"))) else "No"
        last_latency = float(latest_log.get("latency_ms", 0.0)) if latest_log else 0.0

        server_display = (
            "Learning Resource MCP" if server_name == "learning_resources"
            else ("GitHub Project Review MCP" if "github" in server_name else server_name)
        )

        return {
            "mcp_layer": layer_status,
            "server": server_display,
            "available_tools": len(available_tools),
            "tools_list": available_tools,
            "last_tool": last_tool,
            "last_skill": last_skill,
            "status": last_status,
            "fallback": fallback_flag,
            "latency_ms": round(last_latency, 1),
            "is_healthy": is_healthy,
        }

    def get_recent_logs(self, limit: int = 10, server_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieve recent tool call logs from SQLite database or client memory."""
        try:
            from database.database import get_mcp_tool_logs
            logs = get_mcp_tool_logs(limit=limit, server_name=server_name)
            if logs:
                return logs
        except Exception:
            pass

        client = self.get_client(server_name or "learning_resources")
        if client:
            return [l.model_dump() for l in reversed(client.call_history[-limit:])]
        return []

    def call_tool_sync(
        self,
        server_name: str,
        tool_name: str,
        arguments: Dict[str, Any],
        fallback_fn: Optional[Any] = None,
    ) -> Tuple[Any, bool]:
        """
        Synchronously call an MCP tool with automatic fallback on failure and latency measurement.

        Args:
            server_name: Target MCP server name.
            tool_name: Tool to invoke.
            arguments: Tool arguments.
            fallback_fn: Optional callable to invoke if MCP call fails or is disabled.

        Returns:
            Tuple[Any, bool]: (result_payload, is_fallback_flag)
        """
        if not self.is_enabled():
            if fallback_fn:
                logger.info(f"MCP is disabled. Executing local fallback for '{tool_name}'.")
                client = self.get_client(server_name)
                if client:
                    client._log_call(
                        tool_name=tool_name,
                        arguments=arguments,
                        latency_ms=0.0,
                        success=False,
                        error="MCP is disabled (MCP_ENABLED=false)",
                        fallback_used=True,
                    )
                self._last_call_fallback = True
                self._last_call_source = "Local Catalog"
                return fallback_fn(**arguments), True
            self._last_call_fallback = True
            self._last_call_source = "Local Catalog"
            return None, True

        client = self.get_client(server_name)
        if not client:
            if fallback_fn:
                self._last_call_fallback = True
                self._last_call_source = "Local Catalog"
                return fallback_fn(**arguments), True
            raise MCPConnectionError(f"No client configured for server '{server_name}'.")

        # Fast direct execution for in-process synchronous tools
        if client.config.transport == "in_process":
            server = client._get_in_process_server()
            tool = getattr(server, "_tool_manager", None) and server._tool_manager.get_tool(tool_name)
            if tool is not None and not getattr(tool, "is_async", False):
                start_time = time.perf_counter()
                try:
                    output = tool.fn(**arguments)
                    latency = (time.perf_counter() - start_time) * 1000
                    client._log_call(tool_name, arguments, latency, success=True)
                    self._last_call_fallback = False
                    self._last_call_source = "GitHub Project Review MCP" if "github" in client.config.name.lower() else "Learning Resource MCP"
                    return output, False
                except Exception as sync_err:
                    logger.warning(f"In-process tool '{tool_name}' raised: {sync_err}. Falling back...")
                    if self.settings.fallback_to_local and fallback_fn:
                        client._log_call(tool_name, arguments, 0.0, success=False, error=str(sync_err), fallback_used=True)
                        self._last_call_fallback = True
                        self._last_call_source = "Local Catalog"
                        return fallback_fn(**arguments), True
                    raise

        try:
            # Run async tool call in event loop safely
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = None

            if loop and loop.is_running():
                # In nested event loops (like Streamlit threads or tests)
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                    future = executor.submit(
                        lambda: asyncio.run(client.call_tool(tool_name, arguments))
                    )
                    result = future.result(timeout=self.settings.default_timeout + 1.0)
            else:
                result = asyncio.run(client.call_tool(tool_name, arguments))

            self._last_call_fallback = False
            self._last_call_source = "Learning Resource MCP"
            return result, False

        except Exception as e:
            logger.warning(f"MCP tool call '{tool_name}' failed: {e}. Attempting fallback...")
            if self.settings.fallback_to_local and fallback_fn:
                try:
                    fallback_result = fallback_fn(**arguments)
                    client._log_call(tool_name, arguments, 0.0, success=False, error=str(e), fallback_used=True)
                    self._last_call_fallback = True
                    self._last_call_source = "Local Catalog"
                    return fallback_result, True
                except Exception as fb_err:
                    logger.error(f"Fallback also failed for '{tool_name}': {fb_err}")
                    raise
            raise

    # ------------------------------------------------------------------------
    # High-level Typed Facades
    # ------------------------------------------------------------------------
    def search_learning_resources(
        self,
        skill: str,
        level: Optional[str] = None,
        difficulty: Optional[str] = None,
        max_results: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Retrieve curated learning resources via MCP with local catalog fallback.
        """
        def _fallback(skill, level=None, difficulty=None, max_results=5):
            res = local_get_learning_resources(
                topic=skill,
                learner_level=level,
                difficulty=difficulty,
                max_results=max_results,
            )
            return [
                {
                    "resource_id": r.resource_id,
                    "skill": r.skill,
                    "title": r.title,
                    "description": r.description,
                    "resource_type": r.resource_type,
                    "url": r.url,
                    "difficulty": r.difficulty,
                    "learner_level": r.learner_level,
                    "estimated_minutes": r.estimated_minutes,
                    "learning_objectives": r.learning_objectives,
                    "prerequisites": r.prerequisites,
                }
                for r in res
            ]

        result, _ = self.call_tool_sync(
            server_name="learning_resources",
            tool_name="search_learning_resources",
            arguments={
                "skill": skill,
                "level": level,
                "difficulty": difficulty,
                "max_results": max_results,
            },
            fallback_fn=_fallback,
        )
        return result or []

    def get_exercises(
        self,
        skill: str,
        difficulty: Optional[str] = None,
        max_results: int = 5,
    ) -> List[Dict[str, Any]]:
        """Retrieve practice exercises via MCP with local fallback."""
        def _fallback(skill, difficulty=None, max_results=5):
            res = local_get_learning_resources(
                topic=skill,
                difficulty=difficulty,
                resource_type="practice",
                max_results=max_results,
            )
            return [
                {
                    "resource_id": r.resource_id,
                    "skill": r.skill,
                    "title": r.title,
                    "description": r.description,
                    "url": r.url,
                    "difficulty": r.difficulty,
                    "estimated_minutes": r.estimated_minutes,
                    "learning_objectives": r.learning_objectives,
                }
                for r in res
            ]

        result, _ = self.call_tool_sync(
            server_name="learning_resources",
            tool_name="get_exercises",
            arguments={
                "skill": skill,
                "difficulty": difficulty,
                "max_results": max_results,
            },
            fallback_fn=_fallback,
        )
        return result or []

    def get_project_ideas(
        self,
        skill: str,
        level: Optional[str] = None,
        max_results: int = 5,
    ) -> List[Dict[str, Any]]:
        """Retrieve project ideas via MCP with local fallback."""
        def _fallback(skill, level=None, max_results=5):
            res = local_get_learning_resources(
                topic=skill,
                learner_level=level,
                resource_type="project",
                max_results=max_results,
            )
            return [
                {
                    "resource_id": r.resource_id,
                    "skill": r.skill,
                    "title": r.title,
                    "description": r.description,
                    "url": r.url,
                    "difficulty": r.difficulty,
                    "learner_level": r.learner_level,
                    "estimated_minutes": r.estimated_minutes,
                    "learning_objectives": r.learning_objectives,
                }
                for r in res
            ]

        result, _ = self.call_tool_sync(
            server_name="learning_resources",
            tool_name="get_project_ideas",
            arguments={
                "skill": skill,
                "level": level,
                "max_results": max_results,
            },
            fallback_fn=_fallback,
        )
        return result or []

    def get_resource_details(self, resource_id: str) -> Dict[str, Any]:
        """Retrieve complete resource details via MCP with local fallback."""
        def _fallback(resource_id):
            all_r = local_load_all_resources()
            for r in all_r:
                if r.resource_id.lower() == resource_id.lower():
                    return {
                        "resource_id": r.resource_id,
                        "skill": r.skill,
                        "title": r.title,
                        "description": r.description,
                        "resource_type": r.resource_type,
                        "url": r.url,
                        "difficulty": r.difficulty,
                        "learner_level": r.learner_level,
                        "estimated_minutes": r.estimated_minutes,
                        "learning_objectives": r.learning_objectives,
                        "prerequisites": r.prerequisites,
                        "found": True,
                    }
            return {"error": f"Resource '{resource_id}' not found.", "found": False}

        result, _ = self.call_tool_sync(
            server_name="learning_resources",
            tool_name="get_resource_details",
            arguments={"resource_id": resource_id},
            fallback_fn=_fallback,
        )
        return result or {}

    # ------------------------------------------------------------------------
    # GitHub Project Review Facades
    # ------------------------------------------------------------------------
    def get_repository_metadata(self, repository_url: str) -> Dict[str, Any]:
        """Retrieve read-only metadata for a validated GitHub repository via MCP."""
        result, _ = self.call_tool_sync(
            server_name="github_project_review",
            tool_name="get_repository_metadata",
            arguments={"repository_url": repository_url},
        )
        return result or {}

    def get_repository_structure(self, repository_url: str) -> Dict[str, Any]:
        """Retrieve directory tree and file listing for a GitHub repository via MCP."""
        result, _ = self.call_tool_sync(
            server_name="github_project_review",
            tool_name="get_repository_structure",
            arguments={"repository_url": repository_url},
        )
        return result or {}

    def get_file_content(self, repository_url: str, file_path: str) -> Dict[str, Any]:
        """Retrieve read-only file content with path traversal protection via MCP."""
        result, _ = self.call_tool_sync(
            server_name="github_project_review",
            tool_name="get_file_content",
            arguments={"repository_url": repository_url, "file_path": file_path},
        )
        return result or {}

    def get_project_evidence(self, repository_url: str, target_skill: str) -> Dict[str, Any]:
        """Extract structured technical competency evidence from a student repository via MCP."""
        result, _ = self.call_tool_sync(
            server_name="github_project_review",
            tool_name="get_project_evidence",
            arguments={"repository_url": repository_url, "target_skill": target_skill},
        )
        return result or {}


def get_mcp_service():
    """Proxy to registry.get_mcp_service for convenient importing."""
    from mcp_layer.registry import get_mcp_service as _get_svc
    return _get_svc()
