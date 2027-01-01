"""Learning Resource Retrieval and Personalized Recommendation Tools."""
import json
import os
from typing import List, Dict, Any, Optional, Union, Tuple

from models.schemas import (
    LearningResource,
    RecommendedResource,
    ResourceRecommendation,
    UserProfile,
    SkillGap,
    AdaptiveLearningDecision,
    ProgressRecord,
)
from utils.helpers import get_project_root


DEFAULT_RESOURCES_PATH = os.path.join(get_project_root(), "data", "learning_resources.json")


def load_all_learning_resources(filepath: Optional[str] = None) -> List[LearningResource]:
    """
    Load and validate all curated learning resources from the JSON knowledge base.

    Args:
        filepath: Optional custom path to learning_resources.json.

    Returns:
        List[LearningResource]: Validated Pydantic models for all available resources.
    """
    path = filepath or DEFAULT_RESOURCES_PATH
    if not os.path.exists(path):
        return []

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            raw_list = data.get("resources", []) if isinstance(data, dict) else data
    except Exception:
        return []

    resources: List[LearningResource] = []
    for item in raw_list:
        try:
            # Map backward compatibility fields if necessary
            clean_item = dict(item)
            if "level" in clean_item and "learner_level" not in clean_item:
                lvl = clean_item.pop("level")
                clean_item["learner_level"] = [lvl]
            if "type" in clean_item and "resource_type" not in clean_item:
                clean_item["resource_type"] = clean_item.pop("type")
            if "estimated_hours" in clean_item and "estimated_minutes" not in clean_item:
                clean_item["estimated_minutes"] = int(clean_item.pop("estimated_hours") * 60)
            if "topics" in clean_item and "learning_objectives" not in clean_item:
                clean_item["learning_objectives"] = clean_item.pop("topics")
            if "resource_id" not in clean_item:
                clean_item["resource_id"] = f"{clean_item.get('skill', 'res').lower().replace(' ', '_')}_{len(resources) + 1}"

            resources.append(LearningResource(**clean_item))
        except Exception:
            continue

    return resources


def get_local_learning_resources(
    topic: str,
    learner_level: Optional[Union[str, List[str]]] = None,
    difficulty: Optional[str] = None,
    resource_type: Optional[str] = None,
    max_results: int = 5,
    filepath: Optional[str] = None,
) -> List[LearningResource]:
    """
    Direct deterministic retrieval from local verified JSON catalog.
    Used internally and as the fallback mechanism when MCP is disabled/unavailable.
    """
    if not topic or not str(topic).strip():
        return []

    all_resources = load_all_learning_resources(filepath)
    if not all_resources:
        return []

    target_topic = topic.strip().lower()
    
    # Canonical topic matching keywords
    aliases = {
        "pyspark": "apache spark",
        "spark": "apache spark",
        "airflow": "apache airflow",
        "dw": "data warehousing",
        "warehouse": "data warehousing",
        "dbt": "etl",
        "ml": "machine learning algorithms",
        "machine learning": "machine learning algorithms",
        "llm": "large language models",
        "llms": "large language models",
        "rag": "rag systems",
        "langchain": "langchain / langgraph",
        "langgraph": "langchain / langgraph",
    }
    canonical_target = aliases.get(target_topic, target_topic)

    # 1. Filter by topic match
    topic_matched: List[LearningResource] = []
    for res in all_resources:
        res_skill = res.skill.strip().lower()
        res_canonical = aliases.get(res_skill, res_skill)
        
        if (
            res_skill == target_topic
            or res_canonical == canonical_target
            or target_topic in res_skill
            or res_skill in target_topic
            or canonical_target in res_canonical
            or res_canonical in canonical_target
        ):
            topic_matched.append(res)

    if not topic_matched:
        # Fallback: check if topic appears in description or learning objectives
        for res in all_resources:
            desc = res.description.lower()
            objectives_str = " ".join(res.learning_objectives).lower()
            if target_topic in desc or target_topic in objectives_str:
                topic_matched.append(res)

    # 2. Filter by learner level if provided
    level_filtered = topic_matched
    if learner_level:
        target_levels = (
            [l.strip().lower() for l in learner_level]
            if isinstance(learner_level, list)
            else [str(learner_level).strip().lower()]
        )
        filtered = []
        for res in level_filtered:
            res_levels = [l.strip().lower() for l in res.learner_level]
            if any(tl in rl or rl in tl for tl in target_levels for rl in res_levels):
                filtered.append(res)
        if filtered:
            level_filtered = filtered

    # 3. Filter by difficulty if provided
    diff_filtered = level_filtered
    if difficulty:
        target_diff = difficulty.strip().lower()
        filtered = [
            res for res in diff_filtered
            if res.difficulty.strip().lower() == target_diff
        ]
        if filtered:
            diff_filtered = filtered

    # 4. Filter by resource type if provided
    type_filtered = diff_filtered
    if resource_type:
        target_type = resource_type.strip().lower()
        filtered = [
            res for res in type_filtered
            if res.resource_type.strip().lower() == target_type
        ]
        if filtered:
            type_filtered = filtered

    # Deduplicate by resource_id
    seen_ids = set()
    deduped: List[LearningResource] = []
    for res in type_filtered:
        if res.resource_id not in seen_ids:
            seen_ids.add(res.resource_id)
            deduped.append(res)

    return deduped[:max_results]


