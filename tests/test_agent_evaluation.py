"""Test suite for Step 20: Agent Evaluation, Observability & Production Hardening."""
import os
import pytest
import sqlite3
import tempfile
from typing import Dict, Any, List

from models.schemas import (
    UserProfile,
    ProgressRecord,
    SkillValidation,
    ReadinessResult,
    AgentAction,
    AgentDecisionTrace,
    AgentEvaluationScenario,
    AgentEvaluationResult,
    EvaluationMetricsSummary,
    StateValidationResult,
)
from agent.validation import validate_agent_state
from evaluation.scenarios import get_evaluation_scenarios
from evaluation.evaluator import evaluate_agent_scenario, run_all_evaluations
from evaluation.metrics import calculate_evaluation_metrics
from evaluation.report import generate_evaluation_report
from database.database import (
    initialize_database,
    save_agent_evaluation,
    save_agent_evaluations_batch,
    get_agent_evaluations,
    clear_agent_evaluations,
    save_autonomous_run,
    get_autonomous_runs,
    create_user,
)
from utils.llm import get_llm


@pytest.fixture
def temp_db():
    """Create an isolated temporary SQLite database for testing."""
    temp_dir = tempfile.mkdtemp()
    db_path = os.path.join(temp_dir, "test_eval.db")
    initialize_database(db_path)
    yield db_path
    if os.path.exists(db_path):
        os.remove(db_path)
    if os.path.exists(temp_dir):
        os.rmdir(temp_dir)


# ============================================================================
# 1. SCENARIO SUITE COVERAGE TESTS (Tests 1-7)
# ============================================================================

def test_evaluation_scenarios_count():
    """Test 1: Benchmark suite contains at least 30 deterministic scenarios."""
    scenarios = get_evaluation_scenarios()
    assert len(scenarios) >= 30
    assert len(scenarios) == 32


def test_evaluation_scenarios_roles_coverage():
    """Test 2: All 5 supported industry roles are covered in the benchmark."""
    scenarios = get_evaluation_scenarios()
    roles = {s.target_role for s in scenarios}
    expected_roles = {
        "Data Engineer",
        "Data Analyst",
        "ML Engineer",
        "Backend Developer",
        "AI Engineer",
    }
    assert expected_roles.issubset(roles)


def test_evaluation_scenarios_data_engineer():
    """Test 3: Data Engineer scenarios cover fresh, revision, prerequisite, advance, and capstone."""
    scenarios = get_evaluation_scenarios()
    de_scenarios = [s for s in scenarios if s.target_role == "Data Engineer"]
    assert len(de_scenarios) >= 6
    actions = {s.expected_action for s in de_scenarios}
    assert "learn" in actions
    assert "revise" in actions
    assert "practice" in actions
    assert "advance" in actions
    assert "complete" in actions


def test_evaluation_scenarios_data_analyst():
    """Test 4: Data Analyst scenarios cover fresh, revision, practice, advance, and capstone."""
    scenarios = get_evaluation_scenarios()
    da_scenarios = [s for s in scenarios if s.target_role == "Data Analyst"]
    assert len(da_scenarios) >= 5
    topics = {s.expected_topic for s in da_scenarios if s.expected_topic}
    assert any("SQL" in t for t in topics)
    assert any("Excel" in t or "Statistics" in t or "Data Analyst" in t for t in topics)


def test_evaluation_scenarios_ml_engineer():
    """Test 5: ML Engineer scenarios cover Python, ML Algorithms, Deep Learning, MLOps, capstone."""
    scenarios = get_evaluation_scenarios()
    mle_scenarios = [s for s in scenarios if s.target_role == "ML Engineer"]
    assert len(mle_scenarios) >= 5
    actions = {s.expected_action for s in mle_scenarios}
    assert "learn" in actions
    assert "revise" in actions
    assert "advance" in actions
    assert "complete" in actions


def test_evaluation_scenarios_backend_developer():
    """Test 6: Backend Developer scenarios cover Python/Node, REST APIs, Databases, System Design."""
    scenarios = get_evaluation_scenarios()
    be_scenarios = [s for s in scenarios if s.target_role == "Backend Developer"]
    assert len(be_scenarios) >= 5
    actions = {s.expected_action for s in be_scenarios}
    assert "learn" in actions
    assert "revise" in actions
    assert "practice" in actions


