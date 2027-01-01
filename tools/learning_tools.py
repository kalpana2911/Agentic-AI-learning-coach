"""Personalized learning plan generation tools using OpenRouter and deterministic sequencing."""
import os
from typing import List, Dict, Any, Optional, Union

from models.schemas import (
    UserProfile,
    SkillGap,
    LearningWeek,
    LearningPlan,
    AdaptiveLearningDecision,
    ProgressRecord,
    ProgressSummary,
    SkillValidation,
    ReadinessResult,
)
from utils.helpers import get_resource_for_skill


def generate_learning_plan(
    user_profile: UserProfile,
    role_requirements: Dict[str, Any],
    skill_gaps: List[SkillGap],
    use_llm: bool = True,
) -> LearningPlan:
    """
    Generate a customized, week-by-week LearningPlan adhering to deterministic
    learning order, skill dependencies, study time limits, and target duration.

    Args:
        user_profile: Candidate profile containing study hours, duration, skills, etc.
        role_requirements: Curated benchmark requirements containing learning_order and skill_dependencies.
        skill_gaps: Analyzed list of claimed and missing skill gaps.
        use_llm: If True, uses OpenRouter LLM with structured output; otherwise uses deterministic builder.

    Returns:
        LearningPlan: Fully validated Pydantic learning roadmap.

    Raises:
        ValueError: If user_profile, role_requirements, or skill_gaps are missing/invalid.
    """
    if not user_profile:
        raise ValueError("Missing user_profile for learning plan generation.")
    if not role_requirements:
        raise ValueError("Missing role_requirements for learning plan generation.")
    if not skill_gaps:
        raise ValueError("Missing skill_gaps for learning plan generation.")

    target_role = user_profile.target_role
    duration_weeks = user_profile.target_duration_weeks
    weekly_hours = round(user_profile.study_hours_per_day * 7.0, 1)
    total_hours = round(weekly_hours * duration_weeks, 1)

    learning_order = role_requirements.get("learning_order", [])
    dependencies = role_requirements.get("skill_dependencies", {})
    
    claimed_skills = [g.skill for g in skill_gaps if g.current_level == "claimed"]
    missing_skills = [g.skill for g in skill_gaps if g.gap == "missing"]

    # Check if OpenRouter is available and requested
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    is_key_configured = bool(api_key and api_key != "your_openrouter_api_key")

    if use_llm and is_key_configured:
        try:
            from utils.llm import get_llm
            llm = get_llm(temperature=0.2)
            structured_llm = llm.with_structured_output(LearningPlan)

            prompt = (
                f"You are an expert AI Curriculum Architect and Career Coach.\n"
                f"Generate a personalized, structured LearningPlan for {user_profile.name} targeting '{target_role}'.\n\n"
                f"STRICT CONSTRAINTS & REQUIREMENTS:\n"
                f"1. Target Role: {target_role}\n"
                f"2. Duration in Weeks: Exactly {duration_weeks} weeks. You MUST generate exactly {duration_weeks} weekly modules (week 1 to {duration_weeks}).\n"
                f"3. Study Time Budget: Exactly {weekly_hours} hours per week (Total: {total_hours} hours). Set estimated_hours for each week to {weekly_hours}.\n"
                f"4. Candidate Experience: {user_profile.experience}\n"
                f"5. Candidate Claimed Skills: {', '.join(claimed_skills) if claimed_skills else 'None'}. (Do not waste excessive time on basic introductory syntax; emphasize practical application).\n"
                f"6. Missing Gaps To Master: {', '.join(missing_skills) if missing_skills else 'None'}.\n"
                f"7. Mandatory Learning Order: {', '.join(learning_order)}.\n"
                f"8. Prerequisites & Dependencies: {dependencies}.\n\n"
                f"INSTRUCTIONS FOR EACH WEEK:\n"
                f"- 'week': Integer from 1 to {duration_weeks}\n"
                f"- 'topics': Specific technology topics matching the learning order and missing skills\n"
                f"- 'objectives': Concrete, practical learning milestones for that week\n"
                f"- 'estimated_hours': {weekly_hours}\n"
                f"- 'practice_tasks': Hands-on coding exercises, pipeline builds, or portfolio mini-projects\n\n"
                f"Do not invent external job requirements or skip prerequisite order."
            )

            response = structured_llm.invoke(prompt)
            if isinstance(response, LearningPlan):
                return _normalize_and_validate_plan(response, target_role, duration_weeks, weekly_hours, total_hours)
            elif isinstance(response, dict):
                plan = LearningPlan(**response)
                return _normalize_and_validate_plan(plan, target_role, duration_weeks, weekly_hours, total_hours)
        except Exception as e:
            # Fall back to deterministic builder if LLM fails
            import logging
            logging.warning(f"LLM learning plan generation fallback triggered: {e}")

    # Deterministic fallback builder
    return _build_deterministic_learning_plan(
        user_profile=user_profile,
        role_requirements=role_requirements,
        skill_gaps=skill_gaps,
        duration_weeks=duration_weeks,
        weekly_hours=weekly_hours,
        total_hours=total_hours,
    )


def _normalize_and_validate_plan(
    plan: LearningPlan,
    target_role: str,
    duration_weeks: int,
    weekly_hours: float,
    total_hours: float,
) -> LearningPlan:
    """Ensure LLM-generated plan strictly adheres to duration and hour bounds."""
    adjusted_weeks: List[LearningWeek] = []
    for i in range(duration_weeks):
        week_num = i + 1
        if i < len(plan.weeks):
            orig = plan.weeks[i]
            adjusted_weeks.append(
                LearningWeek(
                    week=week_num,
                    topics=orig.topics if orig.topics else [f"Week {week_num} Core Topics"],
                    objectives=orig.objectives if orig.objectives else [f"Master Week {week_num} competencies"],
                    estimated_hours=weekly_hours if weekly_hours > 0 else (orig.estimated_hours or 10.0),
                    practice_tasks=orig.practice_tasks if orig.practice_tasks else [f"Hands-on exercise for week {week_num}"],
                )
            )
        else:
            # Append project / integration week if LLM returned fewer weeks
            adjusted_weeks.append(
                LearningWeek(
                    week=week_num,
                    topics=[f"{target_role} Integration & Capstone Practice"],
                    objectives=[f"Consolidate and review previous milestones"],
                    estimated_hours=weekly_hours,
                    practice_tasks=[f"Build comprehensive end-to-end portfolio project"],
                )
            )

    return LearningPlan(
        target_role=target_role,
        duration_weeks=duration_weeks,
        total_hours=total_hours,
        weeks=adjusted_weeks,
    )


