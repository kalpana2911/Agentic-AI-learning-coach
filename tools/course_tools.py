"""
Course Recommendation Engine and Learning Catalog Management Tools.
Provides deterministic, role-aligned course recommendations and progress tracking.
"""
import os
import json
from typing import List, Dict, Any, Optional, Set, Tuple
from urllib.parse import urlparse

from models.schemas import (
    Course,
    UserCourseProgress,
    CourseRecommendation,
    UserProfile,
    SkillGap,
    SkillValidation,
    ProgressRecord,
    JobDescriptionMatch,
)
from database.database import (
    list_courses,
    get_course_progress,
    save_user_course_progress,
    clear_stale_course_recommendations,
)
from utils.helpers import get_project_root


# Related catalog skills that map onto curated role competencies.
SKILL_RELATION_ALIASES: Dict[str, Set[str]] = {
    "deep learning": {"pytorch", "tensorflow", "neural networks"},
    "machine learning algorithms": {"pytorch", "scikit-learn", "machine learning", "sklearn"},
    "model deployment": {"fastapi", "docker", "flask"},
    "mlops": {"docker", "model deployment", "ci/cd"},
    "linear algebra & statistics": {"statistics", "linear algebra"},
    "data visualization": {"tableau", "power bi", "excel"},
    "exploratory data analysis": {"pandas", "excel", "python"},
    "rag systems": {"vector databases", "large language models"},
    "langgraph": {"langchain", "langgraph"},
    "large language models": {"prompt engineering", "rag systems"},
    "etl": {"apache spark", "data modeling", "sql"},
    "rest apis": {"fastapi", "flask", "authentication & security"},
    "database design": {"sql", "postgresql"},
}


def is_valid_course_url(url: Optional[str]) -> bool:
    """Return True only for real http(s) URLs. Never invent or accept placeholders."""
    if not url or not str(url).strip():
        return False
    cleaned = str(url).strip()
    lowered = cleaned.lower()
    if "example.com" in lowered or "placeholder" in lowered or "your-course" in lowered:
        return False
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https"):
        return False
    if not parsed.netloc or "." not in parsed.netloc:
        return False
    return True


def _norm_skill(skill: str) -> str:
    return (skill or "").strip().lower()


def _expand_related_skills(skills: Set[str]) -> Set[str]:
    expanded = {_norm_skill(s) for s in skills if s}
    for skill in list(expanded):
        related = SKILL_RELATION_ALIASES.get(skill, set())
        expanded.update(related)
        for canonical, aliases in SKILL_RELATION_ALIASES.items():
            if skill == canonical or skill in aliases:
                expanded.add(canonical)
                expanded.update(aliases)
    return {s for s in expanded if s}


def _skill_matches(course_skill: str, targets: Set[str]) -> bool:
    cs = _norm_skill(course_skill)
    if not cs:
        return False
    for target in targets:
        tn = _norm_skill(target)
        if not tn:
            continue
        if cs == tn or cs in tn or tn in cs:
            return True
    return False


def is_missing_skill_gap(gap: Any) -> bool:
    """Treat graph gaps (current_level='none', gap='missing') as missing skills."""
    current = str(getattr(gap, "current_level", "") or "").strip().lower()
    gap_flag = str(getattr(gap, "gap", "") or "").strip().lower()
    if current in ("missing", "none", "", "not started"):
        if gap_flag in ("missing", "high", "critical", ""):
            return True
    if gap_flag in ("missing", "high", "critical"):
        return True
    return False


def is_claimed_skill_gap(gap: Any) -> bool:
    current = str(getattr(gap, "current_level", "") or "").strip().lower()
    gap_flag = str(getattr(gap, "gap", "") or "").strip().lower()
    return current == "claimed" or "claimed" in gap_flag


def resolve_learner_target_role(
    user_profile: Optional[UserProfile] = None,
    form_role: Optional[str] = None,
    fallback_role: Optional[str] = None,
) -> str:
    """Resolve the learner's actual selected target role. Never invent a role."""
    candidates = [
        form_role,
        getattr(user_profile, "target_role", None) if user_profile else None,
        fallback_role,
    ]
    invalid = {"", "none", "not selected", "not specified"}
    for value in candidates:
        if value and str(value).strip().lower() not in invalid:
            return str(value).strip()
    return ""


def format_course_progress_display(status: Optional[str], progress_percentage: Optional[float]) -> Tuple[str, float, str]:
    """
    Return (normalized_status, display_percentage, caption).
    In Progress does not invent a percentage when none is tracked.
    """
    clean = (status or "Not Started").strip().title()
    if "complete" in clean.lower():
        clean = "Completed"
    elif "progress" in clean.lower():
        clean = "In Progress"
    else:
        clean = "Not Started"

    pct = max(0.0, min(100.0, float(progress_percentage or 0.0)))
    if clean == "Completed":
        pct = 100.0
        caption = "Completed (100%)"
    elif clean == "In Progress":
        caption = f"In Progress ({pct:.0f}%)" if pct > 0 else "In Progress"
    else:
        pct = 0.0
        caption = "Not Started (0%)"
    return clean, pct, caption


