"""Unit tests for Progress Tracking and Multi-Attempt Skill Management."""
import unittest

from models.schemas import (
    ProgressRecord,
    ProgressSummary,
    SkillValidation,
    UserProfile,
    AnswerEvaluation,
)
from tools.learning_tools import (
    record_progress,
    update_progress_history,
    calculate_progress_summary,
    initialize_skill_validations,
)
from agent.nodes import progress_tracking_node
from agent.state import AgentState


class TestProgressTracking(unittest.TestCase):
    """Test deterministic progress tracking and multi-attempt score preservation."""

    def test_01_score_2_needs_revision(self):
        """TEST 1: Score 2 -> needs_revision, completed=False."""
        rec = record_progress(topic="ETL", score=2.0, attempt_number=1)
        self.assertEqual(rec.status, "needs_revision")
        self.assertFalse(rec.completed)
        self.assertEqual(rec.score, 2.0)
        self.assertEqual(rec.attempt_number, 1)

    def test_02_score_5_in_progress(self):
        """TEST 2: Score 5 -> in_progress, completed=False."""
        rec = record_progress(topic="ETL", score=5.0, attempt_number=1)
        self.assertEqual(rec.status, "in_progress")
        self.assertFalse(rec.completed)
        self.assertEqual(rec.score, 5.0)
        self.assertEqual(rec.attempt_number, 1)

    def test_03_score_8_passed(self):
        """TEST 3: Score 8 -> passed, completed=True."""
        rec = record_progress(topic="ETL", score=8.0, attempt_number=1)
        self.assertEqual(rec.status, "passed")
        self.assertTrue(rec.completed)
        self.assertEqual(rec.score, 8.0)
        self.assertEqual(rec.attempt_number, 1)

    def test_04_score_10_passed(self):
        """TEST 4: Score 10 -> passed, completed=True."""
        rec = record_progress(topic="Python", score=10.0, attempt_number=1)
        self.assertEqual(rec.status, "passed")
        self.assertTrue(rec.completed)
        self.assertEqual(rec.score, 10.0)

    def test_05_multiple_attempts_etl(self):
        """TEST 5: Multiple attempts: ETL attempt 1 = 4, ETL attempt 2 = 8."""
        rec_attempt1 = record_progress(topic="ETL", score=4.0, attempt_number=1)
        self.assertEqual(rec_attempt1.score, 4.0)
        self.assertEqual(rec_attempt1.attempt_number, 1)
        self.assertEqual(rec_attempt1.status, "in_progress")

        history = [rec_attempt1]

        rec_attempt2 = record_progress(progress=history, topic="ETL", score=8.0, attempt_number=2)
        updated_history = update_progress_history(history, rec_attempt2)

        # Verify only 1 record remains for ETL and latest attempt data is preserved
        self.assertEqual(len(updated_history), 1)
        active_etl = updated_history[0]
        self.assertEqual(active_etl.skill, "ETL")
        self.assertEqual(active_etl.score, 8.0)
        self.assertEqual(active_etl.attempt_number, 2)
        self.assertEqual(active_etl.status, "passed")
        self.assertTrue(active_etl.completed)

    def test_06_progress_summary_calculation(self):
        """
        TEST 6: Progress summary with:
        Python = 8
        SQL = 9
        ETL = 5
        Spark = 3
        """
        records = [
            record_progress(topic="Python", score=8.0, attempt_number=1),
            record_progress(topic="SQL", score=9.0, attempt_number=1),
            record_progress(topic="ETL", score=5.0, attempt_number=1),
            record_progress(topic="Apache Spark", score=3.0, attempt_number=1),
        ]

        summary = calculate_progress_summary(records)

        self.assertEqual(summary.total_skills, 4)
        self.assertEqual(summary.completed_skills, 2)
        self.assertEqual(summary.in_progress_skills, 1)
        self.assertEqual(summary.needs_revision_skills, 1)
        self.assertEqual(summary.completion_percentage, 50.0)
        self.assertEqual(summary.average_score, 6.25)
        self.assertIn("Python", summary.strongest_skills)
        self.assertIn("SQL", summary.strongest_skills)
        self.assertIn("ETL", summary.weakest_skills)
        self.assertIn("Apache Spark", summary.weakest_skills)

    def test_07_claimed_skill_unvalidated(self):
        """TEST 7: Claimed skill: Python claimed=True, validated=False."""
        user_profile = UserProfile(
            name="Rahul Sharma",
            current_skills=["Python"],
            experience="1 year",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=6,
        )
        validations = initialize_skill_validations(user_profile=user_profile)
        python_val = next((v for v in validations if v.skill == "Python"), None)

        self.assertIsNotNone(python_val)
        self.assertTrue(python_val.claimed)
        self.assertFalse(python_val.validated)
        self.assertIsNone(python_val.score)

    def test_08_validated_skill_after_assessment(self):
        """TEST 8: Validated skill: Python score=8 -> validated=True, score=8."""
        user_profile = UserProfile(
            name="Rahul Sharma",
            current_skills=["Python"],
            experience="1 year",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=6,
        )
        progress = [record_progress(topic="Python", score=8.0, attempt_number=1)]
        validations = initialize_skill_validations(
            user_profile=user_profile,
            progress_records=progress,
        )
        python_val = next((v for v in validations if v.skill == "Python"), None)

        self.assertIsNotNone(python_val)
        self.assertTrue(python_val.claimed)
        self.assertTrue(python_val.validated)
        self.assertEqual(python_val.score, 8.0)
        self.assertEqual(python_val.last_attempt, 1)

    def test_09_progress_tracking_node_execution(self):
        """Test progress_tracking_node updates state deterministically."""
        user_profile = UserProfile(
            name="Rahul Sharma",
            current_skills=["Python", "SQL"],
            experience="1 year",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=6,
        )
        evaluations = [
            AnswerEvaluation(
                question="Q1",
                user_answer="A",
                score=8.0,
                feedback="Correct",
                correct=True,
                missing_concepts=[],
                recommended_action="",
            ),
            AnswerEvaluation(
                question="Q2",
                user_answer="B",
                score=8.0,
                feedback="Correct",
                correct=True,
                missing_concepts=[],
                recommended_action="",
            ),
        ]
        state: AgentState = {
            "user_profile": user_profile,
            "current_topic": "ETL",
            "assessment_result": evaluations,
            "progress": [],
        }

        output = progress_tracking_node(state)
        self.assertIn("progress", output)
        self.assertIn("progress_summary", output)
        self.assertIn("skill_validations", output)
        self.assertEqual(len(output["progress"]), 1)
        self.assertEqual(output["progress"][0].skill, "ETL")
        self.assertEqual(output["progress"][0].score, 8.0)
        self.assertEqual(output["progress"][0].status, "passed")
        self.assertTrue(output["progress"][0].completed)


if __name__ == "__main__":
    unittest.main()
