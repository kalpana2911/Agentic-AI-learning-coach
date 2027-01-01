"""UI helper utility functions for parsing, formatting, and validating Streamlit inputs."""
from typing import List, Dict, Any, Optional, Tuple

from models.schemas import (
    UserProfile,
    SkillGap,
    SkillValidation,
    ProgressRecord,
    ReadinessResult,
)


def parse_comma_separated_skills(skills_str: str) -> List[str]:
    """
    Parse a comma-separated skills string into a clean, deduplicated list of skills.

    Args:
        skills_str: Comma-separated skill names (e.g. 'Python, SQL, Git').

    Returns:
        List[str]: Clean list of skill names preserving first-seen casing.
    """
    if not skills_str or not str(skills_str).strip():
        return []

    tokens = [s.strip() for s in skills_str.split(",") if s.strip()]
    seen_lower = set()
    unique_skills: List[str] = []

    for token in tokens:
        lower = token.lower()
        if lower not in seen_lower:
            seen_lower.add(lower)
            unique_skills.append(token)

    return unique_skills


def validate_profile_inputs(
    name: str,
    skills_str: str,
    experience: str,
    target_role: str,
    study_hours: float,
    duration_weeks: int,
) -> Tuple[bool, str, Optional[UserProfile]]:
    """
    Validate raw UI inputs and construct a UserProfile instance.

    Args:
        name: Learner full or first name.
        skills_str: Comma-separated string of current skills.
        experience: Experience level text.
        target_role: Target job title.
        study_hours: Daily study commitment in hours.
        duration_weeks: Target timeline in weeks.

    Returns:
        Tuple[bool, str, Optional[UserProfile]]: (is_valid, error_message, user_profile_or_none)
    """
    cleaned_name = str(name).strip() if name else ""
    if not cleaned_name:
        return False, "Please enter your name.", None

    skills = parse_comma_separated_skills(skills_str)
    if not skills:
        return False, "Please provide at least one current skill (comma-separated).", None

    try:
        hours = float(study_hours)
        if hours <= 0:
            return False, "Daily study hours must be greater than 0.", None
    except (ValueError, TypeError):
        return False, "Invalid number for daily study hours.", None

    try:
        weeks = int(duration_weeks)
        if weeks <= 0:
            return False, "Target duration must be at least 1 week.", None
    except (ValueError, TypeError):
        return False, "Invalid number for target duration weeks.", None

    cleaned_role = str(target_role).strip() if target_role else ""
    if not cleaned_role or cleaned_role in ("Not Selected", "None", ""):
        return False, "Please select a target job role.", None

    cleaned_exp = str(experience).strip() if experience else "Not Specified"
    if cleaned_exp in ("Not Available", ""):
        cleaned_exp = "Not Specified"

    try:
        profile = UserProfile(
            name=cleaned_name,
            current_skills=skills,
            experience=cleaned_exp,
            target_role=cleaned_role,
            study_hours_per_day=hours,
            target_duration_weeks=weeks,
        )
        return True, "", profile
    except Exception as e:
        return False, f"Profile validation error: {str(e)}", None


