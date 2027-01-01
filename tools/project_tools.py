"""Practical Project Evaluation & Review Tools for GitHub MCP Integration."""
from typing import Dict, Any, List, Optional, Union
from datetime import datetime

from models.schemas import (
    ProjectEvidence,
    ProjectReview,
    LearningPlan,
    LearningWeek,
    SkillValidation,
)
from tools.learning_tools import canonicalize_skill


def evaluate_project_evidence(
    evidence: Union[ProjectEvidence, Dict[str, Any]],
    target_skill: str,
    learner_level: str = "Fresher",
) -> ProjectReview:
    """
    Evaluate practical student GitHub project evidence grounded strictly in observable code facts.
    Separates repository evidence extraction (MCP responsibility) from evaluation reasoning (Agent responsibility).

    Args:
        evidence: Structured ProjectEvidence model or dictionary from MCP server.
        target_skill: Target skill being assessed (e.g. 'Apache Spark').
        learner_level: Learner experience level ('Fresher', 'Junior', 'Mid-Level', 'Senior').

    Returns:
        ProjectReview: Structured evaluation containing score, strengths, weaknesses, and recommendations.
    """
    ev = evidence if isinstance(evidence, ProjectEvidence) else ProjectEvidence(**evidence)

    # Handle error or missing repository
    if ev.error or ev.file_count == 0:
        return ProjectReview(
            target_skill=target_skill,
            repository_url=ev.repository_url,
            score=0.0,
            percentage=0.0,
            strengths=[],
            weaknesses=[f"Repository inspection failed: {ev.error or 'Repository is empty or inaccessible.'}"],
            evidence=[f"Error: {ev.error}"],
            recommendations=["Verify repository URL accessibility and ensure public permissions are granted."],
            confidence="Low",
            created_at=datetime.now().isoformat(),
        )

    found_indicators = ev.skill_indicators.get("found", [])
    missing_indicators = ev.skill_indicators.get("missing", [])

    # Grounded scoring rubric
    # 1. Core functional skill patterns (up to 7.0 points)
    # 2. Project architecture & best practices: tests, manifests, docker, error handling (up to 3.0 points)
    total_score = 0.0

    # Functional coverage
    if found_indicators:
        func_weight = min(6.0, len(found_indicators) * 1.2)
        total_score += func_weight

    # Manifests and packaging
    if ev.requirements_present:
        total_score += 0.5
    if ev.readme_present:
        total_score += 0.5
    if ev.dockerfile_present:
        total_score += 0.5

    # Tests present
    if ev.tests_present:
        total_score += 1.5
    else:
        # Explicit penalty / omission note
        if not any("test" in w.lower() for w in missing_indicators):
            missing_indicators.append("No automated test suite detected in repository")

    # Bound score between 1.0 and 10.0
    final_score = round(min(10.0, max(1.0, total_score)), 1)
    percentage = round((final_score / 10.0) * 100.0, 1)

    # Construct Grounded Strengths
    strengths: List[str] = []
    for ind in found_indicators:
        strengths.append(f"Demonstrated: {ind}")
    if ev.dockerfile_present:
        strengths.append("Production-ready containerization configured via Dockerfile")
    if ev.readme_present and ev.requirements_present:
        strengths.append("Clear project structure with dependency manifest and documentation")

    # Construct Grounded Weaknesses
    weaknesses: List[str] = []
    for ind in missing_indicators:
        weaknesses.append(f"Needs Improvement: {ind}")

    # Construct Grounded Evidence citations
    evidence_citations: List[str] = [
        f"Inspected {ev.file_count} repository files across {len(ev.languages)} languages ({', '.join(ev.languages)}).",
        f"Manifests detected: README={'Yes' if ev.readme_present else 'No'}, Requirements={'Yes' if ev.requirements_present else 'No'}, Dockerfile={'Yes' if ev.dockerfile_present else 'No'}.",
    ]
    if ev.relevant_files:
        evidence_citations.append(f"Relevant files reviewed: {', '.join(ev.relevant_files[:5])}.")

    # Construct Targeted Recommendations
    recommendations: List[str] = []
    if not ev.tests_present or any("test" in w.lower() for w in weaknesses):
        recommendations.append(f"Implement automated unit tests for {target_skill} pipelines using pytest or chispa.")
    if any("partition" in w.lower() for w in weaknesses):
        recommendations.append("Apply an explicit partitioning strategy (.repartition or .partitionBy) for distributed scaling.")
    if any("exception" in w.lower() or "error" in w.lower() for w in weaknesses):
        recommendations.append("Add robust try/except exception handling and logging around external I/O operations.")
    if not recommendations:
        recommendations.append(f"Advance to complex multi-stage {target_skill} architecture and performance tuning.")

    confidence = "High" if ev.file_count >= 3 else "Medium"

    return ProjectReview(
        target_skill=target_skill,
        repository_url=ev.repository_url,
        score=final_score,
        percentage=percentage,
        strengths=strengths,
        weaknesses=weaknesses,
        evidence=evidence_citations,
        recommendations=recommendations,
        confidence=confidence,
        created_at=datetime.now().isoformat(),
    )


