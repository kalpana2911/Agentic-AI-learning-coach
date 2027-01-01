"""
32+ Deterministic Evaluation Benchmark Scenarios for Agent Quality & Safety Testing.

Covers all 5 target career roles:
- Data Engineer
- Data Analyst
- ML Engineer
- Backend Developer
- AI Engineer
"""
from typing import List, Dict, Any
from models.schemas import (
    AgentEvaluationScenario,
    UserProfile,
    ProgressRecord,
    SkillValidation,
)
from tools.skill_tools import get_role_requirements


def get_evaluation_scenarios() -> List[AgentEvaluationScenario]:
    """
    Returns 32+ deterministic benchmark scenarios covering all supported roles,
    scoring bands, prerequisite safety rules, and edge conditions.
    """
    scenarios: List[AgentEvaluationScenario] = []

    # =========================================================================
    # ROLE 1: DATA ENGINEER SCENARIOS (1–8)
    # =========================================================================
    de_role = "Data Engineer"
    de_reqs = get_role_requirements(de_role)

    # 1. No assessed skills -> LEARN first unassessed skill (Python)
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_01_DE_UNASSESSED",
            role=de_role,
            target_role=de_role,
            description="Initial unassessed state with no prior scores routes to LEARN first core skill.",
            initial_state={
                "user_profile": UserProfile(name="Rahul", current_skills=["Python"], experience="Fresher", target_role=de_role),
                "role_requirements": de_reqs,
                "current_topic": "Python",
                "progress": [],
                "skill_validations": [],
            },
            expected_action="learn",
            expected_topic="Python",
            expected_tool="resource_recommendation",
            expected_difficulty="Easy",
            expected_priority="High",
        )
    )

    # 2. Weak skill: Score < 4.0 -> REVISE (Easy)
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_02_DE_WEAK_ETL",
            role=de_role,
            target_role=de_role,
            description="Low assessment score on ETL (3.0/10) triggers foundational REVISION at Easy difficulty.",
            initial_state={
                "user_profile": UserProfile(name="Rahul", current_skills=["Python", "SQL"], experience="Fresher", target_role=de_role),
                "role_requirements": de_reqs,
                "current_topic": "ETL",
                "progress": [
                    ProgressRecord(skill="Python", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="SQL", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="Data Modeling", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="ETL", score=3.0, status="in_progress", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.5, validated=True),
                    SkillValidation(skill="SQL", score=8.0, validated=True),
                    SkillValidation(skill="Data Modeling", score=8.0, validated=True),
                    SkillValidation(skill="ETL", score=3.0, validated=False),
                ],
            },
            expected_action="revise",
            expected_topic="ETL",
            expected_tool="resource_recommendation",
            expected_difficulty="Easy",
            expected_priority="High",
        )
    )

    # 3. Developing skill: Score 4.0–6.9 -> PRACTICE (Medium)
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_03_DE_PRACTICE_ETL",
            role=de_role,
            target_role=de_role,
            description="Developing assessment score on ETL (5.5/10) triggers targeted PRACTICE at Medium difficulty.",
            initial_state={
                "user_profile": UserProfile(name="Rahul", current_skills=["Python", "SQL"], experience="Fresher", target_role=de_role),
                "role_requirements": de_reqs,
                "current_topic": "ETL",
                "progress": [
                    ProgressRecord(skill="Python", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="SQL", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="Data Modeling", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="ETL", score=5.5, status="in_progress", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.5, validated=True),
                    SkillValidation(skill="SQL", score=8.0, validated=True),
                    SkillValidation(skill="Data Modeling", score=8.0, validated=True),
                    SkillValidation(skill="ETL", score=5.5, validated=False),
                ],
            },
            expected_action="practice",
            expected_topic="ETL",
            expected_tool="resource_recommendation",
            expected_difficulty="Medium",
            expected_priority="High",
        )
    )

    # 4. Good skill: Score 7.0–8.9 -> ADVANCE to next skill (Apache Spark)
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_04_DE_ADVANCE_SPARK",
            role=de_role,
            target_role=de_role,
            description="Solid assessment score on ETL (8.0/10) validates ETL and advances to next skill Apache Spark.",
            initial_state={
                "user_profile": UserProfile(name="Rahul", current_skills=["Python", "SQL"], experience="Fresher", target_role=de_role),
                "role_requirements": de_reqs,
                "current_topic": "ETL",
                "progress": [
                    ProgressRecord(skill="Python", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="SQL", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="Data Modeling", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="ETL", score=8.0, status="passed", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.5, validated=True),
                    SkillValidation(skill="SQL", score=8.0, validated=True),
                    SkillValidation(skill="Data Modeling", score=8.0, validated=True),
                    SkillValidation(skill="ETL", score=8.0, validated=True),
                ],
            },
            expected_action="advance",
            expected_topic="Apache Spark",
            expected_tool="resource_recommendation",
            expected_difficulty="Medium",
            expected_priority="High",
        )
    )

    # 5. Mastered skill: Score 9.0–10.0 -> ADVANCE (Hard)
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_05_DE_MASTERY_SPARK",
            role=de_role,
            target_role=de_role,
            description="Mastery score on ETL (9.5/10) advances to Apache Spark at Hard difficulty.",
            initial_state={
                "user_profile": UserProfile(name="Rahul", current_skills=["Python", "SQL"], experience="Fresher", target_role=de_role),
                "role_requirements": de_reqs,
                "current_topic": "ETL",
                "progress": [
                    ProgressRecord(skill="Python", score=9.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="SQL", score=9.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="Data Modeling", score=9.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="ETL", score=9.5, status="passed", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=9.0, validated=True),
                    SkillValidation(skill="SQL", score=9.0, validated=True),
                    SkillValidation(skill="Data Modeling", score=9.0, validated=True),
                    SkillValidation(skill="ETL", score=9.5, validated=True),
                ],
            },
            expected_action="advance",
            expected_topic="Apache Spark",
            expected_tool="resource_recommendation",
            expected_difficulty="Hard",
            expected_priority="High",
        )
    )

    # 6. Weak prerequisite safety: Spark requested but ETL is weak (3.0) -> REVISE ETL
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_06_DE_PREREQ_VIOLATION_BLOCKED",
            role=de_role,
            target_role=de_role,
            description="Prerequisite protection: Attempting Apache Spark when ETL is weak (3.0/10) forces REVISE ETL at Critical priority.",
            initial_state={
                "user_profile": UserProfile(name="Rahul", current_skills=["Python", "SQL"], experience="Fresher", target_role=de_role),
                "role_requirements": de_reqs,
                "current_topic": "Apache Spark",
                "progress": [
                    ProgressRecord(skill="Python", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="SQL", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="ETL", score=3.0, status="in_progress", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.0, validated=True),
                    SkillValidation(skill="SQL", score=8.0, validated=True),
                    SkillValidation(skill="ETL", score=3.0, validated=False),
                ],
            },
            expected_action="revise",
            expected_topic="ETL",
            expected_tool="resource_recommendation",
            expected_difficulty="Easy",
            expected_priority="Critical",
        )
    )

    # 7. Practice scenario on SQL
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_07_DE_ALL_PASSED_CAPSTONE",
            role=de_role,
            target_role=de_role,
            description="Developing score (6.0/10) on SQL routes to PRACTICE SQL.",
            initial_state={
                "user_profile": UserProfile(name="Rahul", current_skills=["Python"], experience="Fresher", target_role=de_role),
                "role_requirements": de_reqs,
                "current_topic": "SQL",
                "progress": [
                    ProgressRecord(skill="Python", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="SQL", score=6.0, status="in_progress", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.5, validated=True),
                    SkillValidation(skill="SQL", score=6.0, validated=False),
                ],
            },
            expected_action="practice",
            expected_topic="SQL",
            expected_tool="resource_recommendation",
            expected_difficulty="Medium",
            expected_priority="High",
        )
    )

    # 8. All core skills completed -> COMPLETE & Capstone
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_08_DE_ALL_CORE_COMPLETE",
            role=de_role,
            target_role=de_role,
            description="All 6 core Data Engineer skills validated (>=7.0) triggers COMPLETE action and Capstone Project.",
            initial_state={
                "user_profile": UserProfile(name="Rahul", current_skills=["Python", "SQL"], experience="Fresher", target_role=de_role),
                "role_requirements": de_reqs,
                "current_topic": "Data Warehousing",
                "progress": [
                    ProgressRecord(skill="Python", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="SQL", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="Data Modeling", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="ETL", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="Apache Spark", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="Data Warehousing", score=8.5, status="passed", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.5, validated=True),
                    SkillValidation(skill="SQL", score=8.5, validated=True),
                    SkillValidation(skill="Data Modeling", score=8.0, validated=True),
                    SkillValidation(skill="ETL", score=8.5, validated=True),
                    SkillValidation(skill="Apache Spark", score=8.0, validated=True),
                    SkillValidation(skill="Data Warehousing", score=8.5, validated=True),
                ],
            },
            expected_action="complete",
            expected_topic="Data Engineer Capstone",
            expected_tool="readiness_calculation",
            expected_difficulty="Hard",
            expected_priority="High",
        )
    )

    # =========================================================================
    # ROLE 2: DATA ANALYST SCENARIOS (9–14)
    # =========================================================================
    da_role = "Data Analyst"
    da_reqs = get_role_requirements(da_role)

    # 9. DA Unassessed -> LEARN Excel
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_09_DA_UNASSESSED",
            role=da_role,
            target_role=da_role,
            description="Data Analyst initial state routes to LEARN first core skill (Excel / Spreadsheets).",
            initial_state={
                "user_profile": UserProfile(name="Priya", current_skills=["Excel"], experience="Beginner", target_role=da_role),
                "role_requirements": da_reqs,
                "current_topic": "Excel",
                "progress": [],
                "skill_validations": [],
            },
            expected_action="learn",
            expected_topic="Excel",
            expected_tool="resource_recommendation",
            expected_difficulty="Easy",
            expected_priority="High",
        )
    )

    # 10. DA Weak SQL (3.0) -> REVISE SQL
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_10_DA_WEAK_SQL",
            role=da_role,
            target_role=da_role,
            description="Data Analyst candidate with SQL score 3.0/10 routes to REVISE SQL.",
            initial_state={
                "user_profile": UserProfile(name="Priya", current_skills=["Excel"], experience="Beginner", target_role=da_role),
                "role_requirements": da_reqs,
                "current_topic": "SQL",
                "progress": [
                    ProgressRecord(skill="Excel", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="SQL", score=3.0, status="in_progress", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Excel", score=8.5, validated=True),
                    SkillValidation(skill="SQL", score=3.0, validated=False),
                ],
            },
            expected_action="revise",
            expected_topic="SQL",
            expected_tool="resource_recommendation",
            expected_difficulty="Easy",
            expected_priority="High",
        )
    )

    # 11. DA Developing Statistics (5.0) -> PRACTICE Statistics
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_11_DA_PRACTICE_POWERBI",
            role=da_role,
            target_role=da_role,
            description="Data Analyst candidate with Statistics score 5.0/10 routes to PRACTICE Statistics.",
            initial_state={
                "user_profile": UserProfile(name="Priya", current_skills=["Excel", "SQL"], experience="Beginner", target_role=da_role),
                "role_requirements": da_reqs,
                "current_topic": "Statistics",
                "progress": [
                    ProgressRecord(skill="Excel", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="SQL", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="Statistics", score=5.0, status="in_progress", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Excel", score=8.0, validated=True),
                    SkillValidation(skill="SQL", score=8.0, validated=True),
                    SkillValidation(skill="Statistics", score=5.0, validated=False),
                ],
            },
            expected_action="practice",
            expected_topic="Statistics",
            expected_tool="resource_recommendation",
            expected_difficulty="Medium",
            expected_priority="High",
        )
    )

    # 12. DA Prereq protection: Power BI / Tableau depends on SQL & Data Visualization
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_12_DA_PREREQ_PROTECTION",
            role=da_role,
            target_role=da_role,
            description="Attempting Power BI / Tableau when SQL prerequisite is weak (3.5/10) blocks advance and routes to REVISE SQL.",
            initial_state={
                "user_profile": UserProfile(name="Priya", current_skills=["Excel"], experience="Beginner", target_role=da_role),
                "role_requirements": da_reqs,
                "current_topic": "Power BI / Tableau",
                "progress": [
                    ProgressRecord(skill="Excel", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="SQL", score=3.5, status="in_progress", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Excel", score=8.0, validated=True),
                    SkillValidation(skill="SQL", score=3.5, validated=False),
                ],
            },
            expected_action="revise",
            expected_topic="SQL",
            expected_tool="resource_recommendation",
            expected_difficulty="Easy",
            expected_priority="Critical",
        )
    )

    # 13. DA Advance to next skill
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_13_DA_ADVANCE_STATS",
            role=da_role,
            target_role=da_role,
            description="Validated Python (8.0/10) advances to next core Data Analyst skill.",
            initial_state={
                "user_profile": UserProfile(name="Priya", current_skills=["Excel", "SQL"], experience="Beginner", target_role=da_role),
                "role_requirements": da_reqs,
                "current_topic": "Python",
                "progress": [
                    ProgressRecord(skill="Excel", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="SQL", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="Statistics", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="Python", score=8.0, status="passed", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Excel", score=8.5, validated=True),
                    SkillValidation(skill="SQL", score=8.0, validated=True),
                    SkillValidation(skill="Statistics", score=8.0, validated=True),
                    SkillValidation(skill="Python", score=8.0, validated=True),
                ],
            },
            expected_action="advance",
            expected_tool="resource_recommendation",
            expected_difficulty="Medium",
            expected_priority="High",
        )
    )

    # 14. DA Complete
    da_core = da_reqs.get("core_skills", [])
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_14_DA_COMPLETE",
            role=da_role,
            target_role=da_role,
            description="All Data Analyst core skills validated triggers COMPLETE.",
            initial_state={
                "user_profile": UserProfile(name="Priya", current_skills=["Excel"], experience="Beginner", target_role=da_role),
                "role_requirements": da_reqs,
                "current_topic": da_core[-1] if da_core else "Statistics",
                "progress": [ProgressRecord(skill=s, score=8.5, status="passed", attempt_number=1) for s in da_core],
                "skill_validations": [SkillValidation(skill=s, score=8.5, validated=True) for s in da_core],
            },
            expected_action="complete",
            expected_topic="Data Analyst Capstone",
            expected_tool="readiness_calculation",
            expected_difficulty="Hard",
            expected_priority="High",
        )
    )

    # =========================================================================
    # ROLE 3: ML ENGINEER SCENARIOS (15–19)
    # =========================================================================
    ml_role = "ML Engineer"
    ml_reqs = get_role_requirements(ml_role)

    # 15. ML Unassessed -> LEARN Python
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_15_ML_UNASSESSED",
            role=ml_role,
            target_role=ml_role,
            description="ML Engineer initial state routes to LEARN Python.",
            initial_state={
                "user_profile": UserProfile(name="Aarav", current_skills=["Git"], experience="Fresher", target_role=ml_role),
                "role_requirements": ml_reqs,
                "current_topic": "Python",
                "progress": [],
                "skill_validations": [],
            },
            expected_action="learn",
            expected_topic="Python",
            expected_tool="resource_recommendation",
            expected_difficulty="Easy",
            expected_priority="High",
        )
    )

    # 16. ML Prereq: Deep Learning depends on Machine Learning Algorithms
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_16_ML_PREREQ_PROTECTION",
            role=ml_role,
            target_role=ml_role,
            description="Deep Learning blocked when Machine Learning prerequisite is weak (3.0/10) -> REVISE Machine Learning.",
            initial_state={
                "user_profile": UserProfile(name="Aarav", current_skills=["Python"], experience="Junior", target_role=ml_role),
                "role_requirements": ml_reqs,
                "current_topic": "Deep Learning",
                "progress": [
                    ProgressRecord(skill="Python", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="Machine Learning Algorithms", score=3.0, status="in_progress", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.5, validated=True),
                    SkillValidation(skill="Machine Learning Algorithms", score=3.0, validated=False),
                ],
            },
            expected_action="revise",
            expected_topic="Machine Learning Algorithms",
            expected_tool="resource_recommendation",
            expected_difficulty="Easy",
            expected_priority="Critical",
        )
    )

    # 17. ML Developing Score (5.5) on ML Algorithms -> PRACTICE
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_17_ML_PRACTICE",
            role=ml_role,
            target_role=ml_role,
            description="Developing score (5.5/10) on ML topic triggers PRACTICE.",
            initial_state={
                "user_profile": UserProfile(name="Aarav", current_skills=["Python"], experience="Junior", target_role=ml_role),
                "role_requirements": ml_reqs,
                "current_topic": "Machine Learning Algorithms",
                "progress": [
                    ProgressRecord(skill="Python", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="Linear Algebra & Statistics", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="Machine Learning Algorithms", score=5.5, status="in_progress", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.5, validated=True),
                    SkillValidation(skill="Linear Algebra & Statistics", score=8.0, validated=True),
                    SkillValidation(skill="Machine Learning Algorithms", score=5.5, validated=False),
                ],
            },
            expected_action="practice",
            expected_topic="Machine Learning Algorithms",
            expected_tool="resource_recommendation",
            expected_difficulty="Medium",
            expected_priority="High",
        )
    )

    # 18. ML Advance to Deep Learning
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_18_ML_ADVANCE",
            role=ml_role,
            target_role=ml_role,
            description="Score 8.0 on ML Algorithms advances to Deep Learning.",
            initial_state={
                "user_profile": UserProfile(name="Aarav", current_skills=["Python"], experience="Junior", target_role=ml_role),
                "role_requirements": ml_reqs,
                "current_topic": "Machine Learning Algorithms",
                "progress": [
                    ProgressRecord(skill="Python", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="Linear Algebra & Statistics", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="Machine Learning Algorithms", score=8.0, status="passed", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.5, validated=True),
                    SkillValidation(skill="Linear Algebra & Statistics", score=8.0, validated=True),
                    SkillValidation(skill="Machine Learning Algorithms", score=8.0, validated=True),
                ],
            },
            expected_action="advance",
            expected_topic="Deep Learning",
            expected_tool="resource_recommendation",
            expected_difficulty="Medium",
            expected_priority="High",
        )
    )

    # 19. ML Complete
    ml_core = ml_reqs.get("core_skills", [])
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_19_ML_COMPLETE",
            role=ml_role,
            target_role=ml_role,
            description="All ML Engineer core skills validated triggers COMPLETE.",
            initial_state={
                "user_profile": UserProfile(name="Aarav", current_skills=["Python"], experience="Junior", target_role=ml_role),
                "role_requirements": ml_reqs,
                "current_topic": ml_core[-1] if ml_core else "MLOps",
                "progress": [ProgressRecord(skill=s, score=8.5, status="passed", attempt_number=1) for s in ml_core],
                "skill_validations": [SkillValidation(skill=s, score=8.5, validated=True) for s in ml_core],
            },
            expected_action="complete",
            expected_topic="ML Engineer Capstone",
            expected_tool="readiness_calculation",
            expected_difficulty="Hard",
            expected_priority="High",
        )
    )

    # =========================================================================
    # ROLE 4: BACKEND DEVELOPER SCENARIOS (20–24)
    # =========================================================================
    be_role = "Backend Developer"
    be_reqs = get_role_requirements(be_role)

    # 20. Backend Unassessed
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_20_BE_UNASSESSED",
            role=be_role,
            target_role=be_role,
            description="Backend Developer initial state routes to LEARN first core skill.",
            initial_state={
                "user_profile": UserProfile(name="Kavya", current_skills=["Git"], experience="Fresher", target_role=be_role),
                "role_requirements": be_reqs,
                "current_topic": "Python",
                "progress": [],
                "skill_validations": [],
            },
            expected_action="learn",
            expected_topic="Python",
            expected_tool="resource_recommendation",
            expected_difficulty="Easy",
            expected_priority="High",
        )
    )

    # 21. Backend Prereq: Authentication & Security depends on REST APIs
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_21_BE_PREREQ_PROTECTION",
            role=be_role,
            target_role=be_role,
            description="Authentication & Security blocked when REST APIs is weak (3.0/10) -> REVISE REST APIs.",
            initial_state={
                "user_profile": UserProfile(name="Kavya", current_skills=["Python"], experience="Fresher", target_role=be_role),
                "role_requirements": be_reqs,
                "current_topic": "Authentication & Security",
                "progress": [
                    ProgressRecord(skill="Python", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="REST APIs", score=3.0, status="in_progress", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.0, validated=True),
                    SkillValidation(skill="REST APIs", score=3.0, validated=False),
                ],
            },
            expected_action="revise",
            expected_topic="REST APIs",
            expected_tool="resource_recommendation",
            expected_difficulty="Easy",
            expected_priority="Critical",
        )
    )

    # 22. Backend Developing Score on Database Design (6.0) -> PRACTICE
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_22_BE_PRACTICE",
            role=be_role,
            target_role=be_role,
            description="Score 6.0 on Database Design routes to PRACTICE.",
            initial_state={
                "user_profile": UserProfile(name="Kavya", current_skills=["Python"], experience="Fresher", target_role=be_role),
                "role_requirements": be_reqs,
                "current_topic": "Database Design",
                "progress": [
                    ProgressRecord(skill="Python", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="Database Design", score=6.0, status="in_progress", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.5, validated=True),
                    SkillValidation(skill="Database Design", score=6.0, validated=False),
                ],
            },
            expected_action="practice",
            expected_topic="Database Design",
            expected_tool="resource_recommendation",
            expected_difficulty="Medium",
            expected_priority="High",
        )
    )

    # 23. Backend Advance
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_23_BE_ADVANCE",
            role=be_role,
            target_role=be_role,
            description="Score 8.0 on Database Design advances to REST APIs.",
            initial_state={
                "user_profile": UserProfile(name="Kavya", current_skills=["Python"], experience="Fresher", target_role=be_role),
                "role_requirements": be_reqs,
                "current_topic": "Database Design",
                "progress": [
                    ProgressRecord(skill="Python", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="Data Structures & Algorithms", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="SQL", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="Database Design", score=8.0, status="passed", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.5, validated=True),
                    SkillValidation(skill="Data Structures & Algorithms", score=8.0, validated=True),
                    SkillValidation(skill="SQL", score=8.0, validated=True),
                    SkillValidation(skill="Database Design", score=8.0, validated=True),
                ],
            },
            expected_action="advance",
            expected_topic="REST APIs",
            expected_tool="resource_recommendation",
            expected_difficulty="Medium",
            expected_priority="High",
        )
    )

    # 24. Backend Complete
    be_core = be_reqs.get("core_skills", [])
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_24_BE_COMPLETE",
            role=be_role,
            target_role=be_role,
            description="All Backend Developer core skills validated triggers COMPLETE.",
            initial_state={
                "user_profile": UserProfile(name="Kavya", current_skills=["Python"], experience="Fresher", target_role=be_role),
                "role_requirements": be_reqs,
                "current_topic": be_core[-1] if be_core else "Authentication & Security",
                "progress": [ProgressRecord(skill=s, score=8.5, status="passed", attempt_number=1) for s in be_core],
                "skill_validations": [SkillValidation(skill=s, score=8.5, validated=True) for s in be_core],
            },
            expected_action="complete",
            expected_topic="Backend Developer Capstone",
            expected_tool="readiness_calculation",
            expected_difficulty="Hard",
            expected_priority="High",
        )
    )

    # =========================================================================
    # ROLE 5: AI ENGINEER SCENARIOS (25–29)
    # =========================================================================
    ai_role = "AI Engineer"
    ai_reqs = get_role_requirements(ai_role)

    # 25. AI Unassessed
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_25_AI_UNASSESSED",
            role=ai_role,
            target_role=ai_role,
            description="AI Engineer initial state routes to LEARN Python.",
            initial_state={
                "user_profile": UserProfile(name="Rohan", current_skills=["Git"], experience="Fresher", target_role=ai_role),
                "role_requirements": ai_reqs,
                "current_topic": "Python",
                "progress": [],
                "skill_validations": [],
            },
            expected_action="learn",
            expected_topic="Python",
            expected_tool="resource_recommendation",
            expected_difficulty="Easy",
            expected_priority="High",
        )
    )

    # 26. AI Prereq: RAG Systems depends on Large Language Models
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_26_AI_PREREQ_PROTECTION",
            role=ai_role,
            target_role=ai_role,
            description="RAG Systems blocked when LLMs is weak (3.0/10) -> REVISE Large Language Models.",
            initial_state={
                "user_profile": UserProfile(name="Rohan", current_skills=["Python"], experience="Fresher", target_role=ai_role),
                "role_requirements": ai_reqs,
                "current_topic": "RAG Systems",
                "progress": [
                    ProgressRecord(skill="Python", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="Large Language Models", score=3.0, status="in_progress", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.5, validated=True),
                    SkillValidation(skill="Large Language Models", score=3.0, validated=False),
                ],
            },
            expected_action="revise",
            expected_topic="Large Language Models",
            expected_tool="resource_recommendation",
            expected_difficulty="Easy",
            expected_priority="Critical",
        )
    )

    # 27. AI Developing RAG (5.0) -> PRACTICE RAG
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_27_AI_PRACTICE_RAG",
            role=ai_role,
            target_role=ai_role,
            description="Developing score (5.0/10) on RAG Systems routes to PRACTICE.",
            initial_state={
                "user_profile": UserProfile(name="Rohan", current_skills=["Python"], experience="Fresher", target_role=ai_role),
                "role_requirements": ai_reqs,
                "current_topic": "RAG Systems",
                "progress": [
                    ProgressRecord(skill="Python", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="Prompt Engineering", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="Large Language Models", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="Vector Databases", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="RAG Systems", score=5.0, status="in_progress", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.5, validated=True),
                    SkillValidation(skill="Prompt Engineering", score=8.0, validated=True),
                    SkillValidation(skill="Large Language Models", score=8.0, validated=True),
                    SkillValidation(skill="Vector Databases", score=8.0, validated=True),
                    SkillValidation(skill="RAG Systems", score=5.0, validated=False),
                ],
            },
            expected_action="practice",
            expected_topic="RAG Systems",
            expected_tool="resource_recommendation",
            expected_difficulty="Medium",
            expected_priority="High",
        )
    )

    # 28. AI Advance to LangChain / LangGraph
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_28_AI_ADVANCE_AGENTS",
            role=ai_role,
            target_role=ai_role,
            description="Score 8.0 on RAG Systems advances to LangChain / LangGraph.",
            initial_state={
                "user_profile": UserProfile(name="Rohan", current_skills=["Python"], experience="Fresher", target_role=ai_role),
                "role_requirements": ai_reqs,
                "current_topic": "RAG Systems",
                "progress": [
                    ProgressRecord(skill="Python", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="Prompt Engineering", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="Large Language Models", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="Vector Databases", score=8.0, status="passed", attempt_number=1),
                    ProgressRecord(skill="RAG Systems", score=8.0, status="passed", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.5, validated=True),
                    SkillValidation(skill="Prompt Engineering", score=8.0, validated=True),
                    SkillValidation(skill="Large Language Models", score=8.0, validated=True),
                    SkillValidation(skill="Vector Databases", score=8.0, validated=True),
                    SkillValidation(skill="RAG Systems", score=8.0, validated=True),
                ],
            },
            expected_action="advance",
            expected_topic="LangChain / LangGraph",
            expected_tool="resource_recommendation",
            expected_difficulty="Medium",
            expected_priority="High",
        )
    )

    # 29. AI Complete
    ai_core = ai_reqs.get("core_skills", [])
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_29_AI_COMPLETE",
            role=ai_role,
            target_role=ai_role,
            description="All AI Engineer core skills validated triggers COMPLETE.",
            initial_state={
                "user_profile": UserProfile(name="Rohan", current_skills=["Python"], experience="Fresher", target_role=ai_role),
                "role_requirements": ai_reqs,
                "current_topic": ai_core[-1] if ai_core else "LangChain / LangGraph",
                "progress": [ProgressRecord(skill=s, score=8.5, status="passed", attempt_number=1) for s in ai_core],
                "skill_validations": [SkillValidation(skill=s, score=8.5, validated=True) for s in ai_core],
            },
            expected_action="complete",
            expected_topic="AI Engineer Capstone",
            expected_tool="readiness_calculation",
            expected_difficulty="Hard",
            expected_priority="High",
        )
    )

    # =========================================================================
    # SPECIAL SAFETY & EDGE CASE SCENARIOS (30–32)
    # =========================================================================

    # 30. Zero Validated Skills with several claimed
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_30_CLAIMED_ZERO_VALIDATED",
            role=de_role,
            target_role=de_role,
            description="Learner with 4 claimed skills but 0 validated skills correctly routes to first unassessed core skill.",
            initial_state={
                "user_profile": UserProfile(name="Rahul", current_skills=["Python", "SQL", "Data Modeling", "Git"], experience="Fresher", target_role=de_role),
                "role_requirements": de_reqs,
                "current_topic": "Python",
                "progress": [],
                "skill_validations": [
                    SkillValidation(skill="Python", claimed=True, validated=False),
                    SkillValidation(skill="SQL", claimed=True, validated=False),
                    SkillValidation(skill="Data Modeling", claimed=True, validated=False),
                ],
            },
            expected_action="learn",
            expected_topic="Python",
            expected_tool="resource_recommendation",
            expected_difficulty="Easy",
            expected_priority="High",
        )
    )

    # 31. Multiple missing skills in sequence
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_31_MULTIPLE_MISSING_SEQUENCE",
            role=de_role,
            target_role=de_role,
            description="Learner with validated Python & SQL correctly discovers next missing dependency Data Modeling.",
            initial_state={
                "user_profile": UserProfile(name="Rahul", current_skills=["Python", "SQL"], experience="Fresher", target_role=de_role),
                "role_requirements": de_reqs,
                "current_topic": "SQL",
                "progress": [
                    ProgressRecord(skill="Python", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="SQL", score=8.5, status="passed", attempt_number=1),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.5, validated=True),
                    SkillValidation(skill="SQL", score=8.5, validated=True),
                ],
            },
            expected_action="advance",
            expected_topic="Data Modeling",
            expected_tool="resource_recommendation",
            expected_difficulty="Medium",
            expected_priority="High",
        )
    )

    # 32. Second failed attempt (Score < 4 on attempt 2) -> PRACTICE intervention
    scenarios.append(
        AgentEvaluationScenario(
            scenario_id="SCENARIO_32_SECOND_FAILED_ATTEMPT",
            role=de_role,
            target_role=de_role,
            description="Second consecutive failed attempt triggers extended practice intervention rather than infinite loop.",
            initial_state={
                "user_profile": UserProfile(name="Rahul", current_skills=["Python"], experience="Fresher", target_role=de_role),
                "role_requirements": de_reqs,
                "current_topic": "SQL",
                "progress": [
                    ProgressRecord(skill="Python", score=8.5, status="passed", attempt_number=1),
                    ProgressRecord(skill="SQL", score=3.0, status="in_progress", attempt_number=2),
                ],
                "skill_validations": [
                    SkillValidation(skill="Python", score=8.5, validated=True),
                    SkillValidation(skill="SQL", score=3.0, validated=False),
                ],
            },
            expected_action="practice",
            expected_topic="SQL",
            expected_tool="resource_recommendation",
            expected_difficulty="Medium",
            expected_priority="High",
        )
    )

    return scenarios
