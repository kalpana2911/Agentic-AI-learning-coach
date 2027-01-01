---
name: agentic-coach-workflows
description: >-
  Guides development, testing, execution, and debugging of the Agentic AI Learning Coach core workflows,
  LangGraph cyclic state graph, deterministic decision engine, and adaptive evaluation feedback loops.
---

# Agentic AI Learning Coach Workflows

This skill provides operational workflows and architectural guidance for developing, testing, and running the core LangGraph-powered **Agentic AI Personalized Learning & Skill-Gap Coach**.

---

## 🏛️ System Architecture Overview

The system implements a true **closed-loop autonomous agent** that observes learner state, evaluates prerequisite dependencies, selects deterministic educational actions, executes tools, assesses competency, and adapts curriculum dynamically.

```
       Learner Profile (Claimed Skills, Target Role, Hours/Day)
                                 │
                                 ▼
                     Role Benchmark Analysis
              (Curated Core & Secondary Skill Graphs)
                                 │
                                 ▼
                    Skill Gap & DAG Validation
                    (Claimed ≠ Validated Rule)
                                 │
                                 ▼
                    Deterministic Router Engine
                 (Rule 1-6 Precedence Evaluation)
                                 │
                                 ▼
                    Next Best Educational Action
          (Learn / Quiz / Practice / Revise / Advance)
                                 │
                                 ▼
                   Targeted Diagnostic Assessment
                  (3-Question Rubric Evaluation)
                                 │
                                 ▼
                    Adaptive Learning Adaptation
             (Re-score, Prerequisite Remediation, Plan Update)
                                 │
                                 ▼
                  Role Readiness Recalculation
                    (0.0% → 100.0% Evidence Score)
                                 │
                                 ▼
                   ACID SQLite State Persistence
```

---

## 🔄 Core LangGraph Cyclic Workflow

- **State Schema**: Defined in `agent/state.py` (`AgentState`). Key fields include `user_profile`, `role_requirements`, `skill_gaps`, `learning_plan`, `current_topic`, `quiz`, `progress`, `skill_validations`, `readiness_result`, `selected_action`, `decision_trace`, and `human_checkpoint`.
- **Graph Compilation**: Located in `agent/graph.py` via `build_autonomous_learning_graph()` and `build_assessment_progress_graph()`.
- **Execution Loop**:
  ```python
  from agent.graph import run_autonomous_learning_loop
  final_state = run_autonomous_learning_loop(initial_state, max_iterations=10, db_path=db_path, user_id=user_id)
  ```

---

## 🧭 Deterministic Decision Matrix (Rule Precedence)

All routing decisions are executed deterministically in `agent/router.py` to prevent LLM hallucinations:

1. **Rule 1 — Unvalidated Claimed Foundation**: If a learner claims a prerequisite foundation skill (e.g. Python, SQL) without verified assessment scores, route to diagnostic assessment (`quiz` or `learn`).
2. **Rule 2 — Prerequisite Incomplete**: If a target skill has unmastered prerequisites in the DAG, redirect immediately to the prerequisite skill.
3. **Rule 3 — Failed Assessment Remediation**: If an assessment score is `< 7.0/10.0`, route to `practice` or `revise` and inject remedial exercises via MCP.
4. **Rule 4 — Next Missing Core Skill**: If prerequisites are satisfied, advance to the next unvalidated core skill in the role's canonical learning order.
5. **Rule 5 — Capstone Project & Multi-Source Validation**: Once all core skills reach $\ge 7.0$, route to practical GitHub repository evaluation or mock interview.
6. **Rule 6 — All Core Skills Mastered**: When role readiness reaches 100%, trigger final certification and milestone completion.

---

## 🧪 Testing & Verification Workflows

```bash
# 1. Run all unit and integration tests
python -m pytest

# 2. Run specific workflow test suites
python -m pytest tests/test_autonomous_loop.py
python -m pytest tests/test_agent_router.py
python -m pytest tests/test_readiness.py

# 3. Verify clean bytecode compilation
python -m compileall -q agent tools models database utils evaluation
```

---

## 🛡️ Safety & Human-in-the-Loop Policies

- The agent orchestrates curriculum, fetches exercises, and pre-populates assessments.
- **Never fabricate scores**: When user answers are required, the agent sets `human_checkpoint="awaiting_quiz_submission"` and safely yields control back to the learner.
- State is atomically snapshot in SQLite via `database/database.py` with ACID transaction guarantees.