def adapt_learning_from_project_review(
    project_review: ProjectReview,
    learning_plan: LearningPlan,
) -> LearningPlan:
    """
    Adapt an existing LearningPlan roadmap based on practical project review evidence.

    Rule: If the learner scored >= 7.0 (70%), they understand core fundamentals!
    Do NOT make them repeat basic tutorials.
    Instead, inject targeted exercises directly targeting the observed project weaknesses
    (such as testing, error handling, or performance optimization).

    Args:
        project_review: Evaluated ProjectReview model.
        learning_plan: Existing LearningPlan to adapt.

    Returns:
        LearningPlan: Updated learning roadmap enriched with targeted weakness drills.
    """
    skill = project_review.target_skill.strip()
    new_weeks: List[LearningWeek] = []
    modified = False

    for week in learning_plan.weeks:
        w_copy = week.model_copy(deep=True)
        # Check if this week covers the target skill
        if any(skill.lower() in t.lower() for t in w_copy.topics) and not modified:
            modified = True

            # If project demonstrated strong core competencies (>= 7.0), enrich with advanced targeted drills
            if project_review.score >= 7.0:
                header_topic = f"{skill} (Project Evidence: Competency Verified at {project_review.score}/10)"
                if header_topic not in w_copy.topics:
                    w_copy.topics.append(header_topic)

                # Add specific drills based on weaknesses
                for weakness in project_review.weaknesses:
                    w_lower = weakness.lower()
                    if "test" in w_lower:
                        drill = f"Targeted Practice: {skill} Automated Unit Testing & Validation Drill"
                        if drill not in w_copy.practice_tasks:
                            w_copy.practice_tasks.append(drill)
                    elif "partition" in w_lower or "optim" in w_lower:
                        drill = f"Targeted Practice: {skill} Distributed Partitioning & Caching Lab"
                        if drill not in w_copy.practice_tasks:
                            w_copy.practice_tasks.append(drill)
                    elif "exception" in w_lower or "error" in w_lower:
                        drill = f"Targeted Practice: {skill} Production Error Handling & Fault Tolerance"
                        if drill not in w_copy.practice_tasks:
                            w_copy.practice_tasks.append(drill)

                # Update objectives to reflect project feedback
                w_copy.objectives.append(
                    f"Address project review feedback for {skill}: implement automated tests and optimizations"
                )
            else:
                # Lower score (< 7.0): add reinforcement exercises
                reinforce_topic = f"{skill} (Foundational Project Reinforcement)"
                if reinforce_topic not in w_copy.topics:
                    w_copy.topics.append(reinforce_topic)
                w_copy.practice_tasks.append(f"Targeted Practice: Core {skill} syntax and transformation lab")

        new_weeks.append(w_copy)

    # If the skill was not in any existing week, append reinforcement to the current active week
    if not modified and new_weeks:
        first_week = new_weeks[0]
        first_week.topics.append(f"{skill} (Project Review Follow-up)")
        for rec in project_review.recommendations[:2]:
            first_week.practice_tasks.append(f"Targeted Drill: {rec}")

    return LearningPlan(
        target_role=learning_plan.target_role,
        duration_weeks=learning_plan.duration_weeks,
        total_hours=learning_plan.total_hours,
        weeks=new_weeks,
    )


def update_skill_validation_with_project(
    skill_validations: Optional[List[Union[SkillValidation, Dict[str, Any]]]],
    target_skill: str,
    project_review: ProjectReview,
) -> List[SkillValidation]:
    """
    Update or append a SkillValidation item with practical project review evidence.

    Preserves clear architectural distinctions:
    - claimed: whether user claimed the skill in profile
    - validated: whether quiz-validated
    - score: quiz score (NOT overwritten by project score)
    - project_validated: True if project_review.score >= 7.0
    - project_score: project_review.score (0-10)
    - validation_status: property computed from the above ('Fully Validated', 'Project Validated', etc.)

    Args:
        skill_validations: Existing collection of SkillValidation models or dicts.
        target_skill: Target skill evaluated.
        project_review: Evaluated ProjectReview model.

    Returns:
        List[SkillValidation]: Updated list of SkillValidation models.
    """
    canonical_target = canonicalize_skill(target_skill)
    target_key = canonical_target.lower()

    validations_map: Dict[str, SkillValidation] = {}
    if skill_validations:
        for item in skill_validations:
            val = item if isinstance(item, SkillValidation) else SkillValidation(**item)
            c_name = canonicalize_skill(val.skill)
            validations_map[c_name.lower()] = val.model_copy()

    is_proj_val = bool(project_review.score >= 7.0)

    if target_key in validations_map:
        existing = validations_map[target_key]
        existing.project_validated = is_proj_val
        existing.project_score = project_review.score
    else:
        validations_map[target_key] = SkillValidation(
            skill=canonical_target,
            claimed=False,
            validated=False,
            score=None,
            last_attempt=None,
            project_validated=is_proj_val,
            project_score=project_review.score,
        )

    return list(validations_map.values())
