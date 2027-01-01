"""Comprehensive unit and integration tests for GitHub Project Review MCP Server & LangGraph Agent."""
import asyncio
import os
import unittest
from datetime import datetime
from unittest.mock import patch, MagicMock

from mcp_layer.servers.github_project_review.server import (
    parse_and_validate_github_url,
    get_repository_metadata,
    get_repository_structure,
    get_file_content,
    get_project_evidence,
    extract_skill_evidence_statically,
    KNOWN_FIXTURE_REPOSITORIES,
)
from mcp_layer.config import (
    APPROVED_MCP_TOOLS,
    get_default_mcp_settings,
)
from mcp_layer.client import (
    MCPClient,
    MCPService,
    MCPToolExecutionError,
    get_mcp_service,
)
from models.schemas import (
    ProjectEvidence,
    ProjectReview,
    SkillValidation,
    UserProfile,
    LearningPlan,
    LearningWeek,
    ProgressRecord,
)
from tools.project_tools import (
    evaluate_project_evidence,
    adapt_learning_from_project_review,
    update_skill_validation_with_project,
)
from agent.graph import (
    build_project_review_graph,
    run_project_review,
)
from tools.learning_tools import calculate_readiness
from database.database import (
    initialize_database,
    save_project_review,
    get_latest_project_review,
    get_project_reviews,
    get_mcp_tool_logs,
)