def get_learning_resources(
    topic: str,
    learner_level: Optional[Union[str, List[str]]] = None,
    difficulty: Optional[str] = None,
    resource_type: Optional[str] = None,
    max_results: int = 5,
    filepath: Optional[str] = None,
    use_mcp: bool = True,
) -> List[LearningResource]:
    """
    Standardized retrieval of learning resources. Routes through the Model Context Protocol (MCP)
    server layer when enabled, with automatic fallback to local catalog retrieval if MCP is unavailable.

    Args:
        topic: Skill or topic name to retrieve resources for.
        learner_level: Optional experience level string or list (e.g., 'Fresher', 'Junior').
        difficulty: Optional difficulty filter ('Easy', 'Medium', 'Hard').
        resource_type: Optional resource format ('documentation', 'tutorial', 'practice', 'video', 'project').
        max_results: Maximum number of resources to return.
        filepath: Optional custom file path (bypasses MCP when provided).
        use_mcp: Whether to query via MCP client layer (defaults to True).

    Returns:
        List[LearningResource]: Filtered and deduplicated list of matching learning resources.
    """
    if not topic or not str(topic).strip():
        return []

    # If custom filepath is specified, query directly from that specific file
    if filepath is not None or not use_mcp:
        return get_local_learning_resources(
            topic=topic,
            learner_level=learner_level,
            difficulty=difficulty,
            resource_type=resource_type,
            max_results=max_results,
            filepath=filepath,
        )

    # Attempt MCP Client retrieval
    try:
        from mcp_layer.registry import get_mcp_service
        mcp_svc = get_mcp_service()
        if mcp_svc.is_enabled():
            lvl_str = learner_level if isinstance(learner_level, str) else (learner_level[0] if learner_level else None)
            
            if resource_type == "practice":
                raw_items = mcp_svc.get_exercises(skill=topic, difficulty=difficulty, max_results=max_results)
            elif resource_type == "project":
                raw_items = mcp_svc.get_project_ideas(skill=topic, level=lvl_str, max_results=max_results)
            else:
                raw_items = mcp_svc.search_learning_resources(
                    skill=topic,
                    level=lvl_str,
                    difficulty=difficulty,
                    max_results=max_results,
                )

            if raw_items:
                mcp_models: List[LearningResource] = []
                for item in raw_items:
                    clean = dict(item)
                    if "resource_type" not in clean:
                        clean["resource_type"] = resource_type or "documentation"
                    if "learner_level" not in clean:
                        clean["learner_level"] = ["Fresher", "Junior"]
                    if "learning_objectives" not in clean:
                        clean["learning_objectives"] = []
                    if "prerequisites" not in clean:
                        clean["prerequisites"] = []
                    if "estimated_minutes" not in clean and "estimated_hours" in clean:
                        clean["estimated_minutes"] = int(clean.pop("estimated_hours") * 60)
                    try:
                        mcp_models.append(LearningResource(**clean))
                    except Exception:
                        continue
                if resource_type:
                    mcp_models = [m for m in mcp_models if m.resource_type.lower() == resource_type.strip().lower()]
                if mcp_models:
                    return mcp_models[:max_results]
        else:
            mcp_svc._last_call_fallback = True
            mcp_svc._last_call_source = "Local Catalog"
    except Exception:
        # Graceful fallback to local catalog
        try:
            mcp_svc._last_call_fallback = True
            mcp_svc._last_call_source = "Local Catalog"
        except Exception:
            pass

    return get_local_learning_resources(
        topic=topic,
        learner_level=learner_level,
        difficulty=difficulty,
        resource_type=resource_type,
        max_results=max_results,
        filepath=filepath,
    )



