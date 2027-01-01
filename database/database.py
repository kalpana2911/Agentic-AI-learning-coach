"""SQLite Database management and persistence layer for Agentic Learning Coach."""
import sqlite3
import json
import os
from typing import Optional, Dict, Any, List, Union
from datetime import datetime
from contextlib import contextmanager

from models.schemas import (
    UserProfile,
    SkillGap,
    LearningPlan,
    Quiz,
    QuizQuestion,
    AnswerEvaluation,
    ProgressRecord,
    AdaptiveLearningDecision,
    ProgressSummary,
    SkillValidation,
    ReadinessResult,
    RecommendedResource,
    ResourceRecommendation,
    AgentAction,
    AgentDecisionTrace,
    NextBestAction,
    AgentEvaluationResult,
    JobDescriptionMatch,
    Flashcard,
    MockInterviewSession,
    ProjectEvidence,
    ProjectReview,
    LearnerCheckpoint,
    Course,
    UserCourseProgress,
    CourseRecommendation,
)
from utils.helpers import get_project_root


DEFAULT_DB_PATH = os.path.join(get_project_root(), "database", "learning_coach.db")


def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """
    Establish a safe SQLite connection with foreign keys enabled.

    Args:
        db_path: Optional path to the database file. Defaults to database/learning_coach.db.

    Returns:
        sqlite3.Connection: Configured database connection with Row factory and foreign keys enabled.
    """
    path = db_path if db_path is not None else DEFAULT_DB_PATH
    if path != ":memory:":
        db_dir = os.path.dirname(os.path.abspath(path))
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)

    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def get_db_connection(db_path: Optional[str] = None):
    """
    Context manager that yields an active connection, automatically commits on success,
    rolls back on exception, and guarantees connection closing.
    """
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()



def initialize_database(db_path: Optional[str] = None) -> None:
    """
    Create all required database tables safely if they do not already exist.
    Safe to run repeatedly without modifying or destroying existing data.

    Tables:
    1. users
    2. user_skills
    3. learning_plans
    4. quiz_attempts
    5. assessment_results
    6. progress
    7. adaptive_decisions
    8. readiness_results
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()

        # 1. users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                experience TEXT NOT NULL,
                target_role TEXT NOT NULL,
                study_hours_per_day REAL NOT NULL,
                target_duration_weeks INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
        """)

        # 2. user_skills table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                skill TEXT NOT NULL,
                claimed INTEGER NOT NULL DEFAULT 1,
                validated INTEGER NOT NULL DEFAULT 0,
                score REAL,
                last_attempt INTEGER,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # 3. learning_plans table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS learning_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                target_role TEXT NOT NULL,
                duration_weeks INTEGER NOT NULL,
                total_hours REAL NOT NULL,
                plan_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # 4. quiz_attempts table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS quiz_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                topic TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                attempt_number INTEGER NOT NULL,
                total_questions INTEGER NOT NULL,
                correct_answers INTEGER NOT NULL,
                score REAL NOT NULL,
                percentage REAL NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # 5. assessment_results table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS assessment_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                quiz_attempt_id INTEGER NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(quiz_attempt_id) REFERENCES quiz_attempts(id) ON DELETE CASCADE
            );
        """)

        # 6. progress table (UNIQUE constraint on user_id, skill ensures single active record)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                skill TEXT NOT NULL,
                score REAL NOT NULL,
                status TEXT NOT NULL,
                attempt_number INTEGER NOT NULL,
                completed INTEGER NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
                UNIQUE(user_id, skill)
            );
        """)

        # 7. adaptive_decisions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS adaptive_decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                topic TEXT NOT NULL,
                score REAL NOT NULL,
                percentage REAL NOT NULL,
                attempt_number INTEGER NOT NULL,
                action TEXT NOT NULL,
                decision_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # 8. readiness_results table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS readiness_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                target_role TEXT NOT NULL,
                readiness_percentage REAL NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # 9. resource_recommendations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS resource_recommendations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                topic TEXT NOT NULL,
                recommendation_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # 10. agent_actions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS agent_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                action_type TEXT NOT NULL,
                selected_tool TEXT NOT NULL,
                topic TEXT NOT NULL,
                reason TEXT NOT NULL,
                priority TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                decision_trace_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # 11. autonomous_runs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS autonomous_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                run_id TEXT NOT NULL,
                iteration INTEGER NOT NULL,
                action_type TEXT NOT NULL,
                topic TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                readiness_before REAL NOT NULL,
                readiness_after REAL NOT NULL,
                progress_made INTEGER NOT NULL,
                stop_reason TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # 12. agent_evaluations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS agent_evaluations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scenario_id TEXT NOT NULL,
                passed INTEGER NOT NULL,
                expected_action TEXT NOT NULL,
                actual_action TEXT,
                expected_topic TEXT,
                actual_topic TEXT,
                expected_tool TEXT,
                actual_tool TEXT,
                expected_difficulty TEXT,
                actual_difficulty TEXT,
                expected_priority TEXT,
                actual_priority TEXT,
                prerequisite_violation INTEGER NOT NULL,
                trace_valid INTEGER NOT NULL,
                error TEXT,
                notes TEXT,
                created_at TEXT NOT NULL
            );
        """)

        # 13. flashcard_progress table (SuperMemo SM-2 state per user and card)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS flashcard_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                card_id TEXT NOT NULL,
                topic TEXT NOT NULL,
                repetitions INTEGER NOT NULL DEFAULT 0,
                interval_days INTEGER NOT NULL DEFAULT 1,
                easiness_factor REAL NOT NULL DEFAULT 2.5,
                last_reviewed TEXT,
                next_review_date TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
                UNIQUE(user_id, card_id)
            );
        """)

        # 14. jd_analyses table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS jd_analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                job_title TEXT NOT NULL,
                match_percentage REAL NOT NULL,
                ats_score REAL NOT NULL,
                analysis_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # 15. mock_interviews table (AI Mock Interview Sessions and Scorecards)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mock_interviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                session_id TEXT NOT NULL,
                target_role TEXT NOT NULL,
                focus_topic TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                total_questions INTEGER NOT NULL,
                overall_score REAL NOT NULL,
                technical_score REAL NOT NULL,
                communication_score REAL NOT NULL,
                problem_solving_score REAL NOT NULL,
                structure_score REAL NOT NULL,
                readiness_verdict TEXT NOT NULL,
                session_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # 16. mcp_tool_logs table (Structured MCP Tool Call Observability & History)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mcp_tool_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                server_name TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                skill TEXT,
                difficulty TEXT,
                status TEXT NOT NULL,
                latency_ms REAL NOT NULL,
                result_source TEXT NOT NULL,
                fallback_used INTEGER NOT NULL DEFAULT 0,
                sanitized_input TEXT,
                error_message TEXT
            );
        """)

        # 17. project_reviews table (Practical GitHub project reviews & competency evaluations)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS project_reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                repository_url TEXT NOT NULL,
                target_skill TEXT NOT NULL,
                score REAL NOT NULL,
                confidence TEXT NOT NULL,
                review_json TEXT NOT NULL,
                evidence_json TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # 18. learner_checkpoints table (Autonomous learning state checkpoints & pause points)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS learner_checkpoints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE,
                target_role TEXT NOT NULL,
                current_skill TEXT NOT NULL,
                status TEXT NOT NULL,
                readiness_percentage REAL NOT NULL,
                next_action_type TEXT NOT NULL,
                next_action_topic TEXT NOT NULL,
                next_action_reason TEXT,
                human_checkpoint TEXT,
                retry_counts_json TEXT,
                state_json TEXT,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        # 19. courses table (Verified course catalog)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_id TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                platform TEXT NOT NULL,
                skill TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                duration_hours REAL NOT NULL,
                is_free INTEGER NOT NULL DEFAULT 1,
                url TEXT NOT NULL,
                rating REAL NOT NULL DEFAULT 4.8,
                prerequisites_json TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL
            );
        """)

        # 20. course_skills table (Multi-skill mapping for courses)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS course_skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_id TEXT NOT NULL,
                skill TEXT NOT NULL,
                is_primary INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY(course_id) REFERENCES courses(course_id) ON DELETE CASCADE,
                UNIQUE(course_id, skill)
            );
        """)

        # 21. user_course_progress table (Per-user course progress tracking)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_course_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                course_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Not Started',
                progress_percentage REAL NOT NULL DEFAULT 0.0,
                started_at TEXT,
                completed_at TEXT,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY(course_id) REFERENCES courses(course_id) ON DELETE CASCADE,
                UNIQUE(user_id, course_id)
            );
        """)

        # 22. user_course_recommendations table (Personalized recommendations per user & role)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_course_recommendations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                course_id TEXT NOT NULL,
                target_role TEXT NOT NULL,
                reason TEXT NOT NULL,
                relevance_score REAL NOT NULL,
                recommended_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY(course_id) REFERENCES courses(course_id) ON DELETE CASCADE,
                UNIQUE(user_id, course_id, target_role)
            );
        """)

        # Auto-seed verified course catalog if table is empty
        _seed_courses_catalog_internal(cursor)

        # Migrations: ensure user_skills supports project and interview validation
        try:
            cursor.execute("ALTER TABLE user_skills ADD COLUMN project_validated INTEGER NOT NULL DEFAULT 0;")
        except Exception:
            pass
        try:
            cursor.execute("ALTER TABLE user_skills ADD COLUMN project_score REAL;")
        except Exception:
            pass
        try:
            cursor.execute("ALTER TABLE user_skills ADD COLUMN interview_validated INTEGER NOT NULL DEFAULT 0;")
        except Exception:
            pass
        try:
            cursor.execute("ALTER TABLE user_skills ADD COLUMN interview_score REAL;")
        except Exception:
            pass

        conn.commit()


# ============================================================================
# User CRUD Functions
# ============================================================================

def create_user(profile: Union[UserProfile, Dict[str, Any]], db_path: Optional[str] = None) -> int:
    """Insert a new user record and return the generated user_id."""
    name = profile.name if isinstance(profile, UserProfile) else profile.get("name", "Learner")
    exp = profile.experience if isinstance(profile, UserProfile) else profile.get("experience", "Fresher")
    role = profile.target_role if isinstance(profile, UserProfile) else profile.get("target_role", "Data Engineer")
    hours = profile.study_hours_per_day if isinstance(profile, UserProfile) else profile.get("study_hours_per_day", 2.0)
    weeks = profile.target_duration_weeks if isinstance(profile, UserProfile) else profile.get("target_duration_weeks", 8)
    now = datetime.now().isoformat()

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO users (name, experience, target_role, study_hours_per_day, target_duration_weeks, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (name, exp, role, float(hours), int(weeks), now, now))
        conn.commit()
        return cursor.lastrowid


def get_user(user_id: int, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Retrieve user dictionary by primary key ID."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_user_by_name(name: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Retrieve latest user dictionary matching candidate name."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE LOWER(name) = LOWER(?) ORDER BY id DESC LIMIT 1", (name.strip(),))
        row = cursor.fetchone()
        return dict(row) if row else None


def update_user(user_id: int, profile: Union[UserProfile, Dict[str, Any]], db_path: Optional[str] = None) -> None:
    """Update existing user record."""
    name = profile.name if isinstance(profile, UserProfile) else profile.get("name", "Learner")
    exp = profile.experience if isinstance(profile, UserProfile) else profile.get("experience", "Fresher")
    role = profile.target_role if isinstance(profile, UserProfile) else profile.get("target_role", "Data Engineer")
    hours = profile.study_hours_per_day if isinstance(profile, UserProfile) else profile.get("study_hours_per_day", 2.0)
    weeks = profile.target_duration_weeks if isinstance(profile, UserProfile) else profile.get("target_duration_weeks", 8)
    now = datetime.now().isoformat()

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE users
            SET name = ?, experience = ?, target_role = ?, study_hours_per_day = ?, target_duration_weeks = ?, updated_at = ?
            WHERE id = ?
        """, (name, exp, role, float(hours), int(weeks), now, user_id))
        conn.commit()


