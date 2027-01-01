"""Unit tests for Job Description Matching, ATS Optimization, and STAR bullet generation."""
import pytest
from tools.jd_tools import (
    parse_job_description,
    match_resume_to_jd,
    generate_star_bullet_suggestions,
)
from models.schemas import JobDescriptionMatch, STARBulletSuggestion


def test_parse_job_description_extracts_title_and_skills():
    sample_jd = """
    Job Title: Senior Data Engineer
    Company: TechCorp
    Requirements:
    - 3+ years experience with Python and SQL
    - Hands-on experience with PySpark, Spark, and Airflow
    - Experience in Data Modeling and ETL Pipelines
    Preferred:
    - Docker, Kubernetes, and AWS
    - Knowledge of CI/CD and Agile
    """
    parsed = parse_job_description(sample_jd)
    assert "Data Engineer" in parsed["job_title"]
    assert "Python" in parsed["required_skills"] or "SQL" in parsed["required_skills"]
    assert any("Spark" in s for s in parsed["required_skills"]) or any("Airflow" in s for s in parsed["required_skills"])
    assert "CI/CD" in parsed["ats_keywords"] or "Agile" in parsed["ats_keywords"]


def test_match_resume_to_jd_computes_accurate_scores():
    sample_jd = """
    Requirements:
    - Python
    - SQL
    - PySpark
    - Airflow
    Preferred:
    - Docker
    - AWS
    """
    user_skills = ["Python", "SQL"]
    match_res = match_resume_to_jd(
        user_skills=user_skills,
        jd_text=sample_jd,
        target_role="Data Engineer"
    )

    assert isinstance(match_res, JobDescriptionMatch)
    assert "Python" in match_res.matched_skills
    assert "SQL" in match_res.matched_skills
    assert any("Spark" in s for s in match_res.missing_required_skills)
    assert any("Airflow" in s for s in match_res.missing_required_skills)
    assert 0.0 < match_res.match_percentage < 100.0
    assert match_res.ats_score > 0.0


def test_generate_star_bullet_suggestions_returns_structured_points():
    missing = ["PySpark", "Airflow", "Kafka"]
    suggestions = generate_star_bullet_suggestions(missing, target_role="Data Engineer")
    
    assert len(suggestions) == 3
    for s in suggestions:
        assert isinstance(s, STARBulletSuggestion)
        assert len(s.situation) > 10
        assert len(s.task) > 10
        assert len(s.action) > 10
        assert len(s.result) > 10
        assert len(s.full_bullet) > 20