def test_evaluation_scenarios_ai_engineer():
    """Test 7: AI Engineer scenarios cover LLM Architectures, LangGraph, Vector DBs, capstone."""
    scenarios = get_evaluation_scenarios()
    ai_scenarios = [s for s in scenarios if s.target_role == "AI Engineer"]
    assert len(ai_scenarios) >= 5
    topics = {s.expected_topic for s in ai_scenarios if s.expected_topic}
    assert any("Language Models" in t or "LangChain" in t or "RAG" in t or "AI Engineer" in t for t in topics)


# ============================================================================
# 2. EVALUATOR EXECUTION & ACCURACY TESTS (Tests 8-15)
# ============================================================================

def test_evaluate_single_scenario_pass():
    """Test 8: Evaluating a single scenario executes successfully and passes."""
    scenarios = get_evaluation_scenarios()
    s0 = scenarios[0]
    result = evaluate_agent_scenario(s0)
    assert isinstance(result, AgentEvaluationResult)
    assert result.scenario_id == s0.scenario_id
    assert result.passed is True
    assert result.actual_action == s0.expected_action
    assert result.prerequisite_violation is False
    assert result.trace_valid is True
    assert result.execution_time_ms >= 0.0


def test_run_all_evaluations_execution():
    """Test 9: run_all_evaluations runs all 32 scenarios without error."""
    results = run_all_evaluations()
    assert len(results) == 32
    assert all(isinstance(r, AgentEvaluationResult) for r in results)


def test_benchmark_routing_accuracy_high():
    """Test 10: Benchmark routing accuracy is 100% across all 32 benchmark scenarios."""
    results = run_all_evaluations()
    metrics = calculate_evaluation_metrics(results)
    assert metrics.routing_accuracy_pct == 100.0
    assert metrics.passed_scenarios == metrics.total_scenarios


def test_benchmark_tool_selection_accuracy_high():
    """Test 11: Benchmark tool selection accuracy is 100%."""
    results = run_all_evaluations()
    metrics = calculate_evaluation_metrics(results)
    assert metrics.tool_selection_accuracy_pct == 100.0


def test_benchmark_prerequisite_safety_rate_100():
    """Test 12: Prerequisite safety rate is 100% (zero violations)."""
    results = run_all_evaluations()
    metrics = calculate_evaluation_metrics(results)
    assert metrics.prerequisite_safety_rate_pct == 100.0
    assert all(r.prerequisite_violation is False for r in results)


def test_benchmark_trace_validity_rate_100():
    """Test 13: Decision trace validity rate is 100%."""
    results = run_all_evaluations()
    metrics = calculate_evaluation_metrics(results)
    assert metrics.trace_validity_rate_pct == 100.0
    assert all(r.trace_valid is True for r in results)


def test_calculate_evaluation_metrics_empty():
    """Test 14: calculate_evaluation_metrics handles empty list gracefully."""
    metrics = calculate_evaluation_metrics([])
    assert isinstance(metrics, EvaluationMetricsSummary)
    assert metrics.total_scenarios == 0
    assert metrics.passed_scenarios == 0
    assert metrics.routing_accuracy_pct == 0.0


def test_generate_evaluation_report_markdown():
    """Test 15: Markdown report generates with all required sections and data."""
    results = run_all_evaluations()
    metrics = calculate_evaluation_metrics(results)
    report = generate_evaluation_report(results, metrics)
    assert "# Agent Evaluation & Quality Benchmark Report" in report
    assert "## Executive Summary & Quality KPIs" in report
    assert "## Role-by-Role Benchmark Performance" in report
    assert "## Detailed Benchmark Scenario Results" in report
    assert "Data Engineer" in report
    assert "AI Engineer" in report
    assert "100.0%" in report


# ============================================================================
# 3. DETERMINISTIC STATE VALIDATION TESTS (Tests 16-23)
# ============================================================================

def test_validate_agent_state_valid():
    """Test 16: Valid agent state passes validation."""
    state = {
        "user_profile": UserProfile(
            name="Alice",
            current_skills=["Python", "SQL"],
            experience="Junior (1-2 yrs)",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        ),
        "progress": [
            ProgressRecord(skill="Python", score=8.5, attempt_number=1, status="passed")
        ],
        "readiness_result": ReadinessResult(
            target_role="Data Engineer",
            readiness_percentage=50.0,
            validated_skills=["Python"],
            weak_skills=[],
            missing_skills=["ETL", "Spark"],
            recommendation="Keep going",
        ),
        "loop_iteration": 2,
    }
    val = validate_agent_state(state)
    assert val.is_valid is True
    assert len(val.errors) == 0


def test_validate_agent_state_missing_profile():
    """Test 17: Missing user profile fails state validation."""
    state = {"progress": []}
    val = validate_agent_state(state)
    assert val.is_valid is False
    assert any("user_profile is required" in e for e in val.errors)