def get_or_create_user(profile: UserProfile, db_path: Optional[str] = None) -> int:
    """Find existing user by name and update, or create a new user record."""
    existing = get_user_by_name(profile.name, db_path)
    if existing:
        user_id = existing["id"]
        update_user(user_id, profile, db_path)
        return user_id
    return create_user(profile, db_path)


def list_all_users(db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Return all saved user profiles sorted by updated_at descending."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, name, experience, target_role, study_hours_per_day, target_duration_weeks, created_at, updated_at
            FROM users
            ORDER BY updated_at DESC
        """)
        return [dict(row) for row in cursor.fetchall()]


# ============================================================================
# User Skills & Validation Persistence
# ============================================================================

def save_skill_validations(
    user_id: int,
    skill_validations: List[Union[SkillValidation, Dict[str, Any]]],
    db_path: Optional[str] = None
) -> None:
    """Persist or update skill validations distinguishing claimed, assessment-validated, and project-validated skills."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        for item in skill_validations:
            val = item if isinstance(item, SkillValidation) else SkillValidation(**item)
            claimed_val = 1 if val.claimed else 0
            validated_val = 1 if val.validated else 0
            p_val = 1 if getattr(val, "project_validated", False) else 0
            p_score = getattr(val, "project_score", None)
            i_val = 1 if getattr(val, "interview_validated", False) else 0
            i_score = getattr(val, "interview_score", None)

            # Check if skill exists for this user
            cursor.execute("SELECT id FROM user_skills WHERE user_id = ? AND LOWER(skill) = LOWER(?)", (user_id, val.skill.strip()))
            row = cursor.fetchone()

            if row:
                cursor.execute("""
                    UPDATE user_skills
                    SET claimed = ?, validated = ?, score = ?, last_attempt = ?, project_validated = ?, project_score = ?, interview_validated = ?, interview_score = ?
                    WHERE id = ?
                """, (claimed_val, validated_val, val.score, val.last_attempt, p_val, p_score, i_val, i_score, row["id"]))
            else:
                cursor.execute("""
                    INSERT INTO user_skills (user_id, skill, claimed, validated, score, last_attempt, project_validated, project_score, interview_validated, interview_score)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (user_id, val.skill.strip(), claimed_val, validated_val, val.score, val.last_attempt, p_val, p_score, i_val, i_score))
        conn.commit()


def get_skill_validations(user_id: int, db_path: Optional[str] = None) -> List[SkillValidation]:
    """Retrieve all SkillValidation records for a user."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM user_skills
            WHERE user_id = ?
            ORDER BY id ASC
        """, (user_id,))
        rows = cursor.fetchall()
        validations: List[SkillValidation] = []
        for row in rows:
            r_dict = dict(row)
            validations.append(
                SkillValidation(
                    skill=r_dict["skill"],
                    claimed=bool(r_dict["claimed"]),
                    validated=bool(r_dict["validated"]),
                    score=r_dict["score"],
                    last_attempt=r_dict["last_attempt"],
                    project_validated=bool(r_dict.get("project_validated", 0)),
                    project_score=r_dict.get("project_score"),
                    interview_validated=bool(r_dict.get("interview_validated", 0)),
                    interview_score=r_dict.get("interview_score"),
                )
            )
        return validations


# ============================================================================
# Learning Plan Persistence
# ============================================================================

def save_learning_plan(
    user_id: int,
    learning_plan: Union[LearningPlan, Dict[str, Any]],
    db_path: Optional[str] = None
) -> int:
    """Save a serialized LearningPlan to database and return plan ID."""
    plan = learning_plan if isinstance(learning_plan, LearningPlan) else LearningPlan(**learning_plan)
    plan_json_str = plan.model_dump_json()
    now = datetime.now().isoformat()

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO learning_plans (user_id, target_role, duration_weeks, total_hours, plan_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, plan.target_role, plan.duration_weeks, float(plan.total_hours), plan_json_str, now))
        conn.commit()
        return cursor.lastrowid


def get_latest_learning_plan(user_id: int, db_path: Optional[str] = None) -> Optional[LearningPlan]:
    """Retrieve and deserialize the latest LearningPlan for a user."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT plan_json FROM learning_plans
            WHERE user_id = ?
            ORDER BY id DESC LIMIT 1
        """, (user_id,))
        row = cursor.fetchone()
        if row:
            data = json.loads(row["plan_json"])
            return LearningPlan(**data)
        return None


# ============================================================================
# Quiz Attempt & Assessment Result Persistence
# ============================================================================

def save_quiz_attempt(
    user_id: int,
    topic: str,
    difficulty: str,
    attempt_number: int,
    assessment_result: Union[List[AnswerEvaluation], Dict[str, Any], AnswerEvaluation],
    db_path: Optional[str] = None
) -> int:
    """Save quiz attempt summary metrics and return quiz_attempt_id."""
    evals: List[AnswerEvaluation] = []
    if isinstance(assessment_result, list):
        evals = [e if isinstance(e, AnswerEvaluation) else AnswerEvaluation(**e) for e in assessment_result]
    elif isinstance(assessment_result, AnswerEvaluation):
        evals = [assessment_result]

    total_q = len(evals) if evals else 1
    correct_count = sum(1 for e in evals if e.correct)
    total_score = sum(e.score for e in evals)
    avg_score = round(total_score / total_q, 2) if total_q > 0 else 0.0
    percentage = round((correct_count / total_q) * 100.0, 2) if total_q > 0 else 0.0
    now = datetime.now().isoformat()

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO quiz_attempts (user_id, topic, difficulty, attempt_number, total_questions, correct_answers, score, percentage, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, topic.strip(), difficulty.strip(), int(attempt_number), total_q, correct_count, avg_score, percentage, now))
        conn.commit()
        return cursor.lastrowid


def save_assessment_result(
    quiz_attempt_id: int,
    assessment_result: Union[List[AnswerEvaluation], Dict[str, Any], AnswerEvaluation],
    db_path: Optional[str] = None
) -> int:
    """Serialize and save detailed AnswerEvaluation items for a quiz attempt."""
    evals: List[Dict[str, Any]] = []
    if isinstance(assessment_result, list):
        for e in assessment_result:
            if isinstance(e, AnswerEvaluation):
                evals.append(e.model_dump())
            elif isinstance(e, dict):
                evals.append(e)
    elif isinstance(assessment_result, AnswerEvaluation):
        evals.append(assessment_result.model_dump())
    elif isinstance(assessment_result, dict):
        evals.append(assessment_result)

    result_json_str = json.dumps(evals)
    now = datetime.now().isoformat()

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO assessment_results (quiz_attempt_id, result_json, created_at)
            VALUES (?, ?, ?)
        """, (quiz_attempt_id, result_json_str, now))
        conn.commit()
        return cursor.lastrowid


def get_latest_assessment(user_id: int, topic: str, db_path: Optional[str] = None) -> Optional[List[AnswerEvaluation]]:
    """Retrieve detailed AnswerEvaluation items for the latest attempt on a topic."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT ar.result_json
            FROM assessment_results ar
            JOIN quiz_attempts qa ON ar.quiz_attempt_id = qa.id
            WHERE qa.user_id = ? AND LOWER(qa.topic) = LOWER(?)
            ORDER BY qa.id DESC LIMIT 1
        """, (user_id, topic.strip()))
        row = cursor.fetchone()
        if row:
            raw_list = json.loads(row["result_json"])
            if isinstance(raw_list, list):
                return [AnswerEvaluation(**item) for item in raw_list]
        return None


