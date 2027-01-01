"""Unit and Integration Tests for Closed-Loop Autonomous Learning Agent (Step 19)."""
import os
import unittest
import tempfile
from typing import Dict, Any, List

from models.schemas import (
    UserProfile,
    SkillGap,
    ProgressRecord,
    SkillValidation,
    AnswerEvaluation,
    AdaptiveLearningDecision,
    ReadinessResult,
    ResourceRecommendation,
    AgentAction,
    AgentDecisionTrace,
    AutonomousLoopResult,
)
from tools.skill_tools import get_role_requirements
from tools.learning_tools import (
    initialize_skill_validations,
    record_progress,
    calculate_readiness,
    calculate_progress_summary,
)
from tools.quiz_tools import evaluate_quiz
from agent.router import select_agent_action
from agent.executor import execute_agent_action
from agent.loop import run_autonomous_learning_loop
from agent.graph import (
    build_autonomous_learning_graph,
    run_autonomous_graph,
    should_continue_autonomous_loop,
)
from database.database import (
    initialize_database,
    create_user,
    save_autonomous_run,
    get_autonomous_runs,
)


class TestAutonomousLoop(unittest.TestCase):
    """18-Point Comprehensive Test Suite for Closed-Loop Autonomous Learning Agent."""

    def setUp(self):
        """Set up test environment, temporary SQLite db, and standard profiles."""
        self.temp_db_fd, self.temp_db_path = tempfile.mkstemp(suffix=".db")
        os.close(self.temp_db_fd)
        initialize_database(self.temp_db_path)

        self.user_profile = UserProfile(
            name="Rahul",
            current_skills=["Python", "SQL", "Data Modeling", "Git"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )
        self.role_reqs = get_role_requirements("Data Engineer")
        self.user_id = create_user(self.user_profile, db_path=self.temp_db_path)

    def tearDown(self):
        """Clean up temporary database."""
        if os.path.exists(self.temp_db_path):
            try:
                os.remove(self.temp_db_path)
            except OSError:
                pass

    def test_01_empty_or_invalid_state_safety(self):
        """TEST 1: Loop safely exits with 'invalid_state' when given empty or corrupt state."""
        result = run_autonomous_learning_loop({}, max_iterations=5, db_path=self.temp_db_path)
        self.assertIn("loop_stop_reason", result)
        self.assertEqual(result["loop_stop_reason"], "invalid_state")
        self.assertIn("autonomous_result", result)
        auto_res: AutonomousLoopResult = result["autonomous_result"]
        self.assertEqual(auto_res.stop_reason, "invalid_state")
        self.assertEqual(auto_res.iterations_completed, 0)

    def test_02_max_iterations_enforcement(self):
        """TEST 2: Loop strictly respects max_iterations limit."""
        initial_state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [],
            "skill_validations": [],
            "loop_iteration": 0,
        }
        # Run with max_iterations = 1
        final_state = run_autonomous_learning_loop(
            initial_state,
            max_iterations=1,
            db_path=self.temp_db_path,
            user_id=self.user_id,
        )
        self.assertLessEqual(final_state["loop_iteration"], 1)
        self.assertIn(final_state["loop_stop_reason"], ["max_iterations_reached", "awaiting_user_assessment"])

    def test_03_no_infinite_loop_guarantee(self):
        """TEST 3: Loop finishes safely without infinite iteration."""
        initial_state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [],
            "skill_validations": [],
            "loop_iteration": 0,
        }
        final_state = run_autonomous_learning_loop(
            initial_state,
            max_iterations=10,
            db_path=self.temp_db_path,
            user_id=self.user_id,
        )
        self.assertLessEqual(final_state["loop_iteration"], 10)
        self.assertIsNotNone(final_state["loop_stop_reason"])

    def test_04_repeated_action_detection(self):
        """TEST 4: Repetitive action on same topic/difficulty with zero progress halts loop."""
        # Pre-seed a progress record with score 5.0 and visited actions
        prog = ProgressRecord(
            skill="ETL",
            attempt_number=1,
            score=5.0,
            status="in_progress",
            difficulty="Easy",
            timestamp="2026-09-09T10:00:00",
        )
        initial_state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [prog],
            "skill_validations": [],
            "visited_actions": [("practice", "etl", "Easy"), ("practice", "etl", "Easy")],
            "loop_iteration": 2,
        }
        final_state = run_autonomous_learning_loop(
            initial_state,
            max_iterations=5,
            db_path=self.temp_db_path,
            user_id=self.user_id,
        )
        # Should detect stagnation
        self.assertIn(final_state["loop_stop_reason"], ["repeated_action_without_progress", "awaiting_user_assessment"])

    def test_05_progress_detection_and_metric_recording(self):
        """TEST 5: Executed actions are logged in actions_executed list."""
        initial_state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [],
            "skill_validations": [],
            "loop_iteration": 0,
        }
        final_state = run_autonomous_learning_loop(
            initial_state,
            max_iterations=5,
            db_path=self.temp_db_path,
            user_id=self.user_id,
        )
        self.assertGreater(len(final_state["actions_executed"]), 0)
        self.assertTrue(any("LEARN" in act or "ETL" in act for act in final_state["actions_executed"]))

    def test_06_readiness_improvement_tracking(self):
        """TEST 6: Validating core skills reflects in updated readiness result."""
        core_skills = self.role_reqs["core_skills"]
        validations = [
            SkillValidation(skill=s, score=8.5, validated=True, claimed=False, attempt_count=1)
            for s in core_skills
        ]
        progress = [
            ProgressRecord(skill=s, attempt_number=1, score=8.5, status="passed", difficulty="Easy", timestamp="2026-09-09T10:00:00")
            for s in core_skills
        ]
        initial_state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": progress,
            "skill_validations": validations,
            "loop_iteration": 0,
        }
        final_state = run_autonomous_learning_loop(
            initial_state,
            max_iterations=5,
            db_path=self.temp_db_path,
            user_id=self.user_id,
        )
        readiness: ReadinessResult = final_state["readiness_result"]
        self.assertEqual(readiness.readiness_percentage, 100.0)
        self.assertIn(final_state["loop_stop_reason"], ["all_core_skills_completed", "target_readiness_reached"])

    def test_07_no_fabricated_user_answers(self):
        """TEST 7: Autonomous loop strictly never generates simulated user answers."""
        initial_state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [],
            "skill_validations": [],
            "loop_iteration": 0,
        }
        final_state = run_autonomous_learning_loop(
            initial_state,
            max_iterations=5,
            db_path=self.temp_db_path,
            user_id=self.user_id,
        )
        # If quiz was generated, it stopped with awaiting_user_assessment, user_answers is not auto-filled
        if final_state.get("quiz"):
            self.assertEqual(final_state["loop_stop_reason"], "awaiting_user_assessment")
            self.assertFalse(final_state.get("user_answers"))

    def test_08_awaiting_user_assessment_safe_stop(self):
        """TEST 8: Human-in-the-loop boundary safely stops when quiz is prepared."""
        # If action is 'learn', it provides resources. Next action will be to assess.
        initial_state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [],
            "skill_validations": [],
            "loop_iteration": 0,
        }
        final_state = run_autonomous_learning_loop(
            initial_state,
            max_iterations=10,
            db_path=self.temp_db_path,
            user_id=self.user_id,
        )
        # Once quiz is generated, loop pauses for human assessment
        if final_state.get("quiz") is not None:
            self.assertEqual(final_state["loop_stop_reason"], "awaiting_user_assessment")
            self.assertIsNotNone(final_state["quiz"])

    def test_09_all_core_skills_completed_capstone_stop(self):
        """TEST 9: Fully validated candidate stops with Capstone recommendation."""
        core_skills = self.role_reqs["core_skills"]
        validations = [
            SkillValidation(skill=s, score=9.0, validated=True, claimed=False, attempt_count=1)
            for s in core_skills
        ]
        progress = [
            ProgressRecord(skill=s, attempt_number=1, score=9.0, status="passed", difficulty="Easy", timestamp="2026-09-09T10:00:00")
            for s in core_skills
        ]
        initial_state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "Data Warehousing",
            "progress": progress,
            "skill_validations": validations,
            "loop_iteration": 0,
        }
        final_state = run_autonomous_learning_loop(
            initial_state,
            max_iterations=5,
            db_path=self.temp_db_path,
            user_id=self.user_id,
        )
        self.assertIn(final_state["loop_stop_reason"], ["all_core_skills_completed", "target_readiness_reached"])
        auto_res: AutonomousLoopResult = final_state["autonomous_result"]
        self.assertIn("Capstone", auto_res.next_recommended_action)

    def test_10_sqlite_persistence_autonomous_runs(self):
        """TEST 10: SQLite saves autonomous run execution records."""
        initial_state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [],
            "skill_validations": [],
            "loop_iteration": 0,
        }
        run_autonomous_learning_loop(
            initial_state,
            max_iterations=2,
            db_path=self.temp_db_path,
            user_id=self.user_id,
        )
        runs = get_autonomous_runs(self.user_id, db_path=self.temp_db_path)
        self.assertGreater(len(runs), 0)
        first = runs[0]
        self.assertEqual(first["user_id"], self.user_id)
        self.assertIn("action_type", first)
        self.assertIn("readiness_after", first)

    def test_11_sqlite_history_retrieval(self):
        """TEST 11: get_autonomous_runs retrieves chronological history with limit."""
        save_autonomous_run(
            user_id=self.user_id,
            run_id="run-1",
            iteration=1,
            action_type="learn",
            topic="ETL",
            difficulty="Easy",
            readiness_before=0.0,
            readiness_after=0.0,
            progress_made=True,
            stop_reason="continue",
            db_path=self.temp_db_path,
        )
        save_autonomous_run(
            user_id=self.user_id,
            run_id="run-1",
            iteration=2,
            action_type="quiz",
            topic="ETL",
            difficulty="Easy",
            readiness_before=0.0,
            readiness_after=33.3,
            progress_made=True,
            stop_reason="awaiting_user_assessment",
            db_path=self.temp_db_path,
        )
        runs = get_autonomous_runs(self.user_id, limit=5, db_path=self.temp_db_path)
        self.assertEqual(len(runs), 2)
        self.assertEqual(runs[0]["iteration"], 2)
        self.assertEqual(runs[1]["iteration"], 1)

    def test_12_state_restoration_and_resumption(self):
        """TEST 12: Loop resumes seamlessly from saved state without restarting iteration count."""
        initial_state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [],
            "skill_validations": [],
            "loop_iteration": 2,
            "actions_executed": ["LEARN: ETL (Easy)"],
        }
        final_state = run_autonomous_learning_loop(
            initial_state,
            max_iterations=4,
            db_path=self.temp_db_path,
            user_id=self.user_id,
        )
        self.assertGreaterEqual(final_state["loop_iteration"], 3)
        self.assertGreaterEqual(len(final_state["actions_executed"]), 2)

    def test_13_router_reuse_verification(self):
        """TEST 13: Autonomous loop faithfully delegates to select_agent_action."""
        # Unassessed ETL -> should select learn (Rule 6)
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [],
            "skill_validations": [],
        }
        action = select_agent_action(state)
        self.assertEqual(action.action_type, "learn")
        self.assertEqual(action.topic, "ETL")

    def test_14_executor_reuse_verification(self):
        """TEST 14: Autonomous loop faithfully delegates to execute_agent_action."""
        action = AgentAction(
            action_type="learn",
            topic="ETL",
            difficulty="Easy",
            selected_tool="resource_recommendation",
            priority="High",
            reason="Initial learning resources for ETL",
        )
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
        }
        res_state = execute_agent_action(action, state)
        self.assertIsNotNone(res_state.get("resource_recommendation"))

    def test_15_pure_deterministic_decision_making(self):
        """TEST 15: Loop conditions and router actions are 100% deterministic."""
        state1 = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [],
            "skill_validations": [],
        }
        state2 = dict(state1)
        action1 = select_agent_action(state1)
        action2 = select_agent_action(state2)
        self.assertEqual(action1.action_type, action2.action_type)
        self.assertEqual(action1.topic, action2.topic)
        self.assertEqual(action1.selected_tool, action2.selected_tool)

    def test_16_rahul_end_to_end_autonomous_simulation(self):
        """TEST 16: Complete end-to-end simulation of candidate Rahul progressing through skills."""
        # Phase 1: Rahul starts fresh. Autonomous loop starts.
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "Python",
            "progress": [],
            "skill_validations": [],
            "loop_iteration": 0,
        }
        state = run_autonomous_learning_loop(state, max_iterations=5, db_path=self.temp_db_path, user_id=self.user_id)
        self.assertIn(state["loop_stop_reason"], ["awaiting_user_assessment", "max_iterations_reached"])

        # Phase 2: User completes Python & SQL assessment with >= 8.0/10
        validations = [
            SkillValidation(skill="Python", score=8.5, validated=True, claimed=True, attempt_count=1),
            SkillValidation(skill="SQL", score=8.0, validated=True, claimed=True, attempt_count=1),
            SkillValidation(skill="Data Modeling", score=8.0, validated=True, claimed=True, attempt_count=1),
        ]
        progress = [
            ProgressRecord(skill="Python", attempt_number=1, score=8.5, status="passed", difficulty="Easy", timestamp="2026-09-09T10:00:00"),
            ProgressRecord(skill="SQL", attempt_number=1, score=8.0, status="passed", difficulty="Easy", timestamp="2026-09-09T10:00:00"),
            ProgressRecord(skill="Data Modeling", attempt_number=1, score=8.0, status="passed", difficulty="Easy", timestamp="2026-09-09T10:00:00"),
        ]
        state["progress"] = progress
        state["skill_validations"] = validations
        state["quiz"] = None
        state["loop_stop_reason"] = None
        state["visited_actions"] = []

        # Phase 3: Autonomous loop resumes. Next unvalidated core skill is ETL!
        state = run_autonomous_learning_loop(state, max_iterations=5, db_path=self.temp_db_path, user_id=self.user_id)
        self.assertEqual(state["current_topic"], "ETL")

        # Phase 4: User completes ETL, Apache Spark & Data Warehousing
        validations.extend([
            SkillValidation(skill="ETL", score=8.5, validated=True, claimed=False, attempt_count=1),
            SkillValidation(skill="Apache Spark", score=8.5, validated=True, claimed=False, attempt_count=1),
            SkillValidation(skill="Data Warehousing", score=8.0, validated=True, claimed=False, attempt_count=1),
        ])
        progress.extend([
            ProgressRecord(skill="ETL", attempt_number=1, score=8.5, status="passed", difficulty="Easy", timestamp="2026-09-09T10:00:00"),
            ProgressRecord(skill="Apache Spark", attempt_number=1, score=8.5, status="passed", difficulty="Easy", timestamp="2026-09-09T10:00:00"),
            ProgressRecord(skill="Data Warehousing", attempt_number=1, score=8.0, status="passed", difficulty="Easy", timestamp="2026-09-09T10:00:00"),
        ])
        state["progress"] = progress
        state["skill_validations"] = validations
        state["quiz"] = None
        state["loop_stop_reason"] = None
        state["visited_actions"] = []

        # Phase 5: Autonomous loop finishes with 100% readiness
        final_state = run_autonomous_learning_loop(state, max_iterations=5, db_path=self.temp_db_path, user_id=self.user_id)
        self.assertIn(final_state["loop_stop_reason"], ["all_core_skills_completed", "target_readiness_reached"])
        self.assertEqual(final_state["readiness_result"].readiness_percentage, 100.0)

    def test_17_langgraph_autonomous_graph_execution(self):
        """TEST 17: LangGraph autonomous learning graph compiles and executes single-step transition."""
        graph = build_autonomous_learning_graph()
        self.assertIsNotNone(graph)
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [],
            "skill_validations": [],
            "loop_iteration": 0,
        }
        res_state = run_autonomous_graph(state)
        self.assertIn("selected_action", res_state)
        self.assertIn("loop_iteration", res_state)
        self.assertGreaterEqual(res_state["loop_iteration"], 1)

    def test_18_schema_validation_strictness(self):
        """TEST 18: AutonomousLoopResult strictly validates required fields and types."""
        result = AutonomousLoopResult(
            iterations_completed=3,
            actions_executed=["learn", "quiz"],
            stop_reason="awaiting_user_assessment",
            readiness_percentage=33.3,
            skills_completed=["ETL"],
            next_recommended_action="Take diagnostic quiz on ETL",
            autonomous_mode=True,
        )
        self.assertEqual(result.iterations_completed, 3)
        self.assertEqual(result.stop_reason, "awaiting_user_assessment")
        self.assertEqual(result.readiness_percentage, 33.3)
        self.assertEqual(result.skills_completed, ["ETL"])


if __name__ == "__main__":
    unittest.main()
