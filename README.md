# 🤖 Agentic AI Personalized Learning & Skill-Gap Coach

[![Python Version](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/frontend-Streamlit-FF4B4B.svg)](https://streamlit.io/)
[![LangGraph](https://img.shields.io/badge/orchestration-LangGraph-orange.svg)](https://github.com/langchain-ai/langgraph)
[![Tests Passing](https://img.shields.io/badge/tests-330%20passed%20%7C%200%20failed-brightgreen.svg)](https://pytest.org/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

> **Portfolio Summary**: An enterprise-grade, closed-loop **Agentic AI Learning Coach** that autonomously observes learner state, reasons over skill gaps and prerequisite dependency graphs, selects the next best educational action, executes specialized tools, evaluates diagnostic performance against deterministic rubrics, adapts the curriculum, persists progress to SQLite with ACID safety, and continuously measures validated role readiness.

---

## 🌐 Live Demo & Deployment

- **Official User Manual (PDF)**: Download the 6-page guide: [AI_Learning_Coach_User_Manual.pdf](file:///c:/Users/DELL/OneDrive/Desktop/Agentic%20Learning%20coach/AI_Learning_Coach_User_Manual.pdf)
- **Local Application Port**: `http://localhost:8501`
- **Docker Container**: `docker run -p 8501:8501 agentic-learning-coach`

---

## 📑 Table of Contents

- [1. Overview](#1-overview)
- [2. Problem Statement](#2-problem-statement)
- [3. Solution](#3-solution)
- [4. Why This is Agentic AI?](#4-why-this-is-agentic-ai)
- [5. Architecture](#5-architecture)
- [6. Technology Stack](#6-technology-stack)
- [7. Core System Components](#7-core-system-components)
- [8. Example Learner Journey (Candidate: Rahul)](#8-example-learner-journey-candidate-rahul)
- [9. Agent Decision Matrix](#9-agent-decision-matrix)
- [10. Safety & Human-in-the-Loop Policy](#10-safety--human-in-the-loop-policy)
- [11. Observability & Benchmark Evaluation](#11-observability--benchmark-evaluation)
- [12. Installation & Quickstart](#12-installation--quickstart)
- [13. Streamlit Cloud & Docker Deployment](#13-streamlit-cloud--docker-deployment)
- [14. Automated Testing](#14-automated-testing)
- [15. Project Structure](#15-project-structure)
- [16. Architectural Limitations & Roadmap](#16-architectural-limitations--roadmap)

---

## 1. Overview

The **Agentic AI Personalized Learning & Skill-Gap Coach** acts as an intelligent, autonomous technical mentor designed to bridge the gap between a candidate's current background and verified industry role benchmarks.

Unlike static learning management systems or passive chat wrappers, this platform:
- **Analyzes candidate profiles** (current skills, experience, study hours, target duration).
- **Identifies exact skill gaps** against curated industry benchmarks for 5 major technical roles (*Data Engineer*, *Data Analyst*, *ML Engineer*, *Backend Developer*, *AI Engineer*).
- **Understands prerequisite dependency graphs** (e.g., Python + SQL $\to$ ETL $\to$ Apache Spark $\to$ Data Warehousing).
- **Creates personalized, milestone-driven learning plans**.
- **Recommends curated, high-yield learning resources** matched to the learner's skill level.
- **Generates targeted diagnostic assessments** with deterministic rubric evaluations.
- **Adapts curriculum dynamically** (Revision, Practice, Advance, Master) based on assessment scores.
- **Tracks validated progress vs. claimed skills** (*`Claimed ≠ Validated`*).
- **Calculates mathematical Role Readiness** ($0.0 - 100.0\%$).
- **Orchestrates autonomous closed-loop learning cycles**.
- **Persists state across sessions** using transactional SQLite storage.
- **Evaluates its own agent decisions** through a built-in 32-scenario headless benchmark suite.

---

## 2. Problem Statement

Self-directed engineers and career switchers face recurring bottlenecks:
1. **Ambiguous Skill Requirements**: Job descriptions are broad and buzzword-heavy; candidates do not know which competencies are core must-haves versus secondary nice-to-haves.
2. **Missing Prerequisite Understanding**: Beginners frequently jump into advanced frameworks (e.g., Apache Spark, LangChain, RAG Systems) before mastering foundational prerequisites (e.g., Python, SQL, REST APIs).
3. **Information Overload**: Countless fragmented tutorials without clear practical tasks or weekly milestones.
4. **False Competency ("Claimed $\ne$ Validated")**: Claiming a skill on a resume does not equal operational competency in technical interviews.
5. **Lack of Adaptive Guidance**: Static courses treat all students identically regardless of test performance.

---

## 3. Solution

The system solves these challenges through a unified, stateful feedback loop:

```
Learner Profile
      ↓
Role Requirements (Curated Benchmarks)
      ↓
Skill Gap Analysis (Claimed vs Missing)
      ↓
Dependency Analysis (Prerequisite Graph Validation)
      ↓
Personalized Learning Plan (Weekly Modules & Tasks)
      ↓
Resource Recommendation (Curated Tutorials & Docs)
      ↓
Assessment (Targeted 3-Question Diagnostic Quizzes)
      ↓
Adaptive Learning (Score-Driven Recalibration)
      ↓
Progress Tracking (Scores, Attempt Counts, Status)
      ↓
Readiness Calculation (Weighted Mathematical Index)
      ↓
Next Best Action (Deterministic Router Decision)
      ↓
Autonomous Agent Loop (Orchestration & State Persistence)
```

---

## 4. Why This is Agentic AI?

Traditional AI learning assistants operate as passive chatbots:
$$\text{User} \longrightarrow \text{Prompt} \longrightarrow \text{LLM} \longrightarrow \text{Static Text Response}$$

This application is fundamentally **Agentic**: it maintains an observable state machine, executes deterministic decision policies, delegates tasks to specialized tools, and autonomously orchestrates the learner's journey in a closed loop:

$$\text{OBSERVE} \longrightarrow \text{DECIDE} \longrightarrow \text{SELECT TOOL} \longrightarrow \text{EXECUTE} \longrightarrow \text{ASSESS} \longrightarrow \text{ADAPT} \longrightarrow \text{TRACK} \longrightarrow \text{PERSIST} \longrightarrow \text{OBSERVE AGAIN}$$

### Key Agentic Capabilities:
1. **Dynamic Action Determination**:
   The agent dynamically selects between:
   - `LEARN`: Introduce new core skills when prerequisites are validated.
   - `PRACTICE`: Reinforce concepts through hands-on exercises when scores fall in the $4.0 - 6.9$ range.
   - `REVISE`: Drop to foundational materials when scores fall below $4.0$.
   - `QUIZ`: Generate diagnostic assessments to evaluate unverified competencies.
   - `ADVANCE`: Graduate learner to higher-difficulty topics upon scoring $7.0 - 8.9$.
   - `COMPLETE`: Recommend Capstone Integration Portfolio projects upon achieving $100.0\%$ core validation.
2. **Pure Deterministic Business Logic**:
   Routing decisions, prerequisite enforcement, and readiness calculations are **100% deterministic code**—guaranteeing **zero LLM hallucinations** in educational decision-making.
3. **Targeted LLM Utilization**:
   LLMs (via OpenRouter) are strictly utilized for creative generation tasks (quiz questions, qualitative profile insights) under bounded retries and timeouts.
4. **Human-in-the-Loop Assessment Boundary**:
   The agent orchestrates study resources and prepares quizzes, but **never fabricates learner answers**. It halts safely with `stop_reason = "awaiting_user_assessment"` until the learner genuinely submits their answers.

---

## 5. Architecture

```mermaid
flowchart TD
    U[User / Candidate] --> UI[Streamlit UI - 10 Tabs]

    UI --> LOOP[Autonomous Learning Loop]

    LOOP --> OBS[Observe State]
    OBS --> ROUTER[Deterministic Agent Router]

    ROUTER --> EXEC[Tool Executor]

    EXEC --> TOOLS[Learning / Quiz / Course Tools]
    EXEC --> MCP[Model Context Protocol - FastMCP Layer]
    EXEC --> LLM[OpenRouter LLM]

    TOOLS --> ASSESS[Assessment Engine - Sub-ms Evaluation]
    MCP --> COURSES[Verified 82-Course Catalog]
    LLM --> ASSESS

    ASSESS --> ADAPT[Adaptive Learning Engine]
    ADAPT --> PROGRESS[Progress Tracking]
    PROGRESS --> READY[Role Readiness Index]

    READY --> DB[(SQLite ACID Database)]

    DB --> OBS

    ROUTER --> TRACE[Decision Trace Log]
    TRACE --> EVAL[Agent Evaluation & Monitoring]
```

---

## 6. Technology Stack

- **Frontend & Dashboard**: [Streamlit](https://streamlit.io/) (10 specialized interactive tabs, sidebar state controls, real-time health indicator, in-app PDF manual download).
- **Agent Orchestration**: [LangGraph](https://github.com/langchain-ai/langgraph) & [LangChain](https://www.langchain.com/) (Cyclic state graphs and tool execution nodes).
- **Tool Standard**: Model Context Protocol (MCP) via FastMCP (Learning Resources MCP & GitHub Project Review MCP with in-process sub-millisecond execution).
- **LLM Integration**: OpenRouter API (`openai/gpt-4o-mini` with bounded retries and timeouts for qualitative generation).
- **Data Modeling & Validation**: [Pydantic v2](https://docs.pydantic.dev/) (Strict type constraints, field validators, and bounds checking).
- **Persistence Layer**: SQLite with parameterized queries, foreign keys, and atomic batch transaction context managers.
- **Testing & Quality Assurance**: [pytest](https://pytest.org/) (350+ automated test assertions, 100% pass rate).
- **Containerization**: Docker & Docker Compose (Python 3.11-slim, multi-layer caching, non-root paths).

---

## 7. Core System Components

| Component | File Path | Core Functionality |
|---|---|---|
| **Agent Router** | `agent/router.py` | 100% deterministic Next Best Action decision engine with prerequisite validation and decision trace generation. |
| **Tool Executor** | `agent/executor.py` | Dispatches tools based on router instructions (`resource_retrieval`, `quiz_generation`, `plan_modification`). |
| **Autonomous Loop** | `agent/loop.py` | Multi-iteration closed loop with repetition detection, stagnation safeguards, and safe termination conditions. |
| **State Validation** | `agent/validation.py` | Pre-execution defensive schema and bounds validator. |
| **Adaptive Policy** | `tools/adaptive_learning.py` | Score-based educational transitions (`<4.0` Revise, `4.0-6.9` Practice, `7.0-8.9` Advance, `9.0-10.0` Master). |
| **Readiness Engine** | `tools/learning_tools.py` | Mathematical role readiness scoring ($0.0 - 100.0\%$), weighting core vs. additional skills. |
| **Benchmark Suite** | `evaluation/` | 32 realistic test scenarios evaluating routing accuracy, tool selection, prerequisite safety, and trace validity. |
| **Database Manager** | `database/database.py` | SQLite schema management across 12 tables with ACID batch transactions and error rollbacks. |
| **Health Monitor** | `utils/health.py` | Deterministic system health check utility verifying database, datasets, and configuration without secret exposure. |

---

## 8. Example Learner Journey (Candidate: Rahul)

Let's trace candidate **Rahul**, an aspiring **Data Engineer**:

1. **Profile Ingestion**:
   - *Target Role*: `Data Engineer`
   - *Claimed Skills*: `Python, SQL, Git` | *Experience*: `Fresher`
   - *Initial State*: Role Readiness is **$0.0\%$** (*Claimed skills are unverified*).
2. **Step 1 — Foundation Assessment (Python)**:
   - Router detects unvalidated core skill `Python` $\to$ schedules `LEARN: Python (Easy)`.
   - Tool executor fetches curated documentation and generates a diagnostic quiz.
   - Rahul takes the assessment and scores **$8.5 / 10$**.
   - `Python` status flips to **`Validated`** $\to$ Readiness increases to **$16.7\%$**.
3. **Step 2 — SQL Assessment**:
   - Router observes `SQL` is claimed but unvalidated $\to$ selects `LEARN: SQL (Easy)`.
   - Rahul completes the quiz with **$9.0 / 10$** $\to$ Readiness increases to **$33.3\%$**.
4. **Step 3 — Bridging Core Gaps (ETL)**:
   - With Python and SQL validated, prerequisite checks pass for `ETL`.
   - Rahul studies ETL concepts, completes the assessment with **$8.0 / 10$** $\to$ Readiness rises to **$50.0\%$**.
5. **Step 4 — Advanced Distributed Systems (Apache Spark)**:
   - Prerequisite graph confirms ETL, SQL, and Python are validated $\to$ router selects `LEARN: Apache Spark (Medium)`.
   - Rahul scores **$8.0 / 10$** $\to$ Readiness rises to **$66.7\%$**.
6. **Step 5 — Full Mastery & Capstone Project**:
   - Rahul validates remaining core competencies (`Data Warehousing`, `Data Modeling`).
   - All 6 core skills are validated ($\ge 7.0/10$).
   - Autonomous loop concludes with `stop_reason = "all_core_skills_completed"`.
   - Next Best Action recommends the **Data Engineer End-to-End Capstone Portfolio Project**.

---

## 9. Agent Decision Matrix

The router enforces deterministic transitions based on diagnostic performance:

| Assessment Score | Agent Action | Educational Strategy | Execution Flow |
|---|---|---|---|
| **$0.0 - 3.9$** | `REVISION` | Foundational gap detected. Downgrades difficulty to Easy. | Recommends beginner tutorials before re-assessment. |
| **$4.0 - 6.9$** | `PRACTICE` | Conceptual understanding present; hands-on practice needed. | Dispatches practical exercises and coding tasks. |
| **$7.0 - 8.9$** | `PROGRESS` | Competency validated ($\ge 7.0$). Skill marked Validated. | Advances to next sequential core skill or higher difficulty. |
| **$9.0 - 10.0$** | `ADVANCED` | Mastery demonstrated. Full credit awarded. | Accelerates to advanced topics or capstone integration. |
| **Unmet Prereq** | `BLOCK` | Advanced skill requested before prerequisites are proven. | Redirects learner to complete prerequisite skill first. |
| **All Core $\ge 7.0$** | `COMPLETE` | Role readiness target achieved ($100.0\%$). | Recommends Capstone Integration Project. |

---

## 10. Safety & Human-in-the-Loop Policy

> [!IMPORTANT]
> **Zero Synthetic/Fabricated Learner Scores**:
> The autonomous agent schedules curricula, analyzes dependency graphs, and prepares quizzes, but **never auto-submits fake answers for the user**.
> 
> When an assessment is generated:
> 1. The loop pauses safely with `stop_reason = "awaiting_user_assessment"`.
> 2. The learner reads the questions and submits genuine answers through the Streamlit interface.
> 3. The deterministic answer evaluator grades the submission against reference rubrics.
> 4. The agent updates progress, recalculates readiness, and resumes autonomous execution.

---

## 11. Observability & Benchmark Evaluation

The application includes a built-in **32-Scenario Headless Benchmark Suite** evaluating the deterministic router against edge cases across all 5 roles.

### Benchmark Results
| Metric | Benchmark Target | Verified Result | Status |
|---|---|---|---|
| **Total Benchmark Scenarios** | $\ge 20$ | **32 scenarios** | Exceeded |
| **Routing Decision Accuracy** | $\ge 90.0\%$ | **100.0%** (32/32) | **Pass** |
| **Tool Selection Accuracy** | $\ge 90.0\%$ | **100.0%** (32/32) | **Pass** |
| **Prerequisite Safety Rate** | $100.0\%$ | **100.0%** (32/32) | **Pass** |
| **Decision Trace Validity** | $100.0\%$ | **100.0%** (32/32) | **Pass** |
| **Average Decision Latency** | $< 50\text{ ms}$ | **0.28 ms** | **Pass (<1ms)** |

Run benchmarks directly in Streamlit under **Tab 7: `📊 Observability & Evaluation`** or via CLI:
```bash
pytest -v tests/test_agent_evaluation.py
```

---

## 12. Installation & Quickstart

### Prerequisites
- **Python**: 3.11, 3.12, or 3.13
- **Git**
- **OpenRouter API Key** (for quiz generation and profile insights)

### Local Setup Instructions

1. **Clone the repository**:
   ```bash
   git clone https://github.com/your-username/agentic-learning-coach.git
   cd agentic-learning-coach
   ```

2. **Create and activate a virtual environment**:
   - On Windows (PowerShell):
     ```powershell
     python -m venv .venv
     .venv\Scripts\activate
     ```
   - On macOS/Linux:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install dependencies**:
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Configure environment credentials**:
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and add your OpenRouter credentials:
   ```env
   OPENROUTER_API_KEY=sk-or-v1-your-actual-api-key
   OPENROUTER_MODEL=openai/gpt-4o-mini
   ```

5. **Start the Streamlit application**:
   ```bash
   streamlit run app.py
   ```
   Open your browser at `http://localhost:8501`.

---

## 13. Streamlit Cloud & Docker Deployment

### Deploying to Streamlit Community Cloud

1. **Push repository to GitHub**:
   ```bash
   git add .
   git commit -m "feat: agentic learning coach portfolio release"
   git push origin main
   ```
2. **Connect to Streamlit Community Cloud**:
   - Navigate to [share.streamlit.io](https://share.streamlit.io) and click **"New app"**.
   - Select your repository, branch (`main`), and Main file path (`app.py`).
3. **Configure Secrets**:
   - Under **Advanced settings** $\to$ **Secrets**, paste:
     ```toml
     OPENROUTER_API_KEY = "your_openrouter_api_key"
     OPENROUTER_MODEL = "openai/gpt-4o-mini"
     ```
4. **Deploy**:
   - Click **Deploy!**. The app will install dependencies, initialize SQLite, and launch.

---

### Running with Docker (Container Deployment)

```bash
# Build container image
docker build -t agentic-learning-coach .

# Run container
docker run -d \
  -p 8501:8501 \
  -e OPENROUTER_API_KEY="your_openrouter_api_key" \
  -e OPENROUTER_MODEL="openai/gpt-4o-mini" \
  -v "$(pwd)/database:/app/database" \
  --name learning_coach_app \
  agentic-learning-coach
```

### Running with Docker Compose (Recommended for Local Dev)

```bash
docker-compose up -d --build
```
Access the application at `http://localhost:8501`.

---

## 14. Automated Testing

The codebase includes a comprehensive 330-assertion test suite covering routing, tools, workflows, state schemas, autonomous loops, SQLite ACID batching, health checks, cloud deployment configs, and security:

```bash
# 1. Verify clean Python bytecode compilation
python -m compileall .

# 2. Run full test suite
pytest -v
```

**Verified Test Summary**:
```
================= 330 passed, 1 skipped, 1 warning in 25.67s ==================
```

---

## 15. Project Structure

```
agentic-learning-coach/
│
├── app.py                      # Streamlit UI (7 interactive tabs + Autonomous panel)
├── requirements.txt            # Core Python dependencies
├── Dockerfile                  # Production container image definition
├── .dockerignore               # Container build exclusion list
├── docker-compose.yml          # Multi-container orchestration & volume mount
├── .env.example                # Template for environment credentials
├── .gitignore                  # Git repository exclusion rules
├── README.md                   # Comprehensive project documentation
├── DEPLOYMENT.md               # Production deployment & infrastructure guide
├── DEMO.md                     # Step-by-step interview / portfolio demo script
├── INTERVIEW_GUIDE.md          # Technical interview Q&A, resume bullets & design deep dive
│
├── .streamlit/
│   └── config.toml             # Production Streamlit server settings
│
├── data/
│   ├── roles.json              # Curated industry benchmarks for 5 target roles
│   └── learning_resources.json # Curated learning materials & links
│
├── agent/
│   ├── router.py               # Deterministic Agent Router & Next Best Action
│   ├── executor.py             # Agent Tool Executor
│   ├── loop.py                 # Multi-iteration closed-loop autonomous runner
│   ├── validation.py           # Pre-execution state & bounds validation
│   ├── state.py                # Typed Agent State definitions
│   ├── nodes.py                # LangGraph workflow node functions
│   └── graph.py                # LangGraph compiled state graphs
│
├── tools/
│   ├── profile_tools.py        # Profile parsing & input validation
│   ├── skill_tools.py          # Skill gap & priority calculation
│   ├── learning_tools.py       # Plan generation, adaptation & readiness index
│   ├── quiz_tools.py           # Quiz generation & rubric answer grading
│   ├── adaptive_learning.py    # Adaptive learning transitions & policies
│   ├── progress_tracking.py    # Progress records & attempt tracking
│   └── resource_tools.py       # Curated resource search & matching
│
├── models/
│   ├── __init__.py
│   └── schemas.py              # Pydantic schemas, validation models & benchmarks
│
├── database/
│   ├── __init__.py
│   └── database.py             # SQLite persistence layer with ACID batching
│
├── evaluation/
│   ├── scenarios.py            # 32 deterministic benchmark test cases
│   ├── evaluator.py            # Headless evaluation test runner
│   ├── metrics.py              # KPI calculation engine (Accuracy, Safety, Trace)
│   └── report.py               # Markdown report generator
│
├── utils/
│   ├── version.py              # Centralized application version metadata
│   ├── health.py               # Deterministic system health check utility
│   ├── helpers.py              # JSON loaders, secret resolution & path utilities
│   ├── ui_helpers.py           # Streamlit formatting & display helpers
│   └── llm.py                  # OpenRouter LLM client with retries & timeouts
│
└── tests/
    ├── test_deployment_config.py # Cloud readiness & secrets resolution tests (6 tests)
    ├── test_production.py      # Deployment, Docker & health check tests (12 tests)
    ├── test_agent_evaluation.py# Benchmark suite & hardening tests (30 tests)
    ├── test_autonomous_loop.py # Closed-loop autonomous agent tests (18 tests)
    ├── test_agent_router.py    # Deterministic router & action tests (14 tests)
    ├── test_resource_tools.py  # Learning resource matching tests (20 tests)
    └── ... (330 total unit and integration tests)
```

---

## 16. Architectural Limitations & Roadmap

### Current Limitations
- **Single-Node SQLite Storage**: SQLite provides local persistence with ACID safety. For multi-instance, horizontally scaled deployments, migrate persistence to a managed PostgreSQL cluster.
- **External LLM Availability**: Quiz question synthesis and natural language profile summaries require network access to OpenRouter. Deterministic routing, prerequisite safety, adaptive scoring, progress tracking, and benchmarks run 100% offline.
- **Human-in-the-Loop Assessments**: The agent intentionally pauses for human assessment input rather than fabricating synthetic user scores.
- **Readiness Metric Scope**: The Role Readiness Score ($0-100\%$) is an internal objective indicator of curriculum mastery against curated benchmarks, not a legal employment guarantee.

### Future Roadmap
- [ ] **PostgreSQL Migration**: Connection pooling for multi-tenant, cloud-native deployments.
- [ ] **User Authentication & RBAC**: OAuth2 / JWT authentication for enterprise multi-user tracking.
- [ ] **Expanded Role Benchmarks**: Adding DevOps Engineer, Cybersecurity Analyst, and Cloud Architect.
- [ ] **Coding Sandbox Execution**: In-browser Python code execution for real-time practical task evaluation.
- [ ] **Spaced Repetition Engine**: Automated interval review scheduling based on forgetting-curve algorithms.

---

## 📄 License
Distributed under the MIT License. See `LICENSE` for details.