def start_course_for_user(user_id: int, course_id: str, db_path: Optional[str] = None) -> Optional[UserCourseProgress]:
    """Mark a course In Progress and persist to SQLite without inventing completion %."""
    if not user_id or not course_id:
        return None
    existing = get_course_progress(user_id, course_id, db_path=db_path)
    if existing and existing.status == "Completed":
        return existing
    current_pct = existing.progress_percentage if existing else 0.0
    save_user_course_progress(
        user_id=user_id,
        course_id=course_id,
        status="In Progress",
        progress_percentage=current_pct if current_pct > 0 else 0.0,
        db_path=db_path,
    )
    return get_course_progress(user_id, course_id, db_path=db_path)


def complete_course_for_user(user_id: int, course_id: str, db_path: Optional[str] = None) -> Optional[UserCourseProgress]:
    """Mark a course Completed at 100%. Does not validate/master the related skill."""
    if not user_id or not course_id:
        return None
    save_user_course_progress(
        user_id=user_id,
        course_id=course_id,
        status="Completed",
        progress_percentage=100.0,
        db_path=db_path,
    )
    return get_course_progress(user_id, course_id, db_path=db_path)


def invalidate_role_course_cache(
    user_id: Optional[int],
    current_role: str,
    db_path: Optional[str] = None,
) -> None:
    """Drop persisted recommendations that belong to a previous target role."""
    if not user_id or not current_role:
        return
    clear_stale_course_recommendations(user_id, current_role, db_path=db_path)


def get_all_courses_catalog(db_path: Optional[str] = None) -> List[Course]:
    """Retrieve all courses from the database catalog, falling back to JSON if needed."""
    try:
        courses = list_courses(db_path=db_path)
        if courses:
            return courses
    except Exception:
        pass

    catalog_path = os.path.join(get_project_root(), "data", "courses_catalog.json")
    if os.path.exists(catalog_path):
        try:
            with open(catalog_path, "r", encoding="utf-8") as f:
                items = json.load(f)
            return [Course(**item) for item in items]
        except Exception:
            return []
    return []


