"""Unit and integration tests for quiz answer evaluation."""
import os
import unittest
from dotenv import load_dotenv
from pydantic import ValidationError

from models.schemas import (
    Quiz,
    QuizQuestion,
    AnswerEvaluation,
    ProgressRecord,
    UserProfile,
)
from tools.quiz_tools import (
    evaluate_answer,
    evaluate_quiz,
    calculate_quiz_summary,
    get_recommended_action,
    generate_quiz,
)
from agent.nodes import answer_evaluation_node
from agent.graph import (
    build_evaluation_graph,
    evaluate_current_quiz,
    run_quiz_evaluation,
)

load_dotenv()


class TestDeterministicAnswerEvaluation(unittest.TestCase):
    """Test deterministic scoring, correctness evaluation, and metric calculations."""

    def setUp(self):
        self.question_etl = QuizQuestion(
            question="What is the primary function of Extract in ETL?",
            options=[
                "Extract data from source systems",
                "Load data into warehouse",
                "Transform data formats",
                "Delete old database records",
            ],
            correct_answer="Extract data from source systems",
            explanation="Extraction captures raw data from source systems before processing.",
            difficulty="Easy",
            topic="ETL",
        )

        self.sample_quiz = Quiz(
            topic="ETL",
            difficulty="Easy",
            questions=[
                QuizQuestion(
                    question="Q1: What is Extract?",
                    options=["Extract data", "Load data", "Transform data", "Delete data"],
                    correct_answer="Extract data",
                    explanation="Extract retrieves data.",
                    difficulty="Easy",
                    topic="ETL",
                ),
                QuizQuestion(
                    question="Q2: What is Transform?",
                    options=["Clean data", "Fetch data", "Store data", "Print data"],
                    correct_answer="Clean data",
                    explanation="Transform cleans and structures data.",
                    difficulty="Easy",
                    topic="ETL",
                ),
                QuizQuestion(
                    question="Q3: What is Load?",
                    options=["Write to warehouse", "Extract data", "Run machine learning", "Filter rows"],
                    correct_answer="Write to warehouse",
                    explanation="Load stores processed data into the destination.",
                    difficulty="Easy",
                    topic="ETL",
                ),
                QuizQuestion(
                    question="Q4: What is Incremental Loading?",
                    options=["Process delta only", "Reload everything", "Manual edits", "Truncate table"],
                    correct_answer="Process delta only",
                    explanation="Incremental load processes only new or changed records.",
                    difficulty="Easy",
                    topic="ETL",
                ),
                QuizQuestion(
                    question="Q5: What is Idempotency?",
                    options=["Same result on retries", "Random output", "Skip error logs", "Speed up CPU"],
                    correct_answer="Same result on retries",
                    explanation="Idempotency ensures consistent results even on task retries.",
                    difficulty="Easy",
                    topic="ETL",
                ),
            ],
        )

    def test_correct_answer_deterministic_score(self):
        """Test that a correct answer deterministically yields score=10, correct=True."""
        eval_res = evaluate_answer(
            question=self.question_etl,
            user_answer="Extract data from source systems",
            use_llm=False,
        )
        self.assertEqual(eval_res.score, 10.0)
        self.assertTrue(eval_res.correct)
        self.assertEqual(eval_res.recommended_action, "Strong")
        self.assertEqual(eval_res.missing_concepts, [])
        self.assertIn("Correct!", eval_res.feedback)

    def test_incorrect_answer_deterministic_score(self):
        """Test that an incorrect answer deterministically yields score=0, correct=False."""
        eval_res = evaluate_answer(
            question=self.question_etl,
            user_answer="Load data into warehouse",
            use_llm=False,
        )
        self.assertEqual(eval_res.score, 0.0)
        self.assertFalse(eval_res.correct)
        self.assertEqual(eval_res.recommended_action, "Needs Revision")
        self.assertIn("ETL", eval_res.missing_concepts)
        self.assertIn("Incorrect.", eval_res.feedback)

    def test_option_letter_matching(self):
        """Test that option letters ('A', 'B', 'C', 'D') match option positions deterministically."""
        # Option A is correct
        eval_a = evaluate_answer(self.question_etl, "A", use_llm=False)
        self.assertTrue(eval_a.correct)
        self.assertEqual(eval_a.score, 10.0)

        # Option B is incorrect
        eval_b = evaluate_answer(self.question_etl, "B", use_llm=False)
        self.assertFalse(eval_b.correct)
        self.assertEqual(eval_b.score, 0.0)

    def test_missing_and_empty_answers_handled(self):
        """Test that empty or None answers are handled gracefully as 0 score."""
        eval_empty = evaluate_answer(self.question_etl, "", use_llm=False)
        self.assertFalse(eval_empty.correct)
        self.assertEqual(eval_empty.score, 0.0)
        self.assertEqual(eval_empty.user_answer, "Unanswered")
        self.assertEqual(eval_empty.recommended_action, "Needs Revision")

    def test_quiz_summary_4_out_of_5_correct(self):
        """Test 4/5 correct answers yields exactly 80% and average score 8.0/10."""
        user_answers = {
            0: "Extract data",         # Q1: correct
            1: "Clean data",           # Q2: correct
            2: "Run machine learning", # Q3: incorrect (correct: Write to warehouse)
            3: "Process delta only",   # Q4: correct
            4: "Same result on retries", # Q5: correct
        }
        evaluations = evaluate_quiz(self.sample_quiz, user_answers, use_llm=False)
        self.assertEqual(len(evaluations), 5)
        
        summary = calculate_quiz_summary(evaluations)
        self.assertEqual(summary["number_correct"], 4)
        self.assertEqual(summary["number_incorrect"], 1)
        self.assertEqual(summary["total_score"], 40.0)
        self.assertEqual(summary["percentage"], 80.0)
        self.assertEqual(summary["average_score"], 8.0)
        self.assertEqual(summary["recommended_action"], "Good")

    def test_quiz_summary_all_correct_100_percent(self):
        """Test all 5 correct answers yields 100% and average score 10.0."""
        user_answers = ["Extract data", "Clean data", "Write to warehouse", "Process delta only", "Same result on retries"]
        evaluations = evaluate_quiz(self.sample_quiz, user_answers, use_llm=False)
        summary = calculate_quiz_summary(evaluations)

        self.assertEqual(summary["number_correct"], 5)
        self.assertEqual(summary["number_incorrect"], 0)
        self.assertEqual(summary["percentage"], 100.0)
        self.assertEqual(summary["average_score"], 10.0)
        self.assertEqual(summary["recommended_action"], "Strong")

    def test_quiz_summary_all_incorrect_0_percent(self):
        """Test all 5 incorrect answers yields 0% and average score 0.0."""
        user_answers = ["Wrong 1", "Wrong 2", "Wrong 3", "Wrong 4", "Wrong 5"]
        evaluations = evaluate_quiz(self.sample_quiz, user_answers, use_llm=False)
        summary = calculate_quiz_summary(evaluations)

        self.assertEqual(summary["number_correct"], 0)
        self.assertEqual(summary["number_incorrect"], 5)
        self.assertEqual(summary["percentage"], 0.0)
        self.assertEqual(summary["average_score"], 0.0)
        self.assertEqual(summary["recommended_action"], "Needs Revision")

    def test_unanswered_questions_in_dict_handled(self):
        """Test that missing keys in user_answers dict are evaluated as unanswered without dropping questions."""
        partial_answers = {0: "Extract data", 1: "Clean data"} # only 2 answered of 5
        evaluations = evaluate_quiz(self.sample_quiz, partial_answers, use_llm=False)
        self.assertEqual(len(evaluations), 5)
        self.assertTrue(evaluations[0].correct)
        self.assertTrue(evaluations[1].correct)
        self.assertFalse(evaluations[2].correct)
        self.assertFalse(evaluations[3].correct)
        self.assertFalse(evaluations[4].correct)

    def test_recommended_action_thresholds(self):
        """Test recommended action mapping for various score thresholds."""
        self.assertEqual(get_recommended_action(10.0), "Strong")
        self.assertEqual(get_recommended_action(9.0), "Strong")
        self.assertEqual(get_recommended_action(8.5), "Good")
        self.assertEqual(get_recommended_action(7.0), "Good")
        self.assertEqual(get_recommended_action(6.5), "Developing")
        self.assertEqual(get_recommended_action(4.0), "Developing")
        self.assertEqual(get_recommended_action(3.0), "Needs Revision")
        self.assertEqual(get_recommended_action(0.0), "Needs Revision")