def format_skill_gap_table(
    skill_gaps: Optional[List[SkillGap]],
    skill_validations: Optional[List[SkillValidation]] = None,
) -> List[Dict[str, Any]]:
    """
    Format skill gaps and validation statuses into a tabular format for Streamlit display.

    Columns:
    - Skill
    - Category (Core / Additional)
    - Importance (Must-Have / Good-to-Have)
    - Validation Status (Validated / Claimed / Missing / Weak)
    - Gap Level
    - Prerequisites / Dependencies
    """
    if not skill_gaps:
        return []

    val_map: Dict[str, SkillValidation] = {}
    if skill_validations:
        for v in skill_validations:
            val_map[v.skill.strip().lower()] = v

    table_rows: List[Dict[str, Any]] = []
    for g in skill_gaps:
        skill_name = g.skill
        key = skill_name.strip().lower()
        val_record = val_map.get(key)

        # Determine explicit UI status
        if val_record:
            if val_record.validated and val_record.score is not None:
                status_badge = f"🟢 Validated ({val_record.score:.1f}/10)"
            elif val_record.score is not None and val_record.score < 7.0:
                status_badge = f"🟡 Weak ({val_record.score:.1f}/10)"
            elif val_record.claimed:
                status_badge = "🔵 Claimed (Unverified)"
            else:
                status_badge = "🔴 Missing"
        else:
            if g.current_level == "claimed":
                status_badge = "🔵 Claimed (Unverified)"
            else:
                status_badge = "🔴 Missing"

        deps_str = ", ".join(g.dependencies) if g.dependencies else "None"

        table_rows.append({
            "Skill": skill_name,
            "Category": g.category,
            "Importance": g.importance,
            "Status": status_badge,
            "Gap Level": g.gap.replace("_", " ").title(),
            "Dependencies": deps_str,
        })

    return table_rows


def format_progress_table(
    progress_records: Optional[List[ProgressRecord]],
) -> List[Dict[str, Any]]:
    """
    Format ProgressRecord models into a structured table for Streamlit.
    """
    if not progress_records:
        return []

    rows: List[Dict[str, Any]] = []
    for p in progress_records:
        status_label = {
            "passed": "✅ Passed (Mastered)",
            "in_progress": "🔄 In Progress",
            "needs_revision": "⚠️ Needs Revision",
            "needs_review": "⚠️ Needs Revision",
            "not_started": "⏳ Not Started",
        }.get(p.status.lower(), p.status.title())

        rows.append({
            "Skill": p.skill,
            "Score": f"{p.score:.1f} / 10.0",
            "Status": status_label,
            "Attempt Number": f"Attempt #{p.attempt_number}",
            "Mastered": "Yes" if p.completed else "No",
        })

    return rows


def format_readiness_display(
    readiness_result: Optional[ReadinessResult],
) -> Dict[str, Any]:
    """
    Format ReadinessResult data for dashboard presentation.
    """
    if not readiness_result:
        return {
            "target_role": "N/A",
            "percentage": 0.0,
            "validated_skills": [],
            "weak_skills": [],
            "missing_skills": [],
            "recommendation": "No assessment data available.",
        }

    return {
        "target_role": readiness_result.target_role,
        "percentage": readiness_result.readiness_percentage,
        "validated_skills": readiness_result.validated_skills,
        "weak_skills": readiness_result.weak_skills,
        "missing_skills": readiness_result.missing_skills,
        "recommendation": readiness_result.recommendation,
    }


# ============================================================================
# Role Catalog & Interactive Chart Builders for SaaS Modern UI
# ============================================================================