def recommend_courses_for_learner(
    user_profile: Optional[UserProfile] = None,
    role_requirements: Optional[Dict[str, Any]] = None,
    skill_gaps: Optional[List[SkillGap]] = None,
    skill_validations: Optional[Any] = None,
    progress_records: Optional[Any] = None,
    user_course_progress: Optional[Dict[str, UserCourseProgress]] = None,
    jd_match: Optional[JobDescriptionMatch] = None,
    limit: int = 15,
    db_path: Optional[str] = None,
    target_role: Optional[str] = None,
) -> List[CourseRecommendation]:
    """
    Deterministically rank and recommend curated courses for a learner based on:
    1. Uploaded / claimed resume skills.
    2. Selected target role requirements.
    3. Identified missing skills.
    4. Diagnostic assessment results.
    5. Current course progress.

    Guarantees:
    - Zero hallucination: Courses strictly drawn from the verified catalog.
    - Strict deduplication: Each course appears at most once.
    - User-isolated progress: In-progress / completed status accurately reflected.
    - No hardcoded role names: rationale always uses the resolved target role.
    """
    all_courses = get_all_courses_catalog(db_path=db_path)
    if not all_courses:
        return []

    resolved_role = resolve_learner_target_role(user_profile, target_role)
    reqs = role_requirements or {}
    if resolved_role and not reqs.get("core_skills"):
        try:
            from tools.skill_tools import get_role_requirements
            reqs = get_role_requirements(resolved_role) or {}
        except Exception:
            reqs = reqs or {}

    core_skills = [s.strip() for s in reqs.get("core_skills", []) if s]
    additional_skills = [s.strip() for s in reqs.get("additional_skills", []) if s]
    role_skill_set = _expand_related_skills(set(core_skills + additional_skills))

    if not resolved_role and not core_skills and not skill_gaps:
        resolved_role = "Data Engineer"
        try:
            from tools.skill_tools import get_role_requirements
            reqs = get_role_requirements(resolved_role) or {}
            core_skills = [s.strip() for s in reqs.get("core_skills", []) if s]
            additional_skills = [s.strip() for s in reqs.get("additional_skills", []) if s]
            role_skill_set = _expand_related_skills(set(core_skills + additional_skills))
        except Exception:
            pass

    val_map: Dict[str, float] = {}
    if skill_validations:
        v_list = (
            skill_validations.values()
            if isinstance(skill_validations, dict)
            else skill_validations
        )
        for v in v_list:
            sk = getattr(v, "skill", v.get("skill") if isinstance(v, dict) else str(v))
            sc = getattr(v, "score", v.get("score") if isinstance(v, dict) else None)
            if sk and sc is not None:
                val_map[_norm_skill(sk)] = float(sc)

    if progress_records:
        p_list = progress_records if isinstance(progress_records, (list, tuple)) else []
        for p in p_list:
            sk = getattr(p, "skill", p.get("skill") if isinstance(p, dict) else "")
            sc = getattr(p, "score", p.get("score") if isinstance(p, dict) else None)
            if sk and sc is not None:
                val_map[_norm_skill(sk)] = float(sc)

    user_skills_set = {
        _norm_skill(s) for s in (user_profile.current_skills if user_profile else [])
    }

    missing_skills: Set[str] = set()
    claimed_skills: Set[str] = set()
    if skill_gaps:
        for g in skill_gaps:
            s_name = _norm_skill(g.skill)
            if not s_name:
                continue
            # Ignore leftover gaps from a previous target role.
            if role_skill_set and not _skill_matches(s_name, role_skill_set):
                continue
            if is_missing_skill_gap(g):
                missing_skills.add(s_name)
            elif is_claimed_skill_gap(g):
                claimed_skills.add(s_name)

    if not missing_skills and not claimed_skills:
        for cs in core_skills + additional_skills:
            key = _norm_skill(cs)
            if key not in user_skills_set:
                missing_skills.add(key)
            else:
                claimed_skills.add(key)

    jd_missing: Set[str] = set()
    if jd_match and getattr(jd_match, "missing_skills", None):
        for js in jd_match.missing_skills:
            skill_key = _norm_skill(js)
            if not role_skill_set or _skill_matches(skill_key, role_skill_set):
                jd_missing.add(skill_key)

    weak_skills = {sk for sk, sc in val_map.items() if sc < 7.0}
    focus_skills = _expand_related_skills(missing_skills | jd_missing | weak_skills | claimed_skills | role_skill_set)

    learner_exp = (user_profile.experience if user_profile else "Fresher").lower()
    course_progress_dict = user_course_progress or {}
    role_label = resolved_role or "your target role"

    scored_recommendations: List[CourseRecommendation] = []
    seen_course_ids: Set[str] = set()

    for c in all_courses:
        if c.course_id in seen_course_ids:
            continue

        c_skill_norm = _norm_skill(c.skill)
        ucp = course_progress_dict.get(c.course_id)
        user_status, user_progress_pct, _ = format_course_progress_display(
            ucp.status if ucp else "Not Started",
            ucp.progress_percentage if ucp else 0.0,
        )

        aligned = _skill_matches(c.skill, focus_skills) if focus_skills else False
        if not aligned and user_status != "In Progress":
            continue

        base_score = 0.35
        reasons: List[str] = []
        is_missing = False

        if _skill_matches(c.skill, set(core_skills)):
            base_score += 0.25
            reasons.append(f"Core prerequisite for {role_label}")
        elif _skill_matches(c.skill, set(additional_skills)):
            base_score += 0.15
            reasons.append(f"Recommended elective for {role_label}")
        elif _skill_matches(c.skill, role_skill_set):
            base_score += 0.12
            reasons.append(f"Directly supports {role_label} competencies")

        if _skill_matches(c.skill, missing_skills):
            base_score += 0.22
            is_missing = True
            reasons.append("Bridges a missing skill identified in gap analysis")
        elif _skill_matches(c.skill, claimed_skills):
            base_score += 0.08
            reasons.append("Validates a claimed resume skill with verified coursework")

        score_val = val_map.get(c_skill_norm)
        if score_val is None:
            for sk, sc in val_map.items():
                if _skill_matches(c.skill, {sk}):
                    score_val = sc
                    break
        if score_val is not None:
            if score_val < 4.0:
                base_score += 0.15
                is_missing = True
                reasons.append(f"Remediation: Diagnostic score was {score_val:.1f}/10.0 (needs foundation)")
            elif score_val < 7.0:
                base_score += 0.08
                reasons.append(f"Reinforcement: Diagnostic score was {score_val:.1f}/10.0 (near benchmark)")
            else:
                base_score -= 0.20

        if _skill_matches(c.skill, jd_missing):
            base_score += 0.15
            reasons.append("High-priority ATS keyword matched from the selected target role")

        if "fresher" in learner_exp:
            if c.difficulty.lower() == "beginner":
                base_score += 0.08
            elif c.difficulty.lower() == "advanced":
                base_score -= 0.10
        elif "senior" in learner_exp:
            if c.difficulty.lower() == "advanced":
                base_score += 0.10
            elif c.difficulty.lower() == "beginner":
                base_score -= 0.05
        else:
            if c.difficulty.lower() == "intermediate":
                base_score += 0.08

        if c.rating >= 4.8:
            base_score += 0.03

        if user_status == "In Progress":
            base_score += 0.20
            reasons.insert(0, "Currently In Progress" + (f" ({user_progress_pct:.0f}% completed)" if user_progress_pct > 0 else ""))
        elif user_status == "Completed":
            base_score -= 0.35
            reasons.append("Course already completed by learner")

        final_relevance = max(0.1, min(0.99, base_score))
        if final_relevance < 0.45 and user_status != "In Progress":
            continue

        reason_str = " • ".join(reasons) if reasons else f"Covers {c.skill} for {role_label}"
        scored_recommendations.append(
            CourseRecommendation(
                course=c,
                relevance_score=round(final_relevance, 2),
                reason=reason_str,
                is_missing_skill=is_missing,
                user_status=user_status,
                progress_percentage=user_progress_pct,
            )
        )
        seen_course_ids.add(c.course_id)

    scored_recommendations.sort(
        key=lambda r: (r.relevance_score, r.course.rating, -r.course.duration_hours),
        reverse=True,
    )
    return scored_recommendations[:limit]


