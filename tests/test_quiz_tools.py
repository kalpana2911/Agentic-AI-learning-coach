"""Unit and integration tests for quiz generation and quality validation."""
import os
import unittest
from dotenv import load_dotenv

from models.schemas import Quiz, QuizQuestion, UserProfile, AnswerEvaluation
from tools.quiz_tools import (
    generate_quiz,
    validate_quiz_quality,
    create_quiz_template,
)
from agent.nodes import quiz_generation_node
from agent.graph import build_quiz_graph, run_quiz

# Load environment variables
load_dotenv()


class TestQuizValidationLogic(unittest.TestCase):
    """Deterministic validation tests for quiz quality criteria."""

    def setUp(self):
        self.valid_question = QuizQuestion(
            question="What is the primary function of Extract in ETL?",
            options=[
                "Extract data from source systems",
                "Load data into warehouse",
                "Transform data formats",
                "Delete old records",
            ],
            correct_answer="Extract data from source systems",
            explanation="Extract phase fetches data from source systems.",
            difficulty="Easy",
            topic="ETL",
        )

    def test_valid_quiz_passes_validation(self):
        """Test that a well-formed Quiz passes validation without error."""
        quiz = Quiz(
            topic="ETL",
            difficulty="Easy",
            questions=[self.valid_question],
        )
        # Should not raise
        validate_quiz_quality(quiz, expected_topic="ETL", expected_count=1)

    def test_reject_less_than_4_options(self):
        """Test that questions with fewer than 4 options are rejected."""
        invalid_q = QuizQuestion(
            question="What is SQL?",
            options=["Query language", "Programming language", "Database"],
            correct_answer="Query language",
            explanation="SQL is a query language.",
            difficulty="Easy",
            topic="SQL",
        )
        quiz = Quiz(topic="SQL", difficulty="Easy", questions=[invalid_q])
        with self.assertRaises(ValueError) as ctx:
            validate_quiz_quality(quiz)
        self.assertIn("must have exactly 4 options", str(ctx.exception))

    def test_reject_more_than_4_options(self):
        """Test that questions with more than 4 options are rejected."""
        invalid_q = QuizQuestion(
            question="What is SQL?",
            options=["Option 1", "Option 2", "Option 3", "Option 4", "Option 5"],
            correct_answer="Option 1",
            explanation="Option 1 is correct.",
            difficulty="Easy",
            topic="SQL",
        )
        quiz = Quiz(topic="SQL", difficulty="Easy", questions=[invalid_q])
        with self.assertRaises(ValueError) as ctx:
            validate_quiz_quality(quiz)
        self.assertIn("must have exactly 4 options", str(ctx.exception))

    def test_reject_duplicate_options(self):
        """Test that questions with duplicate options are rejected."""
        invalid_q = QuizQuestion(
            question="What is Python?",
            options=["Language", "Language", "Tool", "Framework"],
            correct_answer="Language",
            explanation="Python is a language.",
            difficulty="Easy",
            topic="Python",
        )
        quiz = Quiz(topic="Python", difficulty="Easy", questions=[invalid_q])
        with self.assertRaises(ValueError) as ctx:
            validate_quiz_quality(quiz)
        self.assertIn("contains duplicate options", str(ctx.exception))

    def test_reject_correct_answer_not_in_options(self):
        """Test that a correct answer not matching any option is rejected."""
        invalid_q = QuizQuestion(
            question="What is Docker?",
            options=["Database", "Operating system", "Container platform", "Text editor"],
            correct_answer="Machine learning model",
            explanation="Docker is a container platform.",
            difficulty="Easy",
            topic="Docker",
        )
        quiz = Quiz(topic="Docker", difficulty="Easy", questions=[invalid_q])
        with self.assertRaises(ValueError) as ctx:
            validate_quiz_quality(quiz)
        self.assertIn("does not match any of the provided options", str(ctx.exception))

    def test_reject_duplicate_questions(self):
        """Test that duplicate questions within the same quiz are rejected."""
        q1 = self.valid_question
        q2 = QuizQuestion(
            question="What is the primary function of Extract in ETL?",
            options=[
                "Extract data from source systems",
                "Option B",
                "Option C",
                "Option D",
            ],
            correct_answer="Extract data from source systems",
            explanation="Duplicate prompt.",
            difficulty="Easy",
            topic="ETL",
        )
        quiz = Quiz(topic="ETL", difficulty="Easy", questions=[q1, q2])
        with self.assertRaises(ValueError) as ctx:
            validate_quiz_quality(quiz)
        self.assertIn("Duplicate question detected", str(ctx.exception))

    def test_reject_empty_question_text(self):
        """Test that empty or whitespace question prompts are rejected."""
        # Pydantic validation rejects whitespace prompts upon construction
        with self.assertRaises((ValueError, Exception)):
            QuizQuestion(
                question="   ",
                options=["Opt A", "Opt B", "Opt C", "Opt D"],
                correct_answer="Opt A",
                explanation="Empty question.",
                difficulty="Easy",
                topic="ETL",
            )

    def test_reject_empty_quiz(self):
        """Test that a quiz with no questions is rejected."""
        # Pydantic validation rejects empty question lists upon construction
        with self.assertRaises((ValueError, Exception)):
            Quiz(topic="ETL", difficulty="Easy", questions=[])

    def test_reject_non_quiz_instance(self):
        """Test that non-Quiz objects are rejected."""
        with self.assertRaises(ValueError) as ctx:
            validate_quiz_quality("Not a quiz")  # type: ignore
        self.assertIn("not a valid Quiz instance", str(ctx.exception))


