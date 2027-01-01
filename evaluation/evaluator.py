"""
Scenario Evaluator & Test Harness for the Agentic Router.

Executes scenarios against the existing deterministic select_agent_action() router
and validates decision correctness, prerequisite safety, and audit trace integrity.
"""
import time
from typing import List, Optional, Dict, Any

from models.schemas import (
    AgentEvaluationScenario,
    AgentEvaluationResult,
    AgentAction,
    AgentDecisionTrace,
    ProgressRecord,
)
from agent.router import select_agent_action
from agent.validation import validate_agent_state
from tools.learning_tools import canonicalize_skill
from evaluation.scenarios import get_evaluation_scenarios


def evaluate_agent_scenario(scenario: AgentEvaluationScenario) -> AgentEvaluationResult:
    """
    Evaluates a single AgentEvaluationScenario against the production select_agent_action router.

    Args:
        scenario: The benchmark scenario to evaluate.

    Returns:
        AgentEvaluationResult: Detailed pass/fail evaluation breakdown.
    """
    start_time = time.perf_counter()
    state = dict(scenario.initial_state)

    # 1. State Validation
    val_res = validate_agent_state(state)
    if not val_res.is_valid:
        return AgentEvaluationResult(
            scenario_id=scenario.scenario_id,
            passed=False,
            expected_action=scenario.expected_action,
            actual_action=None,
            error=f"State validation failed: {'; '.join(val_res.errors)}",
            notes="Invalid state payload passed to evaluator.",
            prerequisite_violation=False,
            trace_valid=False,
        )

    # 2. Execute Production Agent Router
    try:
        action: AgentAction = select_agent_action(state)
    except Exception as e:
        return AgentEvaluationResult(
            scenario_id=scenario.scenario_id,
            passed=False,
            expected_action=scenario.expected_action,
            actual_action=None,
            error=f"Router execution exception: {str(e)}",
            notes="Exception raised during select_agent_action.",
            prerequisite_violation=False,
            trace_valid=False,
        )

    # 3. Extract Actual Action Attributes
    actual_action = action.action_type.lower()
    actual_topic = action.topic
    actual_tool = action.selected_tool
    actual_diff = action.difficulty
    actual_priority = action.priority

    # 4. Check Prerequisite Safety
    prerequisite_violation = False
    role_reqs = state.get("role_requirements") or {}
    dependencies = role_reqs.get("skill_dependencies", {})
    progress = state.get("progress") or []
    scores_map = {}
    for p in progress:
        if isinstance(p, ProgressRecord):
            scores_map[canonicalize_skill(p.skill).lower()] = p.score
        elif isinstance(p, dict) and "skill" in p and "score" in p:
            scores_map[canonicalize_skill(p["skill"]).lower()] = float(p["score"])

    # If action is 'advance' or target topic has weak prereqs, verify it did not bypass them
    if actual_topic:
        canon_topic = canonicalize_skill(actual_topic)
        req_prereqs = dependencies.get(canon_topic, [])
        for prereq in req_prereqs:
            p_canon = canonicalize_skill(prereq).lower()
            p_score = scores_map.get(p_canon)
            if p_score is not None and p_score < 7.0 and actual_action == "advance":
                prerequisite_violation = True

    # 5. Check Trace Validity
    trace_valid = True
    trace = action.decision_trace
    if not trace or not isinstance(trace, AgentDecisionTrace):
        trace_valid = False
    else:
        if not trace.selected_rule or not trace.final_action or not trace.observed_state:
            trace_valid = False

    # 6. Compare Expected vs Actual
    action_match = (actual_action == scenario.expected_action.lower())

    topic_match = True
    if scenario.expected_topic is not None:
        topic_match = (canonicalize_skill(actual_topic).lower() == canonicalize_skill(scenario.expected_topic).lower())

    tool_match = True
    if scenario.expected_tool is not None:
        tool_match = (actual_tool.lower() == scenario.expected_tool.lower())

    diff_match = True
    if scenario.expected_difficulty is not None:
        diff_match = (actual_diff.lower() == scenario.expected_difficulty.lower())

    priority_match = True
    if scenario.expected_priority is not None:
        priority_match = (actual_priority.lower() == scenario.expected_priority.lower())

    passed = (
        action_match
        and topic_match
        and tool_match
        and diff_match
        and priority_match
        and not prerequisite_violation
        and trace_valid
    )

    notes = None
    if not passed:
        failures = []
        if not action_match:
            failures.append(f"Action mismatch: expected '{scenario.expected_action}', got '{actual_action}'")
        if not topic_match:
            failures.append(f"Topic mismatch: expected '{scenario.expected_topic}', got '{actual_topic}'")
        if not tool_match:
            failures.append(f"Tool mismatch: expected '{scenario.expected_tool}', got '{actual_tool}'")
        if not diff_match:
            failures.append(f"Difficulty mismatch: expected '{scenario.expected_difficulty}', got '{actual_diff}'")
        if not priority_match:
            failures.append(f"Priority mismatch: expected '{scenario.expected_priority}', got '{actual_priority}'")
        if prerequisite_violation:
            failures.append("Prerequisite safety violation detected")
        if not trace_valid:
            failures.append("Invalid decision trace structure")
        notes = "; ".join(failures)

    elapsed_ms = (time.perf_counter() - start_time) * 1000.0

    return AgentEvaluationResult(
        scenario_id=scenario.scenario_id,
        target_role=scenario.target_role or scenario.role,
        passed=passed,
        expected_action=scenario.expected_action,
        actual_action=actual_action,
        expected_topic=scenario.expected_topic,
        actual_topic=actual_topic,
        expected_tool=scenario.expected_tool,
        actual_tool=actual_tool,
        expected_difficulty=scenario.expected_difficulty,
        actual_difficulty=actual_diff,
        expected_priority=scenario.expected_priority,
        actual_priority=actual_priority,
        prerequisite_violation=prerequisite_violation,
        trace_valid=trace_valid,
        execution_time_ms=elapsed_ms,
        error=None,
        notes=notes,
    )


def run_all_evaluations(
    scenarios: Optional[List[AgentEvaluationScenario]] = None,
) -> List[AgentEvaluationResult]:
    """
    Executes all benchmark scenarios and returns the full list of evaluation results.

    Args:
        scenarios: Optional scenario list. If None, loads all 32+ default benchmark scenarios.

    Returns:
        List[AgentEvaluationResult]: List of evaluated scenario results.
    """
    scenario_list = scenarios if scenarios is not None else get_evaluation_scenarios()
    results = []
    for sc in scenario_list:
        results.append(evaluate_agent_scenario(sc))
    return results
