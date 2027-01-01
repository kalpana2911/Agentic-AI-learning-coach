"""Unit tests for UI helper utilities used by Streamlit frontend."""
import unittest

from utils.ui_helpers import (
    parse_comma_separated_skills,
    validate_profile_inputs,
    format_skill_gap_table,
    format_progress_table,
    format_readiness_display,
)
from models.schemas import (
    UserProfile,
    SkillGap,
    SkillValidation,
    ProgressRecord,
    ReadinessResult,
)


class TestAppHelpers(unittest.TestCase):
    """Test UI helper functions for parsing, validation, and table transformations."""

    def test_parse_comma_separated_skills(self):
        """Test parsing comma-separated skills with whitespace and deduplication."""
        self.assertEqual(
            parse_comma_separated_skills("Python, SQL, Git"),
            ["Python", "SQL", "Git"]
        )
        self.assertEqual(
            parse_comma_separated_skills("  Python ,  sql, SQL , Git  ,  "),
            ["Python", "sql", "Git"]
        )
        self.assertEqual(parse_comma_separated_skills(""), [])
        self.assertEqual(parse_comma_separated_skills(None), [])

    def test_validate_profile_inputs_success(self):
        """Test valid profile inputs produce a validated UserProfile instance."""
        is_valid, msg, profile = validate_profile_inputs(
            name="Rahul",
            skills_str="Python, SQL, Git",
            experience="Fresher",
            target_role="Data Engineer",
            study_hours=2.0,
            duration_weeks=8,
        )
        self.assertTrue(is_valid)
        self.assertEqual(msg, "")
        self.assertIsNotNone(profile)
        self.assertEqual(profile.name, "Rahul")
        self.assertEqual(profile.current_skills, ["Python", "SQL", "Git"])
        self.assertEqual(profile.study_hours_per_day, 2.0)
        self.assertEqual(profile.target_duration_weeks, 8)

    def test_validate_profile_inputs_empty_name(self):
        """Test validation fails when name is empty."""
        is_valid, msg, profile = validate_profile_inputs(
            name="",
            skills_str="Python, SQL",
            experience="Fresher",
            target_role="Data Engineer",
            study_hours=2.0,
            duration_weeks=8,
        )
        self.assertFalse(is_valid)
        self.assertIn("name", msg.lower())
        self.assertIsNone(profile)

    def test_validate_profile_inputs_empty_skills(self):
        """Test validation fails when no skills are provided."""
        is_valid, msg, profile = validate_profile_inputs(
            name="Rahul",
            skills_str=" , , ",
            experience="Fresher",
            target_role="Data Engineer",
            study_hours=2.0,
            duration_weeks=8,
        )
        self.assertFalse(is_valid)
        self.assertIn("skill", msg.lower())
        self.assertIsNone(profile)

    def test_validate_profile_inputs_invalid_hours(self):
        """Test validation fails when study hours <= 0."""
        is_valid, msg, profile = validate_profile_inputs(
            name="Rahul",
            skills_str="Python",
            experience="Fresher",
            target_role="Data Engineer",
            study_hours=0,
            duration_weeks=8,
        )
        self.assertFalse(is_valid)
        self.assertIn("hours", msg.lower())
        self.assertIsNone(profile)

    def test_validate_profile_inputs_invalid_duration(self):
        """Test validation fails when duration weeks <= 0."""
        is_valid, msg, profile = validate_profile_inputs(
            name="Rahul",
            skills_str="Python",
            experience="Fresher",
            target_role="Data Engineer",
            study_hours=2.0,
            duration_weeks=-1,
        )
        self.assertFalse(is_valid)
        self.assertIn("duration", msg.lower())
        self.assertIsNone(profile)

    def test_format_skill_gap_table(self):
        """Test formatting SkillGap models with claimed vs validated distinction."""
        gaps = [
            SkillGap(
                skill="Python",
                category="Core",
                importance="Must-Have",
                current_level="claimed",
                gap="claimed_unverified",
                dependencies=[],
            ),
            SkillGap(
                skill="ETL",
                category="Core",
                importance="Must-Have",
                current_level="none",
                gap="missing",
                dependencies=["Python", "SQL"],
            ),
        ]
        validations = [
            SkillValidation(skill="Python", claimed=True, validated=True, score=8.0, last_attempt=1),
            SkillValidation(skill="ETL", claimed=False, validated=False, score=5.0, last_attempt=1),
        ]

        table = format_skill_gap_table(gaps, validations)
        self.assertEqual(len(table), 2)
        self.assertEqual(table[0]["Skill"], "Python")
        self.assertIn("Validated", table[0]["Status"])
        self.assertEqual(table[1]["Skill"], "ETL")
        self.assertIn("Weak", table[1]["Status"])
        self.assertEqual(table[1]["Dependencies"], "Python, SQL")

    def test_format_progress_table(self):
        """Test formatting ProgressRecord models into table rows."""
        records = [
            ProgressRecord(skill="Python", score=8.0, status="passed", attempt_number=1, completed=True),
            ProgressRecord(skill="ETL", score=5.0, status="in_progress", attempt_number=1, completed=False),
        ]
        rows = format_progress_table(records)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["Skill"], "Python")
        self.assertIn("Passed", rows[0]["Status"])
        self.assertEqual(rows[0]["Mastered"], "Yes")
        self.assertEqual(rows[1]["Skill"], "ETL")
        self.assertIn("In Progress", rows[1]["Status"])
        self.assertEqual(rows[1]["Mastered"], "No")

    def test_validate_profile_inputs_unselected_role(self):
        """Test validation fails when target role is empty or Not Selected."""
        is_valid, msg, profile = validate_profile_inputs(
            name="Rahul",
            skills_str="Python, SQL",
            experience="Fresher",
            target_role="Not Selected",
            study_hours=2.0,
            duration_weeks=8,
        )
        self.assertFalse(is_valid)
        self.assertIn("target job role", msg.lower())

    def test_validate_profile_inputs_not_available_experience(self):
        """Test experience 'Not Available' is sanitized without defaulting to Fresher."""
        is_valid, msg, profile = validate_profile_inputs(
            name="Rahul",
            skills_str="Python, SQL",
            experience="Not Available",
            target_role="Data Engineer",
            study_hours=2.0,
            duration_weeks=8,
        )
        self.assertTrue(is_valid)
        self.assertEqual(profile.experience, "Not Specified")

    def test_format_readiness_display(self):
        """Test formatting ReadinessResult model."""
        res = ReadinessResult(
            target_role="Data Engineer",
            readiness_percentage=67.0,
            validated_skills=["Python", "SQL"],
            missing_skills=["Data Warehousing"],
            weak_skills=["ETL"],
            recommendation="Approaching role readiness.",
        )
        display = format_readiness_display(res)
        self.assertEqual(display["target_role"], "Data Engineer")
        self.assertEqual(display["percentage"], 67.0)
        self.assertEqual(display["validated_skills"], ["Python", "SQL"])
        self.assertEqual(display["recommendation"], "Approaching role readiness.")


    def test_build_assessment_history_chart_with_user_id(self):
        """Verify build_assessment_history_chart handles int user_id without TypeError."""
        from utils.ui_helpers import build_assessment_history_chart
        # When user has no records, safely returns None without error
        res = build_assessment_history_chart(999999)
        self.assertIsNone(res)

    def test_build_assessment_history_chart_with_records(self):
        """Verify build_assessment_history_chart handles List[ProgressRecord]."""
        from utils.ui_helpers import build_assessment_history_chart
        records = [
            ProgressRecord(skill="SQL", score=8.0, status="passed", attempt_number=1, completed=True),
            ProgressRecord(skill="Python", score=5.0, status="in_progress", attempt_number=1, completed=False),
        ]
        fig = build_assessment_history_chart(records)
        self.assertIsNotNone(fig)

    def test_build_assessment_history_chart_with_none(self):
        """Verify build_assessment_history_chart handles None safely."""
        from utils.ui_helpers import build_assessment_history_chart
        res = build_assessment_history_chart(None)
        self.assertIsNone(res)


if __name__ == "__main__":
    unittest.main()
