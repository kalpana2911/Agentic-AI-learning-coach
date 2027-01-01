# 🎬 Portfolio & Interview Demonstration Guide

A structured 5–10 minute interactive walkthrough demonstrating the full capabilities of the **Agentic AI Personalized Learning & Skill-Gap Coach**.

---

## 🎯 Demo Objectives
1. Prove this is a true **stateful, closed-loop agentic system** (not just a basic chatbot).
2. Showcase the **deterministic decision engine** preventing hallucinations in educational routing.
3. Demonstrate **adaptive feedback loops** that dynamically adjust based on actual assessment scores.
4. Show **SQLite persistence**, **human-in-the-loop safety**, and the **32-scenario benchmark evaluation suite**.

---

## ⏱️ Step-by-Step 5–10 Minute Demo Script

```
   [00:00 - 01:00]  System Overview & Profile Analysis
         ↓
   [01:00 - 02:30]  Skill Gap Benchmark & Weekly Roadmap
         ↓
   [02:30 - 04:30]  Deterministic Router & Diagnostic Assessment
         ↓
   [04:30 - 06:00]  Adaptive Learning Feedback Loop & Readiness Recalculation
         ↓
   [06:00 - 07:30]  Closed-Loop Autonomous Agent Execution
         ↓
   [07:30 - 09:00]  Observability & 32-Scenario Headless Benchmark
```

---

### Step 1: Launch & System Health (00:00 - 01:00)
1. Launch the application:
   ```bash
   streamlit run app.py
   ```
2. **Highlight Sidebar**:
   - Point out the **`v1.0.0 • Production Ready`** badge.
   - Point out the **`🟢 System Online & Healthy`** status indicator verified by `utils/health.py`.
   - Expand the **`ℹ️ About & Architecture`** section displaying 330 passing tests and the 100% deterministic decision engine.

---

### Step 2: Ingest Candidate Profile (01:00 - 02:00)
1. Under **New / Edit Profile** in the sidebar:
   - **Full Name**: `Rahul`
   - **Current Skills**: `Python, SQL, Git`
   - **Experience Level**: `Fresher`
   - **Target Role**: `Data Engineer`
   - **Study Hours / Day**: `2.0`
   - **Target Duration**: `8 Weeks`
2. Click **`🚀 Analyze My Profile`**.
3. **Show Tab 1: `📋 Profile & Insight`**:
   - Point out the AI Coach Insight synthesizing Rahul's claimed competencies, priority skill gaps, and strategic advice.
   - Mention that data is automatically written to SQLite with user ID generated.

---

### Step 3: Curated Skill Gaps & Personalized Roadmap (02:00 - 03:00)
1. **Switch to Tab 2: `🎯 Skill Gaps`**:
   - Emphasize the core architectural principle: **`CLAIMED ≠ VALIDATED`**.
   - Show that although Rahul claimed `Python` and `SQL`, their verified status is `Claimed (0.0/10.0)` and Role Readiness starts at `0.0%`.
   - Show missing core skills (`ETL`, `Apache Spark`, `Data Warehousing`, `Data Modeling`).
2. **Switch to Tab 3: `🗺️ Learning Plan`**:
   - Show the customized 8-week curriculum with weekly learning objectives, estimated hours, and hands-on practice tasks.

---

### Step 4: Next Best Action & Diagnostic Assessment (03:00 - 04:30)
1. **Switch to Tab 5: `🔄 Adaptive AI Action`**:
   - Point out the **Next Best Action** card: `LEARN: Python (Easy)`.
   - Expand the **Agent Decision Trace**:
     - Rule Applied: `Rule 1: Unvalidated Claimed Foundation`
     - Deterministic Reasoning: `Foundation skill Python claimed but requires diagnostic assessment validation before advancing.`
     - Timestamp, priority, and factors audited.
2. **Switch to Tab 4: `🧠 Diagnostic Assessment`**:
   - Notice the assessment quiz generated for `Python`.
   - Complete the 3 multiple-choice questions (select correct answers).
   - Click **`Submit Assessment for AI Evaluation`**.

---

### Step 5: Adaptive Evaluation & Readiness Recalculation (04:30 - 06:00)
1. **View Assessment Results**:
   - Score: $\ge 8.0/10.0$ (`8.5/10 - High Competency`).
   - Detailed per-question rubric grading with correct answers and explanations.
2. **Show Adaptive Decision**:
   - Transition: `PROGRESS` $\to$ `Skill Validated`.
3. **Switch to Tab 6: `📈 Progress & Readiness`**:
   - Point out that `Python` has now flipped from `Claimed` to **`Validated`**.
   - Role Readiness has increased from **`0.0%` $\to$ `16.7%`**.
   - Show the persistent progress history table.

---

### Step 6: Closed-Loop Autonomous Agent (06:00 - 07:30)
1. In the sidebar, toggle **`Enable Autonomous Mode`**.
2. Notice the top banner and metrics:
   - *Loop Iteration*, *Role Readiness*, *Validated Skills*, *Loop Status*.
3. Click **`▶️ Run Autonomous Agent Step`**:
   - Observe the agent automatically cycle:
     $$\text{Observe State} \longrightarrow \text{Select Next Best Action (SQL)} \longrightarrow \text{Fetch Resources} \longrightarrow \text{Prepare Assessment}$$
   - Notice the agent pauses with status `Awaiting User Assessment` (**Human-in-the-Loop Safeguard**).
4. Take the `SQL` quiz, submit, and click **`▶️ Run Autonomous Agent Step`** again.
   - The agent observes SQL is now validated and automatically moves to `ETL`.
5. Expand **`📜 Autonomous Run History`** to show the chronologically recorded audit trail in SQLite.

---

### Step 7: Headless Benchmark Suite & Observability (07:30 - 09:00)
1. **Switch to Tab 7: `📊 Observability & Evaluation`**:
2. Click **`▶️ Run Agent Evaluation`**:
   - Executes 32 realistic deterministic test scenarios across all 5 roles in sub-second time.
3. Review the live KPIs:
   - **Routing Accuracy**: `100.0%`
   - **Tool Selection Accuracy**: `100.0%`
   - **Prerequisite Safety Rate**: `100.0%`
   - **Decision Trace Validity Rate**: `100.0%`
   - **Average Latency**: `< 0.5 ms`
4. Show the **Scenario Breakdown Table** and click **`📥 Download Full Evaluation Report (.md)`**.

---

## 💡 Key Talking Points for Interviews
1. **Why LangGraph?**
   - Enables cyclic graphs with typed state (`AgentState`), allowing loops that traditional DAGs cannot handle.
2. **Why Pure Deterministic Routing?**
   - Using an LLM to decide whether a student knows Python before learning Spark is prone to hallucination, non-determinism, and unnecessary latency. Business rules should be deterministic code; LLMs should generate educational content.
3. **How is state persisted?**
   - SQLite with ACID batch transactions (`with get_db_connection()`) and foreign key constraints, ensuring zero data loss across container restarts.
4. **How are safety and human-in-the-loop handled?**
   - The agent orchestrates materials and prepares assessments, but never fabricates learner scores. It halts safely and waits for human input.