# ============================================================================
# Progress Tracking Persistence
# ============================================================================

def save_progress(
    user_id: int,
    progress_records: List[Union[ProgressRecord, Dict[str, Any]]],
    db_path: Optional[str] = None
) -> None:
    """
    Insert or update the current ProgressRecord for each skill for a user.
    Preserves unique active records per skill and maintains attempt number.
    """
    now = datetime.now().isoformat()
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        for item in progress_records:
            p = item if isinstance(item, ProgressRecord) else ProgressRecord(**item)
            completed_val = 1 if p.completed else 0

            cursor.execute("""
                INSERT INTO progress (user_id, skill, score, status, attempt_number, completed, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id, skill) DO UPDATE SET
                    score = excluded.score,
                    status = excluded.status,
                    attempt_number = excluded.attempt_number,
                    completed = excluded.completed,
                    updated_at = excluded.updated_at
            """, (user_id, p.skill.strip(), float(p.score), p.status, int(p.attempt_number), completed_val, now))
        conn.commit()


def get_progress(user_id: int, db_path: Optional[str] = None) -> List[ProgressRecord]:
    """Retrieve all active ProgressRecord objects for a user."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT skill, score, status, attempt_number, completed
            FROM progress
            WHERE user_id = ?
            ORDER BY id ASC
        """, (user_id,))
        rows = cursor.fetchall()
        return [
            ProgressRecord(
                skill=row["skill"],
                score=row["score"],
                status=row["status"],
                attempt_number=row["attempt_number"],
                completed=bool(row["completed"]),
            )
            for row in rows
        ]


# ============================================================================
# Adaptive Decisions Persistence
# ============================================================================

def save_adaptive_decision(
    user_id: int,
    adaptive_decision: Union[AdaptiveLearningDecision, Dict[str, Any]],
    db_path: Optional[str] = None
) -> int:
    """Save an AdaptiveLearningDecision to database."""
    dec = adaptive_decision if isinstance(adaptive_decision, AdaptiveLearningDecision) else AdaptiveLearningDecision(**adaptive_decision)
    dec_json_str = dec.model_dump_json()
    now = datetime.now().isoformat()

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO adaptive_decisions (user_id, topic, score, percentage, attempt_number, action, decision_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, dec.topic, float(dec.score), float(dec.percentage), int(dec.attempt_number), dec.action, dec_json_str, now))
        conn.commit()
        return cursor.lastrowid


def get_latest_adaptive_decision(
    user_id: int,
    topic: Optional[str] = None,
    db_path: Optional[str] = None
) -> Optional[AdaptiveLearningDecision]:
    """Retrieve the latest AdaptiveLearningDecision for a user."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        if topic:
            cursor.execute("""
                SELECT decision_json FROM adaptive_decisions
                WHERE user_id = ? AND LOWER(topic) = LOWER(?)
                ORDER BY id DESC LIMIT 1
            """, (user_id, topic.strip()))
        else:
            cursor.execute("""
                SELECT decision_json FROM adaptive_decisions
                WHERE user_id = ?
                ORDER BY id DESC LIMIT 1
            """, (user_id,))
        row = cursor.fetchone()
        if row:
            data = json.loads(row["decision_json"])
            return AdaptiveLearningDecision(**data)
        return None


# ============================================================================
# Role Readiness Persistence
# ============================================================================

def save_readiness_result(
    user_id: int,
    readiness_result: Union[ReadinessResult, Dict[str, Any]],
    db_path: Optional[str] = None
) -> int:
    """Save a deterministic ReadinessResult to database."""
    res = readiness_result if isinstance(readiness_result, ReadinessResult) else ReadinessResult(**readiness_result)
    res_json_str = res.model_dump_json()
    now = datetime.now().isoformat()

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO readiness_results (user_id, target_role, readiness_percentage, result_json, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, res.target_role, float(res.readiness_percentage), res_json_str, now))
        conn.commit()
        return cursor.lastrowid


def get_latest_readiness(user_id: int, db_path: Optional[str] = None) -> Optional[ReadinessResult]:
    """Retrieve the latest ReadinessResult for a user."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT result_json FROM readiness_results
            WHERE user_id = ?
            ORDER BY id DESC LIMIT 1
        """, (user_id,))
        row = cursor.fetchone()
        if row:
            data = json.loads(row["result_json"])
            return ReadinessResult(**data)
        return None


# ============================================================================
# Resource Recommendation Persistence Functions
# ============================================================================

def save_resource_recommendation(
    user_id: int,
    recommendation: Union[ResourceRecommendation, Dict[str, Any]],
    db_path: Optional[str] = None,
) -> int:
    """
    Persist a structured ResourceRecommendation to SQLite as JSON.

    Args:
        user_id: ID of the user.
        recommendation: ResourceRecommendation model or dictionary.
        db_path: Optional custom database file path.

    Returns:
        int: Generated row ID.
    """
    if isinstance(recommendation, ResourceRecommendation):
        rec_json = json.dumps(recommendation.model_dump())
        topic = recommendation.topic
    elif isinstance(recommendation, dict):
        rec_json = json.dumps(recommendation)
        topic = recommendation.get("topic", "General")
    else:
        raise TypeError("recommendation must be a ResourceRecommendation model or dict.")

    created_at = datetime.now().isoformat()
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO resource_recommendations (user_id, topic, recommendation_json, created_at)
            VALUES (?, ?, ?, ?);
            """,
            (user_id, topic, rec_json, created_at),
        )
        return cursor.lastrowid