ROLE_CATALOG: Dict[str, Dict[str, Any]] = {
    "AI Engineer": {
        "title": "AI Engineer",
        "icon": "⚡",
        "badge": "Generative AI & LLMs",
        "description": "Architect enterprise generative AI applications, production RAG pipelines, vector search databases, and multi-agent cyclic workflows.",
        "key_skills": ["Python", "Prompt Engineering", "Large Language Models", "RAG Systems", "Vector Databases", "LangChain / LangGraph"],
        "additional_skills": ["API Integration", "Evaluation & Benchmarking", "Docker", "Git"],
        "accent": "#6366f1",
    },
    "ML Engineer": {
        "title": "Machine Learning Engineer",
        "icon": "🤖",
        "badge": "Production AI & MLOps",
        "description": "Develop, train, optimize, deploy, and monitor scalable deep learning models, mathematical statistics, and automated MLOps pipelines.",
        "key_skills": ["Python", "Linear Algebra & Statistics", "Machine Learning Algorithms", "Deep Learning", "Model Deployment", "MLOps"],
        "additional_skills": ["FastAPI", "Docker", "Cloud AI Platforms", "Git"],
        "accent": "#8b5cf6",
    },
    "Data Engineer": {
        "title": "Data Engineer",
        "icon": "⚙️",
        "badge": "Pipelines & Big Data",
        "description": "Build high-throughput distributed data pipelines, ETL architectures, dimensional data warehouses, and real-time streaming systems.",
        "key_skills": ["Python", "SQL", "Data Modeling", "ETL", "Apache Spark", "Data Warehousing"],
        "additional_skills": ["Apache Airflow", "Cloud Fundamentals", "Docker", "Git"],
        "accent": "#3b82f6",
    },
    "Data Analyst": {
        "title": "Data Analyst",
        "icon": "📊",
        "badge": "BI & Analytics",
        "description": "Transform raw datasets into actionable executive insights, formulate business KPIs, execute statistical A/B testing, and craft dashboards.",
        "key_skills": ["SQL", "Excel", "Python", "Data Visualization", "Exploratory Data Analysis", "Statistics"],
        "additional_skills": ["Power BI / Tableau", "Business Metrics", "Git", "A/B Testing"],
        "accent": "#0ea5e9",
    },
    "Backend Developer": {
        "title": "Backend Developer",
        "icon": "💻",
        "badge": "APIs & Distributed Systems",
        "description": "Design high-concurrency microservices, robust REST APIs, resilient relational schemas, secure authentication, and Redis caching layers.",
        "key_skills": ["Python", "Data Structures & Algorithms", "SQL", "Database Design", "REST APIs", "Authentication & Security"],
        "additional_skills": ["Redis / Caching", "Docker", "Git", "CI/CD"],
        "accent": "#10b981",
    },
}


def build_skill_proficiency_chart(
    validations: Optional[List[SkillValidation]],
    role_requirements: Optional[Dict[str, Any]] = None,
    is_dark: bool = True,
) -> Any:
    """
    Build an interactive horizontal bar chart depicting real proficiency scores
    against the 7.0/10.0 benchmark threshold line.
    """
    import plotly.graph_objects as go

    skills: List[str] = []
    scores: List[float] = []
    colors: List[str] = []
    hover_texts: List[str] = []

    # Map existing validations
    val_map: Dict[str, SkillValidation] = {}
    if validations:
        for v in validations:
            val_map[v.skill.strip().lower()] = v

    # Extract target role skills if available
    req_skills: List[str] = []
    if role_requirements:
        req_skills = role_requirements.get("core_skills", []) + role_requirements.get("additional_skills", [])

    if not req_skills and validations:
        req_skills = [v.skill for v in validations]

    if not req_skills:
        req_skills = ["Python", "SQL", "Data Modeling", "ETL", "Apache Spark", "Data Warehousing"]

    for s in req_skills:
        v = val_map.get(s.strip().lower())
        score = v.score if (v and v.score is not None) else 0.0
        skills.append(s)
        scores.append(score)

        if v and v.validated and score >= 7.0:
            colors.append("#10b981")  # Emerald green (Mastered)
            hover_texts.append(f"<b>{s}</b><br>Score: {score:.1f}/10.0<br>Status: Mastered (>= 7.0)")
        elif v and score >= 4.0:
            colors.append("#f59e0b")  # Amber (In Progress)
            hover_texts.append(f"<b>{s}</b><br>Score: {score:.1f}/10.0<br>Status: In Progress (4.0 - 6.9)")
        elif v and v.claimed:
            colors.append("#6366f1")  # Indigo (Claimed Unverified)
            hover_texts.append(f"<b>{s}</b><br>Score: {score:.1f}/10.0<br>Status: Claimed (Unverified)")
        else:
            colors.append("#ef4444" if score > 0 else "#64748b")
            hover_texts.append(f"<b>{s}</b><br>Score: {score:.1f}/10.0<br>Status: Unvalidated Gap")

    # Invert order for top-to-bottom reading
    skills = skills[::-1]
    scores = scores[::-1]
    colors = colors[::-1]
    hover_texts = hover_texts[::-1]

    bg_color = "rgba(0,0,0,0)"
    grid_color = "#334155" if is_dark else "#e2e8f0"
    text_color = "#f1f5f9" if is_dark else "#0f172a"

    fig = go.Figure()

    # Proficiency bars
    fig.add_trace(go.Bar(
        y=skills,
        x=scores,
        orientation="h",
        marker=dict(color=colors, line=dict(color="rgba(0,0,0,0)", width=0), cornerradius=6),
        hoverinfo="text",
        hovertext=hover_texts,
        text=[f"{sc:.1f}" if sc > 0 else "" for sc in scores],
        textposition="inside",
        insidetextanchor="middle",
        textfont=dict(color="#ffffff", size=11, family="Inter, sans-serif"),
        showlegend=False,
    ))

    # Threshold Line at 7.0
    fig.add_vline(
        x=7.0,
        line_width=2,
        line_dash="dash",
        line_color="#10b981" if is_dark else "#059669",
        annotation_text="Mastery (7.0)",
        annotation_position="top right",
        annotation_font=dict(size=11, color="#10b981" if is_dark else "#059669"),
    )

    fig.update_layout(
        title=dict(text="<b>Role Competency & Mastery Breakdown</b>", font=dict(size=14, color=text_color)),
        xaxis=dict(
            range=[0, 10.5],
            title="Competency Score (out of 10.0)",
            gridcolor=grid_color,
            tickvals=[0, 2, 4, 6, 7, 8, 10],
            color=text_color,
        ),
        yaxis=dict(gridcolor=grid_color, color=text_color, tickfont=dict(size=11)),
        paper_bgcolor=bg_color,
        plot_bgcolor=bg_color,
        margin=dict(l=10, r=20, t=40, b=30),
        height=max(260, len(skills) * 32),
    )
    return fig


