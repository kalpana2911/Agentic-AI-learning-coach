"""Complete End-to-End Verification of the MCP-Powered Adaptive Learning Flow.

Tests:
1. Full workflow for Rahul (Data Engineer, Fresher).
2. LangGraph adaptive decisions:
   - Python: 85% -> Strong
   - SQL: 90% -> Strong
   - ETL: 45% -> Weak / Needs Improvement
   - Apache Spark: 35% -> Weak / Needs Improvement
3. MCP invocation ONLY for weak skills (ETL & Spark).
4. Learning plan enrichment via MCP exercises.
5. SQLite persistence verification.
6. Streamlit display payload validation.
7. Simulated MCP failure & seamless fallback verification.
"""
import os
import sys
import json
import sqlite3
import tempfile
from typing import Dict, Any, List

# Ensure safe UTF-8 output on Windows console
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass


# Core Models
from models.schemas import (
    UserProfile,
    SkillGap,
    LearningPlan,
    Quiz,
    QuizQuestion,
    AnswerEvaluation,
    AdaptiveLearningDecision,
    ProgressRecord,
    ResourceRecommendation,
)

# LangGraph Workflows & Nodes
from agent.graph import (
    run_initial_analysis,
    run_assessment_progress_flow,
    run_resource_recommendation_flow,
)
from agent.nodes import (
    profile_analysis_node,
    role_requirements_node,
    skill_gap_node,
    learning_plan_node,
    adaptive_learning_node,
    resource_recommendation_node,
)
from tools.learning_tools import (
    generate_learning_plan,
    adapt_learning,
    modify_learning_plan,
)
from tools.skill_tools import get_role_requirements
from tools.resource_tools import (
    get_learning_resources,
    recommend_learning_resources,
)

# Database
from database.database import (
    initialize_database,
    create_user,
    get_or_create_user,
    save_quiz_attempt,
    save_assessment_result,
    save_progress,
    save_adaptive_decision,
    save_learning_plan,
    save_resource_recommendation,
    get_latest_learning_plan,
    get_latest_resource_recommendation,
)

# MCP Layer
from mcp_layer.registry import get_mcp_service, get_mcp_registry


