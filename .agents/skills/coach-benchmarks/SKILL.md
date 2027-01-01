---
name: coach-benchmarks
description: >-
  Executes, evaluates, and extends the 32-scenario headless benchmark evaluation suite for the
  Agentic AI Learning Coach, auditing routing accuracy, tool selection, prerequisite safety, and latency.
---

# Agentic AI Coach Headless Benchmark Evaluation

This skill provides step-by-step instructions for executing, evaluating, and extending the built-in **32-scenario headless benchmark evaluation suite** for the Agentic AI Learning Coach.

---

## 🎯 Benchmark Objectives & Metrics

The benchmark suite rigorously verifies the agent's deterministic decision engine against 32 realistic enterprise scenarios spanning all 5 target roles (*Data Engineer*, *Data Analyst*, *ML Engineer*, *Backend Developer*, *AI Engineer*).

| Metric | Target | Formula / Description |
| :--- | :---: | :--- |
| **Routing Accuracy** | `100.0%` | Correct `action_type` selected across all 32 deterministic edge cases |
| **Tool Selection Accuracy** | `100.0%` | Proper tool dispatched (`generate_quiz`, `recommend_resources`, `adapt_learning`) |
| **Prerequisite Safety Rate** | `100.0%` | Zero occurrences of advancing a learner before prerequisites are mastered |
| **Decision Trace Validity** | `100.0%` | Trace contains valid `rule_applied`, `reasoning`, `priority`, and `timestamp` |
| **Decision Latency** | `< 1.0 ms` | Average execution time per deterministic routing evaluation |

---

## 🚀 Running the Benchmarks

### Option A: Headless Execution via Python

```python
from evaluation.benchmark import load_evaluation_scenarios
from evaluation.evaluator import run_agent_evaluation, generate_evaluation_markdown_report

# 1. Load the 32 curated scenarios
scenarios = load_evaluation_scenarios()

# 2. Run deterministic evaluation
result = run_agent_evaluation(scenarios)

# 3. Print summary metrics
print(f"Total Scenarios Evaluated: {result.summary.total_scenarios}")
print(f"Routing Accuracy:          {result.summary.routing_accuracy_percentage:.1f}%")
print(f"Prerequisite Safety Rate:  {result.summary.prerequisite_safety_rate_percentage:.1f}%")
print(f"Average Decision Latency:  {result.summary.average_latency_ms:.3f} ms")

# 4. Generate markdown report
report_md = generate_evaluation_markdown_report(result)
```

### Option B: Pytest Test Suite

```bash
python -m pytest tests/test_agent_evaluation.py -v
```

### Option C: Live Streamlit UI (Tab 7)

1. Open the running Streamlit web application at [http://localhost:8501](http://localhost:8501).
2. Switch to **Tab 7: `📊 Observability & Evaluation`**.
3. Click **`▶️ Run Agent Evaluation`**.
4. View the KPI metrics cards, scenario breakdowns, and click **`📥 Download Full Evaluation Report (.md)`**.

---

## ➕ Adding New Evaluation Scenarios

Scenarios are defined in `evaluation/scenarios.py` using `AgentEvaluationScenario`:

```python
from models.schemas import AgentEvaluationScenario, UserProfile

new_scenario = AgentEvaluationScenario(
    scenario_id="SCENARIO_33",
    name="AI Engineer RAG Prerequisites Check",
    description="Learner claiming LangChain must validate Python and REST APIs first.",
    target_role="AI Engineer",
    current_skills=["LangChain"],
    validated_skills=[],
    quiz_scores={},
    expected_action="learn",
    expected_target_skill="Python",
    expected_rule_applied="Rule 1: Unvalidated Claimed Foundation",
    category="prerequisite_safety",
)
```
