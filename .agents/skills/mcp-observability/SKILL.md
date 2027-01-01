---
name: mcp-observability
description: >-
  Instructions for managing, testing, and debugging Model Context Protocol (MCP) integrations
  including Learning Resources MCP, GitHub Project Review MCP, telemetry logging, and offline fallbacks.
---

# MCP Layer Observability & Tool Integration

This skill provides operational workflows for inspecting, testing, and verifying the **Model Context Protocol (MCP)** architecture in the Agentic AI Learning Coach.

---

## 🔌 MCP Servers Architecture

The platform integrates two core MCP services:

1. **Learning Resources MCP Server** (`mcp_layer/server.py`):
   - Exposes tools for resource querying and targeted practice exercises:
     - `search_learning_resources`: Queries documentation, tutorials, and courses by skill and learner level.
     - `get_exercises`: Fetches hands-on drills and lab exercises for targeted skill remediation.
     - `get_skill_taxonomy`: Returns the full hierarchical skill dependency graph.
     - `check_mcp_health`: Returns service latency and availability status.

2. **GitHub Practical Project Review MCP Server** (`mcp_layer/project_review_server.py`):
   - Analyzes real-world candidate project repositories without human bias:
     - `get_project_evidence`: Parses repo structure, frameworks, manifests (`requirements.txt`, `Dockerfile`), and AST patterns.
     - `evaluate_code_quality`: Evaluates modularity, testing, error handling, and containerization.

---

## 📊 Live Observability & Telemetry

Every MCP tool invocation is recorded with high-precision telemetry in SQLite:
- **Table**: `mcp_telemetry_logs`
- **Tracked Attributes**: `server_name`, `tool_name`, `skill`, `status` (`Success` / `Error`), `latency_ms`, `fallback_used`, and `timestamp`.

### Viewing Telemetry in Python:
```python
from database.database import get_recent_mcp_telemetry
logs = get_recent_mcp_telemetry(limit=10)
for entry in logs:
    print(f"[{entry['timestamp']}] {entry['server_name']}::{entry['tool_name']} "
          f"({entry['latency_ms']:.1f}ms) -> {entry['status']}")
```

---

## 🛡️ Resilient Offline Fallback Policy

If an MCP server becomes unreachable or crashes:
1. The client intercepts the failure without breaking the LangGraph execution flow.
2. Automatically falls back to the local curated resource catalog in `data/learning_resources.json`.
3. Records `fallback_used=True` in telemetry for full auditability.

---

## 🧪 Verification Commands

```bash
# 1. Run full end-to-end MCP flow verification script
python verify_e2e_mcp_flow.py

# 2. Run GitHub Project Review MCP verification
python verify_github_project_review_demo.py

# 3. Run live observability & fallback demonstration
python verify_mcp_observability_demo.py

# 4. Run dedicated MCP test suites
python -m pytest tests/test_mcp_client.py tests/test_mcp_server.py tests/test_mcp_observability.py
```