class TestDeterministicQuizGeneration(unittest.TestCase):
    """Deterministic tests for quiz generator without LLM calls."""

    def test_generate_quiz_etl_easy(self):
        """Test generating a deterministic 5-question ETL Easy quiz."""
        quiz = generate_quiz(
            topic="ETL",
            difficulty="Easy",
            number_of_questions=5,
            user_level="Fresher",
            use_llm=False,
        )
        self.assertIsInstance(quiz, Quiz)
        self.assertEqual(quiz.topic, "ETL")
        self.assertEqual(quiz.difficulty, "Easy")
        self.assertEqual(len(quiz.questions), 5)
        for q in quiz.questions:
            self.assertEqual(len(q.options), 4)
            self.assertIn(q.correct_answer, q.options)
            self.assertTrue(len(q.question.strip()) > 0)
            self.assertTrue(len(q.explanation.strip()) > 0)

    def test_generate_quiz_python_medium(self):
        """Test generating a deterministic 4-question Python Medium quiz."""
        quiz = generate_quiz(
            topic="Python",
            difficulty="Medium",
            number_of_questions=4,
            user_level="Junior Developer",
            use_llm=False,
        )
        self.assertIsInstance(quiz, Quiz)
        self.assertEqual(quiz.topic, "Python")
        self.assertEqual(len(quiz.questions), 4)
        for q in quiz.questions:
            self.assertEqual(len(q.options), 4)
            self.assertIn(q.correct_answer, q.options)

    def test_generate_quiz_empty_topic_raises(self):
        """Test that generating a quiz with an empty topic raises ValueError."""
        with self.assertRaises(ValueError):
            generate_quiz(topic="", difficulty="Easy", number_of_questions=5, use_llm=False)

    def test_create_quiz_template_helper(self):
        """Test create_quiz_template produces a valid offline quiz."""
        quiz = create_quiz_template(topic="SQL", difficulty="Medium", number_of_questions=3)
        self.assertIsInstance(quiz, Quiz)
        self.assertEqual(len(quiz.questions), 3)
        for q in quiz.questions:
            self.assertEqual(len(q.options), 4)
            self.assertIn(q.correct_answer, q.options)