def test_validate_agent_state_invalid_role():
    """Test 18: Unsupported target role fails state validation."""
    state = {
        "user_profile": UserProfile(
            name="Bob",
            current_skills=["Python"],
            experience="Fresher",
            target_role="Astronaut",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        ),
    }
    val = validate_agent_state(state)
    assert val.is_valid is False
    assert any("Unsupported target_role" in e for e in val.errors)


def test_validate_agent_state_score_out_of_bounds():
    """Test 19: Score out of [0.0, 10.0] bounds fails validation."""
    state = {
        "user_profile": UserProfile(
            name="Charlie",
            current_skills=["Python"],
            experience="Fresher",
            target_role="Data Analyst",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        ),
        "progress": [
            {"skill": "Python", "score": 12.5, "attempts": 1, "status": "passed"}
        ],
    }
    val = validate_agent_state(state)
    assert val.is_valid is False
    assert any("out of bounds [0.0, 10.0]" in e for e in val.errors)


def test_validate_agent_state_attempts_invalid():
    """Test 20: Attempts < 1 fails validation."""
    state = {
        "user_profile": UserProfile(
            name="David",
            current_skills=["Python"],
            experience="Fresher",
            target_role="Data Analyst",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        ),
        "progress": [
            {"skill": "Python", "score": 6.0, "attempts": 0, "status": "failed"}
        ],
    }
    val = validate_agent_state(state)
    assert val.is_valid is False
    assert any("attempts" in e and ">= 1" in e for e in val.errors)