class TestAnswerEvaluationSchema(unittest.TestCase):
    """Test Pydantic schema validation for AnswerEvaluation."""

    def test_valid_answer_evaluation_schema(self):
        """Test valid AnswerEvaluation construction."""
        eval_item = AnswerEvaluation(
            question="What is SQL?",
            user_answer="Query language",
            score=10.0,
            feedback="Correct!",
            correct=True,
            missing_concepts=[],
            recommended_action="Strong",
        )
        self.assertEqual(eval_item.score, 10.0)
        self.assertTrue(eval_item.correct)

    def test_invalid_score_bounds_rejected(self):
        """Test that score > 10 or < 0 is rejected."""
        with self.assertRaises(ValidationError):
            AnswerEvaluation(
                question="What is SQL?",
                user_answer="Query language",
                score=10.5,
                feedback="Out of range",
                correct=True,
            )
        with self.assertRaises(ValidationError):
            AnswerEvaluation(
                question="What is SQL?",
                user_answer="Query language",
                score=-1.0,
                feedback="Negative",
                correct=False,
            )


class TestAnswerEvaluationLangGraphWorkflow(unittest.TestCase):
    """Test LangGraph node and standalone answer evaluation workflow."""

    def setUp(self):
        self.quiz = Quiz(
            topic="ETL",
            difficulty="Easy",
            questions=[
                QuizQuestion(
                    question="What does ETL stand for?",
                    options=["Extract Transform Load", "Evaluate Test Load", "Export Transfer Load", "None"],
                    correct_answer="Extract Transform Load",
                    explanation="ETL = Extract, Transform, Load.",
                    difficulty="Easy",
                    topic="ETL",
                ),
                QuizQuestion(
                    question="Where does transformation happen in ETL?",
                    options=["Staging area", "Client browser", "Printer", "USB drive"],
                    correct_answer="Staging area",
                    explanation="Transformation occurs in staging engine.",
                    difficulty="Easy",
                    topic="ETL",
                ),
            ],
        )

    def test_answer_evaluation_node_success(self):
        """Test answer_evaluation_node updates assessment_result and progress."""
        state = {
            "quiz": self.quiz,
            "user_answers": {
                0: "Extract Transform Load",
                1: "Client browser",
            },
            "progress": [],
        }
        result = answer_evaluation_node(state)
        self.assertIn("assessment_result", result)
        self.assertIn("progress", result)
        self.assertIn("messages", result)

        evals = result["assessment_result"]
        self.assertEqual(len(evals), 2)
        self.assertTrue(evals[0].correct)
        self.assertFalse(evals[1].correct)

        progress = result["progress"]
        self.assertEqual(len(progress), 1)
        self.assertEqual(progress[0].skill, "ETL")
        self.assertEqual(progress[0].score, 5.0)
        self.assertEqual(progress[0].attempt_number, 1)
        self.assertEqual(progress[0].status, "needs_review")
        self.assertFalse(progress[0].completed)

    def test_answer_evaluation_node_missing_quiz_raises(self):
        """Test node raises ValueError when quiz is missing in state."""
        state = {"user_answers": {"0": "A"}}
        with self.assertRaises(ValueError) as ctx:
            answer_evaluation_node(state)
        self.assertIn("Missing 'quiz'", str(ctx.exception))

    def test_answer_evaluation_node_missing_answers_raises(self):
        """Test node raises ValueError when user_answers is missing in state."""
        state = {"quiz": self.quiz}
        with self.assertRaises(ValueError) as ctx:
            answer_evaluation_node(state)
        self.assertIn("Missing 'user_answers'", str(ctx.exception))

    def test_run_quiz_evaluation_workflow(self):
        """Test run_quiz_evaluation helper runs graph and returns state."""
        user_answers = {
            0: "Extract Transform Load",
            1: "Staging area",
        }
        result_state = run_quiz_evaluation(self.quiz, user_answers)
        self.assertIn("assessment_result", result_state)
        evals = result_state["assessment_result"]
        self.assertEqual(len(evals), 2)
        self.assertTrue(evals[0].correct)
        self.assertTrue(evals[1].correct)

        progress = result_state["progress"]
        self.assertEqual(len(progress), 1)
        self.assertEqual(progress[0].score, 10.0)
        self.assertEqual(progress[0].status, "passed")
        self.assertTrue(progress[0].completed)