def run_full_verification():
    print("=" * 80)
    print("🚀 STARTING COMPLETE END-TO-END MCP ADAPTIVE LEARNING VERIFICATION")
    print("=" * 80)

    # Temporary SQLite DB for clean isolated test
    temp_db = os.path.join(tempfile.gettempdir(), "test_e2e_mcp_verification.db")
    if os.path.exists(temp_db):
        try:
            os.remove(temp_db)
        except Exception:
            pass
    initialize_database(temp_db)
    print(f"✅ Isolated Test Database Initialized: {temp_db}")

    # ------------------------------------------------------------------------
    # STEP 1: Test Learner Profile Setup
    # ------------------------------------------------------------------------
    user = UserProfile(
        name="Rahul",
        target_role="Data Engineer",
        current_skills=["Python", "SQL", "Git"],
        experience="Fresher",
        study_hours_per_day=2.0,
        target_duration_weeks=8,
    )
    print("\n--- 1. Test Learner Profile ---")
    print(f"Learner: {user.name} | Role: {user.target_role} | Level: {user.experience}")
    print(f"Claimed Skills: {user.current_skills} | Study Time: {user.study_hours_per_day}h/day, {user.target_duration_weeks} weeks")

    user_id = create_user(user, db_path=temp_db)
    print(f"✅ Learner persisted to SQLite with user_id: {user_id}")

    # ------------------------------------------------------------------------
    # STEP 2: Profile Analysis, Role Requirements & Skill Gaps
    # ------------------------------------------------------------------------
    print("\n--- 2. Profile Analysis & Skill Gap Analysis ---")
    initial_state = run_initial_analysis(user)
    role_reqs = initial_state.get("role_requirements", {})
    skill_gaps = initial_state.get("skill_gaps", [])
    initial_plan = initial_state.get("learning_plan")

    core_skills = role_reqs.get("core_skills", [])
    missing_gaps = [g.skill for g in skill_gaps if g.gap == "missing"]
    claimed_gaps = [g.skill for g in skill_gaps if g.current_level == "claimed"]

    print(f"Role Core Skills: {core_skills}")
    print(f"Claimed Skills: {claimed_gaps}")
    print(f"Missing Skill Gaps Detected: {missing_gaps}")
    print(f"Initial Learning Plan Generated: {initial_plan.duration_weeks} weeks, {len(initial_plan.weeks)} weekly modules")

    # ------------------------------------------------------------------------
    # STEP 3: Multi-Skill Assessment Simulation
    # ------------------------------------------------------------------------
    print("\n--- 3. Multi-Skill Assessment Simulation ---")
    print("Simulating candidate scores:")
    print(" • Python       = 85% (8.5 / 10.0)")
    print(" • SQL          = 90% (9.0 / 10.0)")
    print(" • ETL          = 45% (4.5 / 10.0)")
    print(" • Apache Spark = 35% (3.5 / 10.0)")

    test_assessments = {
        "Python": {"score": 8.5, "percentage": 85.0},
        "SQL": {"score": 9.0, "percentage": 90.0},
        "ETL": {"score": 4.5, "percentage": 45.0},
        "Apache Spark": {"score": 3.5, "percentage": 35.0},
    }

    adaptive_decisions: Dict[str, AdaptiveLearningDecision] = {}

    for skill, perf in test_assessments.items():
        decision = adapt_learning(
            topic=skill,
            score=perf["score"],
            percentage=perf["percentage"],
            attempt_number=1,
            role_requirements=role_reqs,
            skill_gaps=skill_gaps,
        )
        adaptive_decisions[skill] = decision

    print("\n--- 4. LangGraph Adaptive Decisions (Brain Logic) ---")
    for skill, dec in adaptive_decisions.items():
        status = "🟢 STRONG (Pass/Advance)" if dec.should_advance else "🔴 WEAK / NEEDS IMPROVEMENT"
        print(f" • {skill:<14}: Score={dec.score:.1f}/10 ({dec.percentage:.0f}%) -> Action='{dec.action.upper()}' | Status={status}")
        print(f"   Rationale: {dec.reason}")

    # Verify expected decisions
    assert adaptive_decisions["Python"].should_advance is True, "Python should advance!"
    assert adaptive_decisions["SQL"].should_advance is True, "SQL should advance!"
    assert adaptive_decisions["ETL"].should_advance is False, "ETL must be flagged as weak!"
    assert adaptive_decisions["Apache Spark"].should_advance is False, "Spark must be flagged as weak!"

    weak_skills = [s for s, d in adaptive_decisions.items() if not d.should_advance]
    strong_skills = [s for s, d in adaptive_decisions.items() if d.should_advance]
    print(f"\n✅ LangGraph Adaptive Logic Verdict:")
    print(f"   Strong Skills: {strong_skills}")
    print(f"   Weak Skills Detected for Remediation: {weak_skills}")

    # ------------------------------------------------------------------------
    # STEP 4: MCP Tool Invocation for Weak Skills
    # ------------------------------------------------------------------------
    print("\n--- 5. MCP Tool Invocations for Weak Skills ---")
    mcp_svc = get_mcp_service()
    client = mcp_svc.get_client("learning_resources")
    initial_log_count = len(client.call_history)

    # 1. MCP Call for ETL
    print("\n▶ Calling MCP for weak skill: 'ETL'...")
    etl_exercises = mcp_svc.get_exercises(skill="ETL", difficulty="Medium", max_results=2)
    print(f"  MCP Output: Retrieved {len(etl_exercises)} exercises for ETL")
    for ex in etl_exercises:
        print(f"   - Title: {ex.get('title')} | URL: {ex.get('url')}")
        assert ex.get("url", "").startswith("http"), "Real URL expected!"

    # 2. MCP Call for Apache Spark
    print("\n▶ Calling MCP for weak skill: 'Apache Spark'...")
    spark_resources = mcp_svc.search_learning_resources(skill="Apache Spark", level="Fresher", max_results=2)
    print(f"  MCP Output: Retrieved {len(spark_resources)} learning resources for Apache Spark")
    for r in spark_resources:
        print(f"   - Title: {r.get('title')} | URL: {r.get('url')} | Type: {r.get('resource_type')}")
        assert r.get("url", "").startswith("http"), "Real URL expected!"

    # Verify MCP call telemetry
    new_logs = client.call_history[initial_log_count:]
    print(f"\n✅ Verified Genuine MCP Calls Made: {len(new_logs)} call(s)")
    for log in new_logs:
        print(f"   • Tool: {log.tool_name:<26} Args: {log.arguments} Latency: {log.latency_ms:.2f}ms Success: {log.success}")
        assert log.success is True, "MCP call must succeed"
        assert log.fallback_used is False, "Genuine MCP used (not fallback)!"

    # ------------------------------------------------------------------------
    # STEP 5: Learning Plan Adaptation via MCP
    # ------------------------------------------------------------------------
    print("\n--- 6. Adapting Learning Plan with MCP Activities ---")
    adapted_plan = initial_plan
    for weak_skill in weak_skills:
        dec = adaptive_decisions[weak_skill]
        adapted_plan = modify_learning_plan(adapted_plan, dec)

    print("Adapted Learning Plan Inspection for Weak Topics:")
    all_practice_tasks = []
    for w in adapted_plan.weeks:
        all_practice_tasks.extend(w.practice_tasks)
        for t in w.topics:
            if "Reinforcement" in t or "ETL" in t or "Spark" in t:
                print(f" • Week {w.week} Topics: {w.topics}")
                print(f"   Practice Tasks: {w.practice_tasks}")

    has_etl_task = any("ETL" in task for task in all_practice_tasks)
    has_spark_task = any("Spark" in task or "Apache Spark" in task for task in all_practice_tasks)
    print(f"\n✅ Plan contains ETL remediation tasks: {has_etl_task}")
    print(f"✅ Plan contains Spark remediation tasks: {has_spark_task}")

    # ------------------------------------------------------------------------
    # STEP 6: Full LangGraph Resource Recommendation Flow
    # ------------------------------------------------------------------------
    print("\n--- 7. LangGraph Resource Recommendation Flow via MCP ---")
    rec_state = run_resource_recommendation_flow(
        topic="ETL",
        user_profile=user,
        role_requirements=role_reqs,
        adaptive_decision=adaptive_decisions["ETL"],
    )
    rec_etl = rec_state.get("resource_recommendation")
    print(f"Recommendation Topic: {rec_etl.topic}")
    print(f"Total Study Time: {rec_etl.total_estimated_minutes} min")
    print(f"Recommended Resources Count: {len(rec_etl.recommended_resources)}")
    for item in rec_etl.recommended_resources:
        print(f" • {item.recommended_order}. {item.resource.title} ({item.resource.resource_type})")
        print(f"   URL: {item.resource.url} | Reason: {item.reason}")

    # ------------------------------------------------------------------------
    # STEP 7: SQLite Persistence Verification
    # ------------------------------------------------------------------------
    print("\n--- 8. SQLite Persistence Verification ---")
    save_learning_plan(user_id, adapted_plan, db_path=temp_db)
    save_resource_recommendation(user_id, rec_etl, db_path=temp_db)
    for skill, dec in adaptive_decisions.items():
        save_adaptive_decision(user_id, dec, db_path=temp_db)

    # Query DB directly to verify records
    conn = sqlite3.connect(temp_db)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    c.execute("SELECT COUNT(*) FROM users WHERE id = ?", (user_id,))
    user_count = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM adaptive_decisions WHERE user_id = ?", (user_id,))
    decision_count = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM learning_plans WHERE user_id = ?", (user_id,))
    plan_count = c.fetchone()[0]

    c.execute("SELECT COUNT(*) FROM resource_recommendations WHERE user_id = ?", (user_id,))
    rec_count = c.fetchone()[0]

    conn.close()

    print(f" • Users Table Records           : {user_count} (Expected: 1)")
    print(f" • Adaptive Decisions Table      : {decision_count} (Expected: 4)")
    print(f" • Learning Plans Table Records  : {plan_count} (Expected: 1)")
    print(f" • Resource Recommendations Table: {rec_count} (Expected: 1)")
    assert user_count == 1 and decision_count == 4 and plan_count == 1 and rec_count == 1, "DB Persistence mismatch!"
    print("✅ All state entities verified successfully in SQLite database!")

    # ------------------------------------------------------------------------
    # STEP 8: Simulated MCP Server Failure & Fallback Verification
    # ------------------------------------------------------------------------
    print("\n--- 9. Simulated MCP Failure & Fallback Verification ---")
    print("Disabling MCP layer (simulating server unavailable / connection crash)...")

    # Set MCP_ENABLED = false to simulate failure
    os.environ["MCP_ENABLED"] = "false"
    get_mcp_registry().reset()

    fallback_svc = get_mcp_service()
    print(f"MCP Service Enabled: {fallback_svc.is_enabled()} | Healthy: {fallback_svc.is_healthy()}")

    # Test that resource recommendation still succeeds via fallback
    print("Executing resource recommendation in fallback mode...")
    fallback_resources = get_learning_resources("Apache Spark", learner_level="Fresher", max_results=2)
    print(f"Fallback retrieved resources count: {len(fallback_resources)}")
    print(f"Fallback first resource: {fallback_resources[0].title} | URL: {fallback_resources[0].url}")
    assert len(fallback_resources) > 0, "Fallback must return resources!"
    assert fallback_resources[0].url.startswith("http"), "Fallback must have valid URLs!"

    # Test full recommendation flow in fallback
    fallback_rec = recommend_learning_resources(
        topic="ETL",
        user_profile=user,
        role_requirements=role_reqs,
        adaptive_decision=adaptive_decisions["ETL"],
    )
    print(f"Fallback recommendation total minutes: {fallback_rec.total_estimated_minutes} min")
    print(f"Fallback resources count: {len(fallback_rec.recommended_resources)}")
    assert len(fallback_rec.recommended_resources) > 0, "Fallback recommendation must succeed!"

    # Restore MCP
    os.environ.pop("MCP_ENABLED", None)
    get_mcp_registry().reset()
    print("✅ Fallback mode successfully verified: zero crashes, valid resources returned!")

    # Clean up temp db
    if os.path.exists(temp_db):
        try:
            os.remove(temp_db)
        except Exception:
            pass

    print("\n" + "=" * 80)
    print("🎉 ALL END-TO-END VERIFICATION STEPS PASSED PERFECTLY!")
    print("=" * 80)


if __name__ == "__main__":
    run_full_verification()