class TestQuizGraphWorkflow(unittest.TestCase):
    """Test LangGraph node and standalone quiz workflow execution."""

    def setUp(self):
        self.profile = UserProfile(
            name="Rahul",
            current_skills=["Python", "SQL", "Git"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=3.0,
            target_duration_weeks=8,
        )

    def test_quiz_generation_node_success(self):
        """Test quiz_generation_node execution with valid current_topic."""
        state = {
            "current_topic": "ETL",
            "user_profile": self.profile,
            "difficulty": "Easy",
            "number_of_questions": 5,
        }
        result = quiz_generation_node(state)
        self.assertIn("quiz", result)
        self.assertIsInstance(result["quiz"], Quiz)
        self.assertEqual(result["quiz"].topic, "ETL")
        self.assertEqual(len(result["quiz"].questions), 5)
        self.assertIn("messages", result)

    def test_quiz_generation_node_missing_topic_raises(self):
        """Test quiz_generation_node raises ValueError when current_topic is missing."""
        state = {
            "user_profile": self.profile,
        }
        with self.assertRaises(ValueError) as ctx:
            quiz_generation_node(state)
        self.assertIn("Missing 'current_topic'", str(ctx.exception))

    def test_run_quiz_helper(self):
        """Test run_quiz function executes graph and returns state with quiz."""
        result_state = run_quiz(
            topic="ETL",
            difficulty="Easy",
            number_of_questions=5,
            user_profile=self.profile,
        )
        self.assertIn("quiz", result_state)
        quiz = result_state["quiz"]
        self.assertIsInstance(quiz, Quiz)
        self.assertEqual(quiz.topic, "ETL")
        self.assertEqual(len(quiz.questions), 5)
        for q in quiz.questions:
            self.assertEqual(len(q.options), 4)
            self.assertIn(q.correct_answer, q.options)


class TestOpenRouterQuizIntegration(unittest.TestCase):
    """Live OpenRouter integration test for quiz generation (only runs if key configured)."""

    def setUp(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        self.model = os.getenv("OPENROUTER_MODEL", "").strip()
        self.is_configured = bool(
            self.api_key
            and self.api_key != "your_openrouter_api_key"
            and not self.api_key.startswith("sk-or-v1-your")
        )

    def test_openrouter_live_quiz_generation_rahul_etl(self):
        """
        Verify live OpenRouter quiz generation for Rahul (Fresher, Data Engineer, topic ETL, Easy, 5 questions).
        Runs only when valid OPENROUTER_API_KEY is present.
        """
        if not self.is_configured:
            self.skipTest("Skipping live OpenRouter test: OPENROUTER_API_KEY not configured.")

        rahul_profile = UserProfile(
            name="Rahul",
            current_skills=["Python", "SQL", "Git"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=3.0,
            target_duration_weeks=8,
        )

        quiz = generate_quiz(
            topic="ETL",
            difficulty="Easy",
            number_of_questions=5,
            user_level=rahul_profile.experience,
            previous_performance=None,
            use_llm=True,
        )

        # Validate structured Quiz model
        self.assertIsInstance(quiz, Quiz)
        self.assertEqual(quiz.topic, "ETL")
        self.assertEqual(len(quiz.questions), 5)

        for idx, q in enumerate(quiz.questions):
            # Verify 4 options
            self.assertEqual(
                len(q.options),
                4,
                f"Question #{idx + 1} must have exactly 4 options. Got {len(q.options)}."
            )
            # Verify correct answer exists in options
            self.assertIn(
                q.correct_answer,
                q.options,
                f"Question #{idx + 1} correct_answer '{q.correct_answer}' not in options: {q.options}"
            )
            # Verify topic and non-empty explanation
            self.assertEqual(q.topic, "ETL")
            self.assertTrue(len(q.explanation.strip()) > 0)
            self.assertTrue(len(q.question.strip()) > 0)


if __name__ == "__main__":
    unittest.main()