def _build_deterministic_learning_plan(
    user_profile: UserProfile,
    role_requirements: Dict[str, Any],
    skill_gaps: List[SkillGap],
    duration_weeks: int,
    weekly_hours: float,
    total_hours: float,
) -> LearningPlan:
    """Build deterministic, sequence-respecting LearningPlan matching exact duration and hours."""
    learning_order = role_requirements.get("learning_order", [])
    claimed_skills = {g.skill.lower() for g in skill_gaps if g.current_level == "claimed"}
    
    # Prioritize missing skills in learning_order, then claimed skills for advanced review
    missing_in_order = [s for s in learning_order if s.lower() not in claimed_skills]
    claimed_in_order = [s for s in learning_order if s.lower() in claimed_skills]
    
    # Collect any missing skills from skill_gaps not explicitly in learning_order
    extra_missing = [g.skill for g in skill_gaps if g.gap == "missing" and g.skill not in missing_in_order]

    # Combine: focus primarily on missing skills, keeping claimed skills for advanced review / capstone
    study_skills_sequence: List[str] = list(missing_in_order) + extra_missing
    if not study_skills_sequence:
        study_skills_sequence = learning_order if learning_order else [user_profile.target_role]
    elif len(study_skills_sequence) < duration_weeks:
        for s in claimed_in_order:
            if s not in study_skills_sequence:
                study_skills_sequence.append(s)
            if len(study_skills_sequence) >= duration_weeks:
                break

    weeks: List[LearningWeek] = []
    num_skills = len(study_skills_sequence)

    for i in range(duration_weeks):
        week_num = i + 1
        skill_idx = min(i * num_skills // duration_weeks, num_skills - 1)
        skill_name = study_skills_sequence[skill_idx]
        is_claimed = skill_name.lower() in claimed_skills

        # Fetch curated resource details
        res = get_resource_for_skill(skill_name)
        base_topics = res.get("topics", [f"{skill_name} Foundations", f"{skill_name} Advanced Techniques"]) if res else [f"{skill_name} Core Concepts"]

        if is_claimed:
            topics = [f"{skill_name} (Advanced Application & Review)", f"{skill_name} Production Best Practices"]
            objectives = [
                f"Verify and strengthen practical mastery in {skill_name}",
                f"Implement production-grade code adhering to industry patterns",
            ]
            practice_tasks = [
                f"Refactor and benchmark existing {skill_name} scripts",
                f"Complete diagnostic practice exercises for {skill_name}",
            ]
        else:
            subtopics = [t for t in base_topics if t.lower() != skill_name.lower()]
            topics = [f"{skill_name}: Core Concepts"] + subtopics[:2] if subtopics else [f"{skill_name} Foundations", f"{skill_name} Practical Applications"]
            objectives = base_topics[:3] if base_topics else [
                f"Master key theoretical foundations of {skill_name}",
                f"Build hands-on pipelines / components using {skill_name}",
                f"Integrate {skill_name} with dependent technologies",
            ]
            practice_tasks = [
                f"Complete hands-on implementation lab for {skill_name}",
                f"Build a mini-project applying {skill_name}",
            ]

        weeks.append(
            LearningWeek(
                week=week_num,
                topics=topics,
                objectives=objectives,
                estimated_hours=weekly_hours,
                practice_tasks=practice_tasks,
            )
        )

    return LearningPlan(
        target_role=user_profile.target_role,
        duration_weeks=duration_weeks,
        total_hours=total_hours,
        weeks=weeks,
    )


def generate_roadmap_structure(
    profile: UserProfile,
    gap_analysis: Any = None,
) -> LearningPlan:
    """Backward compatibility helper mapping to generate_learning_plan."""
    from tools.skill_tools import get_role_requirements
    try:
        role_req = get_role_requirements(profile.target_role)
    except Exception:
        role_req = {"learning_order": profile.current_skills, "skill_dependencies": {}}
    
    gaps = [
        SkillGap(skill=s, category="Core", importance="Must-Have", current_level="claimed", gap="none")
        for s in profile.current_skills
    ]
    return generate_learning_plan(profile, role_req, gaps, use_llm=False)


def adapt_roadmap(
    plan: LearningPlan,
    failed_skills: List[str],
    weak_topics: List[str],
) -> LearningPlan:
    """Dynamically adapt the learning plan based on assessment feedback."""
    new_weeks = []
    for w in plan.weeks:
        new_w = w.model_copy()
        for s in failed_skills:
            if any(s.lower() in t.lower() for t in new_w.topics):
                new_w.topics = [f"{s} (Reinforcement & Targeted Review)"]
                new_w.objectives = [
                    f"Reinforce core concepts: {', '.join(weak_topics[:2]) if weak_topics else 'fundamentals'}",
                    "Complete extra practice drills and re-take skill assessment",
                ]
        new_weeks.append(new_w)

    return LearningPlan(
        target_role=plan.target_role,
        duration_weeks=plan.duration_weeks,
        total_hours=plan.total_hours,
        weeks=new_weeks,
    )


def adapt_learning(
    topic: str,
    score: float,
    percentage: float,
    attempt_number: int = 1,
    current_learning_plan: Optional[LearningPlan] = None,
    skill_gaps: Optional[List[SkillGap]] = None,
    role_requirements: Optional[Dict[str, Any]] = None,
    progress_history: Optional[List[Any]] = None,
) -> AdaptiveLearningDecision:
    """
    Agentic deterministic policy to decide the learner's next study action based on
    assessment performance, prerequisite dependencies, and reassessment limits.

    Score Policies:
    - 0–3: action = "revision", exercises_to_add = 2, should_advance = False, difficulty = "Easy"
    - 4–6: action = "practice", exercises_to_add = 2, should_advance = False, difficulty = "Medium"
    - 7–8: action = "progress", exercises_to_add = 1, should_advance = True, difficulty = "Medium"
    - 9–10: action = "advanced", exercises_to_add = 0, should_advance = True, difficulty = "Hard"

    Reassessment Limit:
    - attempt_number >= 2: reassessment_allowed = False

    Dependency Protection:
    - Prerequisite weakness prevents advancement and prioritizes prerequisite revision.
    """
    if not topic or not str(topic).strip():
        raise ValueError("Topic cannot be empty for adaptive learning.")

    cleaned_topic = topic.strip()
    clamped_score = max(0.0, min(10.0, float(score)))
    clamped_pct = max(0.0, min(100.0, float(percentage)))
    attempt = max(1, int(attempt_number))

    # 1. Base deterministic score policy
    if clamped_score <= 3.0:
        action = "revision"
        exercises_to_add = 2
        should_advance = False
        difficulty = "Easy"
        reason = (
            f"Learner scored {clamped_score:.1f}/10 ({clamped_pct:.0f}%). "
            f"Fundamental concepts in '{cleaned_topic}' require structured revision and reinforcement."
        )
    elif clamped_score <= 6.0:
        action = "practice"
        exercises_to_add = 2
        should_advance = False
        difficulty = "Medium"
        reason = (
            f"Learner scored {clamped_score:.1f}/10 ({clamped_pct:.0f}%). "
            f"Conceptual grasp of '{cleaned_topic}' is developing; additional focused practice exercises needed before advancement."
        )
    elif clamped_score <= 8.0:
        action = "progress"
        exercises_to_add = 1
        should_advance = True
        difficulty = "Medium"
        reason = (
            f"Learner scored {clamped_score:.1f}/10 ({clamped_pct:.0f}%). "
            f"Good mastery demonstrated in '{cleaned_topic}'; ready to progress to subsequent topics."
        )
    else:
        action = "advanced"
        exercises_to_add = 0
        should_advance = True
        difficulty = "Hard"
        reason = (
            f"Learner scored {clamped_score:.1f}/10 ({clamped_pct:.0f}%). "
            f"Exceptional mastery demonstrated in '{cleaned_topic}'; advancing to higher-order challenges and next modules."
        )

    # 2. Reassessment Limit Policy (Max 2 attempts)
    reassessment_allowed = attempt < 2
    if not reassessment_allowed:
        reason += (
            f" Note: Maximum reassessment limit reached for '{cleaned_topic}' ({attempt} attempts). "
            f"Focus on continuous guided review without automatic re-testing."
        )

    # 3. Dependency & Prerequisite Checks
    recommended_topics: List[str] = []
    
    # Extract dependencies map and learning order
    deps_map: Dict[str, List[str]] = {}
    learning_order: List[str] = []
    if role_requirements:
        deps_map = role_requirements.get("skill_dependencies", {})
        learning_order = role_requirements.get("learning_order", [])

    # Find prerequisites for the current topic
    prerequisites: List[str] = []
    for k, v in deps_map.items():
        if k.lower() == cleaned_topic.lower():
            prerequisites = v
            break

    # Check if any prerequisite is weak in progress_history or skill_gaps
    weak_prereqs: List[str] = []
    if prerequisites:
        if progress_history:
            for prereq in prerequisites:
                prereq_scores = [
                    p.score if hasattr(p, "score") else p.get("score", 0.0)
                    for p in progress_history
                    if (p.skill.lower() if hasattr(p, "skill") else str(p.get("skill", "")).lower()) == prereq.lower()
                ]
                if prereq_scores:
                    latest_prereq_score = prereq_scores[-1]
                    if latest_prereq_score < 7.0:
                        weak_prereqs.append(prereq)
                elif skill_gaps:
                    for g in skill_gaps:
                        if g.skill.lower() == prereq.lower() and g.gap == "missing":
                            weak_prereqs.append(prereq)
                            break
        elif skill_gaps:
            for prereq in prerequisites:
                for g in skill_gaps:
                    if g.skill.lower() == prereq.lower() and g.gap == "missing":
                        weak_prereqs.append(prereq)
                        break

    # If prerequisites are weak, override advancement
    if weak_prereqs:
        should_advance = False
        action = "revision" if clamped_score <= 3.0 else "practice"
        difficulty = "Easy" if action == "revision" else "Medium"
        reason = (
            f"Prerequisite dependency alert: Foundational skill(s) {weak_prereqs} must be mastered "
            f"before advancing in '{cleaned_topic}'. Prioritizing prerequisite reinforcement."
        )
        recommended_topics = weak_prereqs + [cleaned_topic]
    else:
        # If advancing, determine next topic in learning order
        if should_advance:
            next_topic = None
            if learning_order:
                curr_idx = -1
                for idx, item in enumerate(learning_order):
                    if item.lower() == cleaned_topic.lower():
                        curr_idx = idx
                        break
                if curr_idx >= 0 and curr_idx + 1 < len(learning_order):
                    next_topic = learning_order[curr_idx + 1]

            if next_topic:
                recommended_topics = [next_topic]
            else:
                recommended_topics = [cleaned_topic]
        else:
            recommended_topics = [cleaned_topic]

    return AdaptiveLearningDecision(
        topic=cleaned_topic,
        score=clamped_score,
        percentage=clamped_pct,
        attempt_number=attempt,
        action=action,
        reason=reason,
        recommended_topics=recommended_topics,
        exercises_to_add=exercises_to_add,
        should_advance=should_advance,
        difficulty=difficulty,
        reassessment_allowed=reassessment_allowed,
    )


def modify_learning_plan(
    learning_plan: LearningPlan,
    decision: AdaptiveLearningDecision,
) -> LearningPlan:
    """
    Incrementally modify an existing LearningPlan based on an AdaptiveLearningDecision.

    - For weak topics ("revision", "practice"): Adds extra practice tasks and revision focus.
    - For strong topics ("advanced"): Adds advanced production-grade challenges.
    - For progressive topics ("progress"): Reinforces subsequent milestones.

    Args:
        learning_plan: Existing LearningPlan to adapt.
        decision: AdaptiveLearningDecision determining the action.

    Returns:
        LearningPlan: Modified learning roadmap.
    """
    if isinstance(learning_plan, dict):
        try:
            learning_plan = LearningPlan(**learning_plan)
        except Exception as e:
            raise ValueError(f"Provided learning_plan dict could not be parsed: {str(e)}")
    elif hasattr(learning_plan, "model_dump") and not isinstance(learning_plan, LearningPlan):
        try:
            learning_plan = LearningPlan(**learning_plan.model_dump())
        except Exception:
            pass
    elif type(learning_plan).__name__ == "LearningPlan" and not isinstance(learning_plan, LearningPlan):
        try:
            learning_plan = LearningPlan(**dict(learning_plan))
        except Exception:
            pass

    if not isinstance(learning_plan, LearningPlan):
        raise ValueError("Provided learning_plan must be an instance of LearningPlan.")

    new_weeks: List[LearningWeek] = []
    topic_modified = False

    for w in learning_plan.weeks:
        w_copy = w.model_copy(deep=True)
        topic_in_week = any(decision.topic.lower() in t.lower() for t in w_copy.topics)

        if topic_in_week and not topic_modified:
            topic_modified = True
            if decision.action in ["revision", "practice"]:
                rev_topic = f"{decision.topic} (Reinforcement & Targeted Review)"
                if rev_topic not in w_copy.topics:
                    w_copy.topics.append(rev_topic)

                added_count = 0
                try:
                    from mcp_layer.registry import get_mcp_service
                    mcp_svc = get_mcp_service()
                    if mcp_svc.is_enabled():
                        diff = "Easy" if decision.action == "revision" else "Medium"
                        mcp_exs = mcp_svc.get_exercises(
                            skill=decision.topic,
                            difficulty=diff,
                            max_results=max(1, decision.exercises_to_add),
                        )
                        for ex in mcp_exs:
                            task_name = f"Targeted Practice: {ex.get('title', decision.topic)}"
                            if task_name not in w_copy.practice_tasks:
                                w_copy.practice_tasks.append(task_name)
                                added_count += 1
                                if added_count >= decision.exercises_to_add:
                                    break
                except Exception:
                    pass

                # If MCP was disabled, failed, or returned fewer items than needed, supplement with drills
                while added_count < decision.exercises_to_add:
                    added_count += 1
                    drill_name = f"Targeted Practice: {decision.topic} hands-on drill #{added_count}"
                    if drill_name not in w_copy.practice_tasks:
                        w_copy.practice_tasks.append(drill_name)

                w_copy.objectives.append(f"Strengthen and solidify foundational mastery in {decision.topic}")

            elif decision.action == "advanced":
                adv_task = f"Advanced Challenge: {decision.topic} production optimization & architecture project"
                if adv_task not in w_copy.practice_tasks:
                    w_copy.practice_tasks.append(adv_task)
                w_copy.objectives.append(f"Master advanced edge cases and production patterns for {decision.topic}")

        new_weeks.append(w_copy)

    # If the topic wasn't found in existing weeks, add reinforcement to week 1 or earliest week
    if not topic_modified and new_weeks and decision.action in ["revision", "practice"]:
        w0 = new_weeks[0]
        added_from_mcp = False
        try:
            from mcp_layer.registry import get_mcp_service
            mcp_svc = get_mcp_service()
            if mcp_svc.is_enabled():
                diff = "Easy" if decision.action == "revision" else "Medium"
                mcp_exs = mcp_svc.get_exercises(
                    skill=decision.topic,
                    difficulty=diff,
                    max_results=max(1, decision.exercises_to_add),
                )
                for ex in mcp_exs:
                    task_name = f"Targeted Practice: {ex.get('title', decision.topic)}"
                    if task_name not in w0.practice_tasks:
                        w0.practice_tasks.append(task_name)
                        added_from_mcp = True
        except Exception:
            pass

        if not added_from_mcp:
            for idx in range(decision.exercises_to_add):
                w0.practice_tasks.append(f"Targeted Practice: {decision.topic} extra practice #{idx + 1}")

    return LearningPlan(
        target_role=learning_plan.target_role,
        duration_weeks=learning_plan.duration_weeks,
        total_hours=learning_plan.total_hours,
        weeks=new_weeks,
    )


# ============================================================================
# Progress Tracking & Readiness Foundation
# ============================================================================

SKILL_ALIASES: Dict[str, str] = {
    "python": "Python",
    "python3": "Python",
    "py": "Python",
    "sql": "SQL",
    "structured query language": "SQL",
    "postgresql": "SQL",
    "postgres": "SQL",
    "mysql": "SQL",
    "sqlite": "SQL",
    "pl/sql": "SQL",
    "tsql": "SQL",
    "t-sql": "SQL",
    "git": "Git",
    "github": "Git",
    "gitlab": "Git",
    "etl": "ETL",
    "elt": "ETL",
    "dbt": "ETL",
    "data pipelines": "ETL",
    "data pipeline": "ETL",
    "apache spark": "Apache Spark",
    "spark": "Apache Spark",
    "pyspark": "Apache Spark",
    "data modeling": "Data Modeling",
    "dimensional modeling": "Data Modeling",
    "star schema": "Data Modeling",
    "snowflake schema": "Data Modeling",
    "data warehousing": "Data Warehousing",
    "data warehouse": "Data Warehousing",
    "dw": "Data Warehousing",
    "snowflake": "Data Warehousing",
    "bigquery": "Data Warehousing",
    "redshift": "Data Warehousing",
    "apache airflow": "Apache Airflow",
    "airflow": "Apache Airflow",
    "prefect": "Apache Airflow",
    "docker": "Docker",
    "docker compose": "Docker",
    "containers": "Docker",
    "cloud fundamentals": "Cloud Fundamentals",
    "aws": "Cloud Fundamentals",
    "amazon web services": "Cloud Fundamentals",
    "gcp": "Cloud Fundamentals",
    "google cloud": "Cloud Fundamentals",
    "azure": "Cloud Fundamentals",
    "microsoft azure": "Cloud Fundamentals",
    "excel": "Excel",
    "ms excel": "Excel",
    "advanced excel": "Excel",
    "data visualization": "Data Visualization",
    "visualization": "Data Visualization",
    "matplotlib": "Data Visualization",
    "seaborn": "Data Visualization",
    "plotly": "Data Visualization",
    "exploratory data analysis": "Exploratory Data Analysis",
    "eda": "Exploratory Data Analysis",
    "pandas": "Exploratory Data Analysis",
    "numpy": "Exploratory Data Analysis",
    "statistics": "Statistics",
    "statistical modeling": "Statistics",
    "power bi / tableau": "Power BI / Tableau",
    "power bi": "Power BI / Tableau",
    "powerbi": "Power BI / Tableau",
    "tableau": "Power BI / Tableau",
    "looker": "Power BI / Tableau",
    "business metrics": "Business Metrics",
    "kpi": "Business Metrics",
    "kpis": "Business Metrics",
    "a/b testing": "A/B Testing",
    "ab testing": "A/B Testing",
    "linear algebra & statistics": "Linear Algebra & Statistics",
    "linear algebra": "Linear Algebra & Statistics",
    "machine learning algorithms": "Machine Learning Algorithms",
    "ml": "Machine Learning Algorithms",
    "machine learning": "Machine Learning Algorithms",
    "scikit-learn": "Machine Learning Algorithms",
    "sklearn": "Machine Learning Algorithms",
    "xgboost": "Machine Learning Algorithms",
    "random forest": "Machine Learning Algorithms",
    "deep learning": "Deep Learning",
    "pytorch": "Deep Learning",
    "tensorflow": "Deep Learning",
    "keras": "Deep Learning",
    "neural networks": "Deep Learning",
    "fastapi": "FastAPI",
    "flask": "REST APIs",
    "django": "REST APIs",
    "model deployment": "Model Deployment",
    "mlops": "MLOps",
    "mlflow": "MLOps",
    "kubeflow": "MLOps",
    "cloud ai platforms": "Cloud AI Platforms",
    "sagemaker": "Cloud AI Platforms",
    "vertex ai": "Cloud AI Platforms",
    "data structures & algorithms": "Data Structures & Algorithms",
    "data structures": "Data Structures & Algorithms",
    "dsa": "Data Structures & Algorithms",
    "database design": "Database Design",
    "nosql": "Database Design",
    "mongodb": "Database Design",
    "cassandra": "Database Design",
    "schema design": "Database Design",
    "rest apis": "REST APIs",
    "rest api": "REST APIs",
    "restful": "REST APIs",
    "restful apis": "REST APIs",
    "authentication & security": "Authentication & Security",
    "oauth": "Authentication & Security",
    "jwt": "Authentication & Security",
    "redis / caching": "Redis / Caching",
    "redis": "Redis / Caching",
    "caching": "Redis / Caching",
    "memcached": "Redis / Caching",
    "ci/cd": "CI/CD",
    "jenkins": "CI/CD",
    "github actions": "CI/CD",
    "prompt engineering": "Prompt Engineering",
    "prompts": "Prompt Engineering",
    "large language models": "Large Language Models",
    "llms": "Large Language Models",
    "llm": "Large Language Models",
    "openai": "Large Language Models",
    "gpt": "Large Language Models",
    "rag systems": "RAG Systems",
    "rag": "RAG Systems",
    "retrieval augmented generation": "RAG Systems",
    "vector databases": "Vector Databases",
    "vector database": "Vector Databases",
    "chromadb": "Vector Databases",
    "pinecone": "Vector Databases",
    "faiss": "Vector Databases",
    "weaviate": "Vector Databases",
    "qdrant": "Vector Databases",
    "langchain / langgraph": "LangChain / LangGraph",
    "langchain": "LangChain / LangGraph",
    "langgraph": "LangChain / LangGraph",
    "llamaindex": "LangChain / LangGraph",
    "evaluation & benchmarking": "Evaluation & Benchmarking",
    "ragas": "Evaluation & Benchmarking",
    "api integration": "API Integration",
}


def canonicalize_skill(skill_name: str) -> str:
    """Resolve skill string to canonical casing and nomenclature."""
    cleaned = str(skill_name).strip()
    return SKILL_ALIASES.get(cleaned.lower(), cleaned)


def record_progress(
    progress: Any = None,
    topic: Optional[str] = None,
    score: Optional[float] = None,
    attempt_number: Optional[int] = None,
    **kwargs: Any,
) -> ProgressRecord:
    """
    Deterministically creates or updates a ProgressRecord for a topic based on assessment score.

    Rules:
    - score < 4.0: status = 'needs_revision', completed = False
    - 4.0 <= score < 7.0: status = 'in_progress', completed = False
    - score >= 7.0: status = 'passed', completed = True

    Args:
        progress: Existing progress records list, or topic string if called positionally.
        topic: Skill or topic name assessed.
        score: Numeric score achieved (0.0 to 10.0).
        attempt_number: Assessment attempt number (>= 1).

    Returns:
        ProgressRecord: Validated deterministic progress tracking record.
    """
    target_topic = topic
    target_score = score
    target_attempt = attempt_number
    history_list = progress if isinstance(progress, list) else []

    # Support multiple argument calling conventions
    if isinstance(progress, str) and (topic is None or isinstance(topic, (int, float))):
        target_topic = progress
        target_score = float(topic) if topic is not None else 0.0
        target_attempt = int(score) if score is not None else 1
    elif isinstance(progress, (int, float)) and isinstance(topic, str):
        target_score = float(progress)
        target_topic = topic
        target_attempt = int(score) if score is not None else 1

    if target_topic is None:
        target_topic = kwargs.get("topic") or kwargs.get("skill") or "General"
    if target_score is None:
        target_score = kwargs.get("score", 0.0)

    target_topic = str(target_topic).strip()
    clamped_score = max(0.0, min(10.0, float(target_score)))

    # Determine attempt number if not explicitly specified
    if target_attempt is None or target_attempt < 1:
        if history_list:
            matching = [
                p for p in history_list
                if (p.skill.lower() if hasattr(p, "skill") else str(p.get("skill", "")).lower()) == target_topic.lower()
            ]
            target_attempt = len(matching) + 1
        else:
            target_attempt = 1
    else:
        target_attempt = int(target_attempt)

    # Deterministic status and completion logic
    if clamped_score < 4.0:
        status = "needs_revision"
        completed = False
    elif clamped_score < 7.0:
        status = "in_progress"
        completed = False
    else:
        status = "passed"
        completed = True

    return ProgressRecord(
        skill=target_topic,
        score=clamped_score,
        status=status,
        attempt_number=target_attempt,
        completed=completed,
    )


def update_progress_history(
    existing_progress: Optional[List[Union[ProgressRecord, Dict[str, Any]]]] = None,
    new_record: Optional[Union[ProgressRecord, Dict[str, Any]]] = None,
    **kwargs: Any,
) -> List[ProgressRecord]:
    """
    Updates the list of ProgressRecords with a new record for a topic.
    - Replaces the current progress for the given topic with the new record
    - Preserves all other topics
    - Correctly updates the latest attempt
    - Avoids duplicate current records for the same topic

    Args:
        existing_progress: List of existing ProgressRecords or dicts.
        new_record: Newly created ProgressRecord for the topic.

    Returns:
        List[ProgressRecord]: Deduplicated and updated progress history list.
    """
    if new_record is None:
        if "record" in kwargs:
            new_record = kwargs["record"]
        else:
            raise ValueError("Missing new_record for updating progress history.")

    if isinstance(new_record, dict):
        rec = ProgressRecord(**new_record)
    elif isinstance(new_record, ProgressRecord):
        rec = new_record
    else:
        raise TypeError("new_record must be a ProgressRecord or dict.")

    history: List[ProgressRecord] = []
    if existing_progress:
        for item in existing_progress:
            if isinstance(item, ProgressRecord):
                history.append(item)
            elif isinstance(item, dict):
                history.append(ProgressRecord(**item))

    target_skill_canonical = canonicalize_skill(rec.skill).lower()
    updated = False
    updated_history: List[ProgressRecord] = []

    for item in history:
        item_canonical = canonicalize_skill(item.skill).lower()
        if item_canonical == target_skill_canonical:
            if not updated:
                updated_history.append(rec)
                updated = True
            # Deduplicate any redundant occurrences
        else:
            updated_history.append(item)

    if not updated:
        updated_history.append(rec)

    return updated_history


def calculate_progress_summary(
    progress_records: Optional[List[Union[ProgressRecord, Dict[str, Any]]]] = None,
) -> ProgressSummary:
    """
    Deterministically computes aggregate progress metrics across all tracked skills.

    Metrics:
    - total_skills: Total number of unique tracked skills
    - completed_skills: Count of skills with completed=True / status='passed'
    - in_progress_skills: Count of skills with status='in_progress' and completed=False
    - needs_revision_skills: Count of skills with status in ('needs_revision', 'needs_review')
    - completion_percentage: (completed_skills / total_skills) * 100.0
    - average_score: Average of latest scores across all tracked skills
    - strongest_skills: Skills with top/passing scores (descending)
    - weakest_skills: Skills with lowest scores (< 7.0 or bottom scores)

    Args:
        progress_records: Collection of ProgressRecords.

    Returns:
        ProgressSummary: Validated summary metrics model.
    """
    if not progress_records:
        return ProgressSummary(
            total_skills=0,
            completed_skills=0,
            in_progress_skills=0,
            needs_revision_skills=0,
            completion_percentage=0.0,
            average_score=0.0,
            strongest_skills=[],
            weakest_skills=[],
        )

    # Deduplicate by canonical skill name, preserving the latest record per skill
    records_map: Dict[str, ProgressRecord] = {}
    for item in progress_records:
        rec = item if isinstance(item, ProgressRecord) else ProgressRecord(**item)
        canonical = canonicalize_skill(rec.skill)
        records_map[canonical.lower()] = rec

    unique_records = list(records_map.values())
    total_skills = len(unique_records)
    if total_skills == 0:
        return ProgressSummary(
            total_skills=0,
            completed_skills=0,
            in_progress_skills=0,
            needs_revision_skills=0,
            completion_percentage=0.0,
            average_score=0.0,
            strongest_skills=[],
            weakest_skills=[],
        )

    completed_skills = sum(1 for p in unique_records if p.completed or p.status == "passed")
    in_progress_skills = sum(1 for p in unique_records if p.status == "in_progress" and not p.completed)
    needs_revision_skills = sum(1 for p in unique_records if p.status in ("needs_revision", "needs_review") and not p.completed)

    completion_pct = round((completed_skills / total_skills) * 100.0, 2)
    avg_score = round(sum(p.score for p in unique_records) / total_skills, 2)

    sorted_by_score_desc = sorted(unique_records, key=lambda x: x.score, reverse=True)
    sorted_by_score_asc = sorted(unique_records, key=lambda x: x.score)

    strongest = [p.skill for p in sorted_by_score_desc if p.score >= 7.0]
    if not strongest and sorted_by_score_desc:
        max_score = sorted_by_score_desc[0].score
        strongest = [p.skill for p in sorted_by_score_desc if p.score == max_score]

    weakest = [p.skill for p in sorted_by_score_asc if p.score < 7.0]

    return ProgressSummary(
        total_skills=total_skills,
        completed_skills=completed_skills,
        in_progress_skills=in_progress_skills,
        needs_revision_skills=needs_revision_skills,
        completion_percentage=completion_pct,
        average_score=avg_score,
        strongest_skills=strongest,
        weakest_skills=weakest,
    )


def initialize_skill_validations(
    user_profile: Optional[UserProfile] = None,
    role_requirements: Optional[Dict[str, Any]] = None,
    progress_records: Optional[List[Union[ProgressRecord, Dict[str, Any]]]] = None,
    existing_validations: Optional[List[Union[SkillValidation, Dict[str, Any]]]] = None,
) -> List[SkillValidation]:
    """
    Maintains and updates SkillValidation objects distinguishing claimed from assessment-validated skills.

    Rules:
    - Profile skills: claimed = True, validated = False (unless assessment has passed).
    - Unvalidated claimed skills do NOT count as validated.
    - Assessment score >= 7.0: validated = True, score = latest score.
    - Assessment score < 7.0: validated = False, score = latest score.

    Args:
        user_profile: User profile containing claimed current_skills.
        role_requirements: Target role benchmark requirements.
        progress_records: Assessment progress history.
        existing_validations: Previously tracked skill validations.

    Returns:
        List[SkillValidation]: Consolidated list of SkillValidation models.
    """
    validations_map: Dict[str, SkillValidation] = {}

    # 1. Load existing validations if available
    if existing_validations:
        for item in existing_validations:
            val = item if isinstance(item, SkillValidation) else SkillValidation(**item)
            canonical = canonicalize_skill(val.skill)
            validations_map[canonical.lower()] = val.model_copy()

    # 2. Add/update claimed skills from user profile
    if user_profile:
        skills = user_profile.current_skills if isinstance(user_profile, UserProfile) else user_profile.get("current_skills", [])
        for raw_s in skills:
            canonical = canonicalize_skill(raw_s)
            key = canonical.lower()
            if key in validations_map:
                validations_map[key].claimed = True
            else:
                validations_map[key] = SkillValidation(
                    skill=canonical,
                    claimed=True,
                    validated=False,
                    score=None,
                    last_attempt=None,
                )

    # 3. Add unclaimed skills from role requirements if present
    if role_requirements:
        all_role_skills = (
            role_requirements.get("core_skills", []) +
            role_requirements.get("additional_skills", [])
        )
        for raw_s in all_role_skills:
            canonical = canonicalize_skill(raw_s)
            key = canonical.lower()
            if key not in validations_map:
                validations_map[key] = SkillValidation(
                    skill=canonical,
                    claimed=False,
                    validated=False,
                    score=None,
                    last_attempt=None,
                )

    # 4. Update with progress records
    if progress_records:
        for item in progress_records:
            rec = item if isinstance(item, ProgressRecord) else ProgressRecord(**item)
            canonical = canonicalize_skill(rec.skill)
            key = canonical.lower()
            is_validated = (rec.score >= 7.0)

            if key in validations_map:
                validations_map[key].score = rec.score
                validations_map[key].last_attempt = rec.attempt_number
                validations_map[key].validated = is_validated
            else:
                validations_map[key] = SkillValidation(
                    skill=canonical,
                    claimed=False,
                    validated=is_validated,
                    score=rec.score,
                    last_attempt=rec.attempt_number,
                )

    return list(validations_map.values())


def calculate_readiness(
    target_role: str,
    role_requirements: Dict[str, Any],
    progress_records: Optional[List[Union[ProgressRecord, Dict[str, Any]]]] = None,
    skill_validations: Optional[List[Union[SkillValidation, Dict[str, Any]]]] = None,
    mock_interview_score: Optional[float] = None,
) -> ReadinessResult:
    """
    Deterministically computes candidate job role readiness based STRICTLY on validated skill performance.

    Scoring Policy per Core Skill:
    - Validated score >= 7.0: contribution = 100% (1.0), placed in validated_skills
    - Validated score 4.0 to 6.9: contribution = 50% (0.5), placed in weak_skills
    - Validated score < 4.0: contribution = 0% (0.0), placed in weak_skills
    - Claimed only (unassessed / no score): contribution = 0% (0.0), placed in missing_skills
    - Missing / Unassessed: contribution = 0% (0.0), placed in missing_skills

    Readiness Percentage:
    sum(core skill contributions) / len(core skills) * 100.0

    Recommendation Category Policy:
    - 0–39%: "Significant skill development required."
    - 40–59%: "Developing toward the target role."
    - 60–79%: "Approaching role readiness. Focus on remaining skill gaps."
    - 80–100%: "Strong readiness. Focus on advanced practice and interview preparation."

    Evidence Types Tracked:
    - Self Reported (Claimed)
    - Quiz Validated
    - Project Validated
    - Interview Validated

    Args:
        target_role: Name of target job role.
        role_requirements: Curated role requirements dictionary.
        progress_records: List of ProgressRecords.
        skill_validations: List of SkillValidations.
        mock_interview_score: Optional overall mock interview score (0-10 or 0-100).

    Returns:
        ReadinessResult: Validated deterministic role readiness model with explainable breakdown.
    """
    if not target_role or not str(target_role).strip():
        raise ValueError("target_role cannot be empty for readiness calculation.")

    role_cleaned = str(target_role).strip()
    core_skills: List[str] = role_requirements.get("core_skills", []) if role_requirements else []

    if not core_skills:
        core_skills = role_requirements.get("learning_order", []) if role_requirements else []

    if not core_skills:
        return ReadinessResult(
            target_role=role_cleaned,
            readiness_percentage=0.0,
            validated_skills=[],
            missing_skills=[],
            weak_skills=[],
            recommendation="Significant skill development required.",
            explanation=f"No core skills defined for target role '{role_cleaned}'.",
            evidence_breakdown={"total_core_skills": 0, "validated_count": 0, "weak_count": 0, "missing_count": 0, "skills": {}},
        )

    # Build a lookup map of latest validated scores by canonical skill name
    scores_map: Dict[str, float] = {}
    val_by_canonical: Dict[str, SkillValidation] = {}

    if progress_records:
        for item in progress_records:
            rec = item if isinstance(item, ProgressRecord) else ProgressRecord(**item)
            canonical = canonicalize_skill(rec.skill).lower()
            scores_map[canonical] = rec.score

    if skill_validations:
        for item in skill_validations:
            val = item if isinstance(item, SkillValidation) else SkillValidation(**item)
            canonical = canonicalize_skill(val.skill).lower()
            val_by_canonical[canonical] = val

            # Find the best validated evidence across quiz, project, and interview scores
            candidate_scores: List[float] = []
            if val.score is not None:
                candidate_scores.append(val.score)
            if val.project_score is not None:
                candidate_scores.append(val.project_score)
            if getattr(val, "interview_score", None) is not None:
                candidate_scores.append(val.interview_score)

            effective_score = max(candidate_scores) if candidate_scores else None

            if effective_score is not None:
                if canonical not in scores_map:
                    scores_map[canonical] = effective_score
                else:
                    scores_map[canonical] = max(scores_map[canonical], effective_score)

    validated_skills: List[str] = []
    weak_skills: List[str] = []
    missing_skills: List[str] = []
    total_contribution = 0.0
    skills_evidence: Dict[str, Any] = {}

    for core_skill in core_skills:
        canonical_key = canonicalize_skill(core_skill).lower()
        val_obj = val_by_canonical.get(canonical_key)

        if canonical_key in scores_map:
            score = scores_map[canonical_key]
            if score >= 7.0:
                total_contribution += 1.0
                validated_skills.append(core_skill)
                status_str = "Validated"
            elif score >= 4.0:
                total_contribution += 0.5
                weak_skills.append(core_skill)
                status_str = "Weak"
            else:
                total_contribution += 0.0
                weak_skills.append(core_skill)
                status_str = "Weak"
        else:
            score = None
            total_contribution += 0.0
            missing_skills.append(core_skill)
            status_str = "Missing"

        # Evidence classification
        self_rep = val_obj.self_reported_level if (val_obj and val_obj.self_reported_level) else ("Claimed" if (val_obj and val_obj.claimed) else "None")
        quiz_sc = val_obj.score if (val_obj and val_obj.score is not None) else (score if (score is not None and (not val_obj or val_obj.project_score is None)) else None)
        proj_sc = getattr(val_obj, "project_score", None) if val_obj else None
        proj_val = getattr(val_obj, "project_validated", False) if val_obj else False
        int_sc = getattr(val_obj, "interview_score", None) if val_obj else None
        int_val = getattr(val_obj, "interview_validated", False) if val_obj else False

        confidence = "None"
        if val_obj:
            confidence = getattr(val_obj, "confidence_level", getattr(val_obj, "confidence", "Medium"))
        elif score is not None:
            confidence = "Medium" if score >= 7.0 else "Low"

        skills_evidence[core_skill] = {
            "status": status_str,
            "effective_score": score,
            "self_reported": self_rep,
            "quiz_validated": (quiz_sc is not None and quiz_sc >= 7.0),
            "quiz_score": quiz_sc,
            "project_validated": proj_val,
            "project_score": proj_sc,
            "interview_validated": int_val,
            "interview_score": int_sc,
            "confidence": confidence,
        }

    readiness_percentage = round((total_contribution / len(core_skills)) * 100.0, 2)
    readiness_percentage = max(0.0, min(100.0, readiness_percentage))

    if readiness_percentage < 40.0:
        recommendation = "Significant skill development required."
    elif readiness_percentage < 60.0:
        recommendation = "Developing toward the target role."
    elif readiness_percentage < 80.0:
        recommendation = "Approaching role readiness. Focus on remaining skill gaps."
    else:
        recommendation = "Strong readiness. Focus on advanced practice and interview preparation."

    evidence_breakdown = {
        "total_core_skills": len(core_skills),
        "validated_count": len(validated_skills),
        "weak_count": len(weak_skills),
        "missing_count": len(missing_skills),
        "skills": skills_evidence,
        "mock_interview_score": mock_interview_score,
    }

    # Deterministic explainable breakdown
    explanation_parts = [
        f"Readiness Score: {readiness_percentage}% for {role_cleaned}.",
        f"Core Skill Coverage: {len(validated_skills)}/{len(core_skills)} validated (>= 70% threshold).",
        f"- Validated (+100% credit): {', '.join(validated_skills) if validated_skills else 'None'}",
        f"- Weak / In Progress (+50% credit for 40-69%): {', '.join(weak_skills) if weak_skills else 'None'}",
        f"- Missing / Unassessed (0% credit): {', '.join(missing_skills) if missing_skills else 'None'}",
    ]
    if mock_interview_score is not None:
        interview_status = "Passed (>=7.0)" if mock_interview_score >= 7.0 else "In Progress / Practice Needed"
        explanation_parts.append(f"Mock Interview: {mock_interview_score:.1f}/10.0 ({interview_status}).")

    explanation = "\n".join(explanation_parts)

    return ReadinessResult(
        target_role=role_cleaned,
        readiness_percentage=readiness_percentage,
        validated_skills=validated_skills,
        missing_skills=missing_skills,
        weak_skills=weak_skills,
        recommendation=recommendation,
        explanation=explanation,
        evidence_breakdown=evidence_breakdown,
    )



