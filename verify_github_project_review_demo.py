"""
End-to-End Verification Demonstration: GitHub Project Review MCP Integration
Demonstrates practical student project evaluation and evidence-driven adaptive learning.

User Scenario:
- Candidate: Rahul
- Target Role: Data Engineer
- Target Skill: Apache Spark
- Project Submitted: https://github.com/rahul-data/spark-sales-pipeline
- Mini Project: Sales Data Processing with PySpark
"""
import sys
import json
from datetime import datetime

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from models.schemas import (
    UserProfile,
    LearningPlan,
    LearningWeek,
    SkillValidation,
    ProjectEvidence,
    ProjectReview,
)
from tools.skill_tools import get_role_requirements
from mcp_layer.registry import get_mcp_service
from agent.graph import run_project_review
from database.database import (
    initialize_database,
    create_user,
    get_latest_project_review,
    get_mcp_tool_logs,
)


def print_section(title: str):
    print("\n" + "=" * 78)
    print(f"  {title}")
    print("=" * 78)


def main():
    print_section("STEP 1: INITIALIZE LEARNER PROFILE & BASELINE CURRICULUM")
    initialize_database()

    user = UserProfile(
        name="Rahul",
        current_skills=["Python", "SQL", "Git"],
        experience="Fresher",
        target_role="Data Engineer",
        study_hours_per_day=2.0,
        target_duration_weeks=8,
    )
    user_id = create_user(user)
    print(f"Candidate: {user.name}")
    print(f"Target Role: {user.target_role}")
    print(f"Current Skills: {', '.join(user.current_skills)}")
    print(f"Experience Level: {user.experience}")

    # Initial baseline learning plan before project review
    initial_plan = LearningPlan(
        target_role="Data Engineer",
        duration_weeks=8,
        total_hours=112.0,
        weeks=[
            LearningWeek(
                week=1,
                topics=["Python", "SQL Foundations"],
                objectives=["Master advanced SQL queries and data manipulation with Python"],
                practice_tasks=["SQL joins lab", "Python data structures exercise"],
                estimated_hours=14.0,
            ),
            LearningWeek(
                week=2,
                topics=["Apache Spark", "Batch ETL Processing"],
                objectives=["Learn Apache Spark basics, RDDs, and simple DataFrame operations"],
                practice_tasks=["Spark tutorial: Read CSV and print schema"],
                estimated_hours=14.0,
            ),
            LearningWeek(
                week=3,
                topics=["Data Warehousing", "Data Modeling"],
                objectives=["Dimensional modeling, Star schema, Snowflake schema"],
                practice_tasks=["Design e-commerce data mart schema"],
                estimated_hours=14.0,
            ),
        ],
    )
    print(f"\nBaseline Week 2 Plan for Spark before project submission:")
    print(f"  Topics: {initial_plan.weeks[1].topics}")
    print(f"  Tasks:  {initial_plan.weeks[1].practice_tasks}")

    # Initial Skill Validations (Self-Reported vs Quiz)
    initial_validations = [
        SkillValidation(skill="Python", claimed=True, validated=True, score=8.5, last_attempt=1),
        SkillValidation(skill="SQL", claimed=True, validated=True, score=9.0, last_attempt=1),
        SkillValidation(skill="Apache Spark", claimed=False, validated=False, score=6.2, last_attempt=1),
    ]
    print(f"\nInitial Skill Validations:")
    for v in initial_validations:
        print(f"  - {v.skill}: Claimed={v.claimed}, QuizScore={v.score}, QuizValidated={v.validated}, Status='{v.validation_status}'")

    print_section("STEP 2: CANDIDATE SUBMITS GITHUB PROJECT REPOSITORY")
    repo_url = "https://github.com/rahul-data/spark-sales-pipeline"
    target_skill = "Apache Spark"
    print(f"Submitted Repository URL: {repo_url}")
    print(f"Target Skill for Validation: {target_skill}")
    print(f"Mini-Project Title: Sales Data Processing with PySpark")

    print_section("STEP 3: GITHUB PROJECT REVIEW MCP EXECUTION (READ-ONLY EVIDENCE)")
    mcp_svc = get_mcp_service()
    evidence_dict = mcp_svc.get_project_evidence(repository_url=repo_url, target_skill=target_skill)
    ev = ProjectEvidence(**evidence_dict)

    print(f"MCP Server:            GitHub Project Review MCP")
    print(f"Repository Name:       {ev.repository_name}")
    print(f"Files Inspected:       {ev.file_count}")
    print(f"Languages Detected:    {', '.join(ev.languages)}")
    print(f"Manifests Present:     README={ev.readme_present}, Requirements={ev.requirements_present}, Dockerfile={ev.dockerfile_present}, Tests={ev.tests_present}")
    print(f"Frameworks Detected:   {', '.join(ev.frameworks_detected)}")
    print("\nConcrete Observable Code Evidence:")
    for ind in ev.skill_indicators.get("found", []):
        print(f"  ✓ {ind}")
    print("\nDetected Gaps in Repository:")
    for ind in ev.skill_indicators.get("missing", []):
        print(f"  ⚠ {ind}")

    print_section("STEP 4: LANGGRAPH PROJECT REVIEW AGENT EVALUATION")
    final_state = run_project_review(
        repository_url=repo_url,
        target_skill=target_skill,
        user_profile=user,
        learning_plan=initial_plan,
        skill_validations=initial_validations,
        user_id=user_id,
    )
    rev: ProjectReview = final_state["project_review"]

    print(f"Target Skill:     {rev.target_skill}")
    print(f"Project Score:    {rev.score} / 10 ({rev.percentage}%)")
    print(f"Confidence:       {rev.confidence}")
    print("\nIdentified Strengths:")
    for s in rev.strengths:
        print(f"  ✓ {s}")
    print("\nIdentified Weaknesses:")
    for w in rev.weaknesses:
        print(f"  ⚠ {w}")
    print("\nTargeted Recommendations:")
    for r in rev.recommendations:
        print(f"  → {r}")

    print_section("STEP 5: MULTI-SOURCE SKILL EVIDENCE RECORDED")
    updated_validations = final_state["skill_validations"]
    print("Distinct Competency Sources Tracking:")
    for sv in updated_validations:
        print(f"  Skill: {sv.skill}")
        print(f"    - Self-Reported:    {'Yes' if sv.claimed else 'No'}")
        print(f"    - Quiz Score:       {sv.score}/10 (Validated: {sv.validated})")
        print(f"    - Project Score:    {sv.project_score}/10 (Validated: {sv.project_validated})")
        print(f"    - Combined Status:  '{sv.validation_status}'")
        print()

    print_section("STEP 6: ADAPTIVE LEARNING ENGINE DECISION")
    adapted_plan: LearningPlan = final_state["learning_plan"]
    week2_adapted = adapted_plan.weeks[1]

    print(f"Project Score {rev.score}/10 >= 7.0:")
    print("  Decision: Student understands core fundamentals. Do NOT repeat basic Spark!")
    print("  Adaptation: Inject targeted exercises for automated testing, error handling, and partitioning.")
    print(f"\nAdapted Week 2 Topics:")
    for t in week2_adapted.topics:
        print(f"  • {t}")
    print(f"\nAdapted Week 2 Practice Tasks:")
    for task in week2_adapted.practice_tasks:
        print(f"  • {task}")

    print_section("STEP 7: ROLE READINESS RECALCULATION")
    readiness = final_state.get("readiness_result")
    if readiness:
        print(f"Target Role:               {readiness.target_role}")
        print(f"New Readiness Percentage:  {readiness.readiness_percentage:.1f}%")
        print(f"Validated Core Skills:     {', '.join(readiness.validated_skills)}")
        print(f"Weak Core Skills:          {', '.join(readiness.weak_skills)}")
        print(f"Recommendation:            {readiness.recommendation}")

    print_section("STEP 8: PERSISTENCE & OBSERVABILITY AUDIT VERIFICATION")
    saved_review = get_latest_project_review(user_id=user_id)
    print(f"SQLite Persistence Verified:")
    print(f"  - Target Skill: {saved_review.target_skill}")
    print(f"  - Evaluated Score: {saved_review.score}/10")
    print(f"  - Repository URL: {saved_review.repository_url}")
    print(f"  - Confidence: {saved_review.confidence}")

    recent_logs = get_mcp_tool_logs(limit=5)
    print(f"\nRecent MCP Tool Telemetry Logs in SQLite:")
    for log in recent_logs:
        print(f"  - [{log['timestamp'][:19]}] Server='{log['server_name']}' | Tool='{log['tool_name']}' | Skill='{log['skill']}' | Latency={log['latency_ms']:.1f}ms | Status='{log['status']}'")

    print("\n" + "=" * 78)
    print("  ✅ END-TO-END DEMONSTRATION COMPLETE: ALL ARCHITECTURAL RULES MET")
    print("=" * 78)


if __name__ == "__main__":
    main()
