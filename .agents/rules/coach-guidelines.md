# Agentic Learning Coach Architectural Rules & Guidelines

These workspace rules define constraints and principles for developing, maintaining, and extending this codebase.

---

## 1. Deterministic Decision Engine Over LLM Hallucination
- Educational routing, prerequisite checks, and curriculum transitions must remain 100% deterministic code in `agent/router.py`.
- LLMs are reserved for generative content: synthesizing insights, explaining quiz questions, and providing interview feedback.
- Never use an LLM prompt to make prerequisite safety decisions.

## 2. Claimed ≠ Validated Principle
- Self-reported skills from resume parsing or user input must start as unvalidated (`validated=False`, `score=None`).
- Initial role readiness must be calculated strictly from verified assessment scores ($\ge 7.0/10.0$), never claimed competencies.

## 3. Human-in-the-Loop Safety
- The autonomous agent loop orchestrates study materials, generates quizzes, and monitors progress, but must NEVER fabricate learner answers or scores.
- When an assessment is ready, the agent sets `human_checkpoint="awaiting_quiz_submission"` and halts safely.

## 4. ACID Database Persistence
- All database operations in `database/database.py` must use parameterized queries and the transaction context manager (`with get_db_connection()`).
- Never write raw unparameterized SQL queries.

## 5. Strict Pydantic v2 Typing
- All shared payloads, inputs, outputs, and state transitions must be typed using Pydantic models in `models/schemas.py`.
- Keep fields validated with bounds and validators.