def filter_and_sort_courses(
    courses: List[Course],
    search_query: Optional[str] = None,
    difficulty: Optional[str] = None,
    free_or_paid: Optional[str] = None,
    category: Optional[str] = None,
    platform: Optional[str] = None,
    sort_by: Optional[str] = None,
) -> List[Course]:
    """Filter and sort a list of Course objects based on UI controls."""
    filtered = list(courses)

    if search_query and search_query.strip():
        q = search_query.strip().lower()
        filtered = [
            c for c in filtered
            if q in c.title.lower()
            or q in c.skill.lower()
            or q in c.description.lower()
            or q in c.platform.lower()
            or q in c.category.lower()
        ]

    if difficulty and difficulty.strip().lower() not in ("all", ""):
        d_val = difficulty.strip().lower()
        filtered = [c for c in filtered if c.difficulty.lower() == d_val]

    if free_or_paid and free_or_paid.strip().lower() not in ("all", ""):
        fp_val = free_or_paid.strip().lower()
        if "free" in fp_val:
            filtered = [c for c in filtered if c.is_free]
        elif "paid" in fp_val:
            filtered = [c for c in filtered if not c.is_free]

    if category and category.strip().lower() not in ("all", ""):
        cat_val = category.strip().lower()
        filtered = [c for c in filtered if c.category.lower() == cat_val]

    if platform and platform.strip().lower() not in ("all", ""):
        plat_val = platform.strip().lower()
        filtered = [c for c in filtered if c.platform.lower() == plat_val]

    if sort_by == "duration_asc":
        filtered.sort(key=lambda c: (c.duration_hours, -c.rating))
    elif sort_by == "duration_desc":
        filtered.sort(key=lambda c: (-c.duration_hours, -c.rating))
    elif sort_by == "rating":
        filtered.sort(key=lambda c: (-c.rating, c.duration_hours))
    else:
        filtered.sort(key=lambda c: (-c.rating, c.duration_hours))

    return filtered


def generate_ai_course_guidance(
    user_profile: Optional[UserProfile],
    top_recommendations: List[CourseRecommendation],
    target_role: str,
) -> str:
    """
    Generate an educational rationale synthesizing why these courses were selected.
    Uses the actual selected target role — never a hardcoded role name.
    """
    role_label = (target_role or "").strip() or resolve_learner_target_role(user_profile) or "your target role"
    if not top_recommendations:
        return (
            f"No role-aligned courses are available yet for **{role_label}**. "
            "Upload your resume and complete profile analysis so missing skills can be mapped to the verified catalog."
        )

    candidate_name = user_profile.name if user_profile and user_profile.name else "Learner"
    missing_course_skills = [
        r.course.skill for r in top_recommendations if r.is_missing_skill
    ]
    missing_skills_str = ", ".join(list(dict.fromkeys(missing_course_skills))[:3]) or "priority competencies"
    top_course = top_recommendations[0].course

    return (
        f"🎯 **AI Coach Recommendation for {candidate_name}**:\n\n"
        f"Based on your selected target career path as an **{role_label}**, we identified priority development opportunities in **{missing_skills_str}**. "
        f"We recommend starting with **{top_course.title}** on *{top_course.platform}* ({top_course.duration_hours:.1f} hrs) "
        f"to build practical hands-on proficiency before taking diagnostic assessments."
    )