class TestGitHubProjectReviewMCP(unittest.TestCase):
    """Test suite covering GitHub URL validation, read-only tools, allowlisting, evaluation, and security."""

    @classmethod
    def setUpClass(cls):
        initialize_database()

    def setUp(self):
        self.settings = get_default_mcp_settings()
        self.service = MCPService(self.settings)
        self.client = self.service.get_client("github_project_review")
        self.repo_url = "https://github.com/rahul-data/spark-sales-pipeline"

    # ------------------------------------------------------------------------
    # 1. URL Validation & Injection Rejection
    # ------------------------------------------------------------------------
    def test_github_url_validation_success(self):
        """Test valid GitHub repository URLs are correctly parsed."""
        valid_urls = [
            "https://github.com/rahul-data/spark-sales-pipeline",
            "https://github.com/apache/spark.git",
            "http://github.com/octocat/Hello-World/",
        ]
        for url in valid_urls:
            owner, repo = parse_and_validate_github_url(url)
            self.assertTrue(len(owner) > 0)
            self.assertTrue(len(repo) > 0)

    def test_invalid_and_malicious_urls_rejected(self):
        """Test non-GitHub domains, path injection, and malformed URLs are strictly rejected."""
        invalid_urls = [
            "https://gitlab.com/user/project",
            "https://malicious.site.com/github.com/hack",
            "https://github.com/",
            "not-a-url",
            "http://127.0.0.1:8000/repo",
            "https://github.com/../traversal/repo",
            "ftp://github.com/user/repo",
            "",
        ]
        for url in invalid_urls:
            with self.assertRaises(ValueError):
                parse_and_validate_github_url(url)

    # ------------------------------------------------------------------------
    # 2. Read-Only Tools: Metadata & Structure
    # ------------------------------------------------------------------------
    def test_repository_metadata_retrieval(self):
        """Test get_repository_metadata returns structured read-only metadata."""
        meta = get_repository_metadata(self.repo_url)
        self.assertEqual(meta["owner"], "rahul-data")
        self.assertEqual(meta["repo"], "spark-sales-pipeline")
        self.assertFalse(meta["is_private"])
        self.assertIn("Python", meta.get("languages", []))
        self.assertGreater(meta["file_count"], 0)

    def test_repository_structure_retrieval(self):
        """Test get_repository_structure returns file tree listing with depth limits."""
        struct = get_repository_structure(self.repo_url)
        self.assertEqual(struct["owner"], "rahul-data")
        self.assertEqual(struct["repo"], "spark-sales-pipeline")
        self.assertIn("src/main.py", struct["files"])
        self.assertIn("README.md", struct["files"])
        self.assertIn("requirements.txt", struct["files"])
        self.assertIn("Dockerfile", struct["files"])

    # ------------------------------------------------------------------------
    # 3. Read-Only File Content & Path Traversal Protection
    # ------------------------------------------------------------------------
    def test_file_retrieval_success(self):
        """Test get_file_content safely returns content of an existing file."""
        res = get_file_content(self.repo_url, "src/main.py")
        self.assertEqual(res["file_path"], "src/main.py")
        self.assertIn("SparkSession", res["content"])
        self.assertFalse(res["truncated"])

    def test_file_retrieval_path_traversal_rejected(self):
        """Test path traversal attempts are detected and rejected."""
        malicious_paths = [
            "../secret.txt",
            "/etc/passwd",
            "src/../../root",
            r"..\..\windows\system32",
        ]
        for path in malicious_paths:
            with self.assertRaises(ValueError):
                get_file_content(self.repo_url, path)

    def test_file_retrieval_oversized_limit(self):
        """Test oversized files are truncated to safe bounds without crashing."""
        with patch("mcp_layer.servers.github_project_review.server.MAX_FILE_BYTES", 50):
            res = get_file_content(self.repo_url, "src/main.py")
            self.assertTrue(res["truncated"])
            self.assertLessEqual(len(res["content"]), 60)

    # ------------------------------------------------------------------------
    # 4. Project Evidence Extraction
    # ------------------------------------------------------------------------
    def test_get_project_evidence_extraction(self):
        """Test structured technical competency evidence is extracted from repository code."""
        ev = get_project_evidence(self.repo_url, "Apache Spark")
        self.assertIsInstance(ev, dict)
        self.assertEqual(ev["target_skill"], "Apache Spark")
        self.assertEqual(ev["repository_name"], "rahul-data/spark-sales-pipeline")
        self.assertTrue(ev["readme_present"])
        self.assertTrue(ev["requirements_present"])
        self.assertTrue(ev["dockerfile_present"])
        self.assertFalse(ev["tests_present"])  # Demonstrates detected absence

        indicators = ev["skill_indicators"]
        self.assertIn("found", indicators)
        self.assertIn("missing", indicators)

        found_str = " ".join(indicators["found"])
        self.assertIn("pyspark", found_str)
        self.assertIn("SparkSession", found_str)
        self.assertIn("DataFrame transformations", found_str)

    # ------------------------------------------------------------------------
    # 5. Tool Allowlisting & Security
    # ------------------------------------------------------------------------
    def test_tool_allowlisting_approved_set(self):
        """Verify only read-only tools are approved in the registry."""
        approved = APPROVED_MCP_TOOLS["github_project_review"]
        self.assertIn("get_repository_metadata", approved)
        self.assertIn("get_repository_structure", approved)
        self.assertIn("get_file_content", approved)
        self.assertIn("get_project_evidence", approved)
        self.assertEqual(len(approved), 4)

    def test_unauthorized_tool_execution_rejected(self):
        """Verify attempting to call an unapproved or mutating tool is blocked."""
        disallowed_tools = [
            "create_repository",
            "push_code",
            "delete_file",
            "create_pull_request",
            "merge_branch",
            "execute_script",
        ]
        for tool in disallowed_tools:
            with self.assertRaises(MCPToolExecutionError):
                asyncio.run(self.client.call_tool(tool, {"repo": self.repo_url}))

    def test_repository_not_found_handling(self):
        """Verify non-existent repository returns clean error without crashing."""
        ev = get_project_evidence("https://github.com/nonexistent-org/does-not-exist-repo-12345", "Apache Spark")
        self.assertIsNotNone(ev.get("error"))

    def test_zero_repository_code_execution(self):
        """
        Critical security test: Verify repository code is ONLY inspected as static text/AST.
        Subprocess, eval, exec, and package installation must NEVER be invoked.
        """
        with patch("subprocess.run") as mock_subproc, \
             patch("subprocess.Popen") as mock_popen, \
             patch("builtins.exec") as mock_exec, \
             patch("builtins.eval") as mock_eval:

            # Execute evidence extraction
            ev = get_project_evidence(self.repo_url, "Apache Spark")
            self.assertIsNotNone(ev)

            # Assert zero command execution
            mock_subproc.assert_not_called()
            mock_popen.assert_not_called()
            mock_exec.assert_not_called()
            mock_eval.assert_not_called()

    # ------------------------------------------------------------------------
    # 6. Project Evaluation Agent (LangGraph Node / Tool)
    # ------------------------------------------------------------------------
    def test_project_review_evaluation_grounded_scoring(self):
        """Test Project Review Agent scores grounded strictly in observable facts."""
        ev = get_project_evidence(self.repo_url, "Apache Spark")
        review = evaluate_project_evidence(
            evidence=ev,
            target_skill="Apache Spark",
            learner_level="Fresher",
        )
        self.assertIsInstance(review, ProjectReview)
        self.assertEqual(review.target_skill, "Apache Spark")
        self.assertEqual(review.score, 7.5)
        self.assertEqual(review.percentage, 75.0)
        self.assertEqual(review.confidence, "High")

        # Grounded Strengths
        str_text = " ".join(review.strengths)
        self.assertIn("SparkSession", str_text)
        self.assertIn("DataFrame transformations", str_text)

        # Grounded Weaknesses
        weak_text = " ".join(review.weaknesses)
        self.assertTrue("test" in weak_text.lower() or "partition" in weak_text.lower())

        # Grounded Recommendations
        rec_text = " ".join(review.recommendations)
        self.assertIn("test", rec_text.lower())

    # ------------------------------------------------------------------------
    # 7. Skill Validation Integration (Multi-Source Evidence)
    # ------------------------------------------------------------------------
    def test_skill_validation_multi_source_distinctions(self):
        """
        Test that claimed, quiz-validated, and project-validated statuses remain distinct.
        """
        existing = [
            SkillValidation(skill="Apache Spark", claimed=True, validated=False, score=6.2, last_attempt=1),
            SkillValidation(skill="Python", claimed=True, validated=True, score=8.5, last_attempt=1),
        ]
        ev = get_project_evidence(self.repo_url, "Apache Spark")
        review = evaluate_project_evidence(ev, "Apache Spark")

        updated = update_skill_validation_with_project(existing, "Apache Spark", review)
        spark_val = next(v for v in updated if v.skill == "Apache Spark")

        # Self-Reported = True (claimed)
        self.assertTrue(spark_val.claimed)
        # Quiz Score = 6.2 (NOT overwritten)
        self.assertEqual(spark_val.score, 6.2)
        # Quiz Validated = False (since 6.2 < 7.0)
        self.assertFalse(spark_val.validated)
        # Project Score = 7.5
        self.assertEqual(spark_val.project_score, 7.5)
        # Project Validated = True (since 7.5 >= 7.0)
        self.assertTrue(spark_val.project_validated)
        # Validation Status
        self.assertEqual(spark_val.validation_status, "Project Validated")

    # ------------------------------------------------------------------------
    # 8. Adaptive Learning Integration
    # ------------------------------------------------------------------------
    def test_adaptive_learning_plan_update_avoids_repetition(self):
        """
        Test that score >= 7.0 does NOT repeat basic Spark, but injects targeted drills
        for testing and partitioning weaknesses.
        """
        current_plan = LearningPlan(
            target_role="Data Engineer",
            duration_weeks=8,
            total_hours=112.0,
            weeks=[
                LearningWeek(
                    week=1,
                    topics=["Python", "SQL"],
                    objectives=["Foundations"],
                    practice_tasks=["Python lab"],
                    estimated_hours=14.0,
                ),
                LearningWeek(
                    week=2,
                    topics=["Apache Spark", "Data Pipelines"],
                    objectives=["Learn Spark basics"],
                    practice_tasks=["Basic Spark tutorial"],
                    estimated_hours=14.0,
                ),
            ],
        )

        ev = get_project_evidence(self.repo_url, "Apache Spark")
        review = evaluate_project_evidence(ev, "Apache Spark")

        adapted_plan = adapt_learning_from_project_review(review, current_plan)
        week2 = adapted_plan.weeks[1]

        # Verify basic Spark is NOT replaced by repeat beginner tutorial
        self.assertTrue(any("Competency Verified at 7.5/10" in t for t in week2.topics))

        # Verify targeted drills for testing and partitioning were injected
        tasks_str = " ".join(week2.practice_tasks)
        self.assertIn("Automated Unit Testing", tasks_str)
        self.assertIn("Distributed Partitioning", tasks_str)

    # ------------------------------------------------------------------------
    # 9. MCP Observability & Persistence
    # ------------------------------------------------------------------------
    def test_mcp_observability_logging(self):
        """Verify GitHub MCP calls are logged with latency, server name, and sanitized inputs."""
        mcp_svc = get_mcp_service()
        ev = mcp_svc.get_project_evidence(self.repo_url, "Apache Spark")
        self.assertIsNotNone(ev)

        # Check call history in client
        client = mcp_svc.get_client("github_project_review")
        self.assertGreater(len(client.call_history), 0)
        last_log = client.call_history[-1]

        self.assertIn("github", last_log.server_name.lower())
        self.assertEqual(last_log.tool_name, "get_project_evidence")
        self.assertEqual(last_log.skill, "Apache Spark")
        self.assertEqual(last_log.status, "Success")
        self.assertGreaterEqual(last_log.latency_ms, 0.0)

    # ------------------------------------------------------------------------
    # 10. End-to-End LangGraph Flow Execution
    # ------------------------------------------------------------------------
    def test_end_to_end_project_review_flow(self):
        """Execute complete run_project_review flow and verify state outputs."""
        user = UserProfile(
            name="Rahul",
            current_skills=["Python", "SQL", "Git"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )

        final_state = run_project_review(
            repository_url=self.repo_url,
            target_skill="Apache Spark",
            user_profile=user,
        )

        self.assertIn("project_evidence", final_state)
        self.assertIn("project_review", final_state)
        self.assertIn("skill_validations", final_state)
        self.assertIn("readiness_result", final_state)

        rev = final_state["project_review"]
        self.assertEqual(rev.score, 7.5)
        self.assertEqual(rev.confidence, "High")

        validations = final_state["skill_validations"]
        spark_val = next(v for v in validations if "spark" in v.skill.lower())
        self.assertTrue(spark_val.project_validated)
        self.assertEqual(spark_val.project_score, 7.5)


if __name__ == "__main__":
    unittest.main()