def get_latest_resource_recommendation(
    user_id: int,
    topic: Optional[str] = None,
    db_path: Optional[str] = None,
) -> Optional[ResourceRecommendation]:
    """
    Retrieve the latest saved ResourceRecommendation for a user (and optional topic).

    Args:
        user_id: ID of the user.
        topic: Optional topic filter.
        db_path: Optional custom database file path.

    Returns:
        Optional[ResourceRecommendation]: Deserialized model or None.
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        if topic:
            cursor.execute(
                """
                SELECT recommendation_json FROM resource_recommendations
                WHERE user_id = ? AND LOWER(topic) = LOWER(?)
                ORDER BY id DESC LIMIT 1;
                """,
                (user_id, topic.strip()),
            )
        else:
            cursor.execute(
                """
                SELECT recommendation_json FROM resource_recommendations
                WHERE user_id = ?
                ORDER BY id DESC LIMIT 1;
                """,
                (user_id,),
            )
        row = cursor.fetchone()
        if not row:
            return None
        data = json.loads(row["recommendation_json"])
        return ResourceRecommendation(**data)


# ============================================================================
# Agent Action Persistence Functions
# ============================================================================

def save_agent_action(
    user_id: int,
    action: Union[AgentAction, Dict[str, Any]],
    trace: Optional[AgentDecisionTrace] = None,
    db_path: Optional[str] = None,
) -> int:
    """
    Persist a structured AgentAction and its decision trace to SQLite.

    Args:
        user_id: ID of the user.
        action: AgentAction model or dictionary.
        trace: Optional AgentDecisionTrace if not embedded in action.
        db_path: Optional database file path.

    Returns:
        int: Generated action record ID.
    """
    if isinstance(action, AgentAction):
        act = action
    elif isinstance(action, dict):
        act = AgentAction(**action)
    else:
        raise TypeError("action must be an AgentAction model or dict.")

    effective_trace = act.decision_trace or trace
    trace_json_str = effective_trace.model_dump_json() if effective_trace else "{}"
    now = datetime.now().isoformat()

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO agent_actions (user_id, action_type, selected_tool, topic, reason, priority, difficulty, decision_trace_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                user_id,
                act.action_type,
                act.selected_tool,
                act.topic,
                act.reason,
                act.priority,
                act.difficulty,
                trace_json_str,
                now,
            ),
        )
        return cursor.lastrowid


def get_latest_agent_action(
    user_id: int,
    topic: Optional[str] = None,
    db_path: Optional[str] = None,
) -> Optional[AgentAction]:
    """
    Retrieve the latest AgentAction record for a user.

    Args:
        user_id: ID of the user.
        topic: Optional topic filter.
        db_path: Optional database file path.

    Returns:
        Optional[AgentAction]: Deserialized AgentAction or None.
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        if topic:
            cursor.execute(
                """
                SELECT action_type, selected_tool, topic, reason, priority, difficulty, decision_trace_json
                FROM agent_actions
                WHERE user_id = ? AND LOWER(topic) = LOWER(?)
                ORDER BY id DESC LIMIT 1;
                """,
                (user_id, topic.strip()),
            )
        else:
            cursor.execute(
                """
                SELECT action_type, selected_tool, topic, reason, priority, difficulty, decision_trace_json
                FROM agent_actions
                WHERE user_id = ?
                ORDER BY id DESC LIMIT 1;
                """,
                (user_id,),
            )
        row = cursor.fetchone()
        if not row:
            return None

        trace_data = None
        if row["decision_trace_json"] and row["decision_trace_json"] != "{}":
            try:
                trace_data = AgentDecisionTrace(**json.loads(row["decision_trace_json"]))
            except Exception:
                trace_data = None

        return AgentAction(
            action_type=row["action_type"],
            selected_tool=row["selected_tool"],
            topic=row["topic"],
            reason=row["reason"],
            priority=row["priority"],
            difficulty=row["difficulty"],
            decision_trace=trace_data,
        )


def get_agent_action_history(
    user_id: Optional[int] = None,
    limit: Optional[int] = None,
    db_path: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Retrieve recorded agent actions, optionally filtered by user_id and limited to a maximum number of records.

    Args:
        user_id: Optional ID of the user. If None, retrieves actions for all users.
        limit: Optional maximum number of records to return.
        db_path: Optional database file path.

    Returns:
        List[Dict[str, Any]]: List of recorded action dicts.
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        query = """
            SELECT id, user_id, action_type, selected_tool, topic, reason, priority, difficulty, decision_trace_json, created_at
            FROM agent_actions
        """
        params: List[Any] = []
        if user_id is not None:
            query += " WHERE user_id = ?"
            params.append(user_id)

        if limit is not None and limit > 0:
            query += " ORDER BY id DESC LIMIT ?"
            params.append(int(limit))
        else:
            query += " ORDER BY id ASC"

        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]


# ============================================================================
# Autonomous Run Persistence Functions
# ============================================================================

def save_autonomous_run(
    user_id: int,
    run_id: str,
    iteration: int,
    action_type: str,
    topic: str,
    difficulty: str,
    readiness_before: float,
    readiness_after: float,
    progress_made: bool,
    stop_reason: str,
    db_path: Optional[str] = None,
) -> int:
    """
    Persist an autonomous loop step / iteration to SQLite.

    Args:
        user_id: ID of the user.
        run_id: Identifier grouping iterations of an autonomous session.
        iteration: Iteration index (1-based).
        action_type: Type of action executed ('revise', 'practice', 'learn', 'advance', 'complete', etc.).
        topic: Skill or topic worked on.
        difficulty: Difficulty level of the action.
        readiness_before: Role readiness percentage before this iteration.
        readiness_after: Role readiness percentage after this iteration.
        progress_made: Boolean indicating whether measurable progress occurred.
        stop_reason: Stop reason or status ('ongoing', 'awaiting_user_assessment', 'complete', etc.).
        db_path: Optional custom database file path.

    Returns:
        int: Generated record ID.
    """
    now = datetime.now().isoformat()
    prog_int = 1 if progress_made else 0

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO autonomous_runs (
                user_id, run_id, iteration, action_type, topic, difficulty,
                readiness_before, readiness_after, progress_made, stop_reason, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                user_id,
                str(run_id),
                int(iteration),
                str(action_type),
                str(topic),
                str(difficulty),
                float(readiness_before),
                float(readiness_after),
                prog_int,
                str(stop_reason),
                now,
            ),
        )
        return cursor.lastrowid


def get_autonomous_runs(
    user_id: int,
    run_id: Optional[str] = None,
    limit: int = 50,
    db_path: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Retrieve recorded autonomous loop steps for a user in chronological order.

    Args:
        user_id: ID of the user.
        run_id: Optional session identifier filter.
        limit: Maximum number of records to retrieve (default 50).
        db_path: Optional custom database file path.

    Returns:
        List[Dict[str, Any]]: List of dictionary records.
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        if run_id:
            cursor.execute(
                """
                SELECT id, user_id, run_id, iteration, action_type, topic, difficulty,
                       readiness_before, readiness_after, progress_made, stop_reason, created_at
                FROM autonomous_runs
                WHERE user_id = ? AND run_id = ?
                ORDER BY id ASC
                LIMIT ?;
                """,
                (user_id, str(run_id), int(limit)),
            )
        else:
            cursor.execute(
                """
                SELECT id, user_id, run_id, iteration, action_type, topic, difficulty,
                       readiness_before, readiness_after, progress_made, stop_reason, created_at
                FROM autonomous_runs
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ?;
                """,
                (user_id, int(limit)),
            )
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


# ============================================================================
# Agent Evaluation Persistence Functions
# ============================================================================

def save_agent_evaluation(
    evaluation: Union[AgentEvaluationResult, Dict[str, Any]],
    db_path: Optional[str] = None,
) -> int:
    """
    Persist an agent scenario evaluation result to SQLite.

    Args:
        evaluation: AgentEvaluationResult model or dict.
        db_path: Optional database path.

    Returns:
        int: Generated record ID.
    """
    if isinstance(evaluation, dict):
        evaluation = AgentEvaluationResult(**evaluation)

    now = datetime.now().isoformat()
    passed_int = 1 if evaluation.passed else 0
    prereq_int = 1 if evaluation.prerequisite_violation else 0
    trace_int = 1 if evaluation.trace_valid else 0

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO agent_evaluations (
                scenario_id, passed, expected_action, actual_action,
                expected_topic, actual_topic, expected_tool, actual_tool,
                expected_difficulty, actual_difficulty, expected_priority, actual_priority,
                prerequisite_violation, trace_valid, error, notes, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                evaluation.scenario_id,
                passed_int,
                evaluation.expected_action,
                evaluation.actual_action,
                evaluation.expected_topic,
                evaluation.actual_topic,
                evaluation.expected_tool,
                evaluation.actual_tool,
                evaluation.expected_difficulty,
                evaluation.actual_difficulty,
                evaluation.expected_priority,
                evaluation.actual_priority,
                prereq_int,
                trace_int,
                evaluation.error,
                evaluation.notes,
                now,
            ),
        )
        return cursor.lastrowid


