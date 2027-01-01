"""Unit and integration tests for LangGraph workflow in agent/graph.py."""
import os
import unittest
from unittest.mock import patch

from agent.graph import build_graph, run_initial_analysis
from models.schemas import UserProfile, SkillGap, ProfileInsight, LearningPlan


class TestDeterministicLangGraphWorkflow(unittest.TestCase):
    """Test suite for deterministic graph execution with zero API calls."""

    def setUp(self):
        """Create test user profile for Rahul targeting Data Engineer."""
        self.user_profile = UserProfile(
            name="Rahul",
            current_skills=["python", "SQL", "git"],  # Test normalization
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )

    def test_graph_builds_successfully(self):
        """Verify that build_graph compiles the 5-node workflow without errors."""
        graph = build_graph()
        self.assertIsNotNone(graph)
        self.assertTrue(hasattr(graph, "invoke"), "Compiled graph must have invoke method")

    @patch.dict(os.environ, {"OPENROUTER_API_KEY": ""})
    def test_graph_executes_successfully_for_rahul(self):
        """Verify that graph executes end-to-end for candidate Rahul deterministically."""
        result = run_initial_analysis(self.user_profile)

        # 1. State returned
        self.assertIsInstance(result, dict)

        # 2. Verify known_skills are normalized
        self.assertIn("known_skills", result)
        known = result["known_skills"]
        self.assertEqual(len(known), 3)
        self.assertIn("Python", known)
        self.assertIn("SQL", known)
        self.assertIn("Git", known)

        # 3. Verify role_requirements populated from data/roles.json
        self.assertIn("role_requirements", result)
        role_req = result["role_requirements"]
        self.assertIn("core_skills", role_req)
        self.assertIn("additional_skills", role_req)
        self.assertIn("learning_order", role_req)
        self.assertIn("skill_dependencies", role_req)
        self.assertIn("Apache Spark", role_req["core_skills"])
        self.assertIn("ETL", role_req["core_skills"])
        self.assertIn("Data Warehousing", role_req["core_skills"])

        # 4. Verify skill_gaps list is populated
        self.assertIn("skill_gaps", result)
        gaps = result["skill_gaps"]
        self.assertTrue(len(gaps) > 0)
        self.assertTrue(all(isinstance(g, SkillGap) for g in gaps))

        # 5. Verify missing skills like ETL, Apache Spark, Data Warehousing are identified
        gap_map = {g.skill: g for g in gaps}
        self.assertIn("ETL", gap_map)
        self.assertIn("Apache Spark", gap_map)
        self.assertIn("Data Warehousing", gap_map)

        self.assertEqual(gap_map["ETL"].gap, "missing")
        self.assertEqual(gap_map["ETL"].current_level, "none")
        self.assertEqual(gap_map["Apache Spark"].gap, "missing")

        # 6. Verify claimed skills are marked as claimed
        self.assertIn("Python", gap_map)
        self.assertEqual(gap_map["Python"].current_level, "claimed")
        self.assertIn("SQL", gap_map)
        self.assertEqual(gap_map["SQL"].current_level, "claimed")
        self.assertIn("Git", gap_map)
        self.assertEqual(gap_map["Git"].current_level, "claimed")

        # 7. Verify profile_insight is generated and populated
        self.assertIn("profile_insight", result)
        insight = result["profile_insight"]
        self.assertIsNotNone(insight)
        if isinstance(insight, ProfileInsight):
            self.assertTrue(len(insight.summary) > 0)
            self.assertTrue(len(insight.recommendation) > 0)

        # 8. Verify learning_plan is generated and populated
        self.assertIn("learning_plan", result)
        plan = result["learning_plan"]
        self.assertIsInstance(plan, LearningPlan)
        self.assertEqual(plan.target_role, "Data Engineer")
        self.assertEqual(plan.duration_weeks, 8)
        self.assertEqual(plan.total_hours, 112.0)
        self.assertEqual(len(plan.weeks), 8)

        # 9. Verify messages channel is updated
        self.assertIn("messages", result)
        self.assertTrue(len(result["messages"]) >= 5)

    @patch.dict(os.environ, {"OPENROUTER_API_KEY": ""})
    def test_graph_executes_for_data_analyst(self):
        """Verify graph executes for Data Analyst role."""
        analyst_profile = UserProfile(
            name="Priya",
            current_skills=["Excel", "sql"],
            experience="Fresher",
            target_role="Data Analyst",
            study_hours_per_day=3.0,
            target_duration_weeks=10,
        )
        result = run_initial_analysis(analyst_profile)
        self.assertIn("SQL", result["known_skills"])
        self.assertIn("Excel", result["known_skills"])

        gap_map = {g.skill: g for g in result["skill_gaps"]}
        self.assertIn("Exploratory Data Analysis", gap_map)
        self.assertEqual(gap_map["Exploratory Data Analysis"].gap, "missing")
        self.assertIn("profile_insight", result)
        self.assertIn("learning_plan", result)
        self.assertEqual(result["learning_plan"].duration_weeks, 10)
        self.assertEqual(result["learning_plan"].total_hours, 210.0)

    def test_missing_user_profile_raises_error(self):
        """Verify that invoking graph without user_profile raises an error."""
        graph = build_graph()
        with self.assertRaises(ValueError):
            graph.invoke({})


class TestOpenRouterGraphIntegration(unittest.TestCase):
    """Live integration test for OpenRouter LLM-powered profile insight and learning plan."""

    @unittest.skipUnless(
        bool(os.getenv("OPENROUTER_API_KEY") and os.getenv("OPENROUTER_API_KEY") != "your_openrouter_api_key"),
        "Skipping live OpenRouter test because OPENROUTER_API_KEY is not configured."
    )
    def test_live_openrouter_profile_insight_and_plan(self):
        """Verify live OpenRouter response generation without exposing credentials in logs."""
        profile = UserProfile(
            name="Rahul",
            current_skills=["Python", "SQL", "Git"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )
        result = run_initial_analysis(profile)
        
        self.assertIn("profile_insight", result)
        self.assertIn("learning_plan", result)

        insight = result["profile_insight"]
        plan = result["learning_plan"]

        self.assertIsNotNone(insight)
        self.assertIsInstance(plan, LearningPlan)
        self.assertEqual(plan.duration_weeks, 8)
        self.assertEqual(plan.total_hours, 112.0)
        self.assertEqual(len(plan.weeks), 8)

        # Ensure no secret strings leaked into output
        api_key = os.getenv("OPENROUTER_API_KEY", "")
        self.assertNotIn(api_key, str(insight))
        self.assertNotIn(api_key, str(plan))


if __name__ == "__main__":
    unittest.main()