def build_assessment_history_chart(
    progress_records: Optional[Any] = None,
    is_dark: bool = True,
) -> Any:
    """
    Build an interactive assessment trend chart displaying attempt scores over time.
    Accepts a list of ProgressRecord objects, a list of dicts, or a user_id integer.
    """
    import plotly.graph_objects as go

    if progress_records is None:
        return None

    records: List[Any] = []
    if isinstance(progress_records, int):
        try:
            from database.database import get_progress
            fetched = get_progress(progress_records)
            if isinstance(fetched, list):
                records = fetched
        except Exception:
            records = []
    elif isinstance(progress_records, (list, tuple)):
        records = list(progress_records)
    elif hasattr(progress_records, '__iter__') and not isinstance(progress_records, (str, bytes, dict)):
        try:
            records = list(progress_records)
        except Exception:
            records = []
    else:
        records = []

    if not records:
        return None

    bg_color = "rgba(0,0,0,0)"
    grid_color = "#334155" if is_dark else "#e2e8f0"
    text_color = "#f1f5f9" if is_dark else "#0f172a"

    labels: List[str] = []
    scores: List[float] = []
    colors: List[str] = []
    hover_texts: List[str] = []

    for idx, p in enumerate(records):
        skill = getattr(p, "skill", p.get("skill", "Skill") if isinstance(p, dict) else "Skill")
        raw_score = getattr(p, "score", p.get("score", 0.0) if isinstance(p, dict) else 0.0)
        try:
            score = float(raw_score) if raw_score is not None else 0.0
        except (ValueError, TypeError):
            score = 0.0

        raw_status = getattr(p, "status", p.get("status", "in_progress") if isinstance(p, dict) else "in_progress")
        status_str = str(raw_status).replace("_", " ").title()
        completed = bool(getattr(p, "completed", p.get("completed", False) if isinstance(p, dict) else False))

        lbl = f"#{idx + 1} {skill}"
        labels.append(lbl)
        scores.append(score)
        color = "#10b981" if score >= 7.0 else ("#f59e0b" if score >= 4.0 else "#ef4444")
        colors.append(color)
        hover_texts.append(
            f"<b>Attempt #{idx + 1}: {skill}</b><br>"
            f"Score: {score:.1f}/10.0<br>"
            f"Status: {status_str}<br>"
            f"Mastered: {'Yes' if (completed or score >= 7.0) else 'No'}"
        )

    fig = go.Figure()

    # Line trace
    fig.add_trace(go.Scatter(
        x=labels,
        y=scores,
        mode="lines+markers",
        line=dict(color="#6366f1", width=3, shape="spline"),
        marker=dict(size=10, color=colors, line=dict(color="#ffffff", width=2)),
        hoverinfo="text",
        hovertext=hover_texts,
        showlegend=False,
    ))

    # Threshold horizontal line at 7.0
    fig.add_hline(
        y=7.0,
        line_width=1.5,
        line_dash="dot",
        line_color="#10b981",
        annotation_text="Mastery Benchmark (7.0)",
        annotation_position="bottom right",
        annotation_font=dict(size=10, color="#10b981"),
    )

    fig.update_layout(
        title=dict(text="<b>Assessment Performance Progression</b>", font=dict(size=14, color=text_color)),
        xaxis=dict(gridcolor=grid_color, color=text_color, tickangle=-25),
        yaxis=dict(range=[0, 10.5], gridcolor=grid_color, color=text_color, title="Score (out of 10.0)"),
        paper_bgcolor=bg_color,
        plot_bgcolor=bg_color,
        margin=dict(l=10, r=20, t=40, b=50),
        height=280,
    )
    return fig



