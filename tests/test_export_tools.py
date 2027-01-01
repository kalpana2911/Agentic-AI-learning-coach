"""Unit tests for Learning Plan Export Tools (.ics, Markdown, PDF)."""
import pytest
import datetime
from tools.export_tools import (
    generate_ics_calendar,
    generate_markdown_roadmap,
    generate_pdf_roadmap,
)
from models.schemas import LearningPlan, LearningWeek, UserProfile, ReadinessResult


@pytest.fixture
def sample_plan_and_profile():
    plan = LearningPlan(
        target_role="Data Engineer",
        duration_weeks=2,
        total_hours=28.0,
        weeks=[
            LearningWeek(
                week=1,
                topics=["Python", "SQL"],
                objectives=["Master advanced SQL window functions", "Write modular Python scripts"],
                estimated_hours=14.0,
                practice_tasks=["Solve 5 LeetCode SQL hard queries", "Build CLI parser"],
            ),
            LearningWeek(
                week=2,
                topics=["Data Modeling", "ETL"],
                objectives=["Design star schemas", "Build pandas ETL pipeline"],
                estimated_hours=14.0,
                practice_tasks=["Model e-commerce dimensional schema", "Automate SQLite ETL"],
            ),
        ]
    )
    profile = UserProfile(
        name="Alex Mercer",
        current_skills=["Python", "Git"],
        experience="Junior (1-2 yrs)",
        target_role="Data Engineer",
        study_hours_per_day=2.0,
        target_duration_weeks=2,
    )
    readiness = ReadinessResult(
        target_role="Data Engineer",
        readiness_percentage=65.0,
        validated_skills=["Python"],
        missing_skills=["PySpark", "Airflow"],
    )
    return plan, profile, readiness


def test_generate_ics_calendar_returns_valid_ical(sample_plan_and_profile):
    plan, profile, _ = sample_plan_and_profile
    ics_str = generate_ics_calendar(
        learning_plan=plan,
        study_hours_per_day=profile.study_hours_per_day,
        start_date=datetime.date(2026, 9, 14),
    )

    assert "BEGIN:VCALENDAR" in ics_str
    assert "END:VCALENDAR" in ics_str
    assert "BEGIN:VEVENT" in ics_str
    assert "Python, SQL" in ics_str
    assert "SUMMARY:Study Week 1" in ics_str


def test_generate_markdown_roadmap_structure(sample_plan_and_profile):
    plan, profile, readiness = sample_plan_and_profile
    md_str = generate_markdown_roadmap(plan, profile, readiness)

    assert "# 🎓 Personalized Learning Roadmap: Data Engineer" in md_str
    assert "Alex Mercer" in md_str
    assert "65.0%" in md_str
    assert "| **Week 1** |" in md_str
    assert "| **Week 2** |" in md_str


def test_generate_pdf_roadmap_produces_non_empty_bytes(sample_plan_and_profile):
    plan, profile, readiness = sample_plan_and_profile
    pdf_bytes = generate_pdf_roadmap(plan, profile, readiness)

    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 500
    assert pdf_bytes.startswith(b"%PDF")
