"""Interactive Skill Dependency DAG Graph Visualizer using Plotly."""
from typing import List, Dict, Any, Optional, Tuple, Set
import plotly.graph_objects as go

from models.schemas import SkillGap, SkillValidation, ProgressRecord
from tools.skill_tools import get_role_requirements, canonicalize_skill


# Canonical dependency relationships for curriculum graph construction
SKILL_DEPENDENCY_EDGES: List[Tuple[str, str]] = [
    ("Python", "Data Modeling"),
    ("Python", "FastAPI"),
    ("Python", "PySpark"),
    ("Python", "Machine Learning"),
    ("SQL", "Data Modeling"),
    ("SQL", "Data Warehousing"),
    ("SQL", "ETL"),
    ("Data Modeling", "Data Warehousing"),
    ("Data Modeling", "ETL"),
    ("ETL", "PySpark"),
    ("ETL", "Airflow"),
    ("Linux", "Docker"),
    ("Linux", "Git"),
    ("Git", "CI/CD"),
    ("Docker", "Kubernetes"),
    ("Docker", "CI/CD"),
    ("Docker", "AWS"),
    ("PySpark", "Kafka"),
    ("PySpark", "AWS"),
    ("FastAPI", "Docker"),
    ("FastAPI", "GraphQL"),
    ("Machine Learning", "Deep Learning"),
    ("Machine Learning", "MLOps"),
    ("Deep Learning", "LLMs"),
    ("Deep Learning", "Computer Vision"),
    ("PostgreSQL", "Data Warehousing"),
    ("Redis", "FastAPI"),
    ("Kubernetes", "AWS"),
]

# Hierarchical levels for DAG layer positioning
SKILL_LEVEL_MAP: Dict[str, int] = {
    "Python": 0, "SQL": 0, "Linux": 0, "Git": 0, "HTML/CSS": 0, "JavaScript": 0,
    "Data Modeling": 1, "FastAPI": 1, "PostgreSQL": 1, "Docker": 1, "REST APIs": 1, "OOP": 1, "React": 1, "Node.js": 1,
    "ETL": 2, "Data Warehousing": 2, "PySpark": 2, "Machine Learning": 2, "Redis": 2, "Kubernetes": 2, "CI/CD": 2, "GraphQL": 2,
    "Airflow": 3, "Kafka": 3, "AWS": 3, "Deep Learning": 3, "MLOps": 3, "System Design": 3, "Terraform": 3,
    "LLMs": 4, "Computer Vision": 4, "Data Governance": 4,
}


