"""Unit and Integration Tests for Agentic Router, Tool Selection, and Tool Executor (Step 18)."""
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
    NextBestAction,
)
from tools.skill_tools import get_role_requirements
from agent.router import select_agent_action
from agent.executor import execute_agent_action, TOOL_REGISTRY
from agent.nodes import router_node, executor_node
from agent.graph import (
    run_agent_router,
    run_execute_action,
    build_router_graph,
    build_agentic_loop_graph,
)
from database.database import (
    initialize_database,
    create_user,
    save_agent_action,
    get_latest_agent_action,
    get_agent_action_history,
)


class TestAgentRouter(unittest.TestCase):
    """24-Point Comprehensive Test Suite for Step 18 Agentic Router & Tool Executor."""

    def setUp(self):
        """Set up standard test candidate profile and role requirements."""
        self.user_profile = UserProfile(
            name="Rahul",
            current_skills=["Python", "SQL", "Data Modeling", "Git"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )
        self.role_reqs = get_role_requirements("Data Engineer")
        self.core_skills = self.role_reqs.get("core_skills", [])
        self.learning_order = self.role_reqs.get("learning_order", [])

    def test_01_no_assessment_state(self):
        """TEST 1: Initial unassessed state routes to 'learn' action on first core gap."""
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
        self.assertEqual(action.selected_tool, "resource_recommendation")
        self.assertEqual(action.priority, "High")
        self.assertIsNotNone(action.decision_trace)
        self.assertIn("Rule 6", action.decision_trace.selected_rule)

    def test_02_weak_prerequisite_blocks_advance(self):
        """TEST 2: Weak prerequisite (Score < 7) triggers 'revise' with Critical priority."""
        # Apache Spark depends on ETL. If ETL = 3.0, cannot study Spark.
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "Apache Spark",
            "progress": [
                ProgressRecord(skill="ETL", score=3.0, status="needs_review", attempt_number=1, completed=False)
            ],
            "skill_validations": [
                SkillValidation(skill="ETL", claimed=True, validated=False, score=3.0, last_attempt=1)
            ],
        }
        action = select_agent_action(state)
        self.assertEqual(action.action_type, "revise")
        self.assertEqual(action.topic, "ETL")
        self.assertEqual(action.difficulty, "Easy")
        self.assertEqual(action.priority, "Critical")
        self.assertIn("Rule 1", action.decision_trace.selected_rule)

    def test_03_current_topic_score_under_4(self):
        """TEST 3: Current topic score < 4.0 triggers 'revise' with Easy difficulty and High priority."""
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [
                ProgressRecord(skill="ETL", score=3.5, status="needs_review", attempt_number=1, completed=False)
            ],
            "assessment_result": [
                AnswerEvaluation(question="Q1", user_answer="A", score=3.5, feedback="Poor", correct=False, missing_concepts=[], recommended_action="Revise")
            ],
        }
        action = select_agent_action(state)
        self.assertEqual(action.action_type, "revise")
        self.assertEqual(action.topic, "ETL")
        self.assertEqual(action.difficulty, "Easy")
        self.assertEqual(action.priority, "High")
        self.assertIn("Rule 2", action.decision_trace.selected_rule)

    def test_04_current_topic_score_4_to_6(self):
        """TEST 4: Current topic score 4.0–6.9 triggers 'practice' with Medium difficulty."""
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [
                ProgressRecord(skill="ETL", score=5.5, status="in_progress", attempt_number=1, completed=False)
            ],
            "assessment_result": [
                AnswerEvaluation(question="Q1", user_answer="A", score=5.5, feedback="Developing", correct=True, missing_concepts=[], recommended_action="Practice")
            ],
        }
        action = select_agent_action(state)
        self.assertEqual(action.action_type, "practice")
        self.assertEqual(action.topic, "ETL")
        self.assertEqual(action.difficulty, "Medium")
        self.assertEqual(action.priority, "High")
        self.assertIn("Rule 3", action.decision_trace.selected_rule)

    def test_05_current_topic_score_7_to_8(self):
        """TEST 5: Current topic score 7.0–8.9 triggers 'advance' to next topic with Medium difficulty."""
        # Rahul scores 8.0 on ETL -> Prereqs for Spark satisfied -> Next action is Advance to Apache Spark
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [
                ProgressRecord(skill="Python", score=8.0, status="passed", attempt_number=1, completed=True),
                ProgressRecord(skill="SQL", score=8.0, status="passed", attempt_number=1, completed=True),
                ProgressRecord(skill="ETL", score=8.0, status="passed", attempt_number=1, completed=True),
            ],
            "assessment_result": [
                AnswerEvaluation(question="Q1", user_answer="A", score=8.0, feedback="Good", correct=True, missing_concepts=[], recommended_action="Advance")
            ],
        }
        action = select_agent_action(state)
        self.assertEqual(action.action_type, "advance")
        self.assertEqual(action.topic, "Apache Spark")
        self.assertEqual(action.difficulty, "Medium")
        self.assertEqual(action.priority, "High")
        self.assertIn("Rule 4", action.decision_trace.selected_rule)

    def test_06_current_topic_score_9_to_10(self):
        """TEST 6: Current topic score 9.0–10.0 triggers 'advance' with Hard difficulty."""
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [
                ProgressRecord(skill="Python", score=9.0, status="passed", attempt_number=1, completed=True),
                ProgressRecord(skill="SQL", score=9.0, status="passed", attempt_number=1, completed=True),
                ProgressRecord(skill="ETL", score=9.5, status="passed", attempt_number=1, completed=True),
            ],
            "assessment_result": [
                AnswerEvaluation(question="Q1", user_answer="A", score=9.5, feedback="Mastery", correct=True, missing_concepts=[], recommended_action="Advance")
            ],
        }
        action = select_agent_action(state)
        self.assertEqual(action.action_type, "advance")
        self.assertEqual(action.topic, "Apache Spark")
        self.assertEqual(action.difficulty, "Hard")
        self.assertEqual(action.priority, "High")
        self.assertIn("Rule 5", action.decision_trace.selected_rule)

    def test_07_all_core_skills_passed(self):
        """TEST 7: When all core role skills have score >= 7.0, triggers 'complete' action."""
        all_passed = [
            ProgressRecord(skill=s, score=8.5, status="passed", attempt_number=1, completed=True)
            for s in self.core_skills
        ]
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": self.core_skills[-1],
            "progress": all_passed,
        }
        action = select_agent_action(state)
        self.assertEqual(action.action_type, "complete")
        self.assertEqual(action.selected_tool, "readiness_calculation")
        self.assertEqual(action.difficulty, "Hard")
        self.assertIn("Rule 7", action.decision_trace.selected_rule)

    def test_08_dependency_protection_cross_role(self):
        """TEST 8: Dependency protection functions across different target roles (e.g. ML Engineer)."""
        ml_profile = UserProfile(
            name="Alice",
            current_skills=["Python"],
            experience="Junior",
            target_role="ML Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=12,
        )
        ml_reqs = get_role_requirements("ML Engineer")
        # Deep Learning depends on Machine Learning Algorithms
        state = {
            "user_profile": ml_profile,
            "role_requirements": ml_reqs,
            "current_topic": "Deep Learning",
            "progress": [
                ProgressRecord(skill="Machine Learning Algorithms", score=4.0, status="needs_review", attempt_number=1, completed=False)
            ],
        }
        action = select_agent_action(state)
        self.assertEqual(action.action_type, "revise")
        self.assertEqual(action.topic, "Machine Learning Algorithms")
        self.assertEqual(action.priority, "Critical")

    def test_09_correct_action_types(self):
        """TEST 9: Pydantic validation enforces strict action_type enum."""
        valid_action = AgentAction(
            action_type="advance",
            topic="ETL",
            difficulty="Medium",
            priority="High",
            reason="Prerequisites satisfied",
            selected_tool="resource_recommendation",
        )
        self.assertEqual(valid_action.action_type, "advance")

        with self.assertRaises(ValueError):
            AgentAction(
                action_type="invalid_action",
                topic="ETL",
            )

    def test_10_correct_topic_assignment(self):
        """TEST 10: Selected topic is non-empty, stripped, and matches required curriculum."""
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [
                ProgressRecord(skill="ETL", score=5.0, status="in_progress", attempt_number=1, completed=False)
            ],
        }
        action = select_agent_action(state)
        self.assertEqual(action.topic, "ETL")
        self.assertTrue(len(action.topic) > 0)

    def test_11_correct_difficulty_assignment(self):
        """TEST 11: Difficulty mapping properly validates Easy, Medium, and Hard."""
        for d in ["Easy", "Medium", "Hard"]:
            act = AgentAction(action_type="learn", topic="Python", difficulty=d)
            self.assertEqual(act.difficulty, d)

        with self.assertRaises(ValueError):
            AgentAction(action_type="learn", topic="Python", difficulty="Impossible")

    def test_12_correct_priority_assignment(self):
        """TEST 12: Priority validation correctly supports Critical, High, Medium, Low."""
        for p in ["Critical", "High", "Medium", "Low"]:
            act = AgentAction(action_type="learn", topic="Python", priority=p)
            self.assertEqual(act.priority, p)

        with self.assertRaises(ValueError):
            AgentAction(action_type="learn", topic="Python", priority="Urgent")

    def test_13_resource_recommendation_tool_selection(self):
        """TEST 13: Study actions select the 'resource_recommendation' tool."""
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
        }
        action = select_agent_action(state)
        self.assertEqual(action.selected_tool, "resource_recommendation")

    def test_14_quiz_tool_selection(self):
        """TEST 14: Action with action_type='quiz' sets selected_tool='quiz_generation'."""
        act = AgentAction(
            action_type="quiz",
            topic="ETL",
            difficulty="Medium",
            selected_tool="quiz_generation",
        )
        self.assertEqual(act.selected_tool, "quiz_generation")

    def test_15_revise_routing_execution(self):
        """TEST 15: execute_agent_action handles 'revise' action and retrieves resources."""
        act = AgentAction(
            action_type="revise",
            topic="ETL",
            difficulty="Easy",
            priority="Critical",
            reason="Need foundational review",
            selected_tool="resource_recommendation",
        )
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "Apache Spark",
        }
        updated_state = execute_agent_action(act, state)
        self.assertEqual(updated_state["current_topic"], "ETL")
        self.assertEqual(updated_state["difficulty"], "Easy")
        self.assertIsNotNone(updated_state.get("resource_recommendation"))
        self.assertIsNone(updated_state.get("quiz"))

    def test_16_practice_routing_execution(self):
        """TEST 16: execute_agent_action handles 'practice' action and retrieves practice resources."""
        act = AgentAction(
            action_type="practice",
            topic="ETL",
            difficulty="Medium",
            priority="High",
            reason="Reinforce developing skill",
            selected_tool="resource_recommendation",
        )
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
        }
        updated_state = execute_agent_action(act, state)
        self.assertEqual(updated_state["current_topic"], "ETL")
        self.assertEqual(updated_state["difficulty"], "Medium")
        self.assertIsNotNone(updated_state.get("resource_recommendation"))

    def test_17_advance_routing_execution(self):
        """TEST 17: execute_agent_action handles 'advance' action and transitions to next skill."""
        act = AgentAction(
            action_type="advance",
            topic="Apache Spark",
            difficulty="Medium",
            priority="High",
            reason="ETL passed; moving to Spark",
            selected_tool="resource_recommendation",
        )
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
        }
        updated_state = execute_agent_action(act, state)
        self.assertEqual(updated_state["current_topic"], "Apache Spark")
        self.assertIsNotNone(updated_state.get("resource_recommendation"))

    def test_18_complete_routing_execution(self):
        """TEST 18: execute_agent_action handles 'complete' action and updates readiness."""
        act = AgentAction(
            action_type="complete",
            topic="Data Engineer Capstone",
            difficulty="Hard",
            priority="High",
            reason="All core skills mastered",
            selected_tool="readiness_calculation",
        )
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "progress": [
                ProgressRecord(skill=s, score=8.0, status="passed", attempt_number=1, completed=True)
                for s in self.core_skills
            ],
        }
        updated_state = execute_agent_action(act, state)
        self.assertIsNotNone(updated_state.get("readiness_result"))
        self.assertEqual(updated_state["readiness_result"].readiness_percentage, 100.0)

    def test_19_decision_trace_structure(self):
        """TEST 19: AgentDecisionTrace contains observable facts, rules evaluated, no chain-of-thought."""
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [
                ProgressRecord(skill="ETL", score=8.0, status="passed", attempt_number=1, completed=True)
            ],
        }
        action = select_agent_action(state)
        trace = action.decision_trace
        self.assertIsNotNone(trace)
        self.assertTrue(len(trace.observed_state) >= 2)
        self.assertTrue(len(trace.rules_considered) >= 1)
        self.assertTrue(len(trace.selected_rule) > 0)
        self.assertTrue(len(trace.final_action) > 0)

    def test_20_invalid_or_incomplete_state_handling(self):
        """TEST 20: Router handles empty or partial AgentState gracefully without crashing."""
        empty_state = {}
        action = select_agent_action(empty_state)
        self.assertIsNotNone(action)
        self.assertIn(action.action_type, ["learn", "revise", "practice", "advance"])
        self.assertTrue(len(action.topic) > 0)

    def test_21_deterministic_repeatability(self):
        """TEST 21: Repeated executions of select_agent_action on identical state produce identical outputs."""
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [
                ProgressRecord(skill="ETL", score=5.0, status="in_progress", attempt_number=1, completed=False)
            ],
        }
        action1 = select_agent_action(state)
        action2 = select_agent_action(state)
        self.assertEqual(action1.action_type, action2.action_type)
        self.assertEqual(action1.topic, action2.topic)
        self.assertEqual(action1.difficulty, action2.difficulty)
        self.assertEqual(action1.priority, action2.priority)
        self.assertEqual(action1.reason, action2.reason)

    def test_22_tool_executor_registry_mapping(self):
        """TEST 22: TOOL_REGISTRY contains all required capabilities and metadata."""
        required_tools = [
            "profile_analysis",
            "role_requirements",
            "skill_gap_analysis",
            "learning_plan",
            "resource_recommendation",
            "quiz_generation",
            "answer_evaluation",
            "adaptive_learning",
            "progress_tracking",
            "readiness_calculation",
            "agent_router",
        ]
        for t in required_tools:
            self.assertIn(t, TOOL_REGISTRY)
            self.assertTrue(len(TOOL_REGISTRY[t]["description"]) > 0)

    def test_23_sqlite_persistence_and_retrieval(self):
        """TEST 23: save_agent_action and get_latest_agent_action persist and restore accurately."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tf:
            db_path = tf.name

        try:
            initialize_database(db_path)
            uid = create_user(self.user_profile, db_path=db_path)

            trace = AgentDecisionTrace(
                observed_state=["ETL score 8/10", "Prerequisites satisfied"],
                rules_considered=["Rule 4: Advance"],
                selected_rule="Rule 4 — Advance",
                final_action="Advance to Apache Spark",
            )
            act = AgentAction(
                action_type="advance",
                topic="Apache Spark",
                difficulty="Medium",
                priority="High",
                reason="ETL passed; ready for Spark",
                selected_tool="resource_recommendation",
                decision_trace=trace,
            )

            action_id = save_agent_action(user_id=uid, action=act, db_path=db_path)
            self.assertGreater(action_id, 0)

            retrieved = get_latest_agent_action(user_id=uid, db_path=db_path)
            self.assertIsNotNone(retrieved)
            self.assertEqual(retrieved.action_type, "advance")
            self.assertEqual(retrieved.topic, "Apache Spark")
            self.assertEqual(retrieved.difficulty, "Medium")
            self.assertIsNotNone(retrieved.decision_trace)
            self.assertEqual(retrieved.decision_trace.selected_rule, "Rule 4 — Advance")

            history = get_agent_action_history(user_id=uid, db_path=db_path)
            self.assertEqual(len(history), 1)
            self.assertEqual(history[0]["action_type"], "advance")
        finally:
            if os.path.exists(db_path):
                os.remove(db_path)

    def test_24_langgraph_router_and_executor_nodes(self):
        """TEST 24: router_node and executor_node run correctly within LangGraph workflows."""
        state = {
            "user_profile": self.user_profile,
            "role_requirements": self.role_reqs,
            "current_topic": "ETL",
            "progress": [
                ProgressRecord(skill="ETL", score=8.0, status="passed", attempt_number=1, completed=True)
            ],
        }
        # 1. Test standalone router graph
        router_state = run_agent_router(state)
        self.assertIn("selected_action", router_state)
        self.assertEqual(router_state["selected_action"].action_type, "advance")

        # 2. Test full agentic loop graph
        loop_graph = build_agentic_loop_graph()
        final_state = loop_graph.invoke(state)
        self.assertIn("selected_action", final_state)
        self.assertIn("resource_recommendation", final_state)
        self.assertEqual(final_state["current_topic"], "Apache Spark")


if __name__ == "__main__":
    unittest.main()
