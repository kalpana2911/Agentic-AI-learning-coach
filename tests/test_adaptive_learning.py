"""Unit and integration tests for adaptive learning policy and LangGraph integration."""
import os
import unittest
from dotenv import load_dotenv
from pydantic import ValidationError

from models.schemas import (
    AdaptiveLearningDecision,
    LearningPlan,
    LearningWeek,
    SkillGap,
    ProgressRecord,
    UserProfile,
    Quiz,
    QuizQuestion,
    AnswerEvaluation,
)
from tools.learning_tools import (
    adapt_learning,
    modify_learning_plan,
)
from agent.nodes import adaptive_learning_node
from agent.graph import (
    build_adaptive_graph,
    build_standalone_adaptive_graph,
    run_adaptive_learning,
    run_full_assessment_flow,
)

load_dotenv()


class TestDeterministicAdaptivePolicy(unittest.TestCase):
    """Unit tests verifying deterministic scoring and action policies."""

    def test_1_weak_learner(self):
        """TEST 1: Weak learner (Score: 2.0, Percentage: 20%) -> action='revision'."""
        decision = adapt_learning(
            topic="ETL",
            score=2.0,
            percentage=20.0,
            attempt_number=1,
        )
        self.assertEqual(decision.action, "revision")
        self.assertEqual(decision.exercises_to_add, 2)
        self.assertFalse(decision.should_advance)
        self.assertEqual(decision.difficulty, "Easy")
        self.assertTrue(decision.reassessment_allowed)

    def test_2_developing_learner(self):
        """TEST 2: Developing learner (Score: 5.0, Percentage: 50%) -> action='practice'."""
        decision = adapt_learning(
            topic="ETL",
            score=5.0,
            percentage=50.0,
            attempt_number=1,
        )
        self.assertEqual(decision.action, "practice")
        self.assertEqual(decision.exercises_to_add, 2)
        self.assertFalse(decision.should_advance)
        self.assertEqual(decision.difficulty, "Medium")
        self.assertTrue(decision.reassessment_allowed)

    def test_3_good_learner(self):
        """TEST 3: Good learner (Score: 8.0, Percentage: 80%) -> action='progress'."""
        decision = adapt_learning(
            topic="ETL",
            score=8.0,
            percentage=80.0,
            attempt_number=1,
        )
        self.assertEqual(decision.action, "progress")
        self.assertEqual(decision.exercises_to_add, 1)
        self.assertTrue(decision.should_advance)
        self.assertEqual(decision.difficulty, "Medium")
        self.assertTrue(decision.reassessment_allowed)

    def test_4_strong_learner(self):
        """TEST 4: Strong learner (Score: 10.0, Percentage: 100%) -> action='advanced'."""
        decision = adapt_learning(
            topic="ETL",
            score=10.0,
            percentage=100.0,
            attempt_number=1,
        )
        self.assertEqual(decision.action, "advanced")
        self.assertEqual(decision.exercises_to_add, 0)
        self.assertTrue(decision.should_advance)
        self.assertEqual(decision.difficulty, "Hard")
        self.assertTrue(decision.reassessment_allowed)

    def test_5_reassessment_limit(self):
        """TEST 5: Maximum reassessment attempts limit (attempt >= 2) disables further auto reassessments."""
        decision_attempt_2 = adapt_learning(
            topic="ETL",
            score=3.0,
            percentage=30.0,
            attempt_number=2,
        )
        self.assertFalse(decision_attempt_2.reassessment_allowed)
        self.assertIn("Maximum reassessment limit reached", decision_attempt_2.reason)

        decision_attempt_3 = adapt_learning(
            topic="ETL",
            score=4.0,
            percentage=40.0,
            attempt_number=3,
        )
        self.assertFalse(decision_attempt_3.reassessment_allowed)

    def test_6_dependency_protection_weak_prerequisite(self):
        """
        TEST 6: Prerequisite dependency protection.
        When prerequisite ETL is weak (< 7.0), dependent topic Apache Spark is NOT advanced.
        """
        role_req = {
            "learning_order": ["Python", "SQL", "Data Modeling", "ETL", "Apache Spark"],
            "skill_dependencies": {
                "Apache Spark": ["Python", "SQL", "ETL"],
                "ETL": ["Python", "SQL", "Data Modeling"],
            },
        }
        progress_history = [
            ProgressRecord(skill="Python", score=9.0, status="passed", attempt_number=1, completed=True),
            ProgressRecord(skill="SQL", score=9.0, status="passed", attempt_number=1, completed=True),
            ProgressRecord(skill="ETL", score=4.5, status="needs_review", attempt_number=1, completed=False),
        ]

        decision = adapt_learning(
            topic="Apache Spark",
            score=8.0,
            percentage=80.0,
            attempt_number=1,
            role_requirements=role_req,
            progress_history=progress_history,
        )

        # Spark must NOT advance because prerequisite ETL is weak
        self.assertFalse(decision.should_advance)
        self.assertIn(decision.action, ["revision", "practice"])
        self.assertIn("ETL", decision.recommended_topics)
        self.assertIn("Prerequisite dependency alert", decision.reason)

    def test_7_strong_prerequisite_allows_advancement(self):
        """
        TEST 7: Strong prerequisite allows progression toward next dependent topic.
        When ETL is strong (score >= 7.0), progression toward Apache Spark is allowed.
        """
        role_req = {
            "learning_order": ["Python", "SQL", "Data Modeling", "ETL", "Apache Spark"],
            "skill_dependencies": {
                "Apache Spark": ["Python", "SQL", "ETL"],
                "ETL": ["Python", "SQL", "Data Modeling"],
            },
        }
        progress_history = [
            ProgressRecord(skill="Python", score=9.0, status="passed", attempt_number=1, completed=True),
            ProgressRecord(skill="SQL", score=9.0, status="passed", attempt_number=1, completed=True),
            ProgressRecord(skill="Data Modeling", score=8.5, status="passed", attempt_number=1, completed=True),
        ]

        decision = adapt_learning(
            topic="ETL",
            score=9.0,
            percentage=90.0,
            attempt_number=1,
            role_requirements=role_req,
            progress_history=progress_history,
        )

        self.assertTrue(decision.should_advance)
        self.assertEqual(decision.action, "advanced")
        self.assertIn("Apache Spark", decision.recommended_topics)

    def test_8_schema_validation(self):
        """TEST 8: AdaptiveLearningDecision schema validation rejects invalid actions and difficulties."""
        # Invalid action rejected
        with self.assertRaises(ValidationError):
            AdaptiveLearningDecision(
                topic="ETL",
                score=8.0,
                percentage=80.0,
                attempt_number=1,
                action="skip_everything",  # Invalid action
                reason="Invalid",
                recommended_topics=[],
                exercises_to_add=1,
                should_advance=True,
                difficulty="Medium",
            )

        # Invalid difficulty rejected
        with self.assertRaises(ValidationError):
            AdaptiveLearningDecision(
                topic="ETL",
                score=8.0,
                percentage=80.0,
                attempt_number=1,
                action="progress",
                reason="Invalid",
                recommended_topics=[],
                exercises_to_add=1,
                should_advance=True,
                difficulty="Impossible",  # Invalid difficulty
            )


