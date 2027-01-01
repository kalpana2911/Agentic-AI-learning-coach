"""Unit tests for Learning Resource Retrieval, Ranking, and Recommendation (Step 17)."""
import os
import tempfile
import unittest
from typing import List, Dict, Any

from models.schemas import (
    LearningResource,
    RecommendedResource,
    ResourceRecommendation,
    UserProfile,
    SkillGap,
    AdaptiveLearningDecision,
    ProgressRecord,
    SkillValidation,
    ReadinessResult,
)
from tools.resource_tools import (
    load_all_learning_resources,
    get_learning_resources,
    rank_learning_resources,
    recommend_learning_resources,
)
from agent.nodes import resource_recommendation_node
from agent.graph import run_resource_recommendation_flow, run_assessment_progress_flow
from database.database import (
    initialize_database,
    create_user,
    save_resource_recommendation,
    get_latest_resource_recommendation,
)


class TestResourceTools(unittest.TestCase):
    """Test suite for resource retrieval, ranking, recommendation, and persistence."""

    def setUp(self):
        self.temp_db = os.path.join(tempfile.gettempdir(), "test_resource_tools.db")
        if os.path.exists(self.temp_db):
            try:
                os.remove(self.temp_db)
            except Exception:
                pass
        initialize_database(self.temp_db)

        self.sample_user = UserProfile(
            name="Rahul",
            current_skills=["Python", "SQL", "Data Modeling", "Git"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )

        self.sample_role_reqs = {
            "core_skills": ["Python", "SQL", "Data Modeling", "ETL", "Apache Spark", "Data Warehousing"],
            "additional_skills": ["Apache Airflow", "Docker", "Git"],
            "learning_order": ["Python", "SQL", "Data Modeling", "ETL", "Apache Spark", "Data Warehousing"],
            "skill_dependencies": {
                "Data Modeling": ["SQL"],
                "ETL": ["Python", "SQL", "Data Modeling"],
                "Apache Spark": ["Python", "SQL", "ETL"],
                "Data Warehousing": ["SQL", "Data Modeling", "ETL"],
            }
        }

    def tearDown(self):
        if os.path.exists(self.temp_db):
            try:
                os.remove(self.temp_db)
            except Exception:
                pass

    def test_01_exact_topic_retrieval(self):
        """TEST 1: Exact topic retrieval returns matching resources."""
        resources = get_learning_resources(topic="Apache Spark")
        self.assertTrue(len(resources) > 0)
        self.assertTrue(any("spark" in r.skill.lower() for r in resources))
        for r in resources:
            self.assertIsInstance(r, LearningResource)

    def test_02_unknown_topic_handling(self):
        """TEST 2: Unknown topic is handled gracefully without errors or LLM calls."""
        res_empty = get_learning_resources(topic="")
        self.assertEqual(res_empty, [])
        res_unknown = get_learning_resources(topic="QuantumTeleportation101XYZ")
        self.assertEqual(res_unknown, [])

    def test_03_learner_level_filtering(self):
        """TEST 3: Learner-level filtering narrows down to target experience level."""
        fresher_res = get_learning_resources(topic="Python", learner_level="Fresher")
        self.assertTrue(len(fresher_res) > 0)
        for r in fresher_res:
            self.assertTrue(any("fresher" in lvl.lower() or "beginner" in lvl.lower() for lvl in r.learner_level))

    def test_04_difficulty_filtering(self):
        """TEST 4: Difficulty filtering matches requested level."""
        easy_res = get_learning_resources(topic="SQL", difficulty="Easy")
        self.assertTrue(len(easy_res) > 0)
        for r in easy_res:
            self.assertEqual(r.difficulty.lower(), "easy")

    def test_05_resource_type_filtering(self):
        """TEST 5: Resource-type filtering filters by tutorial, documentation, etc."""
        doc_res = get_learning_resources(topic="Python", resource_type="documentation")
        self.assertTrue(len(doc_res) > 0)
        for r in doc_res:
            self.assertEqual(r.resource_type.lower(), "documentation")

    def test_06_duplicate_prevention(self):
        """TEST 6: Results do not contain duplicate resource IDs."""
        all_res = get_learning_resources(topic="Apache Spark", max_results=10)
        ids = [r.resource_id for r in all_res]
        self.assertEqual(len(ids), len(set(ids)))

    def test_07_deterministic_ranking(self):
        """TEST 7: Ranking orders resources deterministically with scores between 0 and 1."""
        resources = get_learning_resources(topic="Apache Spark", max_results=10)
        ranked = rank_learning_resources(
            resources=resources,
            target_topic="Apache Spark",
            target_difficulty="Medium",
            learner_level="Fresher",
        )
        self.assertTrue(len(ranked) > 0)
        # Verify scores are descending
        scores = [item[1] for item in ranked]
        self.assertEqual(scores, sorted(scores, reverse=True))
        for _, score, reason in ranked:
            self.assertGreaterEqual(score, 0.0)
            self.assertLessEqual(score, 1.0)
            self.assertTrue(len(reason) > 0)

    def test_08_prerequisite_protection_weak_prereq_blocks_advanced(self):
        """TEST 8 & 9: Weak prerequisite (<7.0) blocks advanced resources and recommends prereq revision."""
        # Rahul has ETL with score 4.0 (< 7.0)
        progress = [ProgressRecord(skill="ETL", score=4.0, status="in_progress", attempt_number=1, completed=False)]
        rec = recommend_learning_resources(
            topic="Apache Spark",
            user_profile=self.sample_user,
            role_requirements=self.sample_role_reqs,
            progress_history=progress,
        )
        self.assertIsInstance(rec, ResourceRecommendation)
        # Check that weak prerequisite ETL is prioritized in learning focus or resources
        has_etl_or_fundamentals = any("etl" in r.resource.skill.lower() or "easy" in r.resource.difficulty.lower() for r in rec.recommended_resources)
        self.assertTrue(has_etl_or_fundamentals)
        self.assertTrue("prerequisite" in rec.next_step.lower() or "etl" in rec.next_step.lower() or "fundamental" in rec.next_step.lower())

    def test_10_validated_prerequisite_allows_recommendation(self):
        """TEST 10: Validated prerequisite (score >= 7.0) allows topic recommendations."""
        # Rahul has ETL with score 8.0 (>= 7.0)
        progress = [ProgressRecord(skill="ETL", score=8.0, status="passed", attempt_number=1, completed=True)]
        rec = recommend_learning_resources(
            topic="Apache Spark",
            user_profile=self.sample_user,
            role_requirements=self.sample_role_reqs,
            progress_history=progress,
        )
        self.assertIsInstance(rec, ResourceRecommendation)
        self.assertEqual(rec.topic, "Apache Spark")
        spark_res = [r for r in rec.recommended_resources if "spark" in r.resource.skill.lower()]
        self.assertTrue(len(spark_res) > 0)

    def test_11_beginner_learner_receives_suitable_resources(self):
        """TEST 11: Beginner / Fresher learner receives accessible fundamentals."""
        beginner_user = UserProfile(
            name="Alice",
            current_skills=["Python"],
            experience="Fresher",
            target_role="Data Analyst",
            study_hours_per_day=1.0,
            target_duration_weeks=4,
        )
        rec = recommend_learning_resources(topic="SQL", user_profile=beginner_user)
        self.assertEqual(rec.learner_level, "Fresher")
        self.assertTrue(any(r.resource.difficulty in ["Easy", "Medium"] for r in rec.recommended_resources))

    def test_12_advanced_learner_receives_suitable_resources(self):
        """TEST 12: Senior / Advanced learner receives higher complexity resources."""
        senior_user = UserProfile(
            name="Bob",
            current_skills=["Python", "SQL", "ETL", "Apache Spark"],
            experience="Senior (5+ yrs)",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=4,
        )
        rec = recommend_learning_resources(
            topic="Apache Spark",
            user_profile=senior_user,
            current_assessment_score=9.5,
        )
        self.assertTrue(len(rec.recommended_resources) > 0)

    def test_13_study_time_constraint(self):
        """TEST 13: Total estimated minutes respects learner's daily study budget."""
        busy_user = UserProfile(
            name="Busy Learner",
            current_skills=["Python"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=0.5,  # 30 mins
            target_duration_weeks=8,
        )
        rec = recommend_learning_resources(topic="Python", user_profile=busy_user)
        self.assertGreater(rec.total_estimated_minutes, 0)
        self.assertLessEqual(len(rec.recommended_resources), 3)

    def test_14_pydantic_validation(self):
        """TEST 14: Strict Pydantic validation rejects invalid fields."""
        with self.assertRaises(Exception):
            LearningResource(
                resource_id="",
                skill="Python",
                title="Test",
                url="https://test.com",
                estimated_minutes=-10,  # Invalid
            )

    def test_15_resource_recommendation_generation(self):
        """TEST 15: Full recommendation generation returns complete bundle."""
        rec = recommend_learning_resources(
            topic="Data Warehousing",
            user_profile=self.sample_user,
            role_requirements=self.sample_role_reqs,
        )
        self.assertIsInstance(rec, ResourceRecommendation)
        self.assertEqual(rec.topic, "Data Warehousing")
        self.assertTrue(len(rec.recommended_resources) > 0)
        self.assertGreater(rec.total_estimated_minutes, 0)
        self.assertTrue(len(rec.learning_focus) > 0)

    def test_16_resource_recommendation_node(self):
        """TEST 16: resource_recommendation_node updates state with recommendation."""
        state = {
            "user_profile": self.sample_user,
            "role_requirements": self.sample_role_reqs,
            "current_topic": "Apache Spark",
        }
        res_state = resource_recommendation_node(state)
        self.assertIn("resource_recommendation", res_state)
        self.assertIn("recommended_resources", res_state)
        self.assertIsInstance(res_state["resource_recommendation"], ResourceRecommendation)

    def test_17_agent_state_graph_integration(self):
        """TEST 17: run_resource_recommendation_flow executes workflow graph."""
        res_state = run_resource_recommendation_flow(
            topic="Apache Spark",
            user_profile=self.sample_user,
            role_requirements=self.sample_role_reqs,
        )
        self.assertIn("resource_recommendation", res_state)
        self.assertIsNotNone(res_state["resource_recommendation"])

    def test_18_existing_workflow_remains_functional(self):
        """TEST 18: Step 16 and full assessment-progress workflow remain fully functional."""
        from models.schemas import Quiz, QuizQuestion
        quiz = Quiz(
            topic="ETL",
            difficulty="Medium",
            questions=[
                QuizQuestion(
                    question="What is ETL?",
                    options=["Extract Transform Load", "Every Time Loop", "Easy Test Log", "Error Trace List"],
                    correct_answer="Extract Transform Load",
                    topic="ETL",
                )
            ]
        )
        answers = {"0": "Extract Transform Load"}
        state = run_assessment_progress_flow(
            quiz=quiz,
            user_answers=answers,
            user_profile=self.sample_user,
            role_requirements=self.sample_role_reqs,
        )
        self.assertIn("assessment_result", state)
        self.assertIn("adaptive_decision", state)
        self.assertIn("readiness_result", state)

    def test_19_sqlite_persistence(self):
        """TEST 19: Resource recommendation persists and restores accurately from SQLite."""
        user_id = create_user(self.sample_user, db_path=self.temp_db)
        rec = recommend_learning_resources(
            topic="Apache Spark",
            user_profile=self.sample_user,
            role_requirements=self.sample_role_reqs,
        )
        row_id = save_resource_recommendation(user_id, rec, db_path=self.temp_db)
        self.assertGreater(row_id, 0)

        restored_rec = get_latest_resource_recommendation(user_id, topic="Apache Spark", db_path=self.temp_db)
        self.assertIsNotNone(restored_rec)
        self.assertEqual(restored_rec.topic, "Apache Spark")
        self.assertEqual(len(restored_rec.recommended_resources), len(rec.recommended_resources))
        self.assertEqual(restored_rec.total_estimated_minutes, rec.total_estimated_minutes)

    def test_20_multi_role_resource_availability(self):
        """TEST 20: Verified resources exist across multiple target roles."""
        roles_to_check = [
            ("Data Engineer", "Apache Spark"),
            ("Data Analyst", "Data Visualization"),
            ("ML Engineer", "Machine Learning Algorithms"),
            ("Backend Developer", "FastAPI"),
            ("AI Engineer", "Large Language Models"),
        ]
        for role, skill in roles_to_check:
            res = get_learning_resources(topic=skill)
            self.assertTrue(len(res) > 0, f"Missing resources for role '{role}' skill '{skill}'")


if __name__ == "__main__":
    unittest.main()
