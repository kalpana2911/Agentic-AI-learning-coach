"""Unit tests for LangGraph AgentState in agent/state.py."""
import unittest
from langchain_core.messages import HumanMessage, AIMessage

from agent.state import AgentState
from models.schemas import (
    UserProfile,
    SkillGap,
    LearningWeek,
    LearningPlan,
    QuizQuestion,
    Quiz,
    AnswerEvaluation,
    ProgressRecord,
)


class TestAgentState(unittest.TestCase):
    """Test suite for validating AgentState structure, typing, and optionality."""

    def test_import_agent_state(self):
        """Test that AgentState can be imported successfully."""
        from agent.state import AgentState
        self.assertTrue(issubclass(AgentState, dict))

    def test_minimal_valid_state(self):
        """Test that a minimal empty state is valid due to total=False."""
        state: AgentState = {}
        self.assertIsInstance(state, dict)
        self.assertEqual(len(state), 0)

    def test_store_user_profile_in_state(self):
        """Test storing UserProfile in AgentState."""
        profile = UserProfile(
            name="Rahul",
            current_skills=["Python", "SQL", "Git"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )
        state: AgentState = {
            "user_profile": profile,
            "known_skills": profile.current_skills,
        }
        self.assertEqual(state["user_profile"].name, "Rahul")
        self.assertEqual(state["known_skills"], ["Python", "SQL", "Git"])

    def test_store_skill_gaps_in_state(self):
        """Test storing list of SkillGap models in AgentState."""
        gap1 = SkillGap(
            skill="Apache Spark",
            category="Big Data",
            importance="Must-Have",
            current_level="None",
            gap="High",
            reason="Required for distributed data processing",
            dependencies=["Python", "SQL", "ETL"],
        )
        gap2 = SkillGap(
            skill="Data Warehousing",
            category="Storage",
            importance="Must-Have",
            current_level="None",
            gap="High",
            reason="Required for analytics architecture",
            dependencies=["SQL"],
        )
        state: AgentState = {
            "skill_gaps": [gap1, gap2],
        }
        self.assertEqual(len(state["skill_gaps"]), 2)
        self.assertEqual(state["skill_gaps"][0].skill, "Apache Spark")
        self.assertEqual(state["skill_gaps"][1].skill, "Data Warehousing")

    def test_store_learning_plan_in_state(self):
        """Test storing LearningPlan in AgentState."""
        week1 = LearningWeek(
            week=1,
            topics=["SQL & Modeling"],
            objectives=["Master relational concepts"],
            estimated_hours=14.0,
            practice_tasks=["Design star schema"],
        )
        plan = LearningPlan(
            target_role="Data Engineer",
            duration_weeks=8,
            total_hours=112.0,
            weeks=[week1],
        )
        state: AgentState = {
            "learning_plan": plan,
            "current_topic": "SQL & Modeling",
        }
        self.assertEqual(state["learning_plan"].target_role, "Data Engineer")
        self.assertEqual(state["current_topic"], "SQL & Modeling")

    def test_store_quiz_and_answers_in_state(self):
        """Test storing Quiz and user answers in AgentState."""
        q1 = QuizQuestion(
            question="What is an immutable data type in Python?",
            options=["list", "tuple", "dict", "set"],
            correct_answer="tuple",
            explanation="Tuples are immutable.",
            difficulty="easy",
            topic="Python",
        )
        quiz = Quiz(
            topic="Python",
            difficulty="easy",
            questions=[q1],
        )
        state: AgentState = {
            "quiz": quiz,
            "user_answers": {"q_1": "tuple"},
        }
        self.assertEqual(state["quiz"].topic, "Python")
        self.assertEqual(state["user_answers"]["q_1"], "tuple")

    def test_store_assessment_result_in_state(self):
        """Test storing AnswerEvaluation results in AgentState."""
        evaluation = AnswerEvaluation(
            question="What is an immutable data type in Python?",
            user_answer="tuple",
            score=10.0,
            feedback="Correct!",
            correct=True,
            missing_concepts=[],
            recommended_action="Proceed to advanced topics",
        )
        state: AgentState = {
            "assessment_result": evaluation,
        }
        self.assertEqual(state["assessment_result"].score, 10.0)
        self.assertTrue(state["assessment_result"].correct)

    def test_store_progress_records_in_state(self):
        """Test storing list of ProgressRecord models in AgentState."""
        record1 = ProgressRecord(
            skill="Python",
            score=9.0,
            status="passed",
            attempt_number=1,
            completed=True,
        )
        state: AgentState = {
            "progress": [record1],
        }
        self.assertEqual(len(state["progress"]), 1)
        self.assertEqual(state["progress"][0].skill, "Python")
        self.assertTrue(state["progress"][0].completed)

    def test_store_messages_in_state(self):
        """Test storing LangChain messages in AgentState."""
        h_msg = HumanMessage(content="Hello coach!")
        ai_msg = AIMessage(content="Hello! Ready to begin your learning roadmap.")
        state: AgentState = {
            "messages": [h_msg, ai_msg],
        }
        self.assertEqual(len(state["messages"]), 2)
        self.assertEqual(state["messages"][0].content, "Hello coach!")

    def test_complete_end_to_end_state_population(self):
        """Test a fully populated AgentState covering the entire workflow."""
        profile = UserProfile(
            name="Rahul",
            current_skills=["Python", "SQL", "Git"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )
        gap = SkillGap(
            skill="Apache Spark",
            category="Big Data",
            importance="Must-Have",
            current_level="None",
            gap="High",
            reason="Core big data tool",
            dependencies=["Python", "SQL"],
        )
        week = LearningWeek(
            week=1,
            topics=["Apache Spark Architecture"],
            objectives=["Understand RDDs and DataFrames"],
            estimated_hours=14.0,
            practice_tasks=["Run local PySpark script"],
        )
        plan = LearningPlan(
            target_role="Data Engineer",
            duration_weeks=8,
            total_hours=112.0,
            weeks=[week],
        )
        q = QuizQuestion(
            question="What is a DataFrame in PySpark?",
            options=["Distributed collection", "Local list", "File format", "Hardware"],
            correct_answer="Distributed collection",
            topic="Apache Spark",
        )
        quiz = Quiz(topic="Apache Spark", questions=[q])
        eval_res = AnswerEvaluation(
            question="What is a DataFrame in PySpark?",
            user_answer="Distributed collection",
            score=10.0,
            correct=True,
        )
        prog = ProgressRecord(skill="Apache Spark", score=10.0, attempt_number=1, completed=True)

        full_state: AgentState = {
            "user_profile": profile,
            "role_requirements": {"core_skills": ["Python", "SQL", "Apache Spark"]},
            "known_skills": ["Python", "SQL", "Git"],
            "skill_gaps": [gap],
            "learning_plan": plan,
            "current_topic": "Apache Spark",
            "quiz": quiz,
            "user_answers": {"q_1": "Distributed collection"},
            "assessment_result": eval_res,
            "progress": [prog],
            "messages": [HumanMessage(content="Starting Spark module")],
        }

        self.assertEqual(full_state["user_profile"].name, "Rahul")
        self.assertEqual(full_state["current_topic"], "Apache Spark")
        self.assertEqual(len(full_state["skill_gaps"]), 1)
        self.assertEqual(len(full_state["learning_plan"].weeks), 1)
        self.assertEqual(len(full_state["quiz"].questions), 1)
        self.assertEqual(full_state["assessment_result"].score, 10.0)
        self.assertEqual(full_state["progress"][0].skill, "Apache Spark")
        self.assertEqual(len(full_state["messages"]), 1)


if __name__ == "__main__":
    unittest.main()
