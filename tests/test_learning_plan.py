"""Unit and integration tests for learning plan generation in tools/learning_tools.py."""
import os
import unittest
from unittest.mock import patch

from models.schemas import UserProfile, SkillGap, LearningPlan, LearningWeek
from tools.learning_tools import generate_learning_plan
from tools.skill_tools import get_role_requirements


class TestDeterministicLearningPlan(unittest.TestCase):
    """Test suite for deterministic learning plan generation without OpenRouter API calls."""

    def setUp(self):
        """Setup user profile and role requirements for Rahul targeting Data Engineer."""
        self.user_profile = UserProfile(
            name="Rahul",
            current_skills=["Python", "SQL", "Git"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )
        self.role_requirements = get_role_requirements("Data Engineer")
        self.skill_gaps = [
            SkillGap(
                skill="Python",
                category="Core",
                importance="Must-Have",
                current_level="claimed",
                gap="claimed_unverified",
                reason="User provided in profile",
            ),
            SkillGap(
                skill="SQL",
                category="Core",
                importance="Must-Have",
                current_level="claimed",
                gap="claimed_unverified",
                reason="User provided in profile",
            ),
            SkillGap(
                skill="Git",
                category="Additional",
                importance="Good-to-Have",
                current_level="claimed",
                gap="claimed_unverified",
                reason="User provided in profile",
            ),
            SkillGap(
                skill="Data Modeling",
                category="Core",
                importance="Must-Have",
                current_level="none",
                gap="missing",
                reason="Core requirement",
                dependencies=["SQL"],
            ),
            SkillGap(
                skill="ETL",
                category="Core",
                importance="Must-Have",
                current_level="none",
                gap="missing",
                reason="Core requirement",
                dependencies=["Python", "SQL", "Data Modeling"],
            ),
            SkillGap(
                skill="Apache Spark",
                category="Core",
                importance="Must-Have",
                current_level="none",
                gap="missing",
                reason="Core requirement",
                dependencies=["Python", "SQL", "ETL"],
            ),
            SkillGap(
                skill="Data Warehousing",
                category="Core",
                importance="Must-Have",
                current_level="none",
                gap="missing",
                reason="Core requirement",
                dependencies=["SQL", "Data Modeling", "ETL"],
            ),
        ]

    def test_deterministic_learning_plan_structure(self):
        """Verify deterministic plan generation generates exact duration and hours."""
        plan = generate_learning_plan(
            user_profile=self.user_profile,
            role_requirements=self.role_requirements,
            skill_gaps=self.skill_gaps,
            use_llm=False,
        )

        self.assertIsInstance(plan, LearningPlan)
        self.assertEqual(plan.target_role, "Data Engineer")
        self.assertEqual(plan.duration_weeks, 8)
        self.assertEqual(plan.total_hours, 112.0)
        self.assertEqual(len(plan.weeks), 8)

        # Verify sequential week numbering and bounded hours
        for i, week in enumerate(plan.weeks):
            self.assertEqual(week.week, i + 1)
            self.assertEqual(week.estimated_hours, 14.0)
            self.assertTrue(len(week.topics) > 0)
            self.assertTrue(len(week.objectives) > 0)
            self.assertTrue(len(week.practice_tasks) > 0)

    def test_custom_duration_and_hours(self):
        """Verify plan respects arbitrary custom duration and study hours."""
        custom_profile = UserProfile(
            name="Aisha",
            current_skills=["Python"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=3.0,  # 21 hrs/week
            target_duration_weeks=4,  # 84 hrs total
        )
        plan = generate_learning_plan(
            user_profile=custom_profile,
            role_requirements=self.role_requirements,
            skill_gaps=self.skill_gaps,
            use_llm=False,
        )

        self.assertEqual(plan.duration_weeks, 4)
        self.assertEqual(plan.total_hours, 84.0)
        self.assertEqual(len(plan.weeks), 4)
        for week in plan.weeks:
            self.assertEqual(week.estimated_hours, 21.0)

    def test_error_handling_missing_inputs(self):
        """Verify that missing inputs raise clear ValueErrors."""
        with self.assertRaises(ValueError):
            generate_learning_plan(None, self.role_requirements, self.skill_gaps, use_llm=False)  # type: ignore

        with self.assertRaises(ValueError):
            generate_learning_plan(self.user_profile, {}, self.skill_gaps, use_llm=False)

        with self.assertRaises(ValueError):
            generate_learning_plan(self.user_profile, self.role_requirements, [], use_llm=False)


class TestLiveOpenRouterLearningPlan(unittest.TestCase):
    """Live OpenRouter integration test for learning plan generation."""

    @unittest.skipUnless(
        bool(os.getenv("OPENROUTER_API_KEY") and os.getenv("OPENROUTER_API_KEY") != "your_openrouter_api_key"),
        "Skipping live OpenRouter test because OPENROUTER_API_KEY is not configured."
    )
    def test_live_openrouter_learning_plan(self):
        """Verify real OpenRouter API call generates valid structured LearningPlan."""
        profile = UserProfile(
            name="Rahul",
            current_skills=["Python", "SQL", "Git"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )
        role_req = get_role_requirements("Data Engineer")
        gaps = [
            SkillGap(skill="Python", category="Core", importance="Must-Have", current_level="claimed", gap="claimed_unverified"),
            SkillGap(skill="SQL", category="Core", importance="Must-Have", current_level="claimed", gap="claimed_unverified"),
            SkillGap(skill="ETL", category="Core", importance="Must-Have", current_level="none", gap="missing"),
            SkillGap(skill="Apache Spark", category="Core", importance="Must-Have", current_level="none", gap="missing"),
        ]

        plan = generate_learning_plan(profile, role_req, gaps, use_llm=True)

        self.assertIsInstance(plan, LearningPlan)
        self.assertEqual(plan.target_role, "Data Engineer")
        self.assertEqual(plan.duration_weeks, 8)
        self.assertEqual(plan.total_hours, 112.0)
        self.assertEqual(len(plan.weeks), 8)

        for week in plan.weeks:
            self.assertIsInstance(week, LearningWeek)
            self.assertTrue(week.week >= 1)
            self.assertTrue(len(week.topics) > 0)
            self.assertTrue(len(week.objectives) > 0)

        # Verify no credentials leaked into string representation
        api_key = os.getenv("OPENROUTER_API_KEY", "")
        self.assertNotIn(api_key, str(plan))


if __name__ == "__main__":
    unittest.main()