def test_validate_agent_state_readiness_out_of_bounds():
    """Test 21: Readiness percentage out of [0.0, 100.0] fails validation."""
    state = {
        "user_profile": UserProfile(
            name="Eva",
            current_skills=["Python"],
            experience="Fresher",
            target_role="ML Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        ),
        "readiness_result": {
            "target_role": "ML Engineer",
            "readiness_percentage": 150.0,
            "validated_skills": [],
            "weak_skills": [],
            "missing_skills": [],
            "recommendation": "",
        },
    }
    val = validate_agent_state(state)
    assert val.is_valid is False
    assert any("readiness_percentage 150.0 out of bounds" in e for e in val.errors)


def test_validate_agent_state_loop_iteration_invalid():
    """Test 22: Negative loop iteration fails validation."""
    state = {
        "user_profile": UserProfile(
            name="Frank",
            current_skills=["Python"],
            experience="Fresher",
            target_role="Backend Developer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        ),
        "loop_iteration": -3,
    }
    val = validate_agent_state(state)
    assert val.is_valid is False
    assert any("loop_iteration must be >= 0" in e for e in val.errors)


def test_validate_agent_state_prerequisite_blocker():
    """Test 23: State with unvalidated prerequisite produces a warning."""
    state = {
        "user_profile": UserProfile(
            name="Grace",
            current_skills=["Python"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        ),
        "current_topic": "Apache Spark",
        "progress": [
            ProgressRecord(skill="ETL", score=4.0, attempt_number=1, status="needs_revision")
        ],
    }
    val = validate_agent_state(state)
    assert val.is_valid is True
    assert any("Prerequisite 'ETL' for 'Apache Spark'" in w for w in val.warnings)


# ============================================================================
# 4. DATABASE PERSISTENCE, TRANSACTIONS & RESILIENCE (Tests 24-29)
# ============================================================================

def test_database_save_and_get_agent_evaluation(temp_db):
    """Test 24: save_agent_evaluation and get_agent_evaluations round-trip in SQLite."""
    res = AgentEvaluationResult(
        scenario_id="TEST_001",
        target_role="Data Engineer",
        expected_action="study",
        actual_action="study",
        expected_tool="recommend_learning_resources",
        actual_tool="recommend_learning_resources",
        passed=True,
        execution_time_ms=12.4,
        prerequisite_violation=False,
        trace_valid=True,
        notes="All matched",
    )
    row_id = save_agent_evaluation(res, db_path=temp_db)
    assert row_id is not None
    assert row_id > 0

    records = get_agent_evaluations(db_path=temp_db)
    assert len(records) == 1
    rec = records[0]
    assert rec.scenario_id == "TEST_001"
    assert rec.passed is True
    assert rec.actual_action == "study"
    assert rec.prerequisite_violation is False


def test_database_save_agent_evaluations_batch(temp_db):
    """Test 25: save_agent_evaluations_batch persists all results in a single transaction."""
    results = run_all_evaluations()
    ids = save_agent_evaluations_batch(results, db_path=temp_db)
    assert len(ids) == len(results)

    loaded = get_agent_evaluations(limit=100, db_path=temp_db)
    assert len(loaded) == len(results)


def test_database_clear_agent_evaluations(temp_db):
    """Test 26: clear_agent_evaluations deletes all evaluation records."""
    results = run_all_evaluations()
    save_agent_evaluations_batch(results, db_path=temp_db)
    assert len(get_agent_evaluations(db_path=temp_db)) > 0

    deleted = clear_agent_evaluations(db_path=temp_db)
    assert deleted > 0
    assert len(get_agent_evaluations(db_path=temp_db)) == 0


def test_database_transaction_rollback_on_error(temp_db):
    """Test 27: SQLite transaction rolls back safely if an error occurs."""
    conn = sqlite3.connect(temp_db)
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE test_tx (id INTEGER PRIMARY KEY, val TEXT UNIQUE)")
    conn.commit()

    # Attempt batch insert with duplicate that triggers rollback
    try:
        with conn:
            conn.execute("INSERT INTO test_tx (val) VALUES ('item1')")
            conn.execute("INSERT INTO test_tx (val) VALUES ('item2')")
            # Duplicate item1 -> should fail and rollback both
            conn.execute("INSERT INTO test_tx (val) VALUES ('item1')")
    except sqlite3.IntegrityError:
        pass

    cursor.execute("SELECT COUNT(*) FROM test_tx")
    count = cursor.fetchone()[0]
    conn.close()
    assert count == 0, "Transaction should have rolled back all inserts on error"


def test_llm_resilience_configuration():
    """Test 28: LLM is configured with bounded retries and finite timeout."""
    llm = get_llm(temperature=0.0)
    # Check max_retries <= 3
    assert hasattr(llm, "max_retries")
    assert llm.max_retries <= 3
    # Check timeout exists and is <= 60.0
    timeout_val = getattr(llm, "request_timeout", None) or getattr(llm, "timeout", None)
    if timeout_val is not None:
        assert timeout_val <= 60.0


def test_autonomous_run_history_persistence(temp_db):
    """Test 29: Autonomous run history is saved and retrievable via SQLite."""
    prof = UserProfile(
        name="PersistenceTestLearner",
        current_skills=["Python"],
        experience="Fresher",
        target_role="Data Engineer",
        study_hours_per_day=2.0,
        target_duration_weeks=8,
    )
    uid = create_user(prof, db_path=temp_db)
    
    run_id = save_autonomous_run(
        user_id=uid,
        run_id="run-001",
        iteration=1,
        action_type="learn",
        topic="ETL",
        difficulty="Easy",
        readiness_before=40.0,
        readiness_after=62.5,
        progress_made=True,
        stop_reason="awaiting_user_assessment",
        db_path=temp_db,
    )
    assert run_id > 0

    runs = get_autonomous_runs(user_id=uid, db_path=temp_db)
    assert len(runs) == 1
    assert runs[0]["user_id"] == uid
    assert runs[0]["iteration"] == 1
    assert runs[0]["stop_reason"] == "awaiting_user_assessment"
    assert runs[0]["readiness_after"] == 62.5


# ============================================================================
# 5. END-TO-END RAHUL BENCHMARK EVALUATION (Test 30)
# ============================================================================

def test_rahul_data_engineer_e2e_evaluation():
    """Test 30: End-to-end evaluation of Rahul's progression path in Data Engineering."""
    scenarios = get_evaluation_scenarios()
    rahul_scenarios = [
        s for s in scenarios if "_DE_" in s.scenario_id
    ]
    assert len(rahul_scenarios) >= 6

    # Execute all Data Engineer scenarios
    results = [evaluate_agent_scenario(s) for s in rahul_scenarios]
    assert all(r.passed is True for r in results)
    assert all(r.prerequisite_violation is False for r in results)
    assert all(r.trace_valid is True for r in results)

    # Verify key sequential milestones
    actions_map = {r.scenario_id: r.actual_action for r in results}
    assert actions_map["SCENARIO_01_DE_UNASSESSED"] == "learn"
    assert actions_map["SCENARIO_02_DE_WEAK_ETL"] == "revise"
    assert actions_map["SCENARIO_03_DE_PRACTICE_ETL"] == "practice"
    assert actions_map["SCENARIO_04_DE_ADVANCE_SPARK"] == "advance"
    assert actions_map["SCENARIO_06_DE_PREREQ_VIOLATION_BLOCKED"] == "revise"
    assert actions_map["SCENARIO_08_DE_ALL_CORE_COMPLETE"] == "complete"