def save_agent_evaluations_batch(
    evaluations: List[Union[AgentEvaluationResult, Dict[str, Any]]],
    db_path: Optional[str] = None,
) -> List[int]:
    """
    Persist a batch of evaluation results inside a single transactional block.

    Args:
        evaluations: List of AgentEvaluationResult models or dicts.
        db_path: Optional database path.

    Returns:
        List[int]: Generated record IDs.
    """
    ids = []
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        for ev in evaluations:
            if isinstance(ev, dict):
                ev = AgentEvaluationResult(**ev)
            passed_int = 1 if ev.passed else 0
            prereq_int = 1 if ev.prerequisite_violation else 0
            trace_int = 1 if ev.trace_valid else 0

            cursor.execute(
                """
                INSERT INTO agent_evaluations (
                    scenario_id, passed, expected_action, actual_action,
                    expected_topic, actual_topic, expected_tool, actual_tool,
                    expected_difficulty, actual_difficulty, expected_priority, actual_priority,
                    prerequisite_violation, trace_valid, error, notes, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    ev.scenario_id,
                    passed_int,
                    ev.expected_action,
                    ev.actual_action,
                    ev.expected_topic,
                    ev.actual_topic,
                    ev.expected_tool,
                    ev.actual_tool,
                    ev.expected_difficulty,
                    ev.actual_difficulty,
                    ev.expected_priority,
                    ev.actual_priority,
                    prereq_int,
                    trace_int,
                    ev.error,
                    ev.notes,
                    now,
                ),
            )
            ids.append(cursor.lastrowid)
    return ids


def get_agent_evaluations(
    limit: int = 100,
    db_path: Optional[str] = None,
    as_models: bool = True,
) -> Any:
    """
    Retrieve stored agent evaluation results (newest first).

    Args:
        limit: Maximum number of records to retrieve.
        db_path: Optional database path.
        as_models: Whether to return AgentEvaluationResult objects (default True) or raw dicts.

    Returns:
        List of AgentEvaluationResult or dicts.
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, scenario_id, passed, expected_action, actual_action,
                   expected_topic, actual_topic, expected_tool, actual_tool,
                   expected_difficulty, actual_difficulty, expected_priority, actual_priority,
                   prerequisite_violation, trace_valid, error, notes, created_at
            FROM agent_evaluations
            ORDER BY id DESC
            LIMIT ?;
            """,
            (int(limit),),
        )
        rows = [dict(row) for row in cursor.fetchall()]
        if not as_models:
            return rows
        results = []
        for r in rows:
            results.append(
                AgentEvaluationResult(
                    scenario_id=r["scenario_id"],
                    passed=bool(r["passed"]),
                    expected_action=r["expected_action"],
                    actual_action=r.get("actual_action"),
                    expected_topic=r.get("expected_topic"),
                    actual_topic=r.get("actual_topic"),
                    expected_tool=r.get("expected_tool"),
                    actual_tool=r.get("actual_tool"),
                    expected_difficulty=r.get("expected_difficulty"),
                    actual_difficulty=r.get("actual_difficulty"),
                    expected_priority=r.get("expected_priority"),
                    actual_priority=r.get("actual_priority"),
                    prerequisite_violation=bool(r.get("prerequisite_violation", 0)),
                    trace_valid=bool(r.get("trace_valid", 1)),
                    error=r.get("error"),
                    notes=r.get("notes"),
                )
            )
        return results


def clear_agent_evaluations(db_path: Optional[str] = None) -> int:
    """Clear all stored agent evaluation records and return deleted count."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM agent_evaluations;")
        return cursor.rowcount


# ============================================================================
# Object-Oriented DatabaseManager Wrapper
# ============================================================================

class DatabaseManager:
    """Thread-safe object-oriented SQLite persistence manager."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path if db_path is not None else DEFAULT_DB_PATH
        initialize_database(self.db_path)

    def get_connection(self) -> sqlite3.Connection:
        return get_connection(self.db_path)

    def create_user(self, profile: Union[UserProfile, Dict[str, Any]]) -> int:
        return create_user(profile, self.db_path)

    def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        return get_user(user_id, self.db_path)

    def get_user_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        return get_user_by_name(name, self.db_path)

    def get_or_create_user(self, profile: UserProfile) -> int:
        return get_or_create_user(profile, self.db_path)

    def update_user(self, user_id: int, profile: Union[UserProfile, Dict[str, Any]]) -> None:
        update_user(user_id, profile, self.db_path)

    def list_all_users(self) -> List[Dict[str, Any]]:
        return list_all_users(self.db_path)

    def save_skill_validations(self, user_id: int, skill_validations: List[Union[SkillValidation, Dict[str, Any]]]) -> None:
        save_skill_validations(user_id, skill_validations, self.db_path)

    def get_skill_validations(self, user_id: int) -> List[SkillValidation]:
        return get_skill_validations(user_id, self.db_path)

    def save_learning_plan(self, user_id: int, learning_plan: Union[LearningPlan, Dict[str, Any]]) -> int:
        return save_learning_plan(user_id, learning_plan, self.db_path)

    def get_latest_learning_plan(self, user_id: int) -> Optional[LearningPlan]:
        return get_latest_learning_plan(user_id, self.db_path)

    def save_quiz_attempt(
        self,
        user_id: int,
        topic: str,
        difficulty: str,
        attempt_number: int,
        assessment_result: Union[List[AnswerEvaluation], Dict[str, Any], AnswerEvaluation]
    ) -> int:
        return save_quiz_attempt(user_id, topic, difficulty, attempt_number, assessment_result, self.db_path)

    def save_assessment_result(
        self,
        quiz_attempt_id: int,
        assessment_result: Union[List[AnswerEvaluation], Dict[str, Any], AnswerEvaluation]
    ) -> int:
        return save_assessment_result(quiz_attempt_id, assessment_result, self.db_path)

    def get_latest_assessment(self, user_id: int, topic: str) -> Optional[List[AnswerEvaluation]]:
        return get_latest_assessment(user_id, topic, self.db_path)

    def save_progress(self, user_id: int, progress_records: List[Union[ProgressRecord, Dict[str, Any]]]) -> None:
        save_progress(user_id, progress_records, self.db_path)

    def get_progress(self, user_id: int) -> List[ProgressRecord]:
        return get_progress(user_id, self.db_path)

    def save_adaptive_decision(self, user_id: int, adaptive_decision: Union[AdaptiveLearningDecision, Dict[str, Any]]) -> int:
        return save_adaptive_decision(user_id, adaptive_decision, self.db_path)

    def get_latest_adaptive_decision(self, user_id: int, topic: Optional[str] = None) -> Optional[AdaptiveLearningDecision]:
        return get_latest_adaptive_decision(user_id, topic, self.db_path)

    def save_readiness_result(self, user_id: int, readiness_result: Union[ReadinessResult, Dict[str, Any]]) -> int:
        return save_readiness_result(user_id, readiness_result, self.db_path)

    def get_latest_readiness(self, user_id: int) -> Optional[ReadinessResult]:
        return get_latest_readiness(user_id, self.db_path)

    def save_resource_recommendation(self, user_id: int, recommendation: Union[ResourceRecommendation, Dict[str, Any]]) -> int:
        return save_resource_recommendation(user_id, recommendation, self.db_path)

    def get_latest_resource_recommendation(self, user_id: int, topic: Optional[str] = None) -> Optional[ResourceRecommendation]:
        return get_latest_resource_recommendation(user_id, topic, self.db_path)

    def save_agent_action(self, user_id: int, action: Union[AgentAction, Dict[str, Any]], trace: Optional[AgentDecisionTrace] = None) -> int:
        return save_agent_action(user_id, action, trace, self.db_path)

    def get_latest_agent_action(self, user_id: int, topic: Optional[str] = None) -> Optional[AgentAction]:
        return get_latest_agent_action(user_id, topic, self.db_path)

    def get_agent_action_history(self, user_id: Optional[int] = None, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        return get_agent_action_history(user_id=user_id, limit=limit, db_path=self.db_path)

    def save_autonomous_run(
        self,
        user_id: int,
        run_id: str,
        iteration: int,
        action_type: str,
        topic: str,
        difficulty: str,
        readiness_before: float,
        readiness_after: float,
        progress_made: bool,
        stop_reason: str,
    ) -> int:
        return save_autonomous_run(
            user_id=user_id,
            run_id=run_id,
            iteration=iteration,
            action_type=action_type,
            topic=topic,
            difficulty=difficulty,
            readiness_before=readiness_before,
            readiness_after=readiness_after,
            progress_made=progress_made,
            stop_reason=stop_reason,
            db_path=self.db_path,
        )

    def get_autonomous_runs(
        self,
        user_id: int,
        run_id: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        return get_autonomous_runs(
            user_id=user_id,
            run_id=run_id,
            limit=limit,
            db_path=self.db_path,
        )

    def save_agent_evaluation(
        self,
        evaluation: Union[AgentEvaluationResult, Dict[str, Any]],
    ) -> int:
        return save_agent_evaluation(evaluation, self.db_path)

    def save_agent_evaluations_batch(
        self,
        evaluations: List[Union[AgentEvaluationResult, Dict[str, Any]]],
    ) -> List[int]:
        return save_agent_evaluations_batch(evaluations, self.db_path)

    def get_agent_evaluations(
        self,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        return get_agent_evaluations(limit, self.db_path)

    def clear_agent_evaluations(self) -> None:
        clear_agent_evaluations(self.db_path)


# ============================================================================
# 13. Flashcard Progress Persistence (SuperMemo SM-2)
# ============================================================================
def save_flashcard_progress(
    user_id: int,
    card: Flashcard,
    db_path: Optional[str] = None
) -> None:
    """Save or update SuperMemo SM-2 review progress for a specific user and flashcard."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO flashcard_progress (
                user_id, card_id, topic, repetitions, interval_days, easiness_factor, last_reviewed, next_review_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, card_id) DO UPDATE SET
                repetitions = excluded.repetitions,
                interval_days = excluded.interval_days,
                easiness_factor = excluded.easiness_factor,
                last_reviewed = excluded.last_reviewed,
                next_review_date = excluded.next_review_date;
        """, (
            user_id,
            card.card_id,
            card.topic,
            card.repetitions,
            card.interval_days,
            card.easiness_factor,
            card.last_reviewed,
            card.next_review_date,
        ))


def get_flashcard_progress(
    user_id: int,
    db_path: Optional[str] = None
) -> Dict[str, Dict[str, Any]]:
    """Retrieve saved SM-2 tracking state for a user indexed by card_id."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT card_id, topic, repetitions, interval_days, easiness_factor, last_reviewed, next_review_date
            FROM flashcard_progress
            WHERE user_id = ?;
        """, (user_id,))
        rows = cursor.fetchall()
        return {
            row["card_id"]: dict(row) for row in rows
        }


# ============================================================================
# 14. Job Description Match Persistence
# ============================================================================
def save_jd_match(
    user_id: int,
    jd_match: JobDescriptionMatch,
    db_path: Optional[str] = None
) -> int:
    """Persist a job description match and ATS analysis record."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        now_iso = datetime.utcnow().isoformat()
        cursor.execute("""
            INSERT INTO jd_analyses (
                user_id, job_title, match_percentage, ats_score, analysis_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?);
        """, (
            user_id,
            jd_match.job_title,
            jd_match.match_percentage,
            jd_match.ats_score,
            jd_match.model_dump_json(),
            now_iso,
        ))
        return cursor.lastrowid


