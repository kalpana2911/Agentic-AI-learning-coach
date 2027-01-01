"""
Unit and Integration Tests for AI Mock Interviewer Tools and Persistence.
"""
import os
import pytest
import sqlite3
from models.schemas import (
    MockInterviewQuestion,
    MockInterviewTurn,
    QuestionFeedback,
    MockInterviewFeedback,
    MockInterviewSession,
    UserProfile,
)
from tools.interview_tools import (
    generate_mock_interview_questions,
    generate_interviewer_acknowledgment,
    create_mock_interview_session,
    record_candidate_answer,
    evaluate_mock_interview,
    format_interview_markdown_report,
    CURATED_INTERVIEW_BANKS,
)
from database.database import (
    initialize_database,
    create_user,
    save_mock_interview,
    get_mock_interviews,
    get_mock_interview_by_id,
    get_latest_mock_interview,
    delete_mock_interview,
)


@pytest.fixture
def temp_db(tmp_path):
    """Creates a clean temporary SQLite database for testing."""
    db_file = str(tmp_path / "test_mock_interview.db")
    initialize_database(db_file)
    return db_file


def test_curated_interview_banks_structure():
    """Verify curated bank contains questions for all 5 roles with proper fields."""
    roles = ["Data Engineer", "Data Analyst", "ML Engineer", "Backend Developer", "AI Engineer"]
    for r in roles:
        assert r in CURATED_INTERVIEW_BANKS, f"Role {r} missing from CURATED_INTERVIEW_BANKS"
        questions = CURATED_INTERVIEW_BANKS[r]
        assert len(questions) >= 3, f"Role {r} has fewer than 3 curated questions"
        for q in questions:
            assert "question_id" in q
            assert "topic" in q
            assert "question_type" in q
            assert "difficulty" in q
            assert "question_text" in q
            assert len(q["question_text"]) > 10
            assert "ideal_key_points" in q
            assert len(q["ideal_key_points"]) > 0


def test_generate_mock_interview_questions_all_roles():
    """Verify offline question generation for all 5 target roles."""
    roles = ["Data Engineer", "Data Analyst", "ML Engineer", "Backend Developer", "AI Engineer"]
    for r in roles:
        questions = generate_mock_interview_questions(
            target_role=r,
            focus_topic="Full Role Interview",
            difficulty="Mid-Level",
            num_questions=3,
            use_llm=False,
        )
        assert len(questions) == 3
        for q in questions:
            assert isinstance(q, MockInterviewQuestion)
            assert q.question_id
            assert q.topic
            assert q.question_text


def test_generate_mock_interview_questions_focus_topic():
    """Verify focus topic prioritization in question generation."""
    questions = generate_mock_interview_questions(
        target_role="Data Engineer",
        focus_topic="ETL",
        difficulty="Mid-Level",
        num_questions=2,
        use_llm=False,
    )
    assert len(questions) == 2
    # The first question should match the requested focus topic
    assert "ETL" in questions[0].topic or "ETL" in questions[0].question_text


def test_create_mock_interview_session():
    """Verify MockInterviewSession factory creates an active session."""
    session = create_mock_interview_session(
        target_role="Data Engineer",
        focus_topic="Full Role Interview",
        difficulty="Senior",
        num_questions=3,
        user_id=1,
        use_llm=False,
    )
    assert isinstance(session, MockInterviewSession)
    assert session.session_id
    assert session.target_role == "Data Engineer"
    assert session.difficulty == "Senior"
    assert len(session.questions) == 3
    assert len(session.turns) == 0
    assert session.current_question_idx == 0
    assert session.is_completed is False
    assert session.feedback is None


def test_record_candidate_answer_progression():
    """Verify candidate turn recording, interviewer acknowledgments, and state completion."""
    session = create_mock_interview_session(
        target_role="Data Engineer",
        difficulty="Mid-Level",
        num_questions=2,
        use_llm=False,
    )

    # Answer 1
    session, remark1 = record_candidate_answer(
        session,
        "We can diagnose bottlenecks using Apache Airflow task duration logs, optimize with PySpark broadcast joins, and implement partition pruning."
    )
    assert len(session.turns) == 1
    assert session.current_question_idx == 1
    assert session.is_completed is False
    assert "ETL" in remark1 or "Question 2" in remark1 or "Thank you" in remark1 or "explanation" in remark1

    # Answer 2 (final question)
    session, remark2 = record_candidate_answer(
        session,
        "A Star schema denormalizes dimensions for faster OLAP queries, while a Snowflake schema normalizes dimensions to reduce storage redundancy."
    )
    assert len(session.turns) == 2
    assert session.current_question_idx == 2
    assert session.is_completed is True
    assert session.completed_at is not None
    assert "concludes" in remark2.lower() or "feedback" in remark2.lower()