class TestOpenRouterLiveAnswerEvaluation(unittest.TestCase):
    """Live OpenRouter integration test for personalized coaching feedback."""

    def setUp(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        self.is_configured = bool(
            self.api_key
            and self.api_key != "your_openrouter_api_key"
            and not self.api_key.startswith("sk-or-v1-your")
        )

    def test_openrouter_live_rahul_etl_evaluation(self):
        """
        Verify live OpenRouter evaluation for Rahul's 5-question ETL Quiz:
        Q1 correct, Q2 correct, Q3 incorrect, Q4 correct, Q5 correct -> Score 8.0/10 (80%).
        """
        if not self.is_configured:
            self.skipTest("Skipping live OpenRouter test: OPENROUTER_API_KEY not configured.")

        # Generate live 5-question ETL quiz or use structured Rahul quiz
        rahul_quiz = generate_quiz(
            topic="ETL",
            difficulty="Easy",
            number_of_questions=5,
            user_level="Fresher",
            use_llm=False,  # Use deterministic bank to test exact answers
        )

        q1 = rahul_quiz.questions[0]
        q2 = rahul_quiz.questions[1]
        q3 = rahul_quiz.questions[2]
        q4 = rahul_quiz.questions[3]
        q5 = rahul_quiz.questions[4]

        # Find wrong answer for Q3
        wrong_for_q3 = [opt for opt in q3.options if opt != q3.correct_answer][0]

        answers = {
            0: q1.correct_answer,  # Correct
            1: q2.correct_answer,  # Correct
            2: wrong_for_q3,       # Incorrect
            3: q4.correct_answer,  # Correct
            4: q5.correct_answer,  # Correct
        }

        # Run live evaluation with OpenRouter LLM feedback
        evaluations = evaluate_quiz(rahul_quiz, answers, use_llm=True)
        self.assertEqual(len(evaluations), 5)

        # Verify deterministic scores and correctness
        self.assertTrue(evaluations[0].correct)
        self.assertEqual(evaluations[0].score, 10.0)

        self.assertTrue(evaluations[1].correct)
        self.assertEqual(evaluations[1].score, 10.0)

        self.assertFalse(evaluations[2].correct)
        self.assertEqual(evaluations[2].score, 0.0)

        self.assertTrue(evaluations[3].correct)
        self.assertEqual(evaluations[3].score, 10.0)

        self.assertTrue(evaluations[4].correct)
        self.assertEqual(evaluations[4].score, 10.0)

        # Check summary metrics
        summary = calculate_quiz_summary(evaluations)
        self.assertEqual(summary["number_correct"], 4)
        self.assertEqual(summary["number_incorrect"], 1)
        self.assertEqual(summary["percentage"], 80.0)
        self.assertEqual(summary["average_score"], 8.0)
        self.assertEqual(summary["recommended_action"], "Good")

        # Verify that educational feedback was populated
        for e in evaluations:
            self.assertTrue(len(e.feedback.strip()) > 0)
            self.assertIn(e.recommended_action, ["Strong", "Good", "Developing", "Needs Revision"])


if __name__ == "__main__":
    unittest.main()