def get_latest_jd_match(
    user_id: int,
    db_path: Optional[str] = None
) -> Optional[JobDescriptionMatch]:
    """Retrieve the most recent job description analysis for a user."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT analysis_json FROM jd_analyses
            WHERE user_id = ?
            ORDER BY id DESC LIMIT 1;
        """, (user_id,))
        row = cursor.fetchone()
        if row:
            return JobDescriptionMatch.model_validate_json(row["analysis_json"])
        return None


# ============================================================================
# 15. AI Mock Interview Persistence
# ============================================================================
def save_mock_interview(
    user_id: int,
    session: MockInterviewSession,
    db_path: Optional[str] = None
) -> int:
    """
    Persist an AI Mock Interview session transcript, holistic scores, and question evaluations.
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        now_iso = datetime.now().isoformat()

        fb = session.feedback
        overall = fb.overall_score if fb else 0.0
        tech = fb.technical_score if fb else 0.0
        comm = fb.communication_score if fb else 0.0
        prob = fb.problem_solving_score if fb else 0.0
        struct = fb.structure_score if fb else 0.0
        verdict = fb.readiness_verdict if fb else "Completed"

        cursor.execute("""
            INSERT INTO mock_interviews (
                user_id, session_id, target_role, focus_topic, difficulty, total_questions,
                overall_score, technical_score, communication_score, problem_solving_score,
                structure_score, readiness_verdict, session_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            user_id,
            session.session_id,
            session.target_role,
            session.focus_topic,
            session.difficulty,
            len(session.questions),
            overall,
            tech,
            comm,
            prob,
            struct,
            verdict,
            session.model_dump_json(),
            now_iso,
        ))
        return cursor.lastrowid


def get_mock_interviews(
    user_id: int,
    limit: int = 10,
    db_path: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Retrieve list of saved mock interview summaries for a user."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, session_id, target_role, focus_topic, difficulty, total_questions,
                   overall_score, technical_score, communication_score, problem_solving_score,
                   structure_score, readiness_verdict, created_at
            FROM mock_interviews
            WHERE user_id = ?
            ORDER BY id DESC LIMIT ?;
        """, (user_id, limit))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def get_mock_interview_by_id(
    interview_id: int,
    db_path: Optional[str] = None
) -> Optional[MockInterviewSession]:
    """Retrieve full MockInterviewSession object by database row ID."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT session_json FROM mock_interviews
            WHERE id = ?;
        """, (interview_id,))
        row = cursor.fetchone()
        if row:
            return MockInterviewSession.model_validate_json(row["session_json"])
        return None


def get_latest_mock_interview(
    user_id: int,
    db_path: Optional[str] = None
) -> Optional[MockInterviewSession]:
    """Retrieve the most recent MockInterviewSession object for a user."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT session_json FROM mock_interviews
            WHERE user_id = ?
            ORDER BY id DESC LIMIT 1;
        """, (user_id,))
        row = cursor.fetchone()
        if row:
            return MockInterviewSession.model_validate_json(row["session_json"])
        return None


def delete_mock_interview(
    interview_id: int,
    db_path: Optional[str] = None
) -> bool:
    """Delete a mock interview record by ID."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM mock_interviews WHERE id = ?;", (interview_id,))
        return cursor.rowcount > 0


# ============================================================================
# MCP Tool Invocation Observability & History Functions
# ============================================================================

def save_mcp_tool_log(
    log_entry: Union[Dict[str, Any], Any],
    db_path: Optional[str] = None,
) -> int:
    """
    Persist a structured MCP tool call execution record into SQLite for observability.

    Args:
        log_entry: MCPToolCallLog model instance or dictionary.
        db_path: Optional custom database file path.

    Returns:
        int: Generated database row ID.
    """
    if hasattr(log_entry, "model_dump"):
        d = log_entry.model_dump()
    elif isinstance(log_entry, dict):
        d = dict(log_entry)
    else:
        d = dict(getattr(log_entry, "__dict__", {}))

    ts = d.get("timestamp") or datetime.now().isoformat()
    server = d.get("server_name", "learning_resources")
    tool = d.get("tool_name", "unknown")
    args = d.get("arguments", {}) or {}
    skill = d.get("skill") or args.get("skill") or args.get("topic") or args.get("resource_id") or "N/A"
    difficulty = d.get("difficulty") or args.get("difficulty") or "N/A"
    status = d.get("status") or ("Success" if d.get("success", True) else "Failed")
    latency = float(d.get("latency_ms", 0.0))
    result_source = d.get("result_source") or ("Local Fallback" if d.get("fallback_used") else "Learning Resource MCP")
    fallback = 1 if d.get("fallback_used") else 0
    sanitized = json.dumps(d.get("sanitized_input") or args)
    err = d.get("error") or d.get("error_message") or ""

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO mcp_tool_logs (
                timestamp, server_name, tool_name, skill, difficulty,
                status, latency_ms, result_source, fallback_used,
                sanitized_input, error_message
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (ts, server, tool, str(skill), str(difficulty), status, latency, result_source, fallback, sanitized, str(err)))
        return cursor.lastrowid


