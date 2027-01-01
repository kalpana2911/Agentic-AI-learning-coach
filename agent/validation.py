"""
Deterministic Agent State Validation & Production Safety Auditing.

Provides robust validation of AgentState payloads before and during routing,
tool execution, and autonomous loop cycles.
"""
from typing import Dict, Any, List, Optional
from models.schemas import (
    UserProfile,
    ProgressRecord,
    SkillValidation,
    ReadinessResult,
    StateValidationResult,
)
from tools.skill_tools import get_role_requirements
from tools.learning_tools import canonicalize_skill

AVAILABLE_ROLES = [
    "Data Engineer",
    "Data Analyst",
    "ML Engineer",
    "Backend Developer",
    "AI Engineer",
]


def validate_agent_state(state: Optional[Dict[str, Any]]) -> StateValidationResult:
    """
    Deterministically audits an AgentState payload for integrity, safety, and validity.

    Args:
        state: The dictionary representing the AgentState.

    Returns:
        StateValidationResult: Structured validation audit with is_valid, errors, and warnings.
    """
    errors: List[str] = []
    warnings: List[str] = []

    if state is None or not isinstance(state, dict):
        return StateValidationResult(
            is_valid=False,
            errors=["Agent state is None or not a valid dictionary."],
            warnings=[],
        )

    # 1. User Profile Validation
    user_profile = state.get("user_profile")
    if not user_profile:
        errors.append("user_profile is required in agent state.")
    else:
        if isinstance(user_profile, dict):
            try:
                user_profile = UserProfile(**user_profile)
            except Exception as e:
                errors.append(f"Invalid user_profile schema: {str(e)}")
                user_profile = None

        if isinstance(user_profile, UserProfile):
            if not user_profile.name or not user_profile.name.strip():
                errors.append("UserProfile name cannot be empty.")
            if user_profile.target_role not in AVAILABLE_ROLES:
                errors.append(
                    f"Unsupported target_role '{user_profile.target_role}'. Allowed roles: {AVAILABLE_ROLES}"
                )
            if user_profile.study_hours_per_day <= 0.0 or user_profile.study_hours_per_day > 24.0:
                errors.append(
                    f"Invalid study_hours_per_day ({user_profile.study_hours_per_day}). Must be between 0.5 and 24.0."
                )
            if user_profile.target_duration_weeks <= 0 or user_profile.target_duration_weeks > 104:
                errors.append(
                    f"Invalid target_duration_weeks ({user_profile.target_duration_weeks}). Must be between 1 and 104."
                )

    # 2. Target Role & Role Requirements
    target_role = None
    if isinstance(user_profile, UserProfile):
        target_role = user_profile.target_role
    elif state.get("target_role"):
        target_role = state.get("target_role")

    role_reqs = state.get("role_requirements")
    if not role_reqs and target_role and target_role in AVAILABLE_ROLES:
        try:
            role_reqs = get_role_requirements(target_role)
        except Exception:
            pass

    if role_reqs:
        if not isinstance(role_reqs, dict):
            errors.append("role_requirements must be a dictionary.")
        else:
            core_skills = role_reqs.get("core_skills")
            if not core_skills or not isinstance(core_skills, list) or len(core_skills) == 0:
                errors.append("role_requirements must define non-empty 'core_skills' list.")
    elif target_role and target_role in AVAILABLE_ROLES:
        warnings.append(f"role_requirements not explicitly loaded in state for role '{target_role}'.")

    # 3. Progress Records Validation
    progress = state.get("progress")
    if progress is not None:
        if not isinstance(progress, list):
            errors.append("progress must be a list of ProgressRecord objects or dicts.")
        else:
            for idx, p in enumerate(progress):
                if isinstance(p, dict):
                    skill_name = p.get("skill", f"index_{idx}")
                    score_val = p.get("score")
                    att_val = p.get("attempts", p.get("attempt_number"))
                    if score_val is not None:
                        try:
                            s_num = float(score_val)
                            if s_num < 0.0 or s_num > 10.0:
                                errors.append(
                                    f"Progress score for '{skill_name}' ({s_num}) is out of bounds [0.0, 10.0]."
                                )
                        except (ValueError, TypeError):
                            errors.append(f"Progress score for '{skill_name}' is not numeric: {score_val}")
                    if att_val is not None:
                        try:
                            a_num = int(att_val)
                            if a_num < 1:
                                errors.append(
                                    f"Progress attempts for '{skill_name}' ({a_num}) must be >= 1."
                                )
                        except (ValueError, TypeError):
                            errors.append(f"Progress attempts for '{skill_name}' is not an integer: {att_val}")
                    try:
                        p = ProgressRecord(**p)
                    except Exception as pe:
                        if not any(f"Progress score for '{skill_name}'" in e for e in errors) and not any(f"Progress attempts for '{skill_name}'" in e for e in errors):
                            errors.append(f"Invalid progress record at index {idx}: {str(pe)}")
                        continue

                if isinstance(p, ProgressRecord):
                    if p.score < 0.0 or p.score > 10.0:
                        errors.append(
                            f"Progress score for '{p.skill}' ({p.score}) is out of bounds [0.0, 10.0]."
                        )
                    if p.attempt_number < 1:
                        errors.append(
                            f"Progress attempt_number for '{p.skill}' ({p.attempt_number}) must be >= 1."
                        )
                    if not p.skill or not p.skill.strip():
                        errors.append(f"Progress record at index {idx} has empty skill name.")

    # 4. Skill Validations Validation
    validations = state.get("skill_validations")
    if validations is not None:
        if not isinstance(validations, list):
            errors.append("skill_validations must be a list of SkillValidation objects or dicts.")
        else:
            for idx, v in enumerate(validations):
                if isinstance(v, dict):
                    try:
                        v = SkillValidation(**v)
                    except Exception as ve:
                        errors.append(f"Invalid skill validation at index {idx}: {str(ve)}")
                        continue
                if isinstance(v, SkillValidation):
                    if v.score is not None and (v.score < 0.0 or v.score > 10.0):
                        errors.append(
                            f"SkillValidation score for '{v.skill}' ({v.score}) is out of bounds [0.0, 10.0]."
                        )
                    if not v.skill or not v.skill.strip():
                        errors.append(f"SkillValidation at index {idx} has empty skill name.")

    # 5. Readiness Result Validation
    readiness = state.get("readiness_result")
    if readiness is not None:
        if isinstance(readiness, dict):
            r_pct = readiness.get("readiness_percentage")
            if r_pct is not None:
                try:
                    r_num = float(r_pct)
                    if r_num < 0.0 or r_num > 100.0:
                        errors.append(
                            f"readiness_percentage {r_num} out of bounds [0.0, 100.0]."
                        )
                except (ValueError, TypeError):
                    errors.append(f"readiness_percentage is not numeric: {r_pct}")
            try:
                readiness = ReadinessResult(**readiness)
            except Exception as re:
                if not any("readiness_percentage" in e for e in errors):
                    errors.append(f"Invalid readiness_result schema: {str(re)}")
                readiness = None
        if isinstance(readiness, ReadinessResult):
            if readiness.readiness_percentage < 0.0 or readiness.readiness_percentage > 100.0:
                errors.append(
                    f"Readiness percentage ({readiness.readiness_percentage}) is out of bounds [0.0, 100.0]."
                )

    # 6. Current Topic & Skill Dependency Safety Audit
    current_topic = state.get("current_topic")
    if current_topic is not None:
        if not isinstance(current_topic, str) or not current_topic.strip():
            warnings.append("current_topic is specified but empty.")

    if role_reqs and isinstance(role_reqs, dict):
        dependencies = role_reqs.get("skill_dependencies", {})
        scores_map: Dict[str, float] = {}
        if isinstance(progress, list):
            for p in progress:
                if isinstance(p, ProgressRecord):
                    scores_map[canonicalize_skill(p.skill).lower()] = p.score
                elif isinstance(p, dict) and "skill" in p and "score" in p:
                    scores_map[canonicalize_skill(p["skill"]).lower()] = float(p["score"])

        # Check if focus skill has broken prerequisites
        if current_topic:
            canon_focus = canonicalize_skill(current_topic)
            req_prereqs = dependencies.get(canon_focus, [])
            for prereq in req_prereqs:
                p_canon = canonicalize_skill(prereq).lower()
                p_score = scores_map.get(p_canon)
                if p_score is not None and p_score < 7.0:
                    warnings.append(
                        f"Prerequisite '{prereq}' for '{current_topic}' has weak score {p_score:.1f}/10 (< 7.0)."
                    )

    # 7. Autonomous Loop Fields Validation
    loop_iter = state.get("loop_iteration")
    if loop_iter is not None:
        try:
            l_num = int(loop_iter)
            if l_num < 0:
                errors.append(f"loop_iteration must be >= 0 (got {l_num}).")
        except (ValueError, TypeError):
            errors.append(f"loop_iteration must be an integer (got {loop_iter}).")

    is_valid = len(errors) == 0
    return StateValidationResult(
        is_valid=is_valid,
        errors=errors,
        warnings=warnings,
    )