# ============================================================================
# Course UI Badges & Formatting Helpers
# ============================================================================

def get_platform_badge_style(platform: str) -> str:
    """Return CSS style string for a platform pill badge."""
    p_lower = platform.lower()
    base = "display: inline-flex; align-items: center; font-weight: 700; letter-spacing: 0.03em; border-radius: 6px; padding: 3px 8px; font-size: 0.74rem;"
    if "deeplearning" in p_lower:
        return base + " background: rgba(139, 92, 246, 0.22); color: #c084fc; border: 1px solid rgba(139, 92, 246, 0.45);"
    elif "coursera" in p_lower:
        return base + " background: rgba(59, 130, 246, 0.22); color: #60a5fa; border: 1px solid rgba(59, 130, 246, 0.45);"
    elif "freecodecamp" in p_lower:
        return base + " background: rgba(16, 185, 129, 0.22); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.45);"
    elif "hugging" in p_lower:
        return base + " background: rgba(245, 158, 11, 0.22); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.45);"
    elif "microsoft" in p_lower:
        return base + " background: rgba(14, 165, 233, 0.22); color: #38bdf8; border: 1px solid rgba(14, 165, 233, 0.45);"
    elif "google" in p_lower:
        return base + " background: rgba(239, 68, 68, 0.22); color: #f87171; border: 1px solid rgba(239, 68, 68, 0.45);"
    elif "udemy" in p_lower:
        return base + " background: rgba(236, 72, 153, 0.22); color: #f472b6; border: 1px solid rgba(236, 72, 153, 0.45);"
    return base + " background: rgba(100, 116, 139, 0.22); color: #e2e8f0; border: 1px solid rgba(100, 116, 139, 0.45);"


def get_difficulty_badge_style(difficulty: str) -> str:
    """Return CSS style string for difficulty level."""
    d_lower = difficulty.lower()
    base = "display: inline-flex; align-items: center; font-weight: 700; letter-spacing: 0.03em; border-radius: 6px; padding: 3px 8px; font-size: 0.74rem;"
    if "beginner" in d_lower:
        return base + " background: rgba(16, 185, 129, 0.18); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.4);"
    elif "intermediate" in d_lower:
        return base + " background: rgba(245, 158, 11, 0.18); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.4);"
    elif "advanced" in d_lower:
        return base + " background: rgba(239, 68, 68, 0.18); color: #f87171; border: 1px solid rgba(239, 68, 68, 0.4);"
    return base + " background: rgba(100, 116, 139, 0.18); color: #e2e8f0; border: 1px solid rgba(100, 116, 139, 0.4);"
