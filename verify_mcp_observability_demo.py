"""End-to-End Demo Script for MCP Observability, Allowlisting, and Fallback Verification.

Demonstrates:
Scenario 1: Active MCP Flow
Rahul -> Data Engineer -> ETL weak -> MCP get_exercises() -> verified ETL resource -> learning plan updated
Demonstrates:
  MCP Layer: Active
  Tool: get_exercises
  Skill: ETL
  Status: Success
  Fallback: No

Scenario 2: MCP Disabled Fallback Flow
Demonstrates:
  MCP Layer: Unavailable / Disabled
  Fallback: Yes
  Source: Local Catalog
"""
import os
import sys
from datetime import datetime

# Windows encoding safety
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from models.schemas import (
    UserProfile,
    AnswerEvaluation,
    AdaptiveLearningDecision,
    LearningPlan,
    ResourceRecommendation,
)
from mcp_layer.config import get_default_mcp_settings
from mcp_layer.registry import get_mcp_service, get_mcp_registry
from tools.learning_tools import (
    generate_learning_plan,
    adapt_learning,
    modify_learning_plan,
)
from tools.resource_tools import (
    recommend_learning_resources,
    get_learning_resources,
)
from database.database import (
    initialize_database,
    create_user,
    save_learning_plan,
    save_adaptive_decision,
    get_latest_mcp_log,
    get_mcp_tool_logs,
)


def run_scenario_1_active_mcp():
    print("=" * 80)
    print("SCENARIO 1: ACTIVE MCP INTEGRATION & OBSERVABILITY FLOW")
    print("=" * 80)

    # Ensure MCP is enabled
    os.environ["MCP_ENABLED"] = "true"
    registry = get_mcp_registry()
    registry.reset()
    mcp_svc = registry.get_service()

    # 1. Profile Setup
    rahul = UserProfile(
        name="Rahul",
        experience="Fresher",
        target_role="Data Engineer",
        current_skills=["Python", "SQL", "Git"],
        study_hours_per_day=2.0,
        target_duration_weeks=8,
    )
    user_id = create_user(rahul)
    print(f"\n[1] Learner Profile Loaded: {rahul.name} (Role: {rahul.target_role}, Level: {rahul.experience}) -> User ID: {user_id}")

    # 2. Initial Learning Plan via LangGraph
    from agent.graph import run_initial_analysis
    analysis_state = run_initial_analysis(rahul)
    initial_plan = analysis_state["learning_plan"]
    save_learning_plan(user_id, initial_plan)
    print(f"[2] Initial Learning Plan Generated via LangGraph: {len(initial_plan.weeks)} weeks, {initial_plan.total_hours} total hours")

    # 3. Simulated Assessment & Weak Skill Detection
    print("\n[3] Simulated Diagnostic Assessment:")
    print("    - Python: 85% (Strong)")
    print("    - SQL:    90% (Strong)")
    print("    - ETL:    45% (Needs Improvement / Weak)")
    print("    - Spark:  35% (Needs Improvement / Weak)")

    # 4. Adaptive Decision for ETL
    etl_decision = adapt_learning(
        topic="ETL",
        score=4.5,
        percentage=45.0,
        attempt_number=1,
    )
    save_adaptive_decision(user_id, etl_decision)
    print(f"\n[4] Adaptive Decision Engine Output:")
    print(f"    Topic:             {etl_decision.topic}")
    print(f"    Action:            {etl_decision.action.upper()}")
    print(f"    Target Difficulty: {etl_decision.difficulty}")
    print(f"    Exercises to Add:  {etl_decision.exercises_to_add}")
    print(f"    Advance to Next:   {etl_decision.should_advance}")

    # 5. MCP Tool Invocation with Observability
    print("\n[5] Invoking Model Context Protocol (MCP) Tool:")
    mcp_exercises = mcp_svc.get_exercises(
        skill=etl_decision.topic,
        difficulty=etl_decision.difficulty,
        max_results=etl_decision.exercises_to_add,
    )
    print(f"    Retrieved {len(mcp_exercises)} verified exercise(s) from Learning Resource MCP server:")
    for idx, ex in enumerate(mcp_exercises, 1):
        print(f"      {idx}. {ex.get('title')} (Time: {ex.get('estimated_minutes')}m, URL: {ex.get('url')})")

    # 6. Update Learning Plan with Enriched MCP Tasks
    updated_plan = modify_learning_plan(initial_plan, etl_decision)
    save_learning_plan(user_id, updated_plan)
    print(f"\n[6] Learning Plan Successfully Updated & Persisted to SQLite.")

    # 7. Demonstrate Required Status Metrics
    status_summary = mcp_svc.get_status_summary()
    print("\n" + "-" * 40)
    print("DEMONSTRATION 1 (ACTIVE MCP STATUS):")
    print("-" * 40)
    print(f"MCP Layer:       {status_summary['mcp_layer']}")
    print(f"Server:          {status_summary['server']}")
    print(f"Available Tools: {status_summary['available_tools']}")
    print(f"Last Tool:       {status_summary['last_tool']}")
    print(f"Last Skill:      {status_summary['last_skill']}")
    print(f"Status:          {status_summary['status']}")
    print(f"Latency:         {status_summary['latency_ms']} ms")
    print(f"Fallback:        {status_summary['fallback']}")
    print("-" * 40)

    # Validations
    assert status_summary["mcp_layer"] == "Active", f"Expected Active, got {status_summary['mcp_layer']}"
    assert status_summary["last_tool"] == "get_exercises", f"Expected get_exercises, got {status_summary['last_tool']}"
    assert status_summary["last_skill"] == "ETL", f"Expected ETL, got {status_summary['last_skill']}"
    assert status_summary["status"] == "Success", f"Expected Success, got {status_summary['status']}"
    assert status_summary["fallback"] == "No", f"Expected No, got {status_summary['fallback']}"
    print(">>> Scenario 1 PASSED All Assertions!\n")