def build_skill_dependency_figure(
    target_role: str,
    skill_gaps: Optional[List[SkillGap]] = None,
    validations: Optional[List[SkillValidation]] = None,
    progress: Optional[List[ProgressRecord]] = None,
) -> go.Figure:
    """
    Build an interactive, aesthetic Plotly DAG graph visualizing the skill hierarchy,
    prerequisite edges, and learner mastery status.
    """
    role_req = get_role_requirements(target_role) or {}
    core_skills = role_req.get("core_skills", ["Python", "SQL", "Data Modeling", "ETL", "PySpark", "Airflow", "Data Warehousing"])
    additional_skills = role_req.get("additional_skills", ["Docker", "AWS", "Kafka", "Git", "Linux", "CI/CD"])
    all_role_skills = list(dict.fromkeys(core_skills + additional_skills))

    # Determine status of each skill
    val_map: Dict[str, SkillValidation] = {}
    if validations:
        for v in validations:
            val_map[canonicalize_skill(v.skill)] = v

    prog_map: Dict[str, ProgressRecord] = {}
    if progress:
        for p in progress:
            prog_map[canonicalize_skill(p.skill)] = p

    gap_map: Dict[str, SkillGap] = {}
    if skill_gaps:
        for g in skill_gaps:
            gap_map[canonicalize_skill(g.skill)] = g

    # Build node attributes
    nodes_in_graph = [s for s in all_role_skills if s in SKILL_LEVEL_MAP or canonicalize_skill(s) in SKILL_LEVEL_MAP]
    if not nodes_in_graph:
        nodes_in_graph = all_role_skills

    # Assign coordinates based on hierarchy levels
    level_buckets: Dict[int, List[str]] = {}
    for skill in nodes_in_graph:
        lvl = SKILL_LEVEL_MAP.get(skill, SKILL_LEVEL_MAP.get(canonicalize_skill(skill), 2))
        level_buckets.setdefault(lvl, []).append(skill)

    node_x: List[float] = []
    node_y: List[float] = []
    node_colors: List[str] = []
    node_texts: List[str] = []
    node_hover: List[str] = []
    node_names: List[str] = []
    node_symbols: List[str] = []
    node_sizes: List[int] = []

    pos_map: Dict[str, Tuple[float, float]] = {}

    for lvl, skills in sorted(level_buckets.items()):
        count = len(skills)
        for idx, skill in enumerate(skills):
            x = float(lvl) * 2.5
            y = (idx - (count - 1) / 2.0) * 1.8
            pos_map[skill] = (x, y)
            pos_map[canonicalize_skill(skill)] = (x, y)

            canon = canonicalize_skill(skill)
            val = val_map.get(canon)
            prog = prog_map.get(canon)
            gap = gap_map.get(canon)

            # Determine visual state
            if val and val.validated and (val.score or 0) >= 7.0:
                status_label = f"✅ Mastered ({val.score:.1f}/10)"
                color = "#22c55e" # Emerald Green
                size = 32
                symbol = "circle"
            elif prog and (prog.status == "in_progress" or prog.completed):
                score_str = f"{prog.score:.1f}/10" if prog.score else "Started"
                status_label = f"🔄 In Progress ({score_str})"
                color = "#3b82f6" # Royal Blue
                size = 28
                symbol = "circle"
            elif val and val.claimed:
                status_label = "🟡 Claimed (Pending Quiz)"
                color = "#eab308" # Amber Yellow
                size = 28
                symbol = "diamond"
            elif gap and gap.gap == "missing":
                status_label = "🎯 Missing Core Gap"
                color = "#ef4444" # Crimson Red
                size = 26
                symbol = "square"
            else:
                status_label = "⚪ Target Skill"
                color = "#94a3b8" # Slate Grey
                size = 24
                symbol = "circle"

            node_x.append(x)
            node_y.append(y)
            node_colors.append(color)
            node_texts.append(f"<b>{skill}</b>")
            node_names.append(skill)
            node_sizes.append(size)
            node_symbols.append(symbol)

            prereqs = [e[0] for e in SKILL_DEPENDENCY_EDGES if canonicalize_skill(e[1]) == canon and e[0] in pos_map]
            prereq_str = ", ".join(prereqs) if prereqs else "None (Foundational)"

            hover = (
                f"<b>Skill:</b> {skill}<br>"
                f"<b>Status:</b> {status_label}<br>"
                f"<b>Role Track:</b> {target_role}<br>"
                f"<b>Curriculum Level:</b> Level {lvl}<br>"
                f"<b>Prerequisites:</b> {prereq_str}"
            )
            node_hover.append(hover)

    # Build Edges (Lines & Directional Arrows)
    edge_x: List[Optional[float]] = []
    edge_y: List[Optional[float]] = []

    for src, dst in SKILL_DEPENDENCY_EDGES:
        if (src in pos_map or canonicalize_skill(src) in pos_map) and (dst in pos_map or canonicalize_skill(dst) in pos_map):
            p_src = pos_map.get(src, pos_map.get(canonicalize_skill(src)))
            p_dst = pos_map.get(dst, pos_map.get(canonicalize_skill(dst)))
            if p_src and p_dst:
                edge_x.extend([p_src[0], p_dst[0], None])
                edge_y.extend([p_src[1], p_dst[1], None])

    # Plotly Figure Construction
    fig = go.Figure()

    # Edge trace
    fig.add_trace(go.Scatter(
        x=edge_x,
        y=edge_y,
        line=dict(width=2, color="#64748b"),
        hoverinfo="none",
        mode="lines",
        showlegend=False,
    ))

    # Node trace
    fig.add_trace(go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        text=node_texts,
        textposition="top center",
        textfont=dict(size=12, color="#f8fafc", family="Arial, sans-serif"),
        hoverinfo="text",
        hovertext=node_hover,
        marker=dict(
            showscale=False,
            color=node_colors,
            size=node_sizes,
            symbol=node_symbols,
            line=dict(width=2, color="#0f172a"),
        ),
        showlegend=False,
    ))

    fig.update_layout(
        title=dict(
            text=f"🗺️ <b>Interactive Skill Prerequisite & Mastery DAG</b> — {target_role}",
            x=0.02,
            font=dict(size=18, color="#f8fafc"),
        ),
        paper_bgcolor="rgba(15, 23, 42, 0.95)",
        plot_bgcolor="rgba(15, 23, 42, 0.95)",
        showlegend=False,
        hovermode="closest",
        margin=dict(b=40, l=40, r=40, t=60),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        height=520,
    )

    return fig