class TestLearningPlanIncrementalAdaptation(unittest.TestCase):
    """Test modify_learning_plan incremental updates."""

    def setUp(self):
        self.initial_plan = LearningPlan(
            target_role="Data Engineer",
            duration_weeks=4,
            total_hours=84.0,
            weeks=[
                LearningWeek(
                    week=1,
                    topics=["Python Foundations", "SQL Basics"],
                    objectives=["Learn syntax"],
                    estimated_hours=21.0,
                    practice_tasks=["Practice exercises"],
                ),
                LearningWeek(
                    week=2,
                    topics=["ETL Pipelines", "Data Extraction"],
                    objectives=["Build basic pipeline"],
                    estimated_hours=21.0,
                    practice_tasks=["Build ETL script"],
                ),
                LearningWeek(
                    week=3,
                    topics=["Apache Spark", "Distributed Computing"],
                    objectives=["Run Spark jobs"],
                    estimated_hours=21.0,
                    practice_tasks=["Spark lab"],
                ),
                LearningWeek(
                    week=4,
                    topics=["Data Warehousing", "Airflow"],
                    objectives=["Schedule jobs"],
                    estimated_hours=21.0,
                    practice_tasks=["Airflow DAG"],
                ),
            ],
        )

    def test_weak_topic_adds_practice_and_revision(self):
        """Test adapting plan for weak topic adds extra practice tasks and review topic marker."""
        decision = AdaptiveLearningDecision(
            topic="ETL Pipelines",
            score=3.0,
            percentage=30.0,
            attempt_number=1,
            action="revision",
            reason="Needs review",
            recommended_topics=["ETL Pipelines"],
            exercises_to_add=2,
            should_advance=False,
            difficulty="Easy",
        )
        adapted_plan = modify_learning_plan(self.initial_plan, decision)
        self.assertEqual(len(adapted_plan.weeks), 4)

        week2 = adapted_plan.weeks[1]
        self.assertTrue(any("Reinforcement" in t for t in week2.topics))
        self.assertTrue(len(week2.practice_tasks) >= 3)
        self.assertTrue(any("Targeted Practice" in t for t in week2.practice_tasks))

    def test_strong_topic_adds_advanced_challenge(self):
        """Test adapting plan for strong topic adds advanced challenge project."""
        decision = AdaptiveLearningDecision(
            topic="ETL Pipelines",
            score=10.0,
            percentage=100.0,
            attempt_number=1,
            action="advanced",
            reason="Exceptional",
            recommended_topics=["Apache Spark"],
            exercises_to_add=0,
            should_advance=True,
            difficulty="Hard",
        )
        adapted_plan = modify_learning_plan(self.initial_plan, decision)
        week2 = adapted_plan.weeks[1]
        self.assertTrue(any("Advanced Challenge" in t for t in week2.practice_tasks))


