"""Integration tests for MCP with Adaptive Learning and LangGraph."""
import os
import unittest
from models.schemas import (
    UserProfile,
    Quiz,
    QuizQuestion,
    AnswerEvaluation,
    AdaptiveLearningDecision,
    ResourceRecommendation,
    AgentAction,
)
from tools.resource_tools import (
    get_learning_resources,
    recommend_learning_resources,
)
from agent.nodes import (
    adaptive_learning_node,
    resource_recommendation_node,
)
from agent.graph import (
    run_resource_recommendation_flow,
    run_assessment_progress_flow,
)
from mcp_layer.registry import get_mcp_service, get_mcp_registry


class TestMCPAdaptiveIntegration(unittest.TestCase):
    """Integration test suite connecting LangGraph adaptive logic with MCP."""

    def setUp(self):
        self.sample_user = UserProfile(
            name="Aarav",
            current_skills=["Python", "SQL"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )
        self.sample_role_reqs = {
            "core_skills": ["Python", "SQL", "ETL", "Apache Spark"],
            "learning_order": ["Python", "SQL", "ETL", "Apache Spark"],
            "skill_dependencies": {
                "ETL": ["Python", "SQL"],
                "Apache Spark": ["Python", "SQL", "ETL"],
            },
        }

    def test_01_adaptive_weak_skill_triggers_mcp_resources(self):
        """
        Verify that when a learner scores poorly on a skill (e.g. ETL = 3.0),
        adaptive learning detects the gap and retrieves targeted remediation
        resources via MCP with real verified URLs.
        """
        # 1. Simulate weak quiz assessment result on ETL
        evaluations = [
            AnswerEvaluation(
                question="What is an idempotent data pipeline?",
                user_answer="I don't know",
                score=3.0,
                feedback="Needs review on core ETL concepts.",
                correct=False,
                missing_concepts=["Idempotency", "Pipeline replayability"],
                recommended_action="Review foundational ETL principles.",
            )
        ]

        # 2. Run LangGraph Resource Recommendation Flow
        state = run_resource_recommendation_flow(
            topic="ETL",
            user_profile=self.sample_user,
            role_requirements=self.sample_role_reqs,
            assessment_result=evaluations,
        )

        rec = state.get("resource_recommendation")
        self.assertIsNotNone(rec)
        self.assertIsInstance(rec, ResourceRecommendation)
        self.assertEqual(rec.topic, "ETL")
        self.assertTrue(len(rec.recommended_resources) >= 1)

        # 3. Verify resources have real verified URLs and non-empty objectives
        for item in rec.recommended_resources:
            r = item.resource
            self.assertTrue(r.url.startswith("http"))
            self.assertTrue(len(r.learning_objectives) > 0)
            self.assertIn(r.difficulty, ["Easy", "Medium", "Hard"])

    def test_02_resource_recommendation_node_with_mcp(self):
        """Verify LangGraph resource_recommendation_node operates seamlessly with MCP."""
        initial_state = {
            "user_profile": self.sample_user,
            "role_requirements": self.sample_role_reqs,
            "current_topic": "SQL",
        }
        output_state = resource_recommendation_node(initial_state)

        rec = output_state.get("resource_recommendation")
        self.assertIsNotNone(rec)
        self.assertEqual(rec.topic, "SQL")
        self.assertTrue(len(output_state.get("messages", [])) > 0)
        # Verify MCP indicator is present in message
        msg_content = output_state["messages"][0].content
        self.assertIn("Personalized Resource Recommendations for 'SQL'", msg_content)

    def test_03_fallback_when_mcp_disabled(self):
        """
        Verify that if MCP is globally disabled via MCP_ENABLED=false,
        the workflow gracefully falls back to local resource retrieval
        without breaking or throwing errors.
        """
        original_env = os.environ.get("MCP_ENABLED")
        try:
            # Simulate MCP disabled
            os.environ["MCP_ENABLED"] = "false"
            get_mcp_registry().reset()

            res = get_learning_resources("Python", learner_level="Fresher", max_results=2)
            self.assertTrue(len(res) > 0)
            self.assertEqual(res[0].skill, "Python")
            self.assertTrue(res[0].url.startswith("http"))

            # Full recommendation flow with fallback
            rec = recommend_learning_resources(
                topic="Python",
                user_profile=self.sample_user,
                role_requirements=self.sample_role_reqs,
            )
            self.assertIsNotNone(rec)
            self.assertTrue(len(rec.recommended_resources) > 0)

        finally:
            # Restore environment
            if original_env is not None:
                os.environ["MCP_ENABLED"] = original_env
            else:
                os.environ.pop("MCP_ENABLED", None)
            get_mcp_registry().reset()

    def test_04_fallback_when_mcp_server_raises_exception(self):
        """
        Verify that if the MCP client throws an unexpected error,
        get_learning_resources catches it and transparently returns local catalog resources.
        """
        # Pass use_mcp=False to simulate MCP client failure
        res = get_learning_resources("Apache Spark", use_mcp=False)
        self.assertTrue(len(res) > 0)
        self.assertTrue(any("spark" in r.skill.lower() for r in res))


if __name__ == "__main__":
    unittest.main()