def rank_learning_resources(
    resources: List[LearningResource],
    target_topic: str,
    target_difficulty: str,
    learner_level: str,
    preferred_types: Optional[List[str]] = None,
    available_minutes: Optional[int] = None,
) -> List[Tuple[LearningResource, float, str]]:
    """
    Deterministic scoring and ranking of candidate learning resources.

    Returns:
        List[Tuple[LearningResource, float, str]]: (resource, relevance_score, reason)
    """
    scored_items: List[Tuple[LearningResource, float, str]] = []
    target_top_clean = target_topic.strip().lower()
    target_diff_clean = target_difficulty.strip().capitalize()
    target_lvl_clean = learner_level.strip().lower()

    if preferred_types is None:
        if target_diff_clean == "Easy":
            preferred_types = ["documentation", "tutorial", "practice"]
        elif target_diff_clean == "Medium":
            preferred_types = ["tutorial", "practice", "documentation"]
        else:
            preferred_types = ["project", "practice", "documentation"]

    for res in resources:
        score = 0.0
        reasons: List[str] = []

        # 1. Exact topic match (max 0.40)
        res_skill = res.skill.strip().lower()
        if res_skill == target_top_clean:
            score += 0.40
            reasons.append("Exact skill match")
        elif target_top_clean in res_skill or res_skill in target_top_clean:
            score += 0.30
            reasons.append("High topic relevance")
        else:
            score += 0.15
            reasons.append("Related domain coverage")

        # 2. Learner level compatibility (max 0.25)
        res_levels = [l.strip().lower() for l in res.learner_level]
        if any(target_lvl_clean in l or l in target_lvl_clean for l in res_levels):
            score += 0.25
            reasons.append(f"Tailored for {learner_level} learners")
        elif "beginner" in res_levels or "fresher" in res_levels:
            score += 0.15
            reasons.append("Accessible introductory material")
        else:
            score += 0.10

        # 3. Target difficulty alignment (max 0.20)
        if res.difficulty.strip().capitalize() == target_diff_clean:
            score += 0.20
            reasons.append(f"Optimal {target_diff_clean} difficulty")
        elif target_diff_clean == "Medium" and res.difficulty.strip().capitalize() in ["Easy", "Hard"]:
            score += 0.10
        elif target_diff_clean == "Easy" and res.difficulty.strip().capitalize() == "Medium":
            score += 0.08
        else:
            score += 0.05

        # 4. Resource type preference (max 0.10)
        if res.resource_type.lower() in preferred_types:
            idx = preferred_types.index(res.resource_type.lower())
            type_score = max(0.04, 0.10 - (idx * 0.03))
            score += type_score
            reasons.append(f"High-impact {res.resource_type.capitalize()} format")
        else:
            score += 0.03

        # 5. Time suitability (max 0.05)
        if available_minutes:
            if res.estimated_minutes <= available_minutes:
                score += 0.05
            else:
                score += 0.02
        else:
            score += 0.05

        final_score = round(min(1.0, max(0.0, score)), 2)
        rationale = "; ".join(reasons)
        scored_items.append((res, final_score, rationale))

    # Sort descending by score, then ascending by estimated_minutes
    scored_items.sort(key=lambda item: (-item[1], item[0].estimated_minutes))
    return scored_items