class TestAdaptiveLangGraphIntegration(unittest.TestCase):
    """Test adaptive node and graph workflow execution."""

    def setUp(self):
        self.quiz = Quiz(
            topic="ETL",
            difficulty="Easy",
            questions=[
                QuizQuestion(
                    question="What is Extract in ETL?",
                    options=["Extract data", "Load data", "Transform data", "Delete data"],
                    correct_answer="Extract data",
                    explanation="Extract retrieves data.",
                    difficulty="Easy",
                    topic="ETL",
                ),
            ],
        )

    def test_adaptive_learning_node_in_state(self):
        """Test adaptive_learning_node generates decision and updates state."""
        state = {
            "current_topic": "ETL",
            "assessment_result": [
                AnswerEvaluation(
                    question="What is Extract in ETL?",
                    user_answer="Extract data",
                    score=10.0,
                    feedback="Correct!",
                    correct=True,
                    missing_concepts=[],
                    recommended_action="Strong",
                )
            ],
            "progress": [
                ProgressRecord(skill="ETL", score=10.0, status="passed", attempt_number=1, completed=True)
            ],
        }
        result = adaptive_learning_node(state)
        self.assertIn("adaptive_decision", result)
        decision = result["adaptive_decision"]
        self.assertIsInstance(decision, AdaptiveLearningDecision)
        self.assertEqual(decision.topic, "ETL")
        self.assertEqual(decision.action, "advanced")
        self.assertTrue(decision.should_advance)
        self.assertEqual(decision.difficulty, "Hard")
        self.assertIn("messages", result)

    def test_run_full_assessment_flow(self):
        """Test full assessment graph execution (Quiz -> Evaluate -> Adaptive Decision)."""
        answers = {0: "Extract data"}
        result_state = run_full_assessment_flow(
            quiz=self.quiz,
            user_answers=answers,
        )
        self.assertIn("assessment_result", result_state)
        self.assertIn("progress", result_state)
        self.assertIn("adaptive_decision", result_state)

        decision = result_state["adaptive_decision"]
        self.assertEqual(decision.topic, "ETL")
        self.assertEqual(decision.action, "advanced")
        self.assertTrue(decision.should_advance)


if __name__ == "__main__":
    unittest.main()
