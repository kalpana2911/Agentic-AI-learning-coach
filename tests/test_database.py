"""Unit tests for SQLite Persistence Layer."""
import unittest
import tempfile
import os
import sqlite3

from models.schemas import (
    UserProfile,
    SkillGap,
    LearningPlan,
    LearningWeek,
    Quiz,
    QuizQuestion,
    AnswerEvaluation,
    ProgressRecord,
    AdaptiveLearningDecision,
    SkillValidation,
    ReadinessResult,
    AgentAction,
    AgentDecisionTrace,
)
from database.database import (
    DatabaseManager,
    get_connection,
    initialize_database,
    create_user,
    get_user,
    get_user_by_name,
    update_user,
    get_or_create_user,
    list_all_users,
    save_skill_validations,
    get_skill_validations,
    save_learning_plan,
    get_latest_learning_plan,
    save_quiz_attempt,
    save_assessment_result,
    get_latest_assessment,
    save_progress,
    get_progress,
    save_adaptive_decision,
    get_latest_adaptive_decision,
    save_readiness_result,
    get_latest_readiness,
    save_agent_action,
    get_latest_agent_action,
    get_agent_action_history,
)


class TestDatabasePersistence(unittest.TestCase):
    """Test SQLite database operations and integrity on temporary databases."""

    def setUp(self):
        # Create a unique temporary database file for each test
        self.temp_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.temp_file.close()
        self.db_path = self.temp_file.name
        initialize_database(self.db_path)

        self.sample_profile = UserProfile(
            name="Rahul",
            current_skills=["Python", "SQL", "Git"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )

    def tearDown(self):
        if os.path.exists(self.db_path):
            try:
                os.remove(self.db_path)
            except PermissionError:
                pass

    def test_01_database_initialization_creates_tables(self):
        """TEST 1: Database initialization creates all required tables."""
        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = {row["name"] for row in cursor.fetchall()}

        expected_tables = {
            "users",
            "user_skills",
            "learning_plans",
            "quiz_attempts",
            "assessment_results",
            "progress",
            "adaptive_decisions",
            "readiness_results",
        }
        for table in expected_tables:
            self.assertIn(table, tables, f"Expected table '{table}' to exist in SQLite database.")

    def test_02_create_and_retrieve_user(self):
        """TEST 2: Create user and retrieve user."""
        user_id = create_user(self.sample_profile, self.db_path)
        self.assertGreater(user_id, 0)

        user_row = get_user(user_id, self.db_path)
        self.assertIsNotNone(user_row)
        self.assertEqual(user_row["name"], "Rahul")
        self.assertEqual(user_row["target_role"], "Data Engineer")
        self.assertEqual(user_row["study_hours_per_day"], 2.0)
        self.assertEqual(user_row["target_duration_weeks"], 8)

        by_name = get_user_by_name("Rahul", self.db_path)
        self.assertIsNotNone(by_name)
        self.assertEqual(by_name["id"], user_id)

    def test_03_save_and_retrieve_skill_validations(self):
        """TEST 3: Save and retrieve skill validations."""
        user_id = create_user(self.sample_profile, self.db_path)
        validations = [
            SkillValidation(skill="Python", claimed=True, validated=False, score=None, last_attempt=None),
            SkillValidation(skill="SQL", claimed=True, validated=False, score=None, last_attempt=None),
        ]
        save_skill_validations(user_id, validations, self.db_path)

        retrieved = get_skill_validations(user_id, self.db_path)
        self.assertEqual(len(retrieved), 2)
        py_val = next((v for v in retrieved if v.skill == "Python"), None)
        self.assertIsNotNone(py_val)
        self.assertTrue(py_val.claimed)
        self.assertFalse(py_val.validated)
        self.assertIsNone(py_val.score)

    def test_04_claimed_skill_remains_unvalidated(self):
        """TEST 4: Claimed skill remains unvalidated."""
        user_id = create_user(self.sample_profile, self.db_path)
        validations = [
            SkillValidation(skill="Git", claimed=True, validated=False, score=None, last_attempt=None)
        ]
        save_skill_validations(user_id, validations, self.db_path)

        retrieved = get_skill_validations(user_id, self.db_path)
        git_val = next((v for v in retrieved if v.skill == "Git"), None)
        self.assertIsNotNone(git_val)
        self.assertTrue(git_val.claimed)
        self.assertFalse(git_val.validated)

    def test_05_validated_skill_persists_with_score(self):
        """TEST 5: Validated skill persists with score."""
        user_id = create_user(self.sample_profile, self.db_path)
        validations = [
            SkillValidation(skill="Python", claimed=True, validated=True, score=8.0, last_attempt=1)
        ]
        save_skill_validations(user_id, validations, self.db_path)

        retrieved = get_skill_validations(user_id, self.db_path)
        py_val = next((v for v in retrieved if v.skill == "Python"), None)
        self.assertIsNotNone(py_val)
        self.assertTrue(py_val.claimed)
        self.assertTrue(py_val.validated)
        self.assertEqual(py_val.score, 8.0)
        self.assertEqual(py_val.last_attempt, 1)

    def test_06_learning_plan_save_and_load(self):
        """TEST 6: LearningPlan save/load preserves data."""
        user_id = create_user(self.sample_profile, self.db_path)
        plan = LearningPlan(
            target_role="Data Engineer",
            duration_weeks=8,
            total_hours=112.0,
            weeks=[
                LearningWeek(
                    week=1,
                    topics=["Python Core", "SQL Fundamentals"],
                    objectives=["Master syntax", "Write queries"],
                    estimated_hours=14.0,
                    practice_tasks=["Complete drills"],
                )
            ],
        )

        plan_id = save_learning_plan(user_id, plan, self.db_path)
        self.assertGreater(plan_id, 0)

        loaded_plan = get_latest_learning_plan(user_id, self.db_path)
        self.assertIsNotNone(loaded_plan)
        self.assertEqual(loaded_plan.target_role, "Data Engineer")
        self.assertEqual(loaded_plan.duration_weeks, 8)
        self.assertEqual(loaded_plan.total_hours, 112.0)
        self.assertEqual(len(loaded_plan.weeks), 1)
        self.assertEqual(loaded_plan.weeks[0].topics, ["Python Core", "SQL Fundamentals"])

    def test_07_quiz_attempt_persistence(self):
        """TEST 7: Quiz attempt persistence."""
        user_id = create_user(self.sample_profile, self.db_path)
        evaluations = [
            AnswerEvaluation(
                question="What is ETL?",
                user_answer="Extract Transform Load",
                score=10.0,
                feedback="Correct",
                correct=True,
                missing_concepts=[],
                recommended_action="",
            ),
            AnswerEvaluation(
                question="What is SQL?",
                user_answer="Query Language",
                score=10.0,
                feedback="Correct",
                correct=True,
                missing_concepts=[],
                recommended_action="",
            ),
        ]

        attempt_id = save_quiz_attempt(
            user_id=user_id,
            topic="ETL",
            difficulty="Easy",
            attempt_number=1,
            assessment_result=evaluations,
            db_path=self.db_path,
        )
        self.assertGreater(attempt_id, 0)

        with get_connection(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM quiz_attempts WHERE id = ?", (attempt_id,))
            row = cursor.fetchone()
            self.assertIsNotNone(row)
            self.assertEqual(row["topic"], "ETL")
            self.assertEqual(row["difficulty"], "Easy")
            self.assertEqual(row["total_questions"], 2)
            self.assertEqual(row["correct_answers"], 2)
            self.assertEqual(row["score"], 10.0)
            self.assertEqual(row["percentage"], 100.0)

    def test_08_assessment_result_persistence_and_retrieval(self):
        """TEST 8: Assessment result persistence."""
        user_id = create_user(self.sample_profile, self.db_path)
        evaluations = [
            AnswerEvaluation(
                question="What is ETL?",
                user_answer="Extract Transform Load",
                score=10.0,
                feedback="Correct",
                correct=True,
                missing_concepts=[],
                recommended_action="",
            )
        ]

        attempt_id = save_quiz_attempt(
            user_id=user_id,
            topic="ETL",
            difficulty="Easy",
            attempt_number=1,
            assessment_result=evaluations,
            db_path=self.db_path,
        )
        save_assessment_result(attempt_id, evaluations, self.db_path)

        latest_evals = get_latest_assessment(user_id, "ETL", self.db_path)
        self.assertIsNotNone(latest_evals)
        self.assertEqual(len(latest_evals), 1)
        self.assertEqual(latest_evals[0].question, "What is ETL?")
        self.assertEqual(latest_evals[0].score, 10.0)
        self.assertTrue(latest_evals[0].correct)

    def test_09_progress_update_single_current_record(self):
        """
        TEST 9: Progress update:
        Attempt 1 = 4
        Attempt 2 = 8
        Verify only one current record exists with score=8, attempt_number=2.
        """
        user_id = create_user(self.sample_profile, self.db_path)

        # Attempt 1
        rec1 = [ProgressRecord(skill="ETL", score=4.0, status="in_progress", attempt_number=1, completed=False)]
        save_progress(user_id, rec1, self.db_path)

        p1 = get_progress(user_id, self.db_path)
        self.assertEqual(len(p1), 1)
        self.assertEqual(p1[0].score, 4.0)
        self.assertEqual(p1[0].attempt_number, 1)

        # Attempt 2
        rec2 = [ProgressRecord(skill="ETL", score=8.0, status="passed", attempt_number=2, completed=True)]
        save_progress(user_id, rec2, self.db_path)

        p2 = get_progress(user_id, self.db_path)
        self.assertEqual(len(p2), 1)
        self.assertEqual(p2[0].skill, "ETL")
        self.assertEqual(p2[0].score, 8.0)
        self.assertEqual(p2[0].attempt_number, 2)
        self.assertEqual(p2[0].status, "passed")
        self.assertTrue(p2[0].completed)

    def test_10_adaptive_decision_persistence(self):
        """TEST 10: Adaptive decision persistence."""
        user_id = create_user(self.sample_profile, self.db_path)
        decision = AdaptiveLearningDecision(
            topic="ETL",
            score=8.0,
            percentage=80.0,
            attempt_number=1,
            action="progress",
            reason="Good mastery shown",
            recommended_topics=["Apache Spark"],
            exercises_to_add=1,
            should_advance=True,
            difficulty="Medium",
            reassessment_allowed=True,
        )

        dec_id = save_adaptive_decision(user_id, decision, self.db_path)
        self.assertGreater(dec_id, 0)

        loaded = get_latest_adaptive_decision(user_id, "ETL", self.db_path)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.topic, "ETL")
        self.assertEqual(loaded.action, "progress")
        self.assertEqual(loaded.score, 8.0)
        self.assertTrue(loaded.should_advance)

    def test_11_readiness_result_persistence(self):
        """TEST 11: Readiness result persistence."""
        user_id = create_user(self.sample_profile, self.db_path)
        readiness = ReadinessResult(
            target_role="Data Engineer",
            readiness_percentage=58.33,
            validated_skills=["Python", "SQL", "Data Modeling"],
            missing_skills=["Data Warehousing"],
            weak_skills=["ETL", "Apache Spark"],
            recommendation="Developing toward the target role.",
        )

        res_id = save_readiness_result(user_id, readiness, self.db_path)
        self.assertGreater(res_id, 0)

        loaded = get_latest_readiness(user_id, self.db_path)
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.target_role, "Data Engineer")
        self.assertAlmostEqual(loaded.readiness_percentage, 58.33, places=1)
        self.assertEqual(loaded.validated_skills, ["Python", "SQL", "Data Modeling"])
        self.assertEqual(loaded.recommendation, "Developing toward the target role.")

    def test_12_foreign_key_integrity(self):
        """TEST 12: Foreign-key integrity."""
        # Attempting to insert a learning plan with non-existent user_id 99999 should raise IntegrityError
        with self.assertRaises(sqlite3.IntegrityError):
            with get_connection(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO learning_plans (user_id, target_role, duration_weeks, total_hours, plan_json, created_at)
                    VALUES (99999, 'Data Engineer', 8, 112.0, '{}', '2026-09-09')
                """)

    def test_13_repeated_database_initialization_preserves_data(self):
        """TEST 13: Database can be initialized repeatedly without destroying data."""
        user_id = create_user(self.sample_profile, self.db_path)
        self.assertGreater(user_id, 0)

        # Run initialization multiple times
        initialize_database(self.db_path)
        initialize_database(self.db_path)

        user_row = get_user(user_id, self.db_path)
        self.assertIsNotNone(user_row)
        self.assertEqual(user_row["name"], "Rahul")

    def test_14_agent_action_history_limit_and_user_filter(self):
        """TEST 14: get_agent_action_history supports user filtering and limit parameters."""
        user_id_1 = create_user(self.sample_profile, self.db_path)
        user_id_2 = create_user(
            UserProfile(
                name="SecondUser",
                current_skills=["Python"],
                experience="Fresher",
                target_role="Data Analyst",
                study_hours_per_day=1.0,
                target_duration_weeks=4,
            ),
            self.db_path,
        )

        for i in range(5):
            action = AgentAction(
                action_type="revise" if i % 2 == 0 else "practice",
                selected_tool="resource_recommendation" if i % 2 == 0 else "generate_quiz",
                topic=f"Topic_{i}",
                reason=f"Reason {i}",
                priority="High",
                difficulty="Easy",
            )
            save_agent_action(user_id=user_id_1, action=action, db_path=self.db_path)

        # Add 1 action for user_id_2
        action_u2 = AgentAction(
            action_type="advance",
            selected_tool="generate_quiz",
            topic="SQL",
            reason="User 2 action",
            priority="Medium",
            difficulty="Medium",
        )
        save_agent_action(user_id=user_id_2, action=action_u2, db_path=self.db_path)

        # Test user_id_1 all actions
        history_u1 = get_agent_action_history(user_id=user_id_1, db_path=self.db_path)
        self.assertEqual(len(history_u1), 5)

        # Test user_id_1 with limit=2
        history_u1_limit = get_agent_action_history(user_id=user_id_1, limit=2, db_path=self.db_path)
        self.assertEqual(len(history_u1_limit), 2)
        # Verify descending order when limit is applied (most recent first)
        self.assertEqual(history_u1_limit[0]["topic"], "Topic_4")
        self.assertEqual(history_u1_limit[1]["topic"], "Topic_3")

        # Test global history with limit=3
        history_all_limit = get_agent_action_history(limit=3, db_path=self.db_path)
        self.assertEqual(len(history_all_limit), 3)

        # Test DatabaseManager instance method
        mgr = DatabaseManager(self.db_path)
        mgr_history = mgr.get_agent_action_history(user_id=user_id_1, limit=2)
        self.assertEqual(len(mgr_history), 2)


if __name__ == "__main__":
    unittest.main()
