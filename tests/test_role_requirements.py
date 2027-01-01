"""Unit tests for curated role knowledge base and get_role_requirements tool."""
import unittest
from tools.skill_tools import get_role_requirements, validate_all_roles, validate_role_structure
from utils.helpers import load_roles_data


class TestRoleRequirements(unittest.TestCase):
    """Test suite for role knowledge base loading, validation, and retrieval."""

    def setUp(self):
        self.roles_data = load_roles_data()

    def test_all_five_roles_exist(self):
        """Verify that all 5 target roles exist in the curated database."""
        expected_roles = [
            "Data Engineer",
            "Data Analyst",
            "ML Engineer",
            "Backend Developer",
            "AI Engineer",
        ]
        for role in expected_roles:
            self.assertIn(role, self.roles_data, f"Role '{role}' missing from roles.json")

    def test_get_role_requirements_data_engineer(self):
        """Verify retrieval and structure for Data Engineer."""
        req = get_role_requirements("Data Engineer")
        self.assertIsInstance(req, dict)
        self.assertIn("Python", req["core_skills"])
        self.assertIn("SQL", req["core_skills"])
        self.assertIn("Apache Spark", req["core_skills"])
        self.assertIn("Apache Airflow", req["additional_skills"])
        self.assertIn("Data Modeling", req["skill_dependencies"])

    def test_get_role_requirements_data_analyst(self):
        """Verify retrieval and structure for Data Analyst."""
        req = get_role_requirements("Data Analyst")
        self.assertIsInstance(req, dict)
        self.assertIn("SQL", req["core_skills"])
        self.assertIn("Excel", req["core_skills"])
        self.assertIn("Data Visualization", req["core_skills"])
        self.assertIn("Power BI / Tableau", req["additional_skills"])

    def test_get_role_requirements_ml_engineer(self):
        """Verify retrieval and structure for ML Engineer."""
        req = get_role_requirements("ML Engineer")
        self.assertIsInstance(req, dict)
        self.assertIn("Machine Learning Algorithms", req["core_skills"])
        self.assertIn("MLOps", req["core_skills"])
        self.assertIn("Docker", req["additional_skills"])

    def test_get_role_requirements_backend_developer(self):
        """Verify retrieval and structure for Backend Developer."""
        req = get_role_requirements("Backend Developer")
        self.assertIsInstance(req, dict)
        self.assertIn("REST APIs", req["core_skills"])
        self.assertIn("Database Design", req["core_skills"])

    def test_get_role_requirements_ai_engineer(self):
        """Verify retrieval and structure for AI Engineer."""
        req = get_role_requirements("AI Engineer")
        self.assertIsInstance(req, dict)
        self.assertIn("Large Language Models", req["core_skills"])
        self.assertIn("RAG Systems", req["core_skills"])
        self.assertIn("LangChain / LangGraph", req["core_skills"])

    def test_case_insensitive_lookup(self):
        """Verify that get_role_requirements works case-insensitively."""
        req_lower = get_role_requirements("data engineer")
        req_upper = get_role_requirements("DATA ENGINEER")
        self.assertEqual(req_lower, req_upper)

    def test_unknown_role_raises_value_error(self):
        """Verify that unknown role raises a descriptive ValueError."""
        with self.assertRaises(ValueError) as ctx:
            get_role_requirements("Quantum Blockchain Architect")
        self.assertIn("Quantum Blockchain Architect", str(ctx.exception))
        self.assertIn("Available roles", str(ctx.exception))

    def test_empty_role_raises_value_error(self):
        """Verify that empty string raises ValueError."""
        with self.assertRaises(ValueError) as ctx:
            get_role_requirements("   ")
        self.assertIn("Role name cannot be empty", str(ctx.exception))

    def test_returned_structure_has_all_required_keys(self):
        """Verify that all roles have core_skills, additional_skills, learning_order, skill_dependencies."""
        for role_name in self.roles_data.keys():
            req = get_role_requirements(role_name)
            self.assertIn("core_skills", req)
            self.assertIn("additional_skills", req)
            self.assertIn("learning_order", req)
            self.assertIn("skill_dependencies", req)
            self.assertTrue(len(req["core_skills"]) > 0)
            self.assertTrue(len(req["learning_order"]) > 0)

    def test_all_dependencies_reference_valid_skills(self):
        """Verify that every dependency key and prerequisite exists in that role's declared skills."""
        for role_name, role_data in self.roles_data.items():
            all_skills = set(role_data["core_skills"] + role_data["additional_skills"])
            for skill, deps in role_data["skill_dependencies"].items():
                self.assertIn(skill, all_skills, f"Role '{role_name}' dependency '{skill}' not in declared skills")
                for dep in deps:
                    self.assertIn(dep, all_skills, f"Role '{role_name}' prerequisite '{dep}' not in declared skills")

    def test_validate_all_roles_function(self):
        """Verify that the validate_all_roles validator passes for the entire dataset."""
        try:
            validate_all_roles()
        except ValueError as e:
            self.fail(f"validate_all_roles failed: {e}")


if __name__ == "__main__":
    unittest.main()
