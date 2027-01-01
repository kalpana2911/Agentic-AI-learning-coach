"""
Deterministic Evaluation Report Generator.

Formats scenario evaluation results and quality metrics into a clean,
structured Markdown report.
"""
from typing import List, Dict, Any, Optional
from models.schemas import AgentEvaluationResult, EvaluationMetricsSummary


def generate_evaluation_report(
    results: List[AgentEvaluationResult],
    metrics: EvaluationMetricsSummary,
) -> str:
    """
    Generates a structured Markdown report summarizing evaluation metrics and scenario results.

    Args:
        results: List of AgentEvaluationResult models.
        metrics: EvaluationMetricsSummary model.

    Returns:
        str: Formatted Markdown string.
    """
    lines = [
        "# Agent Evaluation & Quality Benchmark Report",
        "",
        "## Executive Summary & Quality KPIs",
        f"- **Total Scenarios Evaluated**: `{metrics.total_scenarios}`",
        f"- **Passed Scenarios**: `{metrics.passed_scenarios}` ({metrics.routing_accuracy_pct:.1f}%)",
        f"- **Failed Scenarios**: `{metrics.failed_scenarios}`",
        f"- **Prerequisite Safety Rate**: `{metrics.prerequisite_safety_rate_pct:.1f}%`",
        f"- **Trace Validity Rate**: `{metrics.trace_validity_rate_pct:.1f}%`",
        f"- **Tool Selection Accuracy**: `{metrics.tool_selection_accuracy_pct:.1f}%`",
        f"- **Difficulty Assignment Accuracy**: `{metrics.difficulty_accuracy:.1f}%`",
        f"- **Priority Assignment Accuracy**: `{metrics.priority_accuracy:.1f}%`",
        "",
        "## Quality & Safety Metrics Table",
        "| Metric | Score | Status |",
        "|---|---|---|",
        f"| Routing Accuracy | {metrics.routing_accuracy_pct:.1f}% | {'🟢 Optimal' if metrics.routing_accuracy_pct >= 95 else '🟡 Acceptable'} |",
        f"| Tool Selection Accuracy | {metrics.tool_selection_accuracy_pct:.1f}% | {'🟢 Optimal' if metrics.tool_selection_accuracy_pct >= 95 else '🟡 Acceptable'} |",
        f"| Prerequisite Safety | {metrics.prerequisite_safety_rate_pct:.1f}% | {'🟢 Zero Violations' if metrics.prerequisite_safety_rate_pct == 100 else '🔴 Violations'} |",
        f"| Decision Trace Validity | {metrics.trace_validity_rate_pct:.1f}% | {'🟢 Valid' if metrics.trace_validity_rate_pct == 100 else '🟡 Warning'} |",
        f"| Safe Termination Rate | {metrics.safe_termination_rate_pct:.1f}% | {'🟢 Safe' if metrics.safe_termination_rate_pct >= 95 else '🟡 Warning'} |",
        f"| Progress Rate | {metrics.progress_rate:.1f}% | 📈 Measured |",
        f"| Readiness Improvement Rate | {metrics.readiness_improvement_rate:.1f}% | 🎯 Monitored |",
        "",
        "## Role-by-Role Benchmark Performance",
        "| Target Role | Scenarios | Passed | Accuracy |",
        "|---|---|---|---|",
    ]

    roles = ["Data Engineer", "Data Analyst", "ML Engineer", "Backend Developer", "AI Engineer"]
    for role in roles:
        role_results = [r for r in results if (r.target_role == role or f"_{role[:2].upper()}_" in r.scenario_id)]
        if role_results:
            role_pass = sum(1 for r in role_results if r.passed)
            role_acc = (role_pass / len(role_results)) * 100.0
            lines.append(f"| **{role}** | {len(role_results)} | {role_pass} | {role_acc:.1f}% |")

    lines.extend([
        "",
        "## Detailed Benchmark Scenario Results",
        "| Scenario ID | Expected Action | Actual Action | Expected Topic | Actual Topic | Status | Notes |",
        "|---|---|---|---|---|---|---|",
    ])

    for r in results:
        status_icon = "✅ PASS" if r.passed else "❌ FAIL"
        exp_top = r.expected_topic or "—"
        act_top = r.actual_topic or "—"
        note = r.notes or "—"
        lines.append(
            f"| `{r.scenario_id}` | `{r.expected_action}` | `{r.actual_action}` | {exp_top} | {act_top} | {status_icon} | {note} |"
        )

    lines.append("")
    lines.append("---")
    lines.append("*Generated deterministically by the Agentic Evaluation Engine.*")

    return "\n".join(lines)