def recommend_learning_resources(
    topic: str,
    user_profile: UserProfile,
    role_requirements: Optional[Dict[str, Any]] = None,
    skill_gaps: Optional[List[SkillGap]] = None,
    current_assessment_score: Optional[float] = None,
    adaptive_decision: Optional[AdaptiveLearningDecision] = None,
    progress_history: Optional[List[Any]] = None,
    filepath: Optional[str] = None,
) -> ResourceRecommendation:
    """
    Personalized, dependency-aware learning resource recommendation system.

    Considers:
    - Target role & learner experience level
    - Current assessment score & adaptive coaching decisions
    - Prerequisite dependencies (blocks advanced resources if foundational prereqs are weak)
    - Daily available study time constraints
    - Learning objectives alignment

    Args:
        topic: Current or next focus topic.
        user_profile: The learner's UserProfile.
        role_requirements: Optional role requirements dict with skill_dependencies.
        skill_gaps: Optional list of SkillGap models.
        current_assessment_score: Optional latest assessment score (0-10).
        adaptive_decision: Optional AdaptiveLearningDecision.
        progress_history: Optional list of ProgressRecords.
        filepath: Optional custom dataset filepath.

    Returns:
        ResourceRecommendation: Structured, personalized recommendation bundle.
    """
    if not topic or not str(topic).strip():
        raise ValueError("Topic cannot be empty for resource recommendation.")

    cleaned_topic = topic.strip()
    learner_level = user_profile.experience if user_profile and user_profile.experience else "Fresher"
    daily_hours = user_profile.study_hours_per_day if user_profile and user_profile.study_hours_per_day > 0 else 2.0
    daily_minutes = int(daily_hours * 60)

    # 1. Determine target difficulty and focus based on score / adaptive decision
    if adaptive_decision:
        target_diff = adaptive_decision.difficulty
        action = adaptive_decision.action
    elif current_assessment_score is not None:
        score = float(current_assessment_score)
        if score <= 3.0:
            target_diff = "Easy"
            action = "revision"
        elif score <= 6.0:
            target_diff = "Medium"
            action = "practice"
        elif score <= 8.0:
            target_diff = "Medium"
            action = "progress"
        else:
            target_diff = "Hard"
            action = "advanced"
    else:
        # Default based on experience level
        if learner_level in ["Fresher", "Beginner"]:
            target_diff = "Easy"
            action = "learn"
        elif learner_level in ["Junior", "Mid-Level"]:
            target_diff = "Medium"
            action = "learn"
        else:
            target_diff = "Hard"
            action = "advanced"

    # 2. Dependency Protection & Prerequisite Checking
    weak_prerequisites: List[str] = []
    if role_requirements:
        deps_map = role_requirements.get("skill_dependencies", {})
        prereqs = deps_map.get(cleaned_topic, [])
        if not prereqs:
            for k, v in deps_map.items():
                if k.lower() == cleaned_topic.lower():
                    prereqs = v
                    break

        if prereqs:
            for prereq in prereqs:
                is_weak = False
                # Check progress history
                if progress_history:
                    p_scores = [
                        p.score if hasattr(p, "score") else p.get("score", 0.0)
                        for p in progress_history
                        if (p.skill.lower() if hasattr(p, "skill") else str(p.get("skill", "")).lower()) == prereq.lower()
                    ]
                    if p_scores:
                        if p_scores[-1] < 7.0:
                            is_weak = True
                    elif skill_gaps:
                        for g in skill_gaps:
                            if g.skill.lower() == prereq.lower() and g.gap == "missing":
                                is_weak = True
                                break
                elif skill_gaps:
                    for g in skill_gaps:
                        if g.skill.lower() == prereq.lower() and g.gap == "missing":
                            is_weak = True
                            break
                
                # Check if prereq was claimed
                if user_profile and user_profile.current_skills:
                    claimed_lower = [s.lower() for s in user_profile.current_skills]
                    if prereq.lower() in claimed_lower and not (progress_history and any(
                        (p.skill.lower() if hasattr(p, "skill") else str(p.get("skill", "")).lower()) == prereq.lower() and (p.score if hasattr(p, "score") else p.get("score", 0.0)) < 7.0
                        for p in progress_history
                    )):
                        is_weak = False

                if is_weak:
                    weak_prerequisites.append(prereq)

    # If prerequisites are weak, override to foundational revision
    candidate_resources: List[LearningResource] = []
    if weak_prerequisites:
        target_diff = "Easy"
        for weak_p in weak_prerequisites:
            p_res = get_learning_resources(
                topic=weak_p,
                learner_level=learner_level,
                difficulty="Easy",
                max_results=2,
                filepath=filepath,
            )
            candidate_resources.extend(p_res)

        topic_res = get_learning_resources(
            topic=cleaned_topic,
            learner_level=learner_level,
            difficulty="Easy",
            max_results=2,
            filepath=filepath,
        )
        candidate_resources.extend(topic_res)
    else:
        # Normal retrieval for target topic
        candidate_resources = get_learning_resources(
            topic=cleaned_topic,
            learner_level=learner_level,
            max_results=10,
            filepath=filepath,
        )
        if not candidate_resources:
            # Fallback to general retrieval without strict level
            candidate_resources = get_learning_resources(
                topic=cleaned_topic,
                max_results=10,
                filepath=filepath,
            )

    # 3. Deterministic Resource Ranking
    ranked_tuples = rank_learning_resources(
        resources=candidate_resources,
        target_topic=cleaned_topic,
        target_difficulty=target_diff,
        learner_level=learner_level,
        available_minutes=daily_minutes,
    )

    # 4. Study-time Constraint Selection
    # Target maximum time: daily available study time (or up to 120 mins if generous, min 1 resource)
    time_limit = max(45, daily_minutes)
    selected_recommended: List[RecommendedResource] = []
    accumulated_minutes = 0
    all_objectives: List[str] = []

    for idx, (res, score, reason) in enumerate(ranked_tuples):
        # Allow at least 2 resources or up to time limit
        if len(selected_recommended) >= 1 and (accumulated_minutes + res.estimated_minutes > time_limit * 1.2):
            if len(selected_recommended) >= 2:
                break

        selected_recommended.append(
            RecommendedResource(
                resource=res,
                relevance_score=score,
                reason=reason,
                recommended_order=len(selected_recommended) + 1,
            )
        )
        accumulated_minutes += res.estimated_minutes
        for obj in res.learning_objectives:
            if obj not in all_objectives:
                all_objectives.append(obj)

        if len(selected_recommended) >= 4:
            break

    # 5. Define Next Step
    if weak_prerequisites:
        next_step = f"Review foundational prerequisite materials for {', '.join(weak_prerequisites)} before attempting {cleaned_topic} diagnostic quiz."
    elif target_diff == "Easy":
        next_step = f"Study the fundamentals of {cleaned_topic}, then take an introductory assessment."
    elif target_diff == "Medium":
        next_step = f"Complete the recommended hands-on exercises, then take a Medium-level {cleaned_topic} assessment."
    else:
        next_step = f"Complete the advanced project lab, then take a comprehensive {cleaned_topic} mastery assessment."

    # Determine recommendation source
    resource_source = "Local Catalog"
    if filepath is None:
        try:
            from mcp_layer.registry import get_mcp_service
            mcp_svc = get_mcp_service()
            if mcp_svc.is_enabled() and not mcp_svc.last_call_fallback:
                resource_source = "Learning Resource MCP"
            else:
                resource_source = "Local Catalog"
        except Exception:
            resource_source = "Local Catalog"

    return ResourceRecommendation(
        topic=cleaned_topic,
        learner_level=learner_level,
        recommended_resources=selected_recommended,
        total_estimated_minutes=accumulated_minutes,
        learning_focus=all_objectives[:5] if all_objectives else [f"Master core concepts of {cleaned_topic}"],
        next_step=next_step,
        source=resource_source,
    )
