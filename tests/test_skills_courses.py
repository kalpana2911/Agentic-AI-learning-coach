"""
Unit and integration tests for Skills & Courses module.
Covers schema validation, catalog querying, recommendation ranking, filtering,
progress tracking, SQLite persistence, user isolation, edge cases, and Claimed != Validated invariant.
"""
import unittest
import os
import tempfile
import sqlite3

from models.schemas import (
    Course,
    UserCourseProgress,
    CourseRecommendation,
    UserProfile,
    SkillGap,
    SkillValidation,
    ProgressRecord,
    JobDescriptionMatch,
)
from database.database import (
    initialize_database,
    seed_courses_catalog,
    list_courses,
    get_course,
    save_user_course_progress,
    get_user_course_progress,
    get_course_progress,
    get_user_completed_courses,
    save_user_course_recommendations,
    get_saved_course_recommendations,
    create_user,
)
from tools.course_tools import (
    get_all_courses_catalog,
    recommend_courses_for_learner,
    filter_and_sort_courses,
    generate_ai_course_guidance,
)


class TestSkillsCoursesModule(unittest.TestCase):
    """Test suite for Skills & Courses schemas, database operations, and recommendation algorithms."""

    def setUp(self):
        """Create a temporary SQLite database for test isolation."""
        self.temp_db_fd, self.temp_db_path = tempfile.mkstemp(suffix=".db")
        initialize_database(self.temp_db_path)
        seed_courses_catalog(self.temp_db_path)

        # Create two test users for isolation testing
        profile_a = UserProfile(
            name="Alice AI",
            experience="Fresher",
            target_role="AI Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
            current_skills=["Python", "SQL"],
        )
        self.user_a_id = create_user(profile_a, db_path=self.temp_db_path)

        profile_b = UserProfile(
            name="Bob Backend",
            experience="Mid-Level",
            target_role="Backend Developer",
            study_hours_per_day=3.0,
            target_duration_weeks=12,
            current_skills=["Python", "REST APIs"],
        )
        self.user_b_id = create_user(profile_b, db_path=self.temp_db_path)

    def tearDown(self):
        """Clean up temporary database file."""
        try:
            os.close(self.temp_db_fd)
            if os.path.exists(self.temp_db_path):
                os.remove(self.temp_db_path)
        except Exception:
            pass

    # -------------------------------------------------------------------------
    # 1. Schema Validation & Edge Cases
    # -------------------------------------------------------------------------
    def test_course_schema_valid(self):
        """Verify valid Course instantiation."""
        c = Course(
            course_id="test-course-101",
            title="Introduction to LangGraph",
            platform="DeepLearning.AI",
            skill="LangGraph",
            category="Core AI",
            description="Build cyclical AI state graphs.",
            difficulty="Intermediate",
            duration_hours=2.5,
            is_free=True,
            url="https://www.deeplearning.ai/short-courses/ai-agents-in-langgraph/",
            rating=4.9,
            prerequisites=["Python"],
        )
        self.assertEqual(c.course_id, "test-course-101")
        self.assertTrue(c.is_free)
        self.assertEqual(c.platform, "DeepLearning.AI")

    def test_course_schema_empty_fields_raise(self):
        """Verify Course validation fails on empty essential strings."""
        with self.assertRaises(ValueError):
            Course(
                course_id="",
                title="Invalid Course",
                platform="Coursera",
                skill="Python",
                url="https://coursera.org",
            )

    def test_user_course_progress_schema_status_normalization(self):
        """Verify UserCourseProgress normalizes status correctly."""
        ucp = UserCourseProgress(
            course_id="c-1",
            user_id=1,
            status="in progress",
            progress_percentage=45.0,
        )
        self.assertEqual(ucp.status, "In Progress")

        ucp_comp = UserCourseProgress(
            course_id="c-2",
            user_id=1,
            status="completed",
            progress_percentage=100.0,
        )
        self.assertEqual(ucp_comp.status, "Completed")

    # -------------------------------------------------------------------------
    # 2. Database Catalog & Query Filtering
    # -------------------------------------------------------------------------
    def test_catalog_seeded_correctly(self):
        """Verify the database catalog contains verified courses."""
        all_courses = list_courses(db_path=self.temp_db_path)
        self.assertGreaterEqual(len(all_courses), 30)

    def test_filter_courses_by_skill(self):
        """Verify querying courses by specific skill."""
        langgraph_courses = list_courses(db_path=self.temp_db_path, skill="LangGraph")
        self.assertGreaterEqual(len(langgraph_courses), 1)
        self.assertTrue(any("LangGraph" in c.title or "LangGraph" == c.skill for c in langgraph_courses))

    def test_filter_courses_by_difficulty(self):
        """Verify querying courses by difficulty."""
        beginner_courses = list_courses(db_path=self.temp_db_path, difficulty="Beginner")
        self.assertGreater(len(beginner_courses), 0)
        for c in beginner_courses:
            self.assertEqual(c.difficulty.lower(), "beginner")

    def test_filter_courses_by_free_and_paid(self):
        """Verify querying courses by free/paid status."""
        free_courses = list_courses(db_path=self.temp_db_path, is_free=True)
        paid_courses = list_courses(db_path=self.temp_db_path, is_free=False)
        self.assertGreater(len(free_courses), 0)
        self.assertGreater(len(paid_courses), 0)
        for c in free_courses:
            self.assertTrue(c.is_free)
        for c in paid_courses:
            self.assertFalse(c.is_free)

    def test_search_courses_keyword(self):
        """Verify keyword search matches titles or descriptions."""
        search_res = list_courses(db_path=self.temp_db_path, search="Docker")
        self.assertGreaterEqual(len(search_res), 1)
        self.assertTrue(any("Docker" in c.title or "Docker" == c.skill for c in search_res))

    # -------------------------------------------------------------------------
    # 3. Course Progress Tracking & User Isolation
    # -------------------------------------------------------------------------
    def test_user_course_progress_lifecycle(self):
        """Verify starting, tracking, and completing a course in SQLite."""
        course_id = "dl-ai-agents-langgraph"

        # Start course
        ok = save_user_course_progress(
            user_id=self.user_a_id,
            course_id=course_id,
            status="In Progress",
            progress_percentage=25.0,
            db_path=self.temp_db_path,
        )
        self.assertTrue(ok)

        prog_map = get_user_course_progress(self.user_a_id, db_path=self.temp_db_path)
        self.assertIn(course_id, prog_map)
        self.assertEqual(prog_map[course_id].status, "In Progress")
        self.assertEqual(prog_map[course_id].progress_percentage, 25.0)
        self.assertIsNotNone(prog_map[course_id].started_at)
        self.assertIsNone(prog_map[course_id].completed_at)

        # Complete course
        save_user_course_progress(
            user_id=self.user_a_id,
            course_id=course_id,
            status="Completed",
            progress_percentage=100.0,
            db_path=self.temp_db_path,
        )
        prog_updated = get_course_progress(self.user_a_id, course_id, db_path=self.temp_db_path)
        self.assertIsNotNone(prog_updated)
        self.assertEqual(prog_updated.status, "Completed")
        self.assertEqual(prog_updated.progress_percentage, 100.0)
        self.assertIsNotNone(prog_updated.completed_at)

        # Check completed list
        completed_courses = get_user_completed_courses(self.user_a_id, db_path=self.temp_db_path)
        self.assertEqual(len(completed_courses), 1)
        self.assertEqual(completed_courses[0].course_id, course_id)

    def test_user_data_isolation(self):
        """Verify User A's enrolled courses do not bleed into User B's dashboard."""
        course_id = "dl-adv-rag-eval"
        save_user_course_progress(
            user_id=self.user_a_id,
            course_id=course_id,
            status="In Progress",
            progress_percentage=50.0,
            db_path=self.temp_db_path,
        )

        user_a_progs = get_user_course_progress(self.user_a_id, db_path=self.temp_db_path)
        user_b_progs = get_user_course_progress(self.user_b_id, db_path=self.temp_db_path)

        self.assertIn(course_id, user_a_progs)
        self.assertNotIn(course_id, user_b_progs)
        self.assertEqual(len(user_b_progs), 0)

    # -------------------------------------------------------------------------
    # 4. Recommendation Engine Relevance & Missing Skill Prioritization
    # -------------------------------------------------------------------------
    def test_recommend_courses_for_missing_skills(self):
        """Verify AI Engineer lacking RAG and LangGraph gets those courses ranked top."""
        profile = UserProfile(
            name="Alice",
            experience="Fresher",
            target_role="AI Engineer",
            current_skills=["Python", "SQL"],
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )
        gaps = [
            SkillGap(skill="LangGraph", required_level="intermediate", current_level="missing", gap_severity="critical"),
            SkillGap(skill="RAG Systems", required_level="intermediate", current_level="missing", gap_severity="critical"),
            SkillGap(skill="Docker", required_level="foundational", current_level="missing", gap_severity="moderate"),
        ]
        reqs = {
            "core_skills": ["Python", "Prompt Engineering", "Large Language Models", "RAG Systems", "Vector Databases", "LangGraph"],
            "additional_skills": ["Docker", "Git"],
        }

        recs = recommend_courses_for_learner(
            user_profile=profile,
            role_requirements=reqs,
            skill_gaps=gaps,
            db_path=self.temp_db_path,
        )

        self.assertGreater(len(recs), 0)
        top_skills = [r.course.skill for r in recs[:3]]
        self.assertTrue("LangGraph" in top_skills or "RAG Systems" in top_skills)
        self.assertGreaterEqual(recs[0].relevance_score, 0.85)
        self.assertTrue(recs[0].is_missing_skill)

    def test_diagnostic_score_triggers_remediation_priority(self):
        """Verify low diagnostic quiz score (<4.0) boosts remediation course priority."""
        profile = UserProfile(
            name="Alice",
            experience="Fresher",
            target_role="AI Engineer",
            current_skills=["Python", "RAG Systems"],
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )
        # Learner claimed RAG Systems but failed quiz with score 3.0
        val_records = [
            SkillValidation(skill="RAG Systems", score=3.0, validated=False, claimed=True),
        ]
        reqs = {"core_skills": ["RAG Systems", "Python"]}

        recs = recommend_courses_for_learner(
            user_profile=profile,
            role_requirements=reqs,
            skill_validations=val_records,
            db_path=self.temp_db_path,
        )

        rag_recs = [r for r in recs if r.course.skill == "RAG Systems"]
        self.assertGreater(len(rag_recs), 0)
        self.assertIn("Remediation", rag_recs[0].reason)

    def test_in_progress_course_surfaced_for_resumption(self):
        """Verify In Progress course is elevated with current progress percentage."""
        profile = UserProfile(
            name="Alice",
            experience="Fresher",
            target_role="AI Engineer",
            current_skills=["Python"],
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )
        course_id = "dl-ai-agents-langgraph"
        user_progress = {
            course_id: UserCourseProgress(
                course_id=course_id,
                user_id=self.user_a_id,
                status="In Progress",
                progress_percentage=50.0,
            )
        }

        recs = recommend_courses_for_learner(
            user_profile=profile,
            user_course_progress=user_progress,
            db_path=self.temp_db_path,
        )

        langgraph_rec = next((r for r in recs if r.course.course_id == course_id), None)
        self.assertIsNotNone(langgraph_rec)
        self.assertEqual(langgraph_rec.user_status, "In Progress")
        self.assertEqual(langgraph_rec.progress_percentage, 50.0)

    def test_no_duplicate_courses_in_recommendations(self):
        """Verify recommendations list contains no duplicate course IDs."""
        profile = UserProfile(
            name="Alice",
            experience="Junior",
            target_role="AI Engineer",
            current_skills=["Python"],
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )
        recs = recommend_courses_for_learner(
            user_profile=profile,
            db_path=self.temp_db_path,
            limit=20,
        )
        course_ids = [r.course.course_id for r in recs]
        self.assertEqual(len(course_ids), len(set(course_ids)), "Duplicate course detected in recommendations")

    # -------------------------------------------------------------------------
    # 5. Invariant Test: Claimed != Validated
    # -------------------------------------------------------------------------
    def test_completing_course_does_not_falsely_validate_skill(self):
        """
        Critical Invariant: Completing a course records course completion in
        user_course_progress, but does NOT mark the skill as validated in
        user_skills. Only diagnostic tests / projects validate mastery (score >= 7.0).
        """
        course_id = "dl-ai-agents-langgraph"
        # User marks course completed
        save_user_course_progress(
            user_id=self.user_a_id,
            course_id=course_id,
            status="Completed",
            progress_percentage=100.0,
            db_path=self.temp_db_path,
        )

        # Check user_skills table in database
        with sqlite3.connect(self.temp_db_path) as conn:
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute("SELECT * FROM user_skills WHERE user_id = ? AND skill = 'LangGraph';", (self.user_a_id,))
            row = cur.fetchone()
            if row:
                self.assertEqual(row["validated"], 0, "Completing course must NOT mark skill as validated!")

    # -------------------------------------------------------------------------
    # 6. Edge Cases: Empty Profile & Missing Target Role
    # -------------------------------------------------------------------------
    def test_recommendations_with_none_profile(self):
        """Verify recommendations handle None profile gracefully without crashing."""
        recs = recommend_courses_for_learner(
            user_profile=None,
            db_path=self.temp_db_path,
        )
        self.assertIsInstance(recs, list)
        self.assertGreater(len(recs), 0)

    def test_filter_and_sort_courses_empty_list(self):
        """Verify filtering empty list returns empty list without error."""
        res = filter_and_sort_courses([], search_query="Python")
        self.assertEqual(res, [])

    def test_ai_course_guidance_generation(self):
        """Verify AI course guidance produces informative personalized summary."""
        profile = UserProfile(
            name="Kalpana",
            experience="Fresher",
            target_role="AI Engineer",
            current_skills=["Python"],
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )
        recs = recommend_courses_for_learner(user_profile=profile, db_path=self.temp_db_path)
        guidance = generate_ai_course_guidance(profile, recs, "AI Engineer")
        self.assertIn("Kalpana", guidance)
        self.assertIn("AI Engineer", guidance)

    def test_all_categories_have_courses_and_platform_diversity(self):
        """Verify every category has multiple courses and multi-platform availability."""
        all_courses = get_all_courses_catalog(db_path=self.temp_db_path)
        expected_categories = [
            "Machine Learning",
            "Core AI",
            "Data Engineering",
            "Analytics",
            "Backend & DevOps",
            "Foundational Programming",
        ]
        cat_counts = {}
        for c in all_courses:
            cat_counts[c.category] = cat_counts.get(c.category, 0) + 1

        for cat in expected_categories:
            self.assertIn(cat, cat_counts, f"Category {cat} must exist in catalog")
            self.assertGreaterEqual(cat_counts[cat], 5, f"Category {cat} must have at least 5 courses")

    def test_user_scenario_machine_learning_udemy_free_beginner(self):
        """Verify user's exact filter: Machine Learning + Udemy + Beginner + Free Only returns results."""
        all_courses = get_all_courses_catalog(db_path=self.temp_db_path)
        filtered = filter_and_sort_courses(
            courses=all_courses,
            category="Machine Learning",
            platform="Udemy",
            difficulty="Beginner",
            free_or_paid="Free Only",
        )
        self.assertGreater(len(filtered), 0, "Expected at least 1 free beginner ML course on Udemy")
        self.assertTrue(all(c.is_free for c in filtered))
        self.assertTrue(all(c.difficulty == "Beginner" for c in filtered))
        self.assertTrue(all(c.platform == "Udemy" for c in filtered))
        self.assertTrue(all(c.category == "Machine Learning" for c in filtered))


if __name__ == "__main__":
    unittest.main()