def get_mcp_tool_logs(
    limit: int = 50,
    server_name: Optional[str] = None,
    db_path: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Retrieve recent structured MCP tool invocation logs from SQLite.

    Args:
        limit: Maximum number of records to retrieve (default: 50).
        server_name: Optional filter by server name.
        db_path: Optional database path.

    Returns:
        List of log dictionaries ordered descending by ID.
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        if server_name:
            cursor.execute("""
                SELECT * FROM mcp_tool_logs
                WHERE server_name = ?
                ORDER BY id DESC LIMIT ?
            """, (server_name, limit))
        else:
            cursor.execute("""
                SELECT * FROM mcp_tool_logs
                ORDER BY id DESC LIMIT ?
            """, (limit,))
        rows = cursor.fetchall()
        return [dict(r) for r in rows]


def get_latest_mcp_log(
    server_name: Optional[str] = None,
    db_path: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Retrieve the most recent MCP tool invocation record from database."""
    logs = get_mcp_tool_logs(limit=1, server_name=server_name, db_path=db_path)
    return logs[0] if logs else None


# ============================================================================
# Project Review Persistence Functions
# ============================================================================
def save_project_review(
    user_id: int,
    review: Union[ProjectReview, Dict[str, Any]],
    evidence: Optional[Union[ProjectEvidence, Dict[str, Any]]] = None,
    db_path: Optional[str] = None,
) -> int:
    """
    Persist an evaluated ProjectReview and optional evidence to SQLite.

    Args:
        user_id: User ID.
        review: ProjectReview instance or dictionary.
        evidence: Optional ProjectEvidence instance or dictionary.
        db_path: Optional database path.

    Returns:
        int: Generated database primary key ID.
    """
    rev = review if isinstance(review, ProjectReview) else ProjectReview(**review)
    rev_json = rev.model_dump_json()

    ev_json = None
    if evidence:
        ev = evidence if isinstance(evidence, ProjectEvidence) else ProjectEvidence(**evidence)
        ev_json = ev.model_dump_json()

    now = rev.created_at or datetime.now().isoformat()

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO project_reviews (
                user_id, repository_url, target_skill, score, confidence,
                review_json, evidence_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, rev.repository_url, rev.target_skill, float(rev.score), rev.confidence, rev_json, ev_json, now))
        conn.commit()
        return cursor.lastrowid


def get_latest_project_review(
    user_id: int,
    skill: Optional[str] = None,
    db_path: Optional[str] = None,
) -> Optional[ProjectReview]:
    """Retrieve the latest saved ProjectReview for a user and optional target skill."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        if skill:
            cursor.execute("""
                SELECT review_json FROM project_reviews
                WHERE user_id = ? AND LOWER(target_skill) = LOWER(?)
                ORDER BY id DESC LIMIT 1
            """, (user_id, skill.strip()))
        else:
            cursor.execute("""
                SELECT review_json FROM project_reviews
                WHERE user_id = ?
                ORDER BY id DESC LIMIT 1
            """, (user_id,))
        row = cursor.fetchone()
        if row:
            data = json.loads(row["review_json"])
            return ProjectReview(**data)
        return None


def get_project_reviews(
    user_id: Optional[int] = None,
    limit: int = 20,
    db_path: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Retrieve recent project reviews, optionally filtered by user ID."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        if user_id is not None:
            cursor.execute("""
                SELECT id, user_id, repository_url, target_skill, score, confidence, review_json, evidence_json, created_at
                FROM project_reviews
                WHERE user_id = ?
                ORDER BY id DESC LIMIT ?
            """, (user_id, limit))
        else:
            cursor.execute("""
                SELECT id, user_id, repository_url, target_skill, score, confidence, review_json, evidence_json, created_at
                FROM project_reviews
                ORDER BY id DESC LIMIT ?
            """, (limit,))
        return [dict(r) for r in cursor.fetchall()]


# ============================================================================
# Learner Checkpoints (Closed-Loop Autonomous State Persistence)
# ============================================================================

def save_learner_checkpoint(
    user_id: int,
    checkpoint: Union[LearnerCheckpoint, Dict[str, Any]],
    state_snapshot: Optional[Dict[str, Any]] = None,
    db_path: Optional[str] = None,
) -> int:
    """
    Persist or update a learner's autonomous execution state checkpoint in SQLite.
    Guarantees that a learner can close the application, restart, and resume without losing state.
    """
    cp = checkpoint if isinstance(checkpoint, LearnerCheckpoint) else LearnerCheckpoint(**checkpoint)
    now = datetime.now().isoformat()
    retry_json = json.dumps(cp.retry_counts or {})

    # Build safe serializable state snapshot
    clean_state_json = "{}"
    if state_snapshot:
        try:
            from pydantic import BaseModel
            serializable = {}
            for k, v in state_snapshot.items():
                if isinstance(v, BaseModel):
                    serializable[k] = v.model_dump()
                elif isinstance(v, list) and v and isinstance(v[0], BaseModel):
                    serializable[k] = [item.model_dump() for item in v]
                elif isinstance(v, (str, int, float, bool, list, dict)) or v is None:
                    serializable[k] = v
            clean_state_json = json.dumps(serializable)
        except Exception:
            clean_state_json = "{}"

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO learner_checkpoints (
                user_id, target_role, current_skill, status, readiness_percentage,
                next_action_type, next_action_topic, next_action_reason,
                human_checkpoint, retry_counts_json, state_json, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                target_role = excluded.target_role,
                current_skill = excluded.current_skill,
                status = excluded.status,
                readiness_percentage = excluded.readiness_percentage,
                next_action_type = excluded.next_action_type,
                next_action_topic = excluded.next_action_topic,
                next_action_reason = excluded.next_action_reason,
                human_checkpoint = excluded.human_checkpoint,
                retry_counts_json = excluded.retry_counts_json,
                state_json = excluded.state_json,
                updated_at = excluded.updated_at
        """, (
            user_id, cp.target_role, cp.current_skill, cp.status, float(cp.readiness_percentage),
            cp.next_action_type, cp.next_action_topic, cp.next_action_reason,
            cp.human_checkpoint, retry_json, clean_state_json, now,
        ))
        conn.commit()
        return cursor.lastrowid or user_id


def load_learner_checkpoint(
    user_id: int,
    db_path: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Retrieve the latest persistent checkpoint and state snapshot for a learner.
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM learner_checkpoints
            WHERE user_id = ?
        """, (user_id,))
        row = cursor.fetchone()
        if not row:
            return None

        r_dict = dict(row)
        retry_counts = {}
        if r_dict.get("retry_counts_json"):
            try:
                retry_counts = json.loads(r_dict["retry_counts_json"])
            except Exception:
                retry_counts = {}

        state_snapshot = {}
        if r_dict.get("state_json"):
            try:
                state_snapshot = json.loads(r_dict["state_json"])
            except Exception:
                state_snapshot = {}

        return {
            "id": r_dict["id"],
            "user_id": r_dict["user_id"],
            "target_role": r_dict["target_role"],
            "current_skill": r_dict["current_skill"],
            "status": r_dict["status"],
            "readiness_percentage": r_dict["readiness_percentage"],
            "next_action_type": r_dict["next_action_type"],
            "next_action_topic": r_dict["next_action_topic"],
            "next_action_reason": r_dict["next_action_reason"],
            "human_checkpoint": r_dict["human_checkpoint"],
            "retry_counts": retry_counts,
            "state_snapshot": state_snapshot,
            "updated_at": r_dict["updated_at"],
        }





# ============================================================================
# Courses & Learning Catalog Persistence Layer
# ============================================================================

def _seed_courses_catalog_internal(cursor: sqlite3.Cursor) -> None:
    """Internal helper to seed the verified courses catalog from data/courses_catalog.json."""
    catalog_path = os.path.join(get_project_root(), "data", "courses_catalog.json")
    if not os.path.exists(catalog_path):
        return
    try:
        with open(catalog_path, "r", encoding="utf-8") as f:
            items = json.load(f)
        now = datetime.now().isoformat()
        for item in items:
            cid = item.get("course_id", "").strip()
            if not cid:
                continue
            cursor.execute("""
                INSERT OR IGNORE INTO courses (
                    course_id, title, platform, skill, category, description,
                    difficulty, duration_hours, is_free, url, rating,
                    prerequisites_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                cid,
                item.get("title", ""),
                item.get("platform", ""),
                item.get("skill", ""),
                item.get("category", "Core Technical"),
                item.get("description", ""),
                item.get("difficulty", "Beginner"),
                float(item.get("duration_hours", 5.0)),
                1 if item.get("is_free", True) else 0,
                item.get("url", ""),
                float(item.get("rating", 4.8)),
                json.dumps(item.get("prerequisites", [])),
                now,
            ))
            # Primary skill mapping
            cursor.execute("""
                INSERT OR IGNORE INTO course_skills (course_id, skill, is_primary)
                VALUES (?, ?, 1);
            """, (cid, item.get("skill", "")))
            # Additional skills mapping
            for add_s in item.get("additional_skills", []):
                cursor.execute("""
                    INSERT OR IGNORE INTO course_skills (course_id, skill, is_primary)
                    VALUES (?, ?, 0);
                """, (cid, add_s))
    except Exception:
        pass


def seed_courses_catalog(db_path: Optional[str] = None) -> int:
    """Seed default verified course catalog into SQLite database if not present."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        _seed_courses_catalog_internal(cursor)
        cursor.execute("SELECT COUNT(*) as cnt FROM courses;")
        row = cursor.fetchone()
        return row["cnt"] if row else 0


def get_course(course_id: str, db_path: Optional[str] = None) -> Optional[Course]:
    """Retrieve a specific verified course by its unique course_id."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM courses WHERE course_id = ?;
        """, (course_id.strip(),))
        row = cursor.fetchone()
        if not row:
            return None
        r = dict(row)
        prereqs = []
        if r.get("prerequisites_json"):
            try:
                prereqs = json.loads(r["prerequisites_json"])
            except Exception:
                prereqs = []
        return Course(
            course_id=r["course_id"],
            title=r["title"],
            platform=r["platform"],
            skill=r["skill"],
            category=r["category"],
            description=r["description"],
            difficulty=r["difficulty"],
            duration_hours=float(r["duration_hours"]),
            is_free=bool(r["is_free"]),
            url=r["url"],
            rating=float(r["rating"]),
            prerequisites=prereqs,
        )


def list_courses(
    db_path: Optional[str] = None,
    skill: Optional[str] = None,
    difficulty: Optional[str] = None,
    is_free: Optional[bool] = None,
    category: Optional[str] = None,
    platform: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: Optional[str] = None,
) -> List[Course]:
    """
    Query and filter courses from the SQLite database catalog.

    Args:
        db_path: Optional SQLite DB path.
        skill: Filter by skill (matches primary or secondary mapped skill).
        difficulty: 'Beginner', 'Intermediate', or 'Advanced'.
        is_free: Filter by free (True) or paid (False).
        category: Filter by course category.
        platform: Filter by platform (e.g. Coursera, DeepLearning.AI).
        search: Free-text search matching title, description, skill, or platform.
        sort_by: 'relevance', 'duration_asc', 'duration_desc', 'rating'.
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()

        query = """
            SELECT DISTINCT c.*
            FROM courses c
            LEFT JOIN course_skills cs ON c.course_id = cs.course_id
            WHERE 1=1
        """
        params: List[Any] = []

        if skill and skill.strip():
            clean_s = skill.strip().lower()
            query += """ AND (
                LOWER(c.skill) = ? OR
                LOWER(cs.skill) = ? OR
                LOWER(c.skill) LIKE ? OR
                LOWER(cs.skill) LIKE ?
            )"""
            params.extend([clean_s, clean_s, f"%{clean_s}%", f"%{clean_s}%"])

        if difficulty and difficulty.strip() and difficulty.strip().lower() != "all":
            query += " AND LOWER(c.difficulty) = ?"
            params.append(difficulty.strip().lower())

        if is_free is not None:
            query += " AND c.is_free = ?"
            params.append(1 if is_free else 0)

        if category and category.strip() and category.strip().lower() != "all":
            query += " AND LOWER(c.category) = ?"
            params.append(category.strip().lower())

        if platform and platform.strip() and platform.strip().lower() != "all":
            query += " AND LOWER(c.platform) = ?"
            params.append(platform.strip().lower())

        if search and search.strip():
            term = f"%{search.strip().lower()}%"
            query += """ AND (
                LOWER(c.title) LIKE ? OR
                LOWER(c.skill) LIKE ? OR
                LOWER(c.description) LIKE ? OR
                LOWER(c.platform) LIKE ?
            )"""
            params.extend([term, term, term, term])

        # Sorting
        if sort_by == "duration_asc":
            query += " ORDER BY c.duration_hours ASC, c.rating DESC"
        elif sort_by == "duration_desc":
            query += " ORDER BY c.duration_hours DESC, c.rating DESC"
        elif sort_by == "rating":
            query += " ORDER BY c.rating DESC, c.duration_hours ASC"
        else:
            query += " ORDER BY c.rating DESC, c.id ASC"

        cursor.execute(query, params)
        rows = cursor.fetchall()
        courses: List[Course] = []
        for row in rows:
            r = dict(row)
            prereqs = []
            if r.get("prerequisites_json"):
                try:
                    prereqs = json.loads(r["prerequisites_json"])
                except Exception:
                    prereqs = []
            courses.append(
                Course(
                    course_id=r["course_id"],
                    title=r["title"],
                    platform=r["platform"],
                    skill=r["skill"],
                    category=r["category"],
                    description=r["description"],
                    difficulty=r["difficulty"],
                    duration_hours=float(r["duration_hours"]),
                    is_free=bool(r["is_free"]),
                    url=r["url"],
                    rating=float(r["rating"]),
                    prerequisites=prereqs,
                )
            )
        return courses


def save_user_course_progress(
    user_id: int,
    course_id: str,
    status: str,
    progress_percentage: float = 0.0,
    db_path: Optional[str] = None,
) -> bool:
    """
    Update or create a user's progress record for a specific course.
    Guarantees user isolation and validates statuses.
    """
    clean_status = status.strip().title()
    if clean_status not in ("Not Started", "In Progress", "Completed"):
        clean_status = "In Progress" if "progress" in status.lower() else ("Completed" if "complete" in status.lower() else "Not Started")

    progress_pct = max(0.0, min(100.0, float(progress_percentage)))
    if clean_status == "Completed":
        progress_pct = 100.0
    elif clean_status == "Not Started":
        progress_pct = 0.0

    now = datetime.now().isoformat()

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        # Check existing
        cursor.execute("""
            SELECT id, status, started_at, completed_at
            FROM user_course_progress
            WHERE user_id = ? AND course_id = ?;
        """, (user_id, course_id))
        row = cursor.fetchone()

        if row:
            started_at = row["started_at"] or (now if clean_status in ("In Progress", "Completed") else None)
            completed_at = now if clean_status == "Completed" else (None if clean_status != "Completed" else row["completed_at"])
            cursor.execute("""
                UPDATE user_course_progress
                SET status = ?, progress_percentage = ?, started_at = ?, completed_at = ?, updated_at = ?
                WHERE user_id = ? AND course_id = ?;
            """, (clean_status, progress_pct, started_at, completed_at, now, user_id, course_id))
        else:
            started_at = now if clean_status in ("In Progress", "Completed") else None
            completed_at = now if clean_status == "Completed" else None
            cursor.execute("""
                INSERT INTO user_course_progress (
                    user_id, course_id, status, progress_percentage, started_at, completed_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?);
            """, (user_id, course_id, clean_status, progress_pct, started_at, completed_at, now))
        return True


def get_user_course_progress(user_id: int, db_path: Optional[str] = None) -> Dict[str, UserCourseProgress]:
    """Retrieve all course progress records for a user mapped by course_id."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM user_course_progress WHERE user_id = ? ORDER BY updated_at DESC;
        """, (user_id,))
        rows = cursor.fetchall()
        result: Dict[str, UserCourseProgress] = {}
        for row in rows:
            r = dict(row)
            result[r["course_id"]] = UserCourseProgress(
                course_id=r["course_id"],
                user_id=r["user_id"],
                status=r["status"],
                progress_percentage=float(r["progress_percentage"]),
                started_at=r["started_at"],
                completed_at=r["completed_at"],
                updated_at=r["updated_at"],
            )
        return result


def get_course_progress(user_id: int, course_id: str, db_path: Optional[str] = None) -> Optional[UserCourseProgress]:
    """Retrieve progress for a specific user and course."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM user_course_progress WHERE user_id = ? AND course_id = ?;
        """, (user_id, course_id))
        row = cursor.fetchone()
        if not row:
            return None
        r = dict(row)
        return UserCourseProgress(
            course_id=r["course_id"],
            user_id=r["user_id"],
            status=r["status"],
            progress_percentage=float(r["progress_percentage"]),
            started_at=r["started_at"],
            completed_at=r["completed_at"],
            updated_at=r["updated_at"],
        )


def get_user_completed_courses(user_id: int, db_path: Optional[str] = None) -> List[Course]:
    """Retrieve all courses marked as Completed by a user."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT c.*
            FROM courses c
            JOIN user_course_progress ucp ON c.course_id = ucp.course_id
            WHERE ucp.user_id = ? AND ucp.status = 'Completed'
            ORDER BY ucp.completed_at DESC;
        """, (user_id,))
        rows = cursor.fetchall()
        courses: List[Course] = []
        for row in rows:
            r = dict(row)
            prereqs = []
            if r.get("prerequisites_json"):
                try:
                    prereqs = json.loads(r["prerequisites_json"])
                except Exception:
                    prereqs = []
            courses.append(
                Course(
                    course_id=r["course_id"],
                    title=r["title"],
                    platform=r["platform"],
                    skill=r["skill"],
                    category=r["category"],
                    description=r["description"],
                    difficulty=r["difficulty"],
                    duration_hours=float(r["duration_hours"]),
                    is_free=bool(r["is_free"]),
                    url=r["url"],
                    rating=float(r["rating"]),
                    prerequisites=prereqs,
                )
            )
        return courses


def clear_stale_course_recommendations(
    user_id: int,
    current_role: str,
    db_path: Optional[str] = None,
) -> None:
    """Delete persisted course recommendations that do not match the current target role."""
    if not user_id or not current_role:
        return
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            DELETE FROM user_course_recommendations
            WHERE user_id = ? AND LOWER(TRIM(target_role)) != LOWER(TRIM(?));
            """,
            (user_id, current_role.strip()),
        )


def save_user_course_recommendations(
    user_id: int,
    target_role: str,
    recommendations: List[CourseRecommendation],
    db_path: Optional[str] = None,
) -> None:
    """Persist course recommendations for a user and target role."""
    now = datetime.now().isoformat()
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        for rec in recommendations:
            cursor.execute("""
                INSERT INTO user_course_recommendations (
                    user_id, course_id, target_role, reason, relevance_score, recommended_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id, course_id, target_role) DO UPDATE SET
                    reason = excluded.reason,
                    relevance_score = excluded.relevance_score,
                    recommended_at = excluded.recommended_at;
            """, (
                user_id,
                rec.course.course_id,
                target_role,
                rec.reason,
                rec.relevance_score,
                now,
            ))


def get_saved_course_recommendations(
    user_id: int,
    target_role: str,
    db_path: Optional[str] = None,
) -> List[CourseRecommendation]:
    """Retrieve persisted course recommendations for a user and target role."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT r.*, c.*, ucp.status as ucp_status, ucp.progress_percentage as ucp_progress
            FROM user_course_recommendations r
            JOIN courses c ON r.course_id = c.course_id
            LEFT JOIN user_course_progress ucp ON r.course_id = ucp.course_id AND r.user_id = ucp.user_id
            WHERE r.user_id = ? AND r.target_role = ?
            ORDER BY r.relevance_score DESC;
        """, (user_id, target_role))
        rows = cursor.fetchall()
        recommendations: List[CourseRecommendation] = []
        for row in rows:
            r = dict(row)
            prereqs = []
            if r.get("prerequisites_json"):
                try:
                    prereqs = json.loads(r["prerequisites_json"])
                except Exception:
                    prereqs = []
            course = Course(
                course_id=r["course_id"],
                title=r["title"],
                platform=r["platform"],
                skill=r["skill"],
                category=r["category"],
                description=r["description"],
                difficulty=r["difficulty"],
                duration_hours=float(r["duration_hours"]),
                is_free=bool(r["is_free"]),
                url=r["url"],
                rating=float(r["rating"]),
                prerequisites=prereqs,
            )
            recommendations.append(
                CourseRecommendation(
                    course=course,
                    relevance_score=float(r["relevance_score"]),
                    reason=r["reason"],
                    user_status=r["ucp_status"] or "Not Started",
                    progress_percentage=float(r["ucp_progress"] or 0.0),
                )
            )
        return recommendations