def test_evaluate_mock_interview_deterministic():
    """Verify deterministic rubric evaluation scoring, model answers, and verdicts."""
    session = create_mock_interview_session(
        target_role="Data Engineer",
        difficulty="Mid-Level",
        num_questions=2,
        use_llm=False,
    )
    session, _ = record_candidate_answer(
        session,
        "To resolve pipeline SLA breaches, I profile executor metrics in Spark UI, apply partition pruning, and salt join keys to eliminate data skew."
    )
    session, _ = record_candidate_answer(
        session,
        "Star Schema features denormalized tables for rapid BI queries, whereas Snowflake normalizes dimensions into sub-tables for zero data redundancy."
    )

    feedback = evaluate_mock_interview(session, use_llm=False)
    assert isinstance(feedback, MockInterviewFeedback)
    assert 1.0 <= feedback.overall_score <= 10.0
    assert 1.0 <= feedback.technical_score <= 10.0
    assert 1.0 <= feedback.communication_score <= 10.0
    assert 1.0 <= feedback.problem_solving_score <= 10.0
    assert 1.0 <= feedback.structure_score <= 10.0
    assert feedback.readiness_verdict in [
        "Strong Hire (Excellent Technical Depth)",
        "Hire (Meets Industry Benchmarks)",
        "Borderline / Needs Targeted Practice",
        "Not Yet Ready (Foundational Skill Gaps)"
    ]
    assert len(feedback.strengths_summary) > 0
    assert len(feedback.weaknesses_summary) > 0
    assert len(feedback.recommendations) > 0
    assert len(feedback.question_feedbacks) == 2

    for qf in feedback.question_feedbacks:
        assert isinstance(qf, QuestionFeedback)
        assert 1.0 <= qf.score <= 10.0
        assert qf.model_answer
        assert len(qf.model_answer) > 20


def test_evaluate_mock_interview_empty_session():
    """Verify edge case behavior when evaluating an empty session."""
    session = create_mock_interview_session(
        target_role="ML Engineer",
        num_questions=2,
        use_llm=False,
    )
    feedback = evaluate_mock_interview(session, use_llm=False)
    assert feedback.overall_score == 0.0
    assert feedback.readiness_verdict == "Not Yet Assessed"


def test_format_interview_markdown_report():
    """Verify markdown report generation contains scorecard and detailed feedback."""
    session = create_mock_interview_session(
        target_role="Backend Developer",
        num_questions=2,
        use_llm=False,
    )
    session, _ = record_candidate_answer(
        session,
        "Idempotency in payment APIs is ensured using unique client Idempotency-Key headers cached in Redis with atomic distributed locks."
    )
    evaluate_mock_interview(session, use_llm=False)

    report_md = format_interview_markdown_report(session)
    assert "# 🎙️ AI Mock Interview Debrief" in report_md
    assert "Executive Scorecard" in report_md
    assert "Overall Performance" in report_md
    assert "Question-by-Question Detailed Breakdown" in report_md
    assert "Staff Engineer Model Answer" in report_md


def test_mock_interview_sqlite_persistence(temp_db):
    """Verify full CRUD persistence for mock interviews in SQLite."""
    profile = UserProfile(
        name="Candidate Priya",
        current_skills=["Python", "SQL", "PySpark"],
        experience="Mid-Level",
        target_role="Data Engineer",
    )
    user_id = create_user(profile, db_path=temp_db)
    assert user_id > 0

    session = create_mock_interview_session(
        target_role="Data Engineer",
        focus_topic="PySpark",
        difficulty="Mid-Level",
        num_questions=2,
        user_id=user_id,
        use_llm=False,
    )
    session, _ = record_candidate_answer(
        session,
        "Data skew causes stragglers in Spark. We resolve it by salting keys and broadcasting small lookup tables."
    )
    evaluate_mock_interview(session, use_llm=False)

    # 1. Save mock interview
    row_id = save_mock_interview(user_id, session, db_path=temp_db)
    assert row_id > 0

    # 2. Get summaries
    summaries = get_mock_interviews(user_id, limit=5, db_path=temp_db)
    assert len(summaries) == 1
    assert summaries[0]["target_role"] == "Data Engineer"
    assert summaries[0]["focus_topic"] == "PySpark"
    assert summaries[0]["total_questions"] == 2
    assert summaries[0]["overall_score"] > 0.0

    # 3. Get full session by ID
    loaded_session = get_mock_interview_by_id(row_id, db_path=temp_db)
    assert loaded_session is not None
    assert loaded_session.session_id == session.session_id
    assert loaded_session.feedback is not None
    assert loaded_session.feedback.overall_score == session.feedback.overall_score
    assert len(loaded_session.turns) == 1

    # 4. Get latest session
    latest_session = get_latest_mock_interview(user_id, db_path=temp_db)
    assert latest_session is not None
    assert latest_session.session_id == session.session_id

    # 5. Delete mock interview
    deleted = delete_mock_interview(row_id, db_path=temp_db)
    assert deleted is True
    assert get_mock_interview_by_id(row_id, db_path=temp_db) is None
