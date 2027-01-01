---
name: demo-walkthrough
description: >-
  Guides conducting the 5-10 minute portfolio and interview walkthrough of the Agentic AI Learning Coach,
  demonstrating the closed-loop agent, Claimed ≠ Validated principle, and adaptive roadmap.
---

# Agentic AI Learning Coach Portfolio & Interview Walkthrough

This skill guides engineering portfolio demonstrations and technical interviews for the **Agentic AI Personalized Learning & Skill-Gap Coach**.

---

## ⏱️ 5–10 Minute Demo Script

```
   [00:00 - 01:00]  System Architecture & Health Verification
         ↓
   [01:00 - 02:30]  Candidate Profile Ingestion & Skill Gap Benchmark
         ↓
   [02:30 - 04:30]  Deterministic Router & Diagnostic Assessment
         ↓
   [04:30 - 06:00]  Adaptive Feedback Loop & Readiness Recalculation
         ↓
   [06:00 - 07:30]  Closed-Loop Autonomous Agent Execution
         ↓
   [07:30 - 09:00]  Observability & 32-Scenario Headless Benchmark
```

---

## 🎯 Step-by-Step Execution Runbook

### Step 1: Launch & System Health (00:00 - 01:00)
1. Verify the app is running at `http://localhost:8501`:
   ```bash
   streamlit run app.py
   ```
2. Highlight the sidebar **`v1.0.0 • Production Ready`** badge.
3. Highlight the **`🟢 System Online & Healthy`** status badge checked via `utils/health.py`.
4. Open the **`ℹ️ About & Architecture`** expander showing **330 passing tests** and 0 hallucinations.

### Step 2: Profile Ingestion (Candidate: Rahul) (01:00 - 02:00)
1. In the sidebar under **New / Edit Profile**:
   - **Full Name**: `Rahul`
   - **Current Skills**: `Python, SQL, Git`
   - **Experience Level**: `Fresher`
   - **Target Role**: `Data Engineer`
   - **Study Hours / Day**: `2.0`
   - **Target Duration**: `8 Weeks`
2. Click **`🚀 Analyze My Profile`**.
3. Point out **Tab 1: `📋 Profile & Insight`**: AI strategic advice synthesized from claimed competencies.

### Step 3: Skill Gaps & Roadmap (02:00 - 03:00)
1. Switch to **Tab 2: `🎯 Skill Gaps`**:
   - Highlight the architectural core principle: **`CLAIMED ≠ VALIDATED`**.
   - Show that despite claiming Python and SQL, initial Role Readiness is **`0.0%`**.
   - Show missing core competencies: `ETL`, `Apache Spark`, `Data Warehousing`, `Data Modeling`.
2. Switch to **Tab 3: `🗺️ Learning Plan`**:
   - Display the customized 8-week curriculum with weekly learning milestones.

### Step 4: Next Best Action & Diagnostic Assessment (03:00 - 04:30)
1. Switch to **Tab 5: `🔄 Adaptive AI Action`**:
   - Show the **Next Best Action**: `LEARN: Python (Easy)`.
   - Expand the **Agent Decision Trace**:
     - Rule Applied: `Rule 1: Unvalidated Claimed Foundation`.
     - Reasoning: Foundation skill Python requires diagnostic validation before advancing.
2. Switch to **Tab 4: `🧠 Diagnostic Assessment`**:
   - Complete the 3-question diagnostic quiz for Python.
   - Click **`Submit Assessment for AI Evaluation`**.

### Step 5: Adaptive Evaluation & Readiness Recalculation (04:30 - 06:00)
1. View Rubric Evaluation: Score $\ge 8.0/10.0$ (`High Competency`).
2. Show Adaptive Decision: Transition `PROGRESS` $\to$ `Skill Validated`.
3. Switch to **Tab 6: `📈 Progress & Readiness`**:
   - `Python` flipped to **`Validated`**.
   - Role Readiness jumped from **`0.0%` $\to$ `16.7%`**.

### Step 6: Autonomous Agent Execution (06:00 - 07:30)
1. Toggle **`Enable Autonomous Mode`** in the sidebar.
2. Click **`▶️ Run Autonomous Agent Step`**.
3. Observe the cycle:
   $$\text{Observe State} \longrightarrow \text{Select Next Best Action (SQL)} \longrightarrow \text{Fetch Resources} \longrightarrow \text{Prepare Quiz}$$
4. Observe the safe stop at `Awaiting User Assessment` (**Human-in-the-Loop Safeguard**).

### Step 7: Headless Benchmark Suite (07:30 - 09:00)
1. Switch to **Tab 7: `📊 Observability & Evaluation`**.
2. Click **`▶️ Run Agent Evaluation`** (32 enterprise scenarios executed in $< 500\text{ ms}$).
3. Review KPIs: `100.0% Routing Accuracy`, `100.0% Prerequisite Safety Rate`.
4. Click **`📥 Download Full Evaluation Report (.md)`**.

---

## 💡 Key Talking Points for Interviews

1. **Why LangGraph?**
   - Traditional DAGs cannot loop. LangGraph enables cyclic state graphs with typed state (`AgentState`) for continuous observation, adaptation, and refinement.
2. **Why Deterministic Routing instead of pure LLM prompting?**
   - Routing learners based on prerequisites is business logic. Delegating prerequisite safety to an LLM introduces hallucination risk and latency. Deterministic code guarantees 100% safety; LLMs excel at generating personalized explanations and content.
3. **How is state persisted?**
   - SQLite with ACID batch transactions (`with get_db_connection()`) and foreign keys, ensuring zero data loss across container restarts.
4. **How are safety and human-in-the-loop handled?**
   - The agent orchestrates learning materials and sets up assessments, but never fabricates scores. It halts safely and waits for human input.
