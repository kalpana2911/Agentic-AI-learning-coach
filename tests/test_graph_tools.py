"""Unit tests for Interactive Plotly DAG Graph Tools."""
import pytest
import plotly.graph_objects as go
from tools.graph_tools import build_skill_dependency_figure
from models.schemas import SkillGap, SkillValidation, ProgressRecord


def test_build_skill_dependency_figure_creates_valid_figure():
    gaps = [
        SkillGap(skill="Python", category="Core", importance="High", current_level="claimed", gap="none"),
        SkillGap(skill="PySpark", category="Core", importance="High", current_level="none", gap="missing"),
    ]
    validations = [
        SkillValidation(skill="Python", claimed=True, validated=True, score=8.5),
        SkillValidation(skill="SQL", claimed=True, validated=False, score=None),
    ]
    progress = [
        ProgressRecord(skill="Python", score=8.5, status="passed", attempt_number=1, completed=True)
    ]

    fig = build_skill_dependency_figure(
        target_role="Data Engineer",
        skill_gaps=gaps,
        validations=validations,
        progress=progress,
    )

    assert isinstance(fig, go.Figure)
    assert len(fig.data) >= 2 # Line trace and Marker trace
    assert "Interactive Skill Prerequisite" in fig.layout.title.text
