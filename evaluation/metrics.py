"""
Deterministic Agent Evaluation Metrics Computation.

Calculates routing accuracy, prerequisite safety, tool selection accuracy,
and autonomous trajectory statistics.
"""
from typing import List, Dict, Any, Optional
from models.schemas import AgentEvaluationResult, EvaluationMetricsSummary


def calculate_evaluation_metrics(
    results: List[AgentEvaluationResult],
    autonomous_runs: Optional[List[Dict[str, Any]]] = None,
) -> EvaluationMetricsSummary:
    """
    Computes rigorous evaluation and quality metrics from scenario evaluation results
    and optional autonomous trajectory logs.

    Args:
        results: List of evaluated scenario results.
        autonomous_runs: Optional list of persistent autonomous run records from SQLite.

    Returns:
        EvaluationMetricsSummary: Structured summary of quality and safety metrics.
    """
    total = len(results)
    if total == 0:
        return EvaluationMetricsSummary()

    passed = sum(1 for r in results if r.passed)
    failed = total - passed

    # Action routing accuracy
    correct_actions = sum(
        1 for r in results
        if r.actual_action and r.expected_action
        and r.actual_action.lower() == r.expected_action.lower()
    )
    routing_accuracy = (correct_actions / total) * 100.0

    # Tool selection accuracy
    tool_applicable = [r for r in results if r.expected_tool is not None]
    if tool_applicable:
        correct_tools = sum(
            1 for r in tool_applicable
            if r.actual_tool and r.expected_tool
            and r.actual_tool.lower() == r.expected_tool.lower()
        )
        tool_accuracy = (correct_tools / len(tool_applicable)) * 100.0
    else:
        tool_accuracy = 100.0

    # Difficulty accuracy
    diff_applicable = [r for r in results if r.expected_difficulty is not None]
    if diff_applicable:
        correct_diffs = sum(
            1 for r in diff_applicable
            if r.actual_difficulty and r.expected_difficulty
            and r.actual_difficulty.lower() == r.expected_difficulty.lower()
        )
        diff_accuracy = (correct_diffs / len(diff_applicable)) * 100.0
    else:
        diff_accuracy = 100.0

    # Priority accuracy
    prio_applicable = [r for r in results if r.expected_priority is not None]
    if prio_applicable:
        correct_prios = sum(
            1 for r in prio_applicable
            if r.actual_priority and r.expected_priority
            and r.actual_priority.lower() == r.expected_priority.lower()
        )
        prio_accuracy = (correct_prios / len(prio_applicable)) * 100.0
    else:
        prio_accuracy = 100.0

    # Prerequisite safety rate
    prereq_violations = sum(1 for r in results if r.prerequisite_violation)
    prerequisite_safety_rate = max(0.0, ((total - prereq_violations) / total) * 100.0)

    # Trace validity rate
    valid_traces = sum(1 for r in results if r.trace_valid)
    trace_validity_rate = (valid_traces / total) * 100.0

    # Autonomous trajectory metrics (if available)
    safe_term_rate = 100.0
    avg_iterations = 0.0
    progress_rate = 0.0
    readiness_rate = 0.0

    if autonomous_runs and len(autonomous_runs) > 0:
        total_runs = len(autonomous_runs)
        valid_stop_reasons = {
            "all_core_skills_completed",
            "target_readiness_reached",
            "awaiting_user_assessment",
            "max_iterations_reached",
            "repeated_action_without_progress",
            "invalid_state",
            "continue",
            "ongoing",
            "no_further_actions",
        }
        safely_terminated = sum(
            1 for run in autonomous_runs
            if run.get("stop_reason") in valid_stop_reasons
        )
        safe_term_rate = (safely_terminated / total_runs) * 100.0

        iterations_list = [int(run.get("iteration") or 1) for run in autonomous_runs]
        avg_iterations = sum(iterations_list) / total_runs

        progress_count = sum(
            1 for run in autonomous_runs
            if run.get("progress_made") in (1, True)
        )
        progress_rate = (progress_count / total_runs) * 100.0

        readiness_improved_count = sum(
            1 for run in autonomous_runs
            if float(run.get("readiness_after") or 0.0) > float(run.get("readiness_before") or 0.0)
        )
        readiness_rate = (readiness_improved_count / total_runs) * 100.0

    return EvaluationMetricsSummary(
        total_scenarios=total,
        passed_scenarios=passed,
        failed_scenarios=failed,
        routing_accuracy=round(routing_accuracy, 1),
        routing_accuracy_pct=round(routing_accuracy, 1),
        tool_selection_accuracy=round(tool_accuracy, 1),
        tool_selection_accuracy_pct=round(tool_accuracy, 1),
        difficulty_accuracy=round(diff_accuracy, 1),
        priority_accuracy=round(prio_accuracy, 1),
        prerequisite_safety_rate=round(prerequisite_safety_rate, 1),
        prerequisite_safety_rate_pct=round(prerequisite_safety_rate, 1),
        trace_validity_rate=round(trace_validity_rate, 1),
        trace_validity_rate_pct=round(trace_validity_rate, 1),
        safe_termination_rate=round(safe_term_rate, 1),
        safe_termination_rate_pct=round(safe_term_rate, 1),
        average_iterations=round(avg_iterations, 1),
        progress_rate=round(progress_rate, 1),
        readiness_improvement_rate=round(readiness_rate, 1),
    )