def run_scenario_2_disabled_mcp_fallback():
    print("=" * 80)
    print("SCENARIO 2: MCP UNAVAILABLE / DISABLED LOCAL FALLBACK FLOW")
    print("=" * 80)

    # Disable MCP
    os.environ["MCP_ENABLED"] = "false"
    registry = get_mcp_registry()
    registry.reset()
    mcp_svc = registry.get_service()

    rahul = UserProfile(
        name="Rahul",
        experience="Fresher",
        target_role="Data Engineer",
        current_skills=["Python", "SQL", "Git"],
        study_hours_per_day=2.0,
        target_duration_weeks=8,
    )

    print("\n[1] Requesting Recommendations with MCP Layer Disabled...")
    rec = recommend_learning_resources(
        topic="ETL",
        user_profile=rahul,
    )

    print(f"[2] Recommendation Retrieved:")
    print(f"    Topic:  {rec.topic}")
    print(f"    Source: {rec.source}")
    print(f"    Items:  {len(rec.recommended_resources)} curated resources")
    for idx, r in enumerate(rec.recommended_resources, 1):
        print(f"      {idx}. {r.resource.title} [{r.resource.resource_type}]")

    status_summary = mcp_svc.get_status_summary()
    print("\n" + "-" * 40)
    print("DEMONSTRATION 2 (MCP UNAVAILABLE FALLBACK STATUS):")
    print("-" * 40)
    print(f"MCP Layer: {status_summary['mcp_layer']}")
    print(f"Fallback:  {status_summary['fallback']}")
    print(f"Source:    {rec.source}")
    print("-" * 40)

    # Validations
    assert status_summary["mcp_layer"] in ("Disabled", "Unavailable"), f"Expected Disabled/Unavailable, got {status_summary['mcp_layer']}"
    assert status_summary["fallback"] == "Yes", f"Expected Yes, got {status_summary['fallback']}"
    assert rec.source == "Local Catalog", f"Expected Local Catalog, got {rec.source}"
    print(">>> Scenario 2 PASSED All Assertions!\n")

    # Reset environment
    os.environ["MCP_ENABLED"] = "true"
    registry.reset()


if __name__ == "__main__":
    initialize_database()
    run_scenario_1_active_mcp()
    run_scenario_2_disabled_mcp_fallback()
    print("=" * 80)
    print("ALL DEMO VERIFICATION SCENARIOS COMPLETED SUCCESSFULLY!")
    print("=" * 80)
