"""Unit tests for Deterministic Role Readiness Calculation and Assessment-Progress Graph."""
import unittest

from models.schemas import (
    ProgressRecord,
    SkillValidation,
    ReadinessResult,
    UserProfile,
    Quiz,
    QuizQuestion,
)
from tools.learning_tools import (
    record_progress,
    initialize_skill_validations,
    calculate_readiness,
)
from tools.skill_tools import get_role_requirements
from agent.nodes import readiness_node, progress_tracking_node
from agent.graph import (
    build_assessment_progress_graph,
    build_progress_readiness_graph,
    run_assessment_progress_flow,
    run_readiness_evaluation,
)
from agent.state import AgentState


class TestReadinessFoundation(unittest.TestCase):
    """Test deterministic readiness calculation and recommendations."""

    def setUp(self):
        self.de_requirements = get_role_requirements("Data Engineer")

    def test_01_data_engineer_scenario(self):
        """
        Scenario:
        Python = 8
        SQL = 9
        Data Modeling = 8
        ETL = 5
        Spark = 3
        Data Warehousing = not validated

        Verify:
        Python, SQL, Data Modeling are validated.
        ETL is weak.
        Spark is weak.
        Data Warehousing is missing.
        Readiness is deterministic: 3.5 / 6 = 58.33%.
        Recommendation = 'Developing toward the target role.'
        """
        records = [
            record_progress(topic="Python", score=8.0, attempt_number=1),
            record_progress(topic="SQL", score=9.0, attempt_number=1),
            record_progress(topic="Data Modeling", score=8.0, attempt_number=1),
            record_progress(topic="ETL", score=5.0, attempt_number=1),
            record_progress(topic="Apache Spark", score=3.0, attempt_number=1),
        ]

        result = calculate_readiness(
            target_role="Data Engineer",
            role_requirements=self.de_requirements,
            progress_records=records,
        )

        self.assertIn("Python", result.validated_skills)
        self.assertIn("SQL", result.validated_skills)
        self.assertIn("Data Modeling", result.validated_skills)
        self.assertEqual(len(result.validated_skills), 3)

        self.assertIn("ETL", result.weak_skills)
        self.assertIn("Apache Spark", result.weak_skills)
        self.assertEqual(len(result.weak_skills), 2)

        self.assertIn("Data Warehousing", result.missing_skills)
        self.assertEqual(len(result.missing_skills), 1)

        self.assertAlmostEqual(result.readiness_percentage, 58.33, places=1)
        self.assertEqual(result.recommendation, "Developing toward the target role.")

    def test_02_claimed_unvalidated_contributes_zero(self):
        """Claimed-but-unvalidated skills must contribute 0%."""
        user_profile = UserProfile(
            name="Rahul Sharma",
            current_skills=["Python", "SQL", "Data Modeling", "ETL", "Apache Spark", "Data Warehousing"],
            experience="1 year",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=6,
        )
        validations = initialize_skill_validations(
            user_profile=user_profile,
            role_requirements=self.de_requirements,
            progress_records=[],
        )

        result = calculate_readiness(
            target_role="Data Engineer",
            role_requirements=self.de_requirements,
            progress_records=[],
            skill_validations=validations,
        )

        self.assertEqual(result.readiness_percentage, 0.0)
        self.assertEqual(len(result.validated_skills), 0)
        self.assertEqual(len(result.missing_skills), 6)
        self.assertEqual(result.recommendation, "Significant skill development required.")

    def test_03_recommendation_categories(self):
        """Test all 4 deterministic recommendation category thresholds."""
        # 0-39% (0.0 / 6 = 0%)
        res_0 = calculate_readiness("Data Engineer", self.de_requirements, progress_records=[])
        self.assertEqual(res_0.recommendation, "Significant skill development required.")

        # 40-59% (3.0 / 6 = 50%)
        recs_50 = [
            record_progress(topic="Python", score=8.0, attempt_number=1),
            record_progress(topic="SQL", score=8.0, attempt_number=1),
            record_progress(topic="Data Modeling", score=8.0, attempt_number=1),
        ]
        res_50 = calculate_readiness("Data Engineer", self.de_requirements, progress_records=recs_50)
        self.assertEqual(res_50.recommendation, "Developing toward the target role.")

        # 60-79% (4.0 / 6 = 66.67%)
        recs_66 = recs_50 + [record_progress(topic="ETL", score=8.0, attempt_number=1)]
        res_66 = calculate_readiness("Data Engineer", self.de_requirements, progress_records=recs_66)
        self.assertEqual(res_66.recommendation, "Approaching role readiness. Focus on remaining skill gaps.")

        # 80-100% (5.0 / 6 = 83.33%)
        recs_83 = recs_66 + [record_progress(topic="Apache Spark", score=8.0, attempt_number=1)]
        res_83 = calculate_readiness("Data Engineer", self.de_requirements, progress_records=recs_83)
        self.assertEqual(res_83.recommendation, "Strong readiness. Focus on advanced practice and interview preparation.")

    def test_04_readiness_node(self):
        """Test readiness_node populates state with ReadinessResult."""
        user_profile = UserProfile(
            name="Rahul Sharma",
            current_skills=["Python"],
            experience="1 year",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=6,
        )
        progress = [
            record_progress(topic="Python", score=9.0, attempt_number=1),
            record_progress(topic="SQL", score=9.0, attempt_number=1),
        ]
        state: AgentState = {
            "user_profile": user_profile,
            "role_requirements": self.de_requirements,
            "progress": progress,
        }

        output = readiness_node(state)
        self.assertIn("readiness_result", output)
        res = output["readiness_result"]
        self.assertIsInstance(res, ReadinessResult)
        self.assertEqual(res.target_role, "Data Engineer")
        self.assertIn("Python", res.validated_skills)
        self.assertIn("SQL", res.validated_skills)

    def test_05_assessment_progress_graph_flow(self):
        """
        Test the complete assessment-progress workflow:
        START -> answer_evaluation_node -> adaptive_learning_node -> progress_tracking_node -> readiness_node -> END
        """
        user_profile = UserProfile(
            name="Rahul Sharma",
            current_skills=["Python"],
            experience="1 year",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=6,
        )
        quiz = Quiz(
            topic="Python",
            difficulty="Easy",
            questions=[
                QuizQuestion(
                    question="What is the result of type([]) in Python?",
                    options=["list", "dict", "set", "tuple"],
                    correct_answer="list",
                    explanation="Square brackets denote a list in Python.",
                    difficulty="Easy",
                    topic="Python",
                ),
                QuizQuestion(
                    question="Which keyword defines a function?",
                    options=["def", "func", "function", "lambda"],
                    correct_answer="def",
                    explanation="The 'def' keyword is used in Python.",
                    difficulty="Easy",
                    topic="Python",
                ),
            ],
        )
        user_answers = {0: "list", 1: "def"}

        final_state = run_assessment_progress_flow(
            quiz=quiz,
            user_answers=user_answers,
            user_profile=user_profile,
            role_requirements=self.de_requirements,
        )

        self.assertIsNotNone(final_state.get("assessment_result"))
        self.assertIsNotNone(final_state.get("adaptive_decision"))
        self.assertIsNotNone(final_state.get("progress"))
        self.assertIsNotNone(final_state.get("progress_summary"))
        self.assertIsNotNone(final_state.get("skill_validations"))
        self.assertIsNotNone(final_state.get("readiness_result"))

        res = final_state["readiness_result"]
        self.assertIn("Python", res.validated_skills)


if __name__ == "__main__":
    unittest.main()
