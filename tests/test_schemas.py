"""Unit tests for Pydantic data schemas in models/schemas.py."""
import unittest
from pydantic import ValidationError
from models.schemas import (
    UserProfile,
    SkillGap,
    LearningWeek,
    LearningPlan,
    QuizQuestion,
    Quiz,
    AnswerEvaluation,
    ProgressRecord,
    ProfileInsight,
)


class TestSchemas(unittest.TestCase):
    """Test suite for validating Pydantic models."""

    # ------------------------------------------------------------------------
    # 1. UserProfile Tests
    # ------------------------------------------------------------------------
    def test_valid_user_profile_creation(self):
        """Test creating a valid UserProfile instance."""
        profile = UserProfile(
            name="Rahul",
            current_skills=["Python", "SQL", "Git"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )
        self.assertEqual(profile.name, "Rahul")
        self.assertEqual(profile.current_skills, ["Python", "SQL", "Git"])
        self.assertEqual(profile.experience, "Fresher")
        self.assertEqual(profile.target_role, "Data Engineer")
        self.assertEqual(profile.study_hours_per_day, 2.0)
        self.assertEqual(profile.target_duration_weeks, 8)

    def test_invalid_empty_name(self):
        """Test that empty or whitespace name is rejected."""
        with self.assertRaises(ValidationError):
            UserProfile(
                name="   ",
                current_skills=["Python"],
                experience="Fresher",
                target_role="Data Engineer",
                study_hours_per_day=2.0,
                target_duration_weeks=8,
            )

    def test_invalid_empty_current_skills(self):
        """Test that empty skills list is rejected."""
        with self.assertRaises(ValidationError):
            UserProfile(
                name="Rahul",
                current_skills=[],
                experience="Fresher",
                target_role="Data Engineer",
                study_hours_per_day=2.0,
                target_duration_weeks=8,
            )

    def test_invalid_study_hours(self):
        """Test that non-positive study hours are rejected."""
        with self.assertRaises(ValidationError):
            UserProfile(
                name="Rahul",
                current_skills=["Python"],
                experience="Fresher",
                target_role="Data Engineer",
                study_hours_per_day=0.0,
                target_duration_weeks=8,
            )

        with self.assertRaises(ValidationError):
            UserProfile(
                name="Rahul",
                current_skills=["Python"],
                experience="Fresher",
                target_role="Data Engineer",
                study_hours_per_day=-1.5,
                target_duration_weeks=8,
            )

    def test_invalid_duration(self):
        """Test that non-positive target duration weeks are rejected."""
        with self.assertRaises(ValidationError):
            UserProfile(
                name="Rahul",
                current_skills=["Python"],
                experience="Fresher",
                target_role="Data Engineer",
                study_hours_per_day=2.0,
                target_duration_weeks=0,
            )

        with self.assertRaises(ValidationError):
            UserProfile(
                name="Rahul",
                current_skills=["Python"],
                experience="Fresher",
                target_role="Data Engineer",
                study_hours_per_day=2.0,
                target_duration_weeks=-4,
            )

    # ------------------------------------------------------------------------
    # 2. SkillGap Tests
    # ------------------------------------------------------------------------
    def test_valid_skill_gap(self):
        """Test creating a valid SkillGap instance."""
        gap = SkillGap(
            skill="Apache Spark",
            category="Big Data",
            importance="Must-Have",
            current_level="None",
            gap="High",
            reason="Core requirement for building scalable data pipelines",
            dependencies=["Python", "SQL", "ETL"],
        )
        self.assertEqual(gap.skill, "Apache Spark")
        self.assertEqual(gap.category, "Big Data")
        self.assertEqual(gap.dependencies, ["Python", "SQL", "ETL"])

    def test_invalid_empty_skill_in_gap(self):
        """Test that empty skill name is rejected in SkillGap."""
        with self.assertRaises(ValidationError):
            SkillGap(
                skill="   ",
                category="Core",
                importance="High",
                current_level="None",
                gap="Missing",
            )

    # ------------------------------------------------------------------------
    # 3. LearningWeek & LearningPlan Tests
    # ------------------------------------------------------------------------
    def test_valid_learning_week(self):
        """Test creating a valid LearningWeek instance."""
        week = LearningWeek(
            week=1,
            topics=["Python OOP", "Iterators & Generators"],
            objectives=["Master advanced Python data structures"],
            estimated_hours=14.0,
            practice_tasks=["Build a custom batch data generator"],
        )
        self.assertEqual(week.week, 1)
        self.assertEqual(week.estimated_hours, 14.0)

    def test_invalid_learning_week_numbers(self):
        """Test that week <= 0 and estimated_hours <= 0 are rejected."""
        with self.assertRaises(ValidationError):
            LearningWeek(week=0, estimated_hours=10.0)

        with self.assertRaises(ValidationError):
            LearningWeek(week=1, estimated_hours=0.0)

    def test_valid_learning_plan(self):
        """Test creating a valid LearningPlan instance."""
        week1 = LearningWeek(
            week=1,
            topics=["SQL & Data Modeling"],
            objectives=["Understand 3NF and Star Schemas"],
            estimated_hours=14.0,
            practice_tasks=["Design a dimensional warehouse schema"],
        )
        plan = LearningPlan(
            target_role="Data Engineer",
            duration_weeks=8,
            total_hours=112.0,
            weeks=[week1],
        )
        self.assertEqual(plan.target_role, "Data Engineer")
        self.assertEqual(plan.duration_weeks, 8)
        self.assertEqual(plan.total_hours, 112.0)
        self.assertEqual(len(plan.weeks), 1)

    def test_invalid_learning_plan_empty_weeks(self):
        """Test that LearningPlan with empty weeks list is rejected."""
        with self.assertRaises(ValidationError):
            LearningPlan(
                target_role="Data Engineer",
                duration_weeks=8,
                total_hours=112.0,
                weeks=[],
            )

    # ------------------------------------------------------------------------
    # 4. QuizQuestion & Quiz Tests
    # ------------------------------------------------------------------------
    def test_valid_quiz_and_question(self):
        """Test creating a valid QuizQuestion and Quiz bundle."""
        q1 = QuizQuestion(
            question="What is an immutable sequence in Python?",
            options=["list", "tuple", "dict", "set"],
            correct_answer="tuple",
            explanation="Tuples cannot be modified after creation.",
            difficulty="easy",
            topic="Python",
        )
        quiz = Quiz(
            topic="Python",
            difficulty="easy",
            questions=[q1],
        )
        self.assertEqual(quiz.topic, "Python")
        self.assertEqual(len(quiz.questions), 1)
        self.assertEqual(quiz.questions[0].correct_answer, "tuple")

    def test_invalid_quiz_with_no_questions(self):
        """Test that Quiz with empty questions list is rejected."""
        with self.assertRaises(ValidationError):
            Quiz(
                topic="Python",
                difficulty="medium",
                questions=[],
            )

    # ------------------------------------------------------------------------
    # 5. AnswerEvaluation Tests
    # ------------------------------------------------------------------------
    def test_valid_answer_evaluation(self):
        """Test creating a valid AnswerEvaluation instance."""
        eval_res = AnswerEvaluation(
            question="Explain Spark Transformations vs Actions",
            user_answer="Transformations are lazy, actions trigger computation.",
            score=9.5,
            feedback="Accurate and concise explanation.",
            correct=True,
            missing_concepts=[],
            recommended_action="Proceed to Catalyst Optimizer concepts",
        )
        self.assertEqual(eval_res.score, 9.5)
        self.assertTrue(eval_res.correct)

    def test_answer_evaluation_score_outside_bounds_rejected(self):
        """Test that score < 0 or > 10 is rejected in AnswerEvaluation."""
        with self.assertRaises(ValidationError):
            AnswerEvaluation(
                question="What is SQL?",
                user_answer="Query language",
                score=10.5,
                feedback="Too high",
                correct=True,
            )

        with self.assertRaises(ValidationError):
            AnswerEvaluation(
                question="What is SQL?",
                user_answer="Query language",
                score=-1.0,
                feedback="Negative score",
                correct=False,
            )

    # ------------------------------------------------------------------------
    # 6. ProgressRecord Tests
    # ------------------------------------------------------------------------
    def test_valid_progress_record(self):
        """Test creating a valid ProgressRecord instance."""
        record = ProgressRecord(
            skill="Python",
            score=8.5,
            status="passed",
            attempt_number=1,
            completed=True,
        )
        self.assertEqual(record.skill, "Python")
        self.assertEqual(record.score, 8.5)
        self.assertEqual(record.attempt_number, 1)
        self.assertTrue(record.completed)

    def test_invalid_attempt_number_rejected(self):
        """Test that attempt_number <= 0 is rejected in ProgressRecord."""
        with self.assertRaises(ValidationError):
            ProgressRecord(
                skill="Python",
                score=8.0,
                status="in_progress",
                attempt_number=0,
                completed=False,
            )

        with self.assertRaises(ValidationError):
            ProgressRecord(
                skill="Python",
                score=8.0,
                status="in_progress",
                attempt_number=-2,
                completed=False,
            )

    def test_progress_record_score_outside_bounds_rejected(self):
        """Test that score < 0 or > 10 is rejected in ProgressRecord."""
        with self.assertRaises(ValidationError):
            ProgressRecord(
                skill="Python",
                score=11.0,
                status="passed",
                attempt_number=1,
                completed=True,
            )

    # ------------------------------------------------------------------------
    # 7. ProfileInsight Tests
    # ------------------------------------------------------------------------
    def test_valid_profile_insight(self):
        """Test creating a valid ProfileInsight instance."""
        insight = ProfileInsight(
            summary="Candidate has strong Python and SQL background for Data Engineering.",
            strengths=["Python", "SQL", "Git"],
            priority_gaps=["Apache Spark", "ETL", "Data Warehousing"],
            recommendation="Begin with ETL and dimensional data modeling.",
        )
        self.assertEqual(len(insight.strengths), 3)
        self.assertEqual(len(insight.priority_gaps), 3)
        self.assertTrue("Python" in insight.summary)


if __name__ == "__main__":
    unittest.main()
