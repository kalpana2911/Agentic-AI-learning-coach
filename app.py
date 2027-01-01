"""Streamlit Web Application for Agentic AI Personalized Learning & Skill-Gap Coach."""
import os
import datetime
import json
import streamlit as st
import sys
import importlib
from typing import Dict, Any, List, Optional

# One-time lazy fallback if running Streamlit process held stale cached schemas in memory
if "models.schemas" in sys.modules and not hasattr(sys.modules["models.schemas"], "Course"):
    importlib.reload(sys.modules["models.schemas"])

from models.schemas import (
    UserProfile,
    SkillGap,
    LearningPlan,
    Quiz,
    QuizQuestion,
    AnswerEvaluation,
    ProgressRecord,
    AdaptiveLearningDecision,
    ProgressSummary,
    SkillValidation,
    ReadinessResult,
    ProfileInsight,
    LearningResource,
    RecommendedResource,
    ResourceRecommendation,
    AgentAction,
    AgentDecisionTrace,
    NextBestAction,
    AutonomousLoopResult,
    AgentEvaluationResult,
    EvaluationMetricsSummary,
    RoleMatchScore,
    ParsedResume,
    JobDescriptionMatch,
    STARBulletSuggestion,
    Flashcard,
    FlashcardReview,
    MockInterviewQuestion,
    MockInterviewTurn,
    QuestionFeedback,
    MockInterviewFeedback,
    MockInterviewSession,
    ProjectEvidence,
    ProjectReview,
    Course,
    UserCourseProgress,
    CourseRecommendation,
)
from tools.skill_tools import get_role_requirements
from tools.learning_tools import (
    generate_learning_plan,
    adapt_learning,
    modify_learning_plan,
    record_progress,
    update_progress_history,
    calculate_progress_summary,
    initialize_skill_validations,
    calculate_readiness,
)
from tools.quiz_tools import (
    generate_quiz,
    evaluate_quiz,
    calculate_quiz_summary,
)
from tools.resource_tools import (
    get_learning_resources,
    recommend_learning_resources,
)
from tools.resume_tools import (
    parse_resume,
    extract_text_from_file,
    extract_skills_from_text,
    calculate_role_compatibility,
)
from tools.jd_tools import (
    parse_job_description,
    match_resume_to_jd,
    generate_star_bullet_suggestions,
)
from tools.graph_tools import build_skill_dependency_figure
from tools.export_tools import (
    generate_ics_calendar,
    generate_markdown_roadmap,
    generate_pdf_roadmap,
)
from tools.flashcard_tools import (
    calculate_sm2_interval,
    get_flashcards_for_topic,
    get_all_flashcards,
    review_flashcard,
)
from tools.interview_tools import (
    generate_mock_interview_questions,
    generate_interviewer_acknowledgment,
    create_mock_interview_session,
    record_candidate_answer,
    evaluate_mock_interview,
    format_interview_markdown_report,
    CURATED_INTERVIEW_BANKS,
)
import importlib
import tools.voice_tools
importlib.reload(tools.voice_tools)
from tools.voice_tools import (
    generate_interviewer_speech,
    transcribe_candidate_audio,
    generate_voice_avatar_html,
    get_interviewer_image_b64,
)
from agent.router import select_agent_action
from agent.executor import execute_agent_action
from agent.loop import run_autonomous_learning_loop
from agent.graph import (
    run_initial_analysis,
    run_assessment_progress_flow,
    run_readiness_evaluation,
    run_resource_recommendation_flow,
    run_agent_router,
    run_execute_action,
    run_autonomous_graph,
    build_autonomous_learning_graph,
    run_project_review,
)
from database.database import (
    initialize_database,
    create_user,
    get_user,
    get_user_by_name,
    update_user,
    get_or_create_user,
    save_skill_validations,
    get_skill_validations,
    save_learning_plan,
    get_latest_learning_plan,
    save_quiz_attempt,
    save_assessment_result,
    get_latest_assessment,
    save_progress,
    get_progress,
    save_adaptive_decision,
    get_latest_adaptive_decision,
    save_readiness_result,
    get_latest_readiness,
    save_resource_recommendation,
    get_latest_resource_recommendation,
    save_agent_action,
    get_latest_agent_action,
    save_project_review,
    get_latest_project_review,
    get_agent_action_history,
    save_autonomous_run,
    get_autonomous_runs,
    save_agent_evaluation,
    save_agent_evaluations_batch,
    get_agent_evaluations,
    save_flashcard_progress,
    get_flashcard_progress,
    save_jd_match,
    get_latest_jd_match,
    save_mock_interview,
    get_mock_interviews,
    get_mock_interview_by_id,
    get_latest_mock_interview,
    get_mcp_tool_logs,
    DEFAULT_DB_PATH,
    list_courses,
    get_course,
    save_user_course_progress,
    get_user_course_progress,
    get_user_completed_courses,
    save_user_course_recommendations,
    get_saved_course_recommendations,
    seed_courses_catalog,
)
from evaluation import (
    run_all_evaluations,
    calculate_evaluation_metrics,
    get_evaluation_scenarios,
    generate_evaluation_report,
)
import importlib
import utils.ui_helpers
importlib.reload(utils.ui_helpers)
from utils.ui_helpers import (
    parse_comma_separated_skills,
    validate_profile_inputs,
    format_skill_gap_table,
    format_progress_table,
    format_readiness_display,
    ROLE_CATALOG,
    build_skill_proficiency_chart,
    build_assessment_history_chart,
    get_platform_badge_style,
    get_difficulty_badge_style,
)
from tools.course_tools import (
    get_all_courses_catalog,
    recommend_courses_for_learner,
    filter_and_sort_courses,
    generate_ai_course_guidance,
)
from utils.version import APP_NAME, APP_VERSION, APP_DESCRIPTION
from utils.health import get_application_health
from utils.theme import (
    THEME_DARK,
    THEME_LIGHT,
    AVAILABLE_THEMES,
    get_theme_palette,
    get_theme_css,
    normalize_theme,
)


# ============================================================================
# 1. Page Configuration & Global Styling
# ============================================================================
st.set_page_config(
    page_title="AI Personalized Learning & Skill-Gap Coach",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Initialize SQLite Database tables
initialize_database()


# ============================================================================
# 2. Session State Initialization
# ============================================================================
def init_session_state():
    defaults = {
        "user_id": None,
        "user_profile": None,
        "role_requirements": None,
        "known_skills": None,
        "skill_gaps": None,
        "profile_insight": None,
        "learning_plan": None,
        "current_topic": "ETL",
        "resource_recommendation": None,
        "selected_action": None,
        "quiz": None,
        "user_answers": {},
        "assessment_result": None,
        "adaptive_decision": None,
        "progress": [],
        "progress_summary": None,
        "skill_validations": [],
        "readiness_result": None,
        "quiz_submitted": False,
        "autonomous_mode": False,
        "loop_iteration": 0,
        "actions_executed": [],
        "loop_stop_reason": None,
        "visited_actions": [],
        "autonomous_result": None,
        "evaluation_results": None,
        "evaluation_metrics": None,
        "parsed_resume": None,
        "resume_filename": None,
        "jd_text": "",
        "jd_text_area_input": "",
        "jd_match_result": None,
        "active_flashcard_idx": 0,
        "flashcard_flipped": False,
        "flashcard_topic_filter": "All Topics",
        "flashcard_deck": [],
        "mock_interview_session": None,
        "mock_interview_last_remark": None,
        "mock_interview_ans_input": "",
        "active_view": "dashboard",
        "form_name": "",
        "form_skills": "",
        "form_exp": None,
        "form_role": None,
        "form_hours": 2.0,
        "form_weeks": 8,
        "app_theme": "dark",
        "project_review_repo": "https://github.com/rahul-data/spark-sales-pipeline",
        "project_review_skill": "Apache Spark",
        "project_review": None,
        "project_evidence": None,
        "courses_search_query": "",
        "courses_filter_difficulty": "All",
        "courses_filter_free": "All",
        "courses_filter_category": "All",
        "courses_filter_platform": "All",
        "courses_sort_by": "Relevance",
        "courses_selected_skill": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


init_session_state()

# Apply Dynamic Appearance Theme (Dark / Light Mode)
_cur_theme = st.session_state.get("app_theme", "dark")
_theme_css = get_theme_css(_cur_theme)
if hasattr(st, "html"):
    st.html(_theme_css)
else:
    st.markdown(_theme_css, unsafe_allow_html=True)

AVAILABLE_ROLES = [
    "Data Engineer",
    "Data Analyst",
    "ML Engineer",
    "Backend Developer",
    "AI Engineer",
]


def run_and_save_profile_analysis(profile: UserProfile):
    """Execute complete profile analysis workflow and persist state to SQLite."""
    with st.spinner("Analyzing profile, assessing skill gaps, and generating personalized roadmap..."):
        try:
            # Run initial LangGraph analysis workflow
            final_state = run_initial_analysis(profile)

            st.session_state.user_profile = profile
            st.session_state.role_requirements = final_state.get("role_requirements")
            st.session_state.known_skills = final_state.get("known_skills")
            st.session_state.skill_gaps = final_state.get("skill_gaps")
            st.session_state.profile_insight = final_state.get("profile_insight")
            st.session_state.learning_plan = final_state.get("learning_plan")

            # Initialize skill validations & initial readiness
            validations = initialize_skill_validations(
                user_profile=profile,
                role_requirements=st.session_state.role_requirements,
                progress_records=st.session_state.progress,
                existing_validations=st.session_state.skill_validations,
            )
            st.session_state.skill_validations = validations

            summary = calculate_progress_summary(st.session_state.progress)
            st.session_state.progress_summary = summary

            readiness = calculate_readiness(
                target_role=profile.target_role,
                role_requirements=st.session_state.role_requirements,
                progress_records=st.session_state.progress,
                skill_validations=validations,
            )
            st.session_state.readiness_result = readiness

            # Set default topic to first missing skill
            missing_skills = [
                g.skill for g in (st.session_state.skill_gaps or []) if g.gap == "missing"
            ]
            st.session_state.current_topic = missing_skills[0] if missing_skills else "ETL"

            # Generate initial resource recommendations for focus topic
            rec_state = run_resource_recommendation_flow(
                topic=st.session_state.current_topic,
                user_profile=profile,
                role_requirements=st.session_state.role_requirements,
                skill_gaps=st.session_state.skill_gaps,
                progress=st.session_state.progress,
            )
            st.session_state.resource_recommendation = rec_state.get("resource_recommendation")

            # Compute initial Agent Action decision
            agent_state_ctx: Dict[str, Any] = {
                "user_profile": profile,
                "role_requirements": st.session_state.role_requirements,
                "skill_gaps": st.session_state.skill_gaps,
                "progress": st.session_state.progress,
                "skill_validations": validations,
                "current_topic": st.session_state.current_topic,
            }
            action_decision = select_agent_action(agent_state_ctx)
            st.session_state.selected_action = action_decision

            # Persist to SQLite Database
            user_id = get_or_create_user(profile)
            st.session_state.user_id = user_id
            save_skill_validations(user_id, validations)
            if st.session_state.learning_plan:
                save_learning_plan(user_id, st.session_state.learning_plan)
            if st.session_state.readiness_result:
                save_readiness_result(user_id, st.session_state.readiness_result)
            if st.session_state.resource_recommendation:
                save_resource_recommendation(user_id, st.session_state.resource_recommendation)
            if st.session_state.selected_action:
                save_agent_action(user_id, st.session_state.selected_action)

            st.success(f"Profile analyzed and saved to SQLite for {profile.name} (ID: {user_id})!")
        except Exception as e:
            st.error(f"Error during profile analysis: {str(e)}")


# ============================================================================
# ============================================================================
# 3. Candidate Profile & Resume Intelligence Component (Full-Width Main View)
# ============================================================================
def render_resume_and_profile_section():
    """
    Renders Resume Ingestion and Candidate Profile Form directly within
    the Dashboard & Profile tab in a modern, full-width 2-column card.
    """
    with st.container(border=True):
        st.markdown("### 👤 Candidate Profile & Resume Intelligence")
        col_res, col_form = st.columns([1, 1], gap="large")

        with col_res:
            st.markdown("#### 📄 Upload Resume")
            st.caption("Upload your resume for automatic skill extraction and role compatibility analysis.")
            uploaded_resume_file = st.file_uploader(
                "Upload Resume (PDF, DOCX, TXT)",
                type=["pdf", "docx", "txt", "md"],
                key="resume_uploader_main",
                help="Upload your resume for automatic skill extraction and role compatibility analysis.",
            )
            if uploaded_resume_file is not None:
                if (
                    st.session_state.get("resume_filename") != uploaded_resume_file.name
                    or st.session_state.get("parsed_resume") is None
                ):
                    with st.spinner("Extracting text, analyzing skills, and scoring benchmark alignment..."):
                        parsed = parse_resume(
                            file_bytes=uploaded_resume_file.getvalue(),
                            filename=uploaded_resume_file.name,
                            use_llm=True,
                        )
                        st.session_state.parsed_resume = parsed
                        st.session_state.resume_filename = uploaded_resume_file.name
                        st.session_state.form_name = parsed.name
                        st.session_state.form_skills = ", ".join(parsed.skills)
                        st.session_state.form_exp = parsed.experience_level
                        role_to_use = st.session_state.get("form_role") or parsed.recommended_role or "Data Analyst"
                        st.session_state.form_role = role_to_use

                        # Immediately generate initial profile and skill gaps so learner sees results instantly
                        is_val, _, auto_prof = validate_profile_inputs(
                            name=parsed.name or "Learner",
                            skills_str=", ".join(parsed.skills) if parsed.skills else "Python, SQL",
                            experience=parsed.experience_level if parsed.experience_level not in ("Not Available", None, "") else "Fresher",
                            target_role=role_to_use,
                            study_hours=2.0,
                            duration_weeks=8,
                        )
                        if is_val and auto_prof:
                            run_and_save_profile_analysis(auto_prof)

                if st.session_state.get("parsed_resume"):
                    res: ParsedResume = st.session_state.parsed_resume
                    st.success(f"✅ **{res.name}** ({res.experience_level})")
                    best_match_pct = res.role_match_scores[0].match_percentage if res.role_match_scores else 0.0
                    st.caption(f"🎯 **Best Fit**: `{res.recommended_role}` ({best_match_pct:.0f}% match)")
                    if res.skills:
                        st.markdown(f"**Extracted Skills ({len(res.skills)})**:")
                        if len(res.skills) <= 8:
                            st.caption(", ".join(res.skills))
                        else:
                            st.caption(", ".join(res.skills[:8]) + f" ... (+{len(res.skills) - 8} more)")
                            with st.expander("🔍 View All Extracted Skills", expanded=False):
                                st.write(", ".join(res.skills))

                    col_btn1, col_btn2 = st.columns(2)
                    with col_btn1:
                        if st.button("📝 Apply to Form", width="stretch", key="btn_apply_resume_to_form"):
                            st.session_state.form_name = res.name
                            st.session_state.form_skills = ", ".join(res.skills)
                            st.session_state.form_exp = res.experience_level
                            st.session_state.form_role = res.recommended_role
                            st.rerun()
                    with col_btn2:
                        if st.button("🚀 Analyze Now", type="primary", width="stretch", key="btn_analyze_resume_now"):
                            is_valid, err_msg, profile = validate_profile_inputs(
                                name=res.name,
                                skills_str=", ".join(res.skills),
                                experience=res.experience_level,
                                target_role=res.recommended_role,
                                study_hours=2.0,
                                duration_weeks=8,
                            )
                            if is_valid and profile:
                                st.session_state.form_name = res.name
                                st.session_state.form_skills = ", ".join(res.skills)
                                st.session_state.form_exp = res.experience_level
                                st.session_state.form_role = res.recommended_role
                                run_and_save_profile_analysis(profile)
                                st.rerun()
                            else:
                                st.error(err_msg)

        with col_form:
            st.markdown("#### ✏️ Candidate Details")
            has_resume = st.session_state.get("parsed_resume") is not None
            has_profile = st.session_state.get("user_profile") is not None

            if has_resume:
                st.caption(f"✨ *Details populated from resume: `{st.session_state.get('resume_filename', 'resume')}`*")
            elif has_profile:
                st.caption(f"✨ *Loaded saved profile for: `{st.session_state.user_profile.name}`*")
            else:
                st.caption("Enter candidate details or upload a resume on the left.")

            default_name = st.session_state.get("form_name") or (
                st.session_state.user_profile.name if st.session_state.user_profile else ""
            )
            default_skills = st.session_state.get("form_skills") or (
                ", ".join(st.session_state.user_profile.current_skills)
                if st.session_state.user_profile else ""
            )
            default_exp = st.session_state.get("form_exp") or (
                st.session_state.user_profile.experience if st.session_state.user_profile else ""
            )
            if default_exp in ("Not Available", None):
                default_exp = ""
            default_role = st.session_state.get("form_role") or (
                st.session_state.user_profile.target_role if st.session_state.user_profile else None
            )

            with st.form(key="profile_form"):
                f_c1, f_c2 = st.columns(2)
                with f_c1:
                    name_input = st.text_input(
                        "Full Name",
                        value=default_name,
                        placeholder="Candidate Full Name",
                        help="Candidate name extracted from resume or entered manually.",
                    )
                with f_c2:
                    experience_input = st.text_input(
                        "Experience Level",
                        value=default_exp,
                        placeholder="e.g. Fresher, Junior (1-2 yrs)",
                        help="Experience level extracted from resume or entered manually.",
                    )

                skills_input = st.text_area(
                    "Current Skills (comma-separated)",
                    value=default_skills,
                    placeholder="Skills extracted from resume (e.g. Python, SQL, Docker)",
                    help="Technical skills extracted from resume.",
                    height=75,
                )

                f_c3, f_c4, f_c5 = st.columns(3)
                with f_c3:
                    role_index = AVAILABLE_ROLES.index(default_role) if (default_role and default_role in AVAILABLE_ROLES) else None
                    target_role_input = st.selectbox(
                        "Target Role",
                        AVAILABLE_ROLES,
                        index=role_index,
                        placeholder="Select target role...",
                        help="Choose the technical career role you are targeting.",
                    )
                with f_c4:
                    study_hours_input = st.number_input(
                        "Study Hours / Day",
                        min_value=0.5,
                        max_value=16.0,
                        value=float(st.session_state.user_profile.study_hours_per_day) if st.session_state.user_profile else 2.0,
                        step=0.5,
                        help="Daily study commitment.",
                    )
                with f_c5:
                    duration_weeks_input = st.number_input(
                        "Target Duration (Wks)",
                        min_value=1,
                        max_value=52,
                        value=int(st.session_state.user_profile.target_duration_weeks) if st.session_state.user_profile else 8,
                        step=1,
                        help="Planned study duration in weeks.",
                    )

                analyze_btn = st.form_submit_button("🚀 Analyze My Profile", type="primary", width="stretch")

            if analyze_btn:
                is_valid, err_msg, profile = validate_profile_inputs(
                    name=name_input,
                    skills_str=skills_input,
                    experience=experience_input,
                    target_role=target_role_input,
                    study_hours=study_hours_input,
                    duration_weeks=duration_weeks_input,
                )

                if not is_valid:
                    st.error(err_msg)
                else:
                    st.session_state.form_name = name_input
                    st.session_state.form_skills = skills_input
                    st.session_state.form_exp = experience_input
                    st.session_state.form_role = target_role_input
                    run_and_save_profile_analysis(profile)
                    st.rerun()

# ============================================================================
# 4. Main Page Header & Direct Mode Navigation
# ============================================================================
col_hdr_main, col_hdr_actions = st.columns([3.2, 1.8], vertical_alignment="center")
with col_hdr_main:
    st.markdown(
        """
        <div style="margin-bottom: 2px;">
            <div style="font-size: 1.85rem; font-weight: 800; color: #f8fafc; letter-spacing: -0.02em; line-height: 1.25;">
                🎓 AI Personalized Learning & Skill-Gap Coach
            </div>
            <div style="font-size: 0.88rem; color: #94a3b8; line-height: 1.4; margin-top: 4px;">
                Agentic AI System &bull; Deterministic Skill Gaps &bull; Adaptive Curriculum &bull; Validated Role Readiness &bull; AI Mock Interviewer
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col_hdr_actions:
    top_c1, top_c2 = st.columns([1, 1], vertical_alignment="center")
    with top_c1:
        with st.popover("⚙️ Settings", width="stretch"):
            st.markdown("#### 🎨 Appearance & Settings")
            cur_theme = st.session_state.get("app_theme", "dark")
            theme_idx = 0 if cur_theme == "dark" else 1
            selected_theme = st.radio(
                "Appearance Theme",
                options=["🌙 Dark Mode", "☀️ Light Mode"],
                index=theme_idx,
                horizontal=True,
                key="app_theme_radio_selector",
            )
            new_theme = "dark" if "Dark" in selected_theme else "light"
            if new_theme != cur_theme:
                st.session_state.app_theme = new_theme
                st.rerun()

            st.markdown("---")
            # System Status
            app_health = get_application_health()
            if app_health["status"] == "healthy":
                st.success("🟢 System Online & Healthy", icon="✅")
            else:
                st.warning("🟡 System Config Notice", icon="⚠️")

            st.markdown("---")
            # About & Architecture
            with st.expander("📘 About & Architecture", expanded=False):
                st.markdown(f"**{APP_NAME}**")
                st.markdown(f"**Version**: `{APP_VERSION}`")
                st.markdown("**Tests**: `253+ Tests Passing (100%)`")
                st.markdown("**Architecture**: `Observe → Decide → Select Tool → Execute → Assess → Adapt → Track → Persist`")
                st.markdown("**Core Logic**: `100% Deterministic (Zero-LLM Routing & Prereq Safety)`")
                st.markdown("**Persistence**: `SQLite ACID Batch Transactions`")

            # Download User Manual PDF
            manual_pdf_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "AI_Learning_Coach_User_Manual.pdf")
            if os.path.exists(manual_pdf_path):
                with open(manual_pdf_path, "rb") as pdf_file:
                    st.download_button(
                        label="📥 Download User Manual (PDF)",
                        data=pdf_file.read(),
                        file_name="AI_Learning_Coach_User_Manual.pdf",
                        mime="application/pdf",
                        help="Download the official 6-page comprehensive user manual and architecture guide.",
                        width="stretch",
                    )

            st.markdown("---")
            # Autonomous Mode Toggle
            auto_toggle = st.toggle(
                "Enable Autonomous Mode",
                value=bool(st.session_state.get("autonomous_mode", False)),
                key="autonomous_mode_toggle_settings",
                help="When enabled, the closed-loop autonomous learning agent orchestrates curriculum, study resources, assessment prep, and readiness tracking automatically.",
            )
            st.session_state.autonomous_mode = auto_toggle

    with top_c2:
        if st.session_state.get("active_view") == "mock_interview":
            if st.button("⬅️ Dashboard", type="secondary", width="stretch", key="hdr_back_to_dashboard_btn"):
                st.session_state.active_view = "dashboard"
                st.rerun()
        else:
            if st.button("🎙️ AI Interview", type="primary", width="stretch", key="hdr_open_mock_interview_btn"):
                st.session_state.active_view = "mock_interview"
                st.rerun()

# ============================================================================
# 5. AI Mock Interview Screen Renderer
# ============================================================================
def render_mock_interview_screen():
    st.subheader("🎙️ Interactive AI Technical & Behavioral Mock Interviewer")
    st.caption("Realistic, human-like technical and scenario interview simulation. The AI asks one question at a time, listens to your answers, and provides a comprehensive Staff-Engineer debrief scorecard upon completion.")

    # 1. State check
    current_session: Optional[MockInterviewSession] = st.session_state.get("mock_interview_session")

    # --- VIEW MODE A: Interview Setup ---
    if current_session is None:
        st.markdown("### 🎯 Configure Your Mock Interview")

        col_banner_img, col_setup_ctrl = st.columns([1, 2])
        with col_banner_img:
            img_b64 = get_interviewer_image_b64()
            if img_b64:
                is_light = st.session_state.get("app_theme") == "light"
                b_bg = "linear-gradient(135deg, #ffffff, #f1f5f9)" if is_light else "linear-gradient(135deg, #1e293b, #0f172a)"
                b_border = "#2563eb" if is_light else "#3b82f6"
                b_shadow = "0 4px 18px rgba(37, 99, 235, 0.12)" if is_light else "0 8px 24px rgba(0,0,0,0.4)"
                b_title = "#0f172a" if is_light else "#f8fafc"
                b_sub = "#475569" if is_light else "#94a3b8"

                banner_card_html = (
                    f'<div style="background: {b_bg}; border: 2px solid {b_border}; border-radius: 14px; padding: 12px; text-align: center; box-shadow: {b_shadow};">'
                    f'<img src="data:image/png;base64,{img_b64}" style="width: 100%; max-height: 240px; object-fit: cover; border-radius: 10px; margin-bottom: 10px;" alt="AI Interviewer" />'
                    f'<div style="font-weight: 700; color: {b_title}; font-size: 1.05rem;">Senior Technical Hiring Lead</div>'
                    f'<div style="color: {b_sub}; font-size: 0.82rem;">Staff Architect & AI Hiring Panel</div>'
                    f'</div>'
                )
                if hasattr(st, "html"):
                    st.html(banner_card_html)
                else:
                    st.markdown(banner_card_html, unsafe_allow_html=True)
            else:
                st.info("🎙️ **AI Voice Interviewer Active**\n\nSpeak naturally via microphone for human-like conversational practice.")

        with col_setup_ctrl:
            col_cfg1, col_cfg2 = st.columns(2)
            with col_cfg1:
                prof_role = st.session_state.user_profile.target_role if st.session_state.user_profile else "Data Engineer"
                role_idx = AVAILABLE_ROLES.index(prof_role) if prof_role in AVAILABLE_ROLES else 0
                sel_role = st.selectbox("Target Career Role", AVAILABLE_ROLES, index=role_idx, key="mock_int_role_sel")
            with col_cfg2:
                prof_exp = st.session_state.user_profile.experience if st.session_state.user_profile else "Mid-Level"
                diff_options = ["Junior (1-2 yrs)", "Mid-Level (3-5 yrs)", "Senior (5+ yrs)"]
                diff_idx = 1 if "Mid" in prof_exp else (0 if "Fresh" in prof_exp or "Jun" in prof_exp else 2)
                sel_diff = st.selectbox("Interview Difficulty Tier", diff_options, index=diff_idx, key="mock_int_diff_sel")

            topic_options = [
                "Full Role Interview",
                "ETL & Data Pipelines",
                "SQL & Data Warehousing",
                "PySpark & Distributed Systems",
                "Model Deployment & MLOps",
                "REST APIs & Microservices",
                "RAG & Vector Databases",
                "System Design & Architecture",
                "Behavioral & Incident Scenarios (STAR)",
            ]
            sel_topic = st.selectbox("Interview Focus Topic", topic_options, index=0, key="mock_int_topic_sel")

            sel_num_q = st.slider("Number of Questions (1 - 10)", min_value=1, max_value=10, value=3, step=1, key="mock_int_num_q")

            if st.session_state.user_profile:
                st.caption(f"👤 Candidate: **{st.session_state.user_profile.name}** | Skills: `{', '.join(st.session_state.user_profile.current_skills[:6])}`...")

            start_btn = st.button("🚀 Begin AI Mock Interview Session", type="primary", width="stretch", key="render_begin_mock_int_btn")
            if start_btn:
                with st.spinner("🤖 AI Interviewer preparing realistic questions for your session..."):
                    cand_skills = st.session_state.user_profile.current_skills if st.session_state.user_profile else None
                    uid = st.session_state.user_id or (get_or_create_user(st.session_state.user_profile) if st.session_state.user_profile else None)
                    new_session = create_mock_interview_session(
                        target_role=sel_role,
                        focus_topic=sel_topic,
                        difficulty=sel_diff,
                        num_questions=sel_num_q,
                        user_id=uid,
                        candidate_skills=cand_skills,
                        use_llm=True,
                    )
                    st.session_state.mock_interview_session = new_session
                    st.session_state.mock_interview_last_remark = None
                    st.session_state.active_view = "mock_interview"
                    st.rerun()

    # --- VIEW MODE B: Active Question-by-Question Interview ---
    elif not current_session.is_completed:
        q_idx = current_session.current_question_idx
        total_q = len(current_session.questions)
        curr_q = current_session.questions[q_idx]
        ans_key = f"mock_answer_input_q_{q_idx}"

        # Top status bar & progress
        progress_val = q_idx / total_q
        st.progress(progress_val, text=f"Question {q_idx + 1} of {total_q} ({int(progress_val * 100)}% Completed)")

        avatar_html = generate_voice_avatar_html(
            interviewer_name="Senior Technical Hiring Lead",
            role_title=f"Staff Interviewer for {current_session.target_role}",
            is_speaking=True,
            theme=st.session_state.get("app_theme", "dark"),
        )
        if hasattr(st, "html"):
            st.html(avatar_html)
        else:
            st.markdown(avatar_html, unsafe_allow_html=True)

        # Spoken text prompt (acknowledgment of previous answer + current question)
        if current_session.turns and q_idx > 0:
            last_turn = current_session.turns[-1]
            if last_turn.interviewer_remark:
                st.success(f"💬 **Interviewer**: *\"{last_turn.interviewer_remark}\"*")
                speech_script = f"{last_turn.interviewer_remark} Now, for Question {q_idx + 1}: {curr_q.question_text}"
            else:
                speech_script = f"Question {q_idx + 1}: {curr_q.question_text}"
        else:
            speech_script = f"Welcome to your mock interview for {current_session.target_role}. Let's begin with Question 1: {curr_q.question_text}"

        # Auto-play AI Interviewer Voice-over
        col_v1, col_v2 = st.columns([3, 1])
        with col_v1:
            voice_bytes = generate_interviewer_speech(speech_script)
            if voice_bytes:
                st.audio(voice_bytes, format="audio/mp3", autoplay=True)
            else:
                st.caption("🔊 Voice-over ready.")
        with col_v2:
            st.caption("🎧 *AI Interviewer speaking aloud*")

        # Active Question Display Card
        is_light = st.session_state.get("app_theme") == "light"
        q_bg = "#ffffff" if is_light else "#1e293b"
        q_border = "#e2e8f0" if is_light else "#334155"
        q_accent = "#2563eb" if is_light else "#3b82f6"
        q_text = "#0f172a" if is_light else "#f8fafc"
        q_context = "#475569" if is_light else "#94a3b8"
        q_shadow = "box-shadow: 0 4px 16px rgba(0,0,0,0.06);" if is_light else ""

        st.markdown(f"### ❓ Question {q_idx + 1} of {total_q}")
        st.markdown(
            f'<div style="background-color: {q_bg}; padding: 20px; border-radius: 10px; border: 1px solid {q_border}; border-left: 5px solid {q_accent}; {q_shadow} margin-bottom: 15px;">'
            f'<span style="background-color: {q_accent}; color: white; padding: 3px 8px; border-radius: 4px; font-size: 0.8rem; font-weight: bold;">{curr_q.question_type}</span> '
            f'<span style="background-color: {"#64748b" if is_light else "#475569"}; color: white; padding: 3px 8px; border-radius: 4px; font-size: 0.8rem;">{curr_q.difficulty}</span> '
            f'<span style="background-color: {"#94a3b8" if is_light else "#334155"}; color: white; padding: 3px 8px; border-radius: 4px; font-size: 0.8rem;">Topic: {curr_q.topic}</span>'
            f'<p style="font-size: 1.18rem; font-weight: 500; margin-top: 12px; color: {q_text}; line-height: 1.5;">{curr_q.question_text}</p>'
            f'{f"<p style=\'color: {q_context}; font-size: 0.9rem;\'><em>Context: {curr_q.context}</em></p>" if curr_q.context else ""}'
            f'</div>',
            unsafe_allow_html=True,
        )

        # Microphone Voice Input Section (Oral Speech-to-Text)
        st.markdown("#### 🎙️ Speak Your Answer Orally (Microphone)")
        st.caption("Click the red microphone record button below, speak your answer aloud, then click stop. Your voice will automatically be transcribed into text below.")

        recorded_mic_audio = st.audio_input(
            "🎙️ Record Oral Response (Click to Record / Stop)",
            key=f"oral_mic_input_q_{curr_q.question_id}_{q_idx}",
        )
        if recorded_mic_audio is not None:
            audio_raw_bytes = recorded_mic_audio.getvalue()
            audio_hash_id = f"audio_{curr_q.question_id}_{q_idx}_{len(audio_raw_bytes)}"
            if st.session_state.get(f"last_audio_hash_q_{q_idx}") != audio_hash_id:
                with st.spinner("🎧 Transcribing your spoken voice response into text..."):
                    transcribed_speech = transcribe_candidate_audio(audio_raw_bytes)
                    if transcribed_speech:
                        st.session_state[ans_key] = transcribed_speech
                        st.session_state[f"last_audio_hash_q_{q_idx}"] = audio_hash_id
                        st.session_state[f"is_voice_turn_q_{q_idx}"] = True
                        st.toast("🎙️ Voice answer transcribed successfully!")
                        st.rerun()
                    else:
                        st.info("💡 Audio recorded. If any words need adjusting, you can refine your response in the box below.")

        with st.expander("💡 **How to structure your answer (STAR Method & Talking Points)**", expanded=False):
            st.markdown("""
            - **Situation**: Briefly set the context or technical scenario.
            - **Task**: Define the core challenge, latency SLA, or requirement.
            - **Action**: Explain the exact technologies, architecture choices, and tools you applied.
            - **Result**: Highlight quantifiable outcomes (e.g., *latency reduced by 60%*, *99.9% uptime*).
            """)
            if st.button("📋 Insert STAR Template into Answer Box", key=f"render_insert_star_template_btn_q_{q_idx}"):
                star_template = (
                    "**Situation**:\n\n"
                    "**Task**:\n\n"
                    "**Action**:\n\n"
                    "**Result**:\n"
                )
                st.session_state[ans_key] = star_template
                st.rerun()

        # Display Live Captured Transcript Badge if available
        current_ans_val = st.session_state.get(ans_key, "")
        if current_ans_val and current_ans_val.strip() and not current_ans_val.startswith("**Situation**"):
            st.success(f"📝 **Recognized Oral Answer ({len(current_ans_val.split())} words)**:\n\n> {current_ans_val}")

        # Candidate Answer text area (Populated automatically by Voice STT or manual typing)
        ans_text = st.text_area(
            "Your Spoken / Transcribed Response (Editable):",
            placeholder="Your spoken response will appear here automatically after recording above, or you can refine / type your answer here...",
            height=160,
            key=ans_key,
        )

        col_act1, col_act2, col_act3 = st.columns([3, 1, 1])
        with col_act1:
            submit_next = st.button("💬 Submit Spoken Answer & Go to Next Question ➡️", type="primary", width="stretch", key="render_submit_next_mock_int_btn")
        with col_act2:
            finish_early = st.button("🏁 Finish & Evaluate Now", width="stretch", key="render_finish_early_mock_int_btn")
        with col_act3:
            cancel_int = st.button("❌ Cancel Interview", width="stretch", key="render_cancel_mock_int_btn")

        if submit_next:
            ans_to_submit = ans_text.strip() or st.session_state.get(ans_key, "").strip()
            if not ans_to_submit:
                st.warning("Please record your oral response or provide your answer before proceeding.")
            else:
                with st.spinner("Interviewer listening and analyzing your answer..."):
                    is_voice = bool(st.session_state.get(f"is_voice_turn_q_{q_idx}", False))
                    updated_session, remark = record_candidate_answer(current_session, ans_to_submit, is_voice=is_voice)
                    st.session_state.mock_interview_session = updated_session
                    st.session_state.mock_interview_last_remark = remark

                    # If session just completed on this answer, run evaluation immediately
                    if updated_session.is_completed:
                        with st.spinner("🤖 Evaluating full oral interview transcript across all rubric dimensions..."):
                            feedback = evaluate_mock_interview(updated_session, use_llm=True)
                            uid = st.session_state.user_id or (get_or_create_user(st.session_state.user_profile) if st.session_state.user_profile else None)
                            if uid:
                                save_mock_interview(uid, updated_session)
                    st.rerun()

        if finish_early:
            ans_to_submit = ans_text.strip() or st.session_state.get(ans_key, "").strip()
            if ans_to_submit:
                is_voice = bool(st.session_state.get(f"is_voice_turn_q_{q_idx}", False))
                record_candidate_answer(current_session, ans_to_submit, is_voice=is_voice)
            current_session.is_completed = True
            current_session.completed_at = datetime.datetime.now().isoformat()

            with st.spinner("🤖 Evaluating completed interview questions..."):
                feedback = evaluate_mock_interview(current_session, use_llm=True)
                uid = st.session_state.user_id or (get_or_create_user(st.session_state.user_profile) if st.session_state.user_profile else None)
                if uid:
                    save_mock_interview(uid, current_session)
            st.rerun()

        if cancel_int:
            st.session_state.mock_interview_session = None
            st.session_state.mock_interview_last_remark = None
            st.session_state.active_view = "dashboard"
            st.rerun()

    # --- VIEW MODE C: Interview Completed & Detailed Feedback Debrief ---
    else:
        fb = current_session.feedback
        if not fb:
            with st.spinner("Generating holistic interview debrief..."):
                fb = evaluate_mock_interview(current_session, use_llm=True)
                uid = st.session_state.user_id or (get_or_create_user(st.session_state.user_profile) if st.session_state.user_profile else None)
                if uid:
                    save_mock_interview(uid, current_session)

        st.balloons()
        st.success(f"🎉 **Mock Interview Completed for {current_session.target_role}!** Verdict: **`{fb.readiness_verdict}`**")

        # Holistic Scorecards
        sc1, sc2, sc3, sc4, sc5 = st.columns(5)
        sc1.metric("🏆 Overall Score", f"{fb.overall_score:.1f} / 10", help="Weighted average across all dimensions")
        sc2.metric("💻 Technical Depth", f"{fb.technical_score:.1f} / 10")
        sc3.metric("🗣️ Communication", f"{fb.communication_score:.1f} / 10")
        sc4.metric("🧩 Problem Solving", f"{fb.problem_solving_score:.1f} / 10")
        sc5.metric("📐 Structure (STAR)", f"{fb.structure_score:.1f} / 10")

        st.info(f"**Executive Hiring Manager Summary**: {fb.summary}")

        col_fb1, col_fb2 = st.columns(2)
        with col_fb1:
            st.success("##### 🌟 Standout Strengths")
            for s in fb.strengths_summary:
                st.markdown(f"- ✅ **{s}**")
        with col_fb2:
            st.warning("##### 🎯 Priority Growth Opportunities")
            for w in fb.weaknesses_summary:
                st.markdown(f"- ⚠️ **{w}**")

        st.markdown("#### 📚 Recommended Next Steps in Learning Coach")
        for rec in fb.recommendations:
            st.markdown(f"- 🚀 **{rec}**")

        st.markdown("---")
        st.markdown("### 📝 Question-by-Question Deep Dive & Staff-Engineer Model Answers")

        for qf in fb.question_feedbacks:
            matched_turn = next((t for t in current_session.turns if t.question_index == qf.question_index), None)
            delivery_badge = "🎙️ Oral Voice Answer" if (matched_turn and matched_turn.is_voice_response) else "⌨️ Dictated / Written Answer"
            with st.expander(f"**Q{qf.question_index + 1}: {qf.topic}** • Score: `{qf.score:.1f}/10` • {delivery_badge}", expanded=True):
                st.markdown(f"**Question Asked**: *\"{qf.question_text}\"*")
                st.markdown(f"**Your Answer ({delivery_badge})**: \n> {qf.candidate_answer if qf.candidate_answer else '*No answer submitted.*'}")
                
                col_q_st, col_q_imp = st.columns(2)
                with col_q_st:
                    st.markdown("**Demonstrated Strengths**:")
                    for s in qf.strengths:
                        st.markdown(f"- ✅ {s}")
                with col_q_imp:
                    st.markdown("**Areas to Improve**:")
                    for imp in qf.improvements:
                        st.markdown(f"- 💡 {imp}")

                st.markdown("**💡 How a Staff Engineer Would Answer**:")
                st.info(qf.model_answer)

        # Action Buttons
        col_dn1, col_dn2, col_dn3, col_dn4 = st.columns(4)
        with col_dn1:
            report_md = format_interview_markdown_report(current_session)
            st.download_button(
                "📥 Download Report (.md)",
                data=report_md,
                file_name=f"mock_interview_{current_session.target_role.replace(' ', '_').lower()}_{current_session.session_id}.md",
                mime="text/markdown",
                width="stretch",
                key="render_download_mock_int_report_btn",
            )
        with col_dn2:
            if st.button("🔄 Start Another", type="primary", width="stretch", key="render_start_another_mock_int_btn"):
                st.session_state.mock_interview_session = None
                st.session_state.mock_interview_last_remark = None
                st.session_state.mock_interview_ans_input = ""
                st.rerun()
        with col_dn3:
            if st.button("📈 Sync Scores", width="stretch", key="render_sync_mock_int_progress_btn"):
                # Update progress records with interview topic scores
                for qf in fb.question_feedbacks:
                    if qf.topic and qf.score > 0:
                        st.session_state.progress = update_progress_history(
                            st.session_state.progress,
                            qf.topic,
                            qf.score,
                        )
                if st.session_state.user_id:
                    save_progress(st.session_state.user_id, st.session_state.progress)
                st.success("Synchronized interview scores with your skill progress records!")
                st.rerun()
        with col_dn4:
            if st.button("⬅️ Dashboard", type="secondary", width="stretch", key="render_debrief_back_dashboard_btn"):
                st.session_state.active_view = "dashboard"
                st.rerun()

    # --- Section D: Saved Past Interviews History ---
    if st.session_state.user_id:
        past_interviews = get_mock_interviews(st.session_state.user_id)
        if past_interviews:
            st.markdown("---")
            with st.expander("📜 **Past Mock Interview Attempts (SQLite Storage)**", expanded=False):
                past_df_data = []
                for pi in past_interviews:
                    past_df_data.append({
                        "Date": pi.get("created_at", "")[:10],
                        "Role": pi.get("target_role"),
                        "Focus": pi.get("focus_topic"),
                        "Difficulty": pi.get("difficulty"),
                        "Questions": pi.get("total_questions"),
                        "Overall Score": f"{pi.get('overall_score', 0.0):.1f}/10",
                        "Verdict": pi.get("readiness_verdict"),
                    })
                st.dataframe(past_df_data, width="stretch", hide_index=True)


# ============================================================================
# 6. Main Dashboard View Routing (Dedicated Mock Interview vs Full Dashboard)
# ============================================================================
if st.session_state.get("active_view") == "mock_interview":
    render_mock_interview_screen()
    st.stop()

# ------------------------------------------------------------------------
# Autonomous Learning Agent Panel (When Autonomous Mode is Active)
# ------------------------------------------------------------------------
if st.session_state.autonomous_mode:
    st.info("🤖 **Closed-Loop Autonomous Learning Mode Active**: The agent observes your validated skill profile, selects the next best educational action, prepares materials/assessments, and tracks role readiness in a closed loop.")

    auto_col1, auto_col2, auto_col3, auto_col4 = st.columns(4)
    auto_col1.metric("Loop Iteration", f"{st.session_state.loop_iteration} / 10")
    readiness_pct = (
        st.session_state.readiness_result.readiness_percentage
        if st.session_state.readiness_result else 0.0
    )
    auto_col2.metric("Role Readiness", f"{readiness_pct:.1f}%")
    val_count = len(st.session_state.readiness_result.validated_skills) if st.session_state.readiness_result else 0
    auto_col3.metric("Validated Skills", f"{val_count}")
    stop_lbl = st.session_state.loop_stop_reason or "Ready"
    auto_col4.metric("Loop Status", stop_lbl.replace("_", " ").title())

    btn_c1, btn_c2 = st.columns([3, 1])
    with btn_c1:
        run_auto_btn = st.button("▶️ Run Autonomous Agent Step", type="primary", width="stretch")
    with btn_c2:
        reset_auto_btn = st.button("🔄 Reset Loop", type="secondary", width="stretch")

    if reset_auto_btn:
        st.session_state.loop_iteration = 0
        st.session_state.actions_executed = []
        st.session_state.loop_stop_reason = None
        st.session_state.visited_actions = []
        st.session_state.autonomous_result = None
        st.session_state.quiz = None
        st.session_state.assessment_result = None
        st.success("Autonomous learning loop state reset.")
        st.rerun()

    if run_auto_btn:
        if not st.session_state.user_profile:
            st.error("Please enter and analyze your profile first in the sidebar!")
        else:
            with st.spinner("🤖 Autonomous Learning Agent running closed loop (Observe → Decide → Execute → Adapt → Track)..."):
                try:
                    uid = st.session_state.user_id or get_or_create_user(st.session_state.user_profile)
                    st.session_state.user_id = uid

                    loop_input: Dict[str, Any] = {
                        "user_profile": st.session_state.user_profile,
                        "role_requirements": st.session_state.role_requirements,
                        "skill_gaps": st.session_state.skill_gaps,
                        "progress": st.session_state.progress,
                        "skill_validations": st.session_state.skill_validations,
                        "current_topic": st.session_state.current_topic,
                        "assessment_result": st.session_state.assessment_result,
                        "adaptive_decision": st.session_state.adaptive_decision,
                        "learning_plan": st.session_state.learning_plan,
                        "autonomous_mode": True,
                        "loop_iteration": st.session_state.loop_iteration,
                        "actions_executed": st.session_state.actions_executed,
                        "loop_stop_reason": None,
                        "visited_actions": st.session_state.visited_actions,
                    }

                    loop_output = run_autonomous_learning_loop(
                        initial_state=loop_input,
                        max_iterations=10,
                        db_path=DEFAULT_DB_PATH,
                        user_id=uid,
                    )

                    # Update session state from loop output
                    st.session_state.progress = loop_output.get("progress", st.session_state.progress)
                    st.session_state.progress_summary = loop_output.get("progress_summary", st.session_state.progress_summary)
                    st.session_state.skill_validations = loop_output.get("skill_validations", st.session_state.skill_validations)
                    st.session_state.readiness_result = loop_output.get("readiness_result", st.session_state.readiness_result)
                    st.session_state.learning_plan = loop_output.get("learning_plan", st.session_state.learning_plan)
                    st.session_state.selected_action = loop_output.get("selected_action", st.session_state.selected_action)
                    st.session_state.current_topic = loop_output.get("current_topic", st.session_state.current_topic)
                    st.session_state.resource_recommendation = loop_output.get("resource_recommendation", st.session_state.resource_recommendation)
                    st.session_state.quiz = loop_output.get("quiz", st.session_state.quiz)
                    st.session_state.loop_iteration = loop_output.get("loop_iteration", st.session_state.loop_iteration)
                    st.session_state.actions_executed = loop_output.get("actions_executed", st.session_state.actions_executed)
                    st.session_state.loop_stop_reason = loop_output.get("loop_stop_reason")
                    st.session_state.visited_actions = loop_output.get("visited_actions", st.session_state.visited_actions)
                    st.session_state.autonomous_result = loop_output.get("autonomous_result")

                    st.success(f"Autonomous loop executed! Stop reason: `{st.session_state.loop_stop_reason}`")
                    st.rerun()
                except Exception as e:
                    st.error(f"Autonomous loop execution error: {str(e)}")

    # Display Human-in-the-Loop Assessment Prompt if stopped for quiz
    if st.session_state.loop_stop_reason == "awaiting_user_assessment" and st.session_state.quiz:
        st.warning(
            f"⏸️ **Autonomous Loop Paused for Diagnostic Assessment**: The agent prepared an assessment for "
            f"**{st.session_state.quiz.topic}** (`{st.session_state.quiz.difficulty}` difficulty). "
            f"Please complete the questions below in the **'🧠 Diagnostic Assessment'** tab or directly below to validate your skill."
        )

    # Display Milestone / Capstone Completion Banner
    if st.session_state.loop_stop_reason in ("all_core_skills_completed", "target_readiness_reached"):
        st.balloons()
        st.success(
            "🏆 **CONGRATULATIONS! Target Role Readiness Achieved!** "
            "All core skills have been validated with scores $\\ge 7.0$. "
            "Recommended Next Step: Work on an end-to-end Capstone Project to showcase your portfolio."
        )

    # Autonomous Run History Expander
    if st.session_state.user_id:
        stored_runs = get_autonomous_runs(st.session_state.user_id)
        if stored_runs:
            with st.expander("📜 Autonomous Run History (SQLite Persistence)", expanded=False):
                st.dataframe(stored_runs, width="stretch", hide_index=True)

    st.markdown("---")

# Main Dashboard Tabs
tab_profile, tab_interview, tab_jd, tab_gaps, tab_plan, tab_quiz, tab_adaptive, tab_courses, tab_progress = st.tabs([
    "📊 Dashboard & Profile",
    "🎙️ AI Mock Interview",
    "💼 JD Match & ATS",
    "🎯 Skill Gap Analysis",
    "🗺️ Learning Roadmap",
    "📝 Diagnostic Quiz",
    "🤖 AI Coach & Actions",
    "📚 Skills & Courses",
    "📈 Progress & Readiness",
])



# ----------------------------------------------------------------------------
# TAB 1: Profile & Insight
# ----------------------------------------------------------------------------
with tab_profile:
    # =========================================================================
    # Modern SaaS Dashboard Overview
    # =========================================================================
    prof_cur: Optional[UserProfile] = st.session_state.get("user_profile")
    res_cur: Optional[ParsedResume] = st.session_state.get("parsed_resume")

    # 1. Candidate Name
    if prof_cur and prof_cur.name and prof_cur.name.strip() and prof_cur.name != "Candidate":
        active_name = prof_cur.name.strip()
    elif res_cur and res_cur.name and res_cur.name.strip() and res_cur.name != "Candidate":
        active_name = res_cur.name.strip()
    elif st.session_state.get("form_name") and st.session_state["form_name"].strip():
        active_name = st.session_state["form_name"].strip()
    else:
        active_name = "Learner"

    # 2. Target Role (Do not assign default)
    if prof_cur and prof_cur.target_role and prof_cur.target_role not in ("Not Selected", "None", ""):
        active_role = prof_cur.target_role
    elif st.session_state.get("form_role") and st.session_state["form_role"] not in ("Not Selected", "None", ""):
        active_role = st.session_state["form_role"]
    else:
        active_role = "Not Selected"

    # 3. Experience Level (Do not automatically classify as Fresher)
    if prof_cur and prof_cur.experience and prof_cur.experience not in ("Not Available", "Not Specified", ""):
        active_exp = prof_cur.experience
    elif res_cur and res_cur.experience_level and res_cur.experience_level not in ("Not Available", ""):
        active_exp = res_cur.experience_level
    elif st.session_state.get("form_exp") and st.session_state["form_exp"] not in ("Not Available", "Not Specified", ""):
        active_exp = st.session_state["form_exp"]
    else:
        active_exp = "Not Available"

    # 4. Role Readiness Assessment Status (Only calculated percentage after diagnostic assessment taken)
    val_records = st.session_state.get("skill_validations")
    val_items = (val_records.values() if isinstance(val_records, dict) else val_records) if val_records else []
    has_assessed = (
        st.session_state.get("assessment_result") is not None
        or st.session_state.get("quiz_submitted", False)
        or any(
            getattr(v, "score", None) is not None
            or getattr(v, "last_attempt", None) is not None
            or getattr(v, "validated", False)
            for v in val_items
        )
    )

    if has_assessed and st.session_state.get("readiness_result"):
        readiness_val = st.session_state.readiness_result.readiness_percentage
        readiness_display = f"{readiness_val:.1f}%"
        readiness_kpi = f"{readiness_val:.1f}%"
    else:
        readiness_display = "Not Assessed"
        readiness_kpi = "Not Assessed"

    initial_letter = (active_name[0] if active_name and active_name != "Learner" else "L").upper()
    is_light = st.session_state.get("app_theme") == "light"
    hero_bg = "linear-gradient(135deg, rgba(79, 70, 229, 0.08), rgba(99, 102, 241, 0.04))" if is_light else "linear-gradient(135deg, rgba(79, 70, 229, 0.22), rgba(15, 23, 42, 0.7))"
    hero_border = "#c7d2fe" if is_light else "#4338ca"
    avatar_bg = "linear-gradient(135deg, #4f46e5, #7c3aed)"
    text_main = "#0f172a" if is_light else "#f8fafc"
    text_sub = "#475569" if is_light else "#cbd5e1"
    accent_val = "#4f46e5" if is_light else "#818cf8"
    readiness_size = "1.85rem" if readiness_display != "Not Assessed" else "1.35rem"

    st.markdown(
        f"""
        <div style="background: {hero_bg}; border: 1px solid {hero_border}; border-radius: 16px; padding: 22px 26px; margin-bottom: 20px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 16px;">
            <div style="display: flex; align-items: center; gap: 18px;">
                <div style="width: 56px; height: 56px; border-radius: 50%; background: {avatar_bg}; color: #ffffff; display: flex; align-items: center; justify-content: center; font-size: 1.5rem; font-weight: 700; box-shadow: 0 4px 12px rgba(79, 70, 229, 0.35);">
                    {initial_letter}
                </div>
                <div>
                    <div style="font-size: 1.4rem; font-weight: 700; color: {text_main}; margin-bottom: 4px;">
                        Welcome back, {active_name}!
                    </div>
                    <div style="font-size: 0.92rem; color: {text_sub};">
                        Target Role: <strong style="color: {accent_val};">{active_role}</strong> &bull; Experience: <strong>{active_exp}</strong>
                    </div>
                </div>
            </div>
            <div style="text-align: right; min-width: 140px;">
                <div style="font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.05em; color: {'#64748b' if is_light else '#94a3b8'};">Role Readiness</div>
                <div style="font-size: {readiness_size}; font-weight: 800; color: {accent_val};">{readiness_display}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # -------------------------------------------------------------------------
    # Progress Overview (Aligned 4-KPI Row)
    # -------------------------------------------------------------------------
    st.markdown("#### 📊 Progress Overview")
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    assessed_total = sum(1 for v in val_items if getattr(v, "score", None) is not None or getattr(v, "last_attempt", None) is not None)
    mastered_total = sum(1 for v in val_items if getattr(v, "score", 0) is not None and getattr(v, "score", 0) >= 7.0)
    gap_total = len(st.session_state.skill_gaps) if st.session_state.skill_gaps else 0
    in_prog_total = max(0, gap_total - mastered_total) if has_assessed else gap_total

    kpi1.metric("Job Readiness", readiness_kpi, help="Calculated after completing diagnostic skill assessments")
    kpi2.metric("Assessments Taken", f"{assessed_total}", help="Total completed diagnostic skill assessments")
    kpi3.metric("Skills Mastered", f"{mastered_total}", help="Skills validated with benchmark score >= 7.0")
    kpi4.metric("Active Skill Gaps", f"{in_prog_total}", help="Remaining skills required for role benchmark")

    # -------------------------------------------------------------------------
    # Candidate Profile & Resume Intelligence Section
    # -------------------------------------------------------------------------
    st.markdown("")
    render_resume_and_profile_section()

    # Interactive Visual Charts
    has_validations = bool(st.session_state.skill_validations) and any(
        getattr(v, "score", None) is not None for v in (
            st.session_state.skill_validations.values()
            if isinstance(st.session_state.skill_validations, dict)
            else st.session_state.skill_validations
        )
    )
    if has_validations:
        prof_fig = build_skill_proficiency_chart(st.session_state.skill_validations or {})
        if prof_fig:
            st.plotly_chart(prof_fig, width="stretch")

    # Interactive Target Job Role Selection Interface
    with st.expander("🎯 **Target Career Role Selection (All 5 Roles)**", expanded=False):
        st.caption("Select your target role to immediately re-calculate benchmark requirements, skill gaps, and learning roadmaps.")
        r_cols = st.columns(len(ROLE_CATALOG))
        for idx_r, (role_title, role_meta) in enumerate(ROLE_CATALOG.items()):
            with r_cols[idx_r]:
                is_selected_role = (role_title == active_role)
                card_bg = "rgba(79, 70, 229, 0.12)" if is_selected_role else ("#ffffff" if is_light else "#1e293b")
                card_border = "#6366f1" if is_selected_role else ("#e2e8f0" if is_light else "#334155")
                role_icon = role_meta.get("icon", "💼")
                role_title = role_meta.get("name", role_title)
                role_skills = ", ".join(role_meta["key_skills"][:3])
                
                st.markdown(
                    f"""
                    <div style="background: {card_bg}; border: 2px solid {card_border}; border-radius: 12px; padding: 14px; text-align: center; min-height: 170px; margin-bottom: 10px;">
                        <div style="font-size: 1.8rem; margin-bottom: 6px;">{role_icon}</div>
                        <div style="font-weight: 700; font-size: 0.95rem; color: {text_main}; margin-bottom: 4px;">{role_title}</div>
                        <div style="font-size: 0.78rem; color: {text_sub}; margin-bottom: 8px;">{role_skills}</div>
                        {"<div style='font-size: 0.75rem; font-weight: 700; color: #4f46e5;'>&bull; Active Role &bull;</div>" if is_selected_role else ""}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if not is_selected_role:
                    if st.button("Select Role", key=f"btn_select_role_{idx_r}", width="stretch"):
                        st.session_state.form_role = role_title
                        if prof_cur:
                            prof_cur.target_role = role_title
                            run_and_save_profile_analysis(prof_cur)
                        elif res_cur:
                            is_val, err, new_prof = validate_profile_inputs(
                                name=res_cur.name,
                                skills_str=", ".join(res_cur.skills),
                                experience=res_cur.experience_level if res_cur.experience_level != "Not Available" else "Not Specified",
                                target_role=role_title,
                                study_hours=2.0,
                                duration_weeks=8,
                            )
                            if is_val and new_prof:
                                run_and_save_profile_analysis(new_prof)
                        st.rerun()

    st.markdown("---")

    # --- Section A: Parsed Resume Alignment & Role Match Breakdown (If Available) ---
    if st.session_state.parsed_resume:
        res: ParsedResume = st.session_state.parsed_resume
        # Guardrail: Ensure Freshers consistently reflect 0.0 yrs experience
        if res.experience_level == "Fresher" and res.experience_years > 0.0:
            res.experience_years = 0.0
            if "1.0 years of experience (Fresher)" in res.summary:
                res.summary = res.summary.replace("1.0 years of experience (Fresher)", "0.0 years of experience (Fresher)")
        with st.expander("📄 **Uploaded Resume & Role Compatibility Analysis**", expanded=True):
            r_col1, r_col2, r_col3, r_col4 = st.columns(4)
            r_col1.metric("Candidate Name", res.name)
            exp_metric_text = f"{res.experience_years} yrs ({res.experience_level})" if res.experience_level != "Not Available" else "Not Available"
            r_col2.metric("Experience", exp_metric_text)
            top_score = res.role_match_scores[0].match_percentage if res.role_match_scores else 0.0
            r_col3.metric("Top Role Match", f"{res.recommended_role} ({top_score:.0f}%)")
            r_col4.metric("Extracted Skills", len(res.skills))

            if res.email or res.phone or res.education:
                c_contact1, c_contact2 = st.columns(2)
                with c_contact1:
                    if res.email:
                        st.markdown(f"📧 **Email**: `{res.email}`")
                    if res.phone:
                        st.markdown(f"📞 **Phone**: `{res.phone}`")
                with c_contact2:
                    if res.education:
                        st.markdown(f"🎓 **Education**: {', '.join(res.education[:2])}")

            if res.summary:
                st.info(f"**Executive Resume Summary**: {res.summary}")

            st.markdown("#### 🎯 Benchmark Role Alignment Matrix (All 5 Roles)")
            # Render role compatibility bars & table
            match_table_data = []
            for item in res.role_match_scores:
                match_table_data.append({
                    "Target Role": item.role_name,
                    "Benchmark Match": f"{item.match_percentage:.1f}%",
                    "Matched Core Skills": ", ".join(item.matched_core_skills) if item.matched_core_skills else "None",
                    "Missing Core Skills": ", ".join(item.missing_core_skills) if item.missing_core_skills else "All Matched",
                    "Matched Additional": ", ".join(item.matched_additional_skills) if item.matched_additional_skills else "None",
                })
            st.dataframe(match_table_data, width="stretch", hide_index=True)

            if res.skills:
                st.markdown(f"**Extracted Technical Skills ({len(res.skills)})**:")
                badges_html = " ".join(
                    f'<span style="background-color: #1e3a8a; color: #93c5fd; padding: 4px 10px; border-radius: 6px; font-size: 0.84rem; margin: 3px 4px; display: inline-block; font-weight: 500; border: 1px solid #3b82f6;">{s}</span>'
                    for s in res.skills
                )
                st.markdown(badges_html, unsafe_allow_html=True)

        st.markdown("---")

    # --- Section B: Active Learner Profile & Qualitative Coaching ---
    if st.session_state.user_profile:
        prof: UserProfile = st.session_state.user_profile
        st.subheader(f"Active Candidate Profile: {prof.name}")

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Target Role", prof.target_role)
        col2.metric("Experience", prof.experience)
        col3.metric("Study Budget", f"{prof.study_hours_per_day} hrs/day")
        col4.metric("Timeline", f"{prof.target_duration_weeks} weeks")

        st.markdown("### 💡 AI Profile Insight & Qualitative Coaching")
        insight = st.session_state.profile_insight

        if isinstance(insight, ProfileInsight):
            st.info(f"**Coach Summary**: {insight.summary}")

            c1, c2 = st.columns(2)
            with c1:
                st.success("##### ✅ Claimed Strengths & Competencies")
                if insight.strengths:
                    for s in insight.strengths:
                        st.markdown(f"- **{s}**")
                else:
                    st.markdown("*None claimed yet.*")

            with c2:
                st.warning("##### 🎯 Priority Skill Gaps to Bridge")
                if insight.priority_gaps:
                    for g in insight.priority_gaps:
                        st.markdown(f"- **{g}**")
                else:
                    st.markdown("*No core skill gaps identified.*")

            st.markdown(f"> **Actionable Advice**: {insight.recommendation}")

            st.markdown("---")
            col_act_i1, col_act_i2 = st.columns([2, 1])
            with col_act_i1:
                st.markdown("🎙️ **Ready for the Hot Seat?** Test your live communication and technical problem-solving with the interactive AI Mock Interviewer.")
            with col_act_i2:
                if st.button("🎙️ Practice Mock Interview", type="primary", width="stretch", key="profile_mock_interview_launch_btn"):
                    uid = st.session_state.user_id or get_or_create_user(prof)
                    st.session_state.user_id = uid
                    with st.spinner(f"🤖 Initializing AI Mock Interview session for {prof.target_role}..."):
                        st.session_state.mock_interview_session = create_mock_interview_session(
                            target_role=prof.target_role,
                            focus_topic="Full Role Interview",
                            difficulty=prof.experience,
                            num_questions=3,
                            user_id=uid,
                            candidate_skills=prof.current_skills,
                            use_llm=True,
                        )
                    st.session_state.mock_interview_last_remark = None
                    st.session_state.mock_interview_ans_input = ""
                    st.session_state.active_view = "mock_interview"
                    st.rerun()
        elif insight:
            st.info(str(insight))
        else:
            st.info("Click **'Analyze My Profile'** in the sidebar to generate qualitative AI coaching insights.")
    else:
        st.info("👈 Please enter your details or **Upload a Resume (PDF/DOCX/TXT)** in the sidebar to get started.")

        # In-tab Quick Upload Dropzone
        st.markdown("### 📤 Quick Resume Upload")
        tab_uploaded_file = st.file_uploader(
            "Upload Resume to Get Instant Skills & Role Analysis",
            type=["pdf", "docx", "txt", "md"],
            key="resume_uploader_tab1",
        )
        if tab_uploaded_file is not None:
            with st.spinner("Extracting text and analyzing candidate background..."):
                parsed_tab = parse_resume(
                    file_bytes=tab_uploaded_file.getvalue(),
                    filename=tab_uploaded_file.name,
                    use_llm=True,
                )
                st.session_state.parsed_resume = parsed_tab
                st.session_state.resume_filename = tab_uploaded_file.name
                st.session_state.form_name = parsed_tab.name
                st.session_state.form_skills = ", ".join(parsed_tab.skills)
                st.session_state.form_exp = parsed_tab.experience_level
                st.session_state.form_role = st.session_state.get("form_role") or None
                st.success("Resume parsed successfully! Please select your target career role to proceed.")
                st.rerun()


# ----------------------------------------------------------------------------
# TAB 2: AI Mock Interviewer
# ----------------------------------------------------------------------------
with tab_interview:
    st.subheader("🎙️ Interactive AI Technical & Behavioral Mock Interviewer")
    st.caption("Realistic, human-like technical and scenario interview simulation with instant Staff-Engineer debrief scorecard.")

    curr_sess: Optional[MockInterviewSession] = st.session_state.get("mock_interview_session")

    col_box1, col_box2 = st.columns([2, 1])
    with col_box1:
        is_light = st.session_state.get("app_theme") == "light"
        arena_bg = "#ffffff" if is_light else "#1e293b"
        arena_border = "#e2e8f0" if is_light else "#334155"
        arena_accent = "#2563eb" if is_light else "#3b82f6"
        arena_title = "#2563eb" if is_light else "#60a5fa"
        arena_text = "#334155" if is_light else "#e2e8f0"
        arena_shadow = "box-shadow: 0 4px 16px rgba(0,0,0,0.06);" if is_light else ""

        st.markdown(
            f'<div style="background-color: {arena_bg}; padding: 22px; border-radius: 12px; border: 1px solid {arena_border}; border-left: 5px solid {arena_accent}; {arena_shadow} margin-bottom: 20px;">'
            f'<h3 style="margin-top:0; color:{arena_title};">🎙️ AI Technical & Scenario Interview Arena</h3>'
            f'<p style="color:{arena_text}; font-size:1rem; line-height:1.6;">'
            f'Step into an immersive, conversational interview room powered by Agentic AI. The interviewer asks realistic questions tailored to your target role, '
            f'listens to your answers with conversational acknowledgment, and evaluates your performance across <strong>Technical Depth, Problem Solving, Communication, and STAR structure</strong>.'
            f'</p>'
            f'</div>',
            unsafe_allow_html=True,
        )

        if curr_sess and not curr_sess.is_completed:
            st.info(f"⚡ **Ongoing Session Found**: Question {curr_sess.current_question_idx + 1} of {len(curr_sess.questions)} for **{curr_sess.target_role}** ({curr_sess.focus_topic}).")
            if st.button("▶️ Resume Active Mock Interview Room", type="primary", width="stretch", key="tab_resume_mock_int_btn"):
                st.session_state.active_view = "mock_interview"
                st.rerun()
        else:
            if st.button("🚀 Enter AI Mock Interview Room", type="primary", width="stretch", key="tab_launch_mock_int_btn"):
                st.session_state.active_view = "mock_interview"
                st.rerun()

    with col_box2:
        img_b64 = get_interviewer_image_b64()
        if img_b64:
            is_light = st.session_state.get("app_theme") == "light"
            t_bg = "linear-gradient(135deg, #ffffff, #f1f5f9)" if is_light else "linear-gradient(135deg, #1e293b, #0f172a)"
            t_border = "#2563eb" if is_light else "#3b82f6"
            t_shadow = "0 4px 14px rgba(37, 99, 235, 0.1)" if is_light else "0 4px 14px rgba(0,0,0,0.3)"
            t_title = "#0f172a" if is_light else "#f8fafc"
            thumb_card_html = (
                f'<div style="background: {t_bg}; border: 2px solid {t_border}; border-radius: 12px; padding: 10px; text-align: center; margin-bottom: 12px; box-shadow: {t_shadow};">'
                f'<img src="data:image/png;base64,{img_b64}" style="width: 100%; max-height: 140px; object-fit: cover; border-radius: 8px;" alt="AI Interviewer" />'
                f'<div style="font-weight: 600; color: {t_title}; font-size: 0.9rem; margin-top: 6px;">Senior Technical Hiring Lead</div>'
                f'</div>'
            )
            if hasattr(st, "html"):
                st.html(thumb_card_html)
            else:
                st.markdown(thumb_card_html, unsafe_allow_html=True)
        st.markdown("#### 🎯 Quick Highlights")
        st.markdown("""
        - 🎙️ **Bi-Directional Voice**: Spoken questions & mic recording
        - 🗣️ **Conversational Turns**: Real-time interviewer feedback
        - 📐 **STAR Method Support**: Built-in template generator
        - 🏆 **Holistic Scorecards**: Rubrics from 0-10
        - 💡 **Model Answers**: Staff Engineer benchmarks
        - 💾 **ACID Persistence**: Stored to SQLite
        """)

    # --- Section D: Saved Past Interviews History ---
    if st.session_state.user_id:
        past_interviews = get_mock_interviews(st.session_state.user_id)
        if past_interviews:
            st.markdown("---")
            st.markdown("### 📜 Past Mock Interview History")
            past_df_data = []
            for pi in past_interviews:
                past_df_data.append({
                    "Date": pi.get("created_at", "")[:10],
                    "Role": pi.get("target_role"),
                    "Focus": pi.get("focus_topic"),
                    "Difficulty": pi.get("difficulty"),
                    "Questions": pi.get("total_questions"),
                    "Overall Score": f"{pi.get('overall_score', 0.0):.1f}/10",
                    "Verdict": pi.get("readiness_verdict"),
                })
            st.dataframe(past_df_data, width="stretch", hide_index=True)

    st.markdown("---")


# ----------------------------------------------------------------------------
# TAB 2: Job Description Match & ATS Optimizer
# ----------------------------------------------------------------------------
with tab_jd:
    st.subheader("💼 Target Job Description Matcher & ATS Optimizer")
    st.caption("Benchmark your skills against live job descriptions, identify ATS keyword gaps, and generate STAR-method resume bullets.")

    sample_jds = {
        "Data Engineer (Mid-Level)": (
            "Job Title: Senior Data Engineer\n"
            "Company: Enterprise Analytics Corp\n"
            "Requirements:\n"
            "- 3+ years of experience with Python and SQL\n"
            "- Strong proficiency in PySpark, Apache Spark, and Apache Airflow\n"
            "- Experience building scalable Data Modeling, ETL pipelines, and Data Warehousing in Snowflake or BigQuery\n"
            "- Experience with Docker, Kubernetes, and AWS (S3, Glue, Lambda)\n"
            "- Familiarity with Kafka for real-time streaming\n"
            "Preferred Qualifications:\n"
            "- Knowledge of CI/CD, Git, Agile, and automated testing\n"
            "- Background in distributed systems and performance optimization\n"
        ),
        "Machine Learning Engineer": (
            "Job Title: Machine Learning Engineer\n"
            "Company: AI Innovation Labs\n"
            "Requirements:\n"
            "- Strong foundation in Python, NumPy, Pandas, and Scikit-learn\n"
            "- Production experience with PyTorch or TensorFlow for Deep Learning\n"
            "- Experience building low-latency REST microservices with FastAPI and Docker\n"
            "- Experience with MLOps pipelines, model deployment, and MLflow\n"
            "Preferred:\n"
            "- Experience with LLMs, HuggingFace, and Kubernetes\n"
            "- Solid understanding of CI/CD and distributed training on AWS/GCP\n"
        ),
        "Full Stack Developer": (
            "Job Title: Full Stack Developer\n"
            "Company: Cloud Scale Technologies\n"
            "Requirements:\n"
            "- Strong programming skills in JavaScript, TypeScript, and Python\n"
            "- Experience with React, Node.js, and FastAPI\n"
            "- Proficiency in PostgreSQL, Redis, and REST APIs\n"
            "- Containerization using Docker and version control with Git\n"
            "Preferred Qualifications:\n"
            "- Experience with GraphQL, CI/CD pipelines, and AWS cloud services\n"
        )
    }

    def _set_sample_jd(content: str):
        st.session_state["jd_text_area_input"] = content
        st.session_state["jd_text"] = content
        st.session_state["jd_match_result"] = None

    def _clear_jd():
        st.session_state["jd_text_area_input"] = ""
        st.session_state["jd_text"] = ""
        st.session_state["jd_match_result"] = None

    c_sample1, c_sample2, c_sample3 = st.columns(3)
    with c_sample1:
        st.button(
            "📋 Sample: Data Engineer JD",
            on_click=_set_sample_jd,
            args=(sample_jds["Data Engineer (Mid-Level)"],),
            width="stretch",
            key="btn_sample_de_jd",
        )
    with c_sample2:
        st.button(
            "📋 Sample: ML Engineer JD",
            on_click=_set_sample_jd,
            args=(sample_jds["Machine Learning Engineer"],),
            width="stretch",
            key="btn_sample_mle_jd",
        )
    with c_sample3:
        st.button(
            "📋 Sample: Full Stack JD",
            on_click=_set_sample_jd,
            args=(sample_jds["Full Stack Developer"],),
            width="stretch",
            key="btn_sample_fs_jd",
        )

    if "jd_text_area_input" not in st.session_state:
        st.session_state["jd_text_area_input"] = st.session_state.get("jd_text", "")

    jd_input_text = st.text_area(
        "Paste Target Job Description (from LinkedIn, Indeed, or Careers portal):",
        height=180,
        placeholder="Paste full job posting requirements and qualifications here...",
        key="jd_text_area_input",
    )

    col_btn1, col_btn2 = st.columns([3, 1])
    with col_btn1:
        run_jd_match_btn = st.button("🎯 Analyze JD vs Profile & Optimize for ATS", type="primary", width="stretch", key="btn_run_jd_match")
    with col_btn2:
        st.button("🗑️ Clear JD Text", on_click=_clear_jd, type="secondary", width="stretch", key="btn_clear_jd_text")

    if run_jd_match_btn:
        effective_jd = (jd_input_text or st.session_state.get("jd_text_area_input", "") or st.session_state.get("jd_text", "")).strip()
        if not effective_jd:
            st.warning("Please paste or load a Job Description to analyze.")
        else:
            st.session_state["jd_text"] = effective_jd
            with st.spinner("Analyzing Job Description, calculating match percentage, and generating STAR bullet suggestions..."):
                cand_skills = []
                if st.session_state.get("parsed_resume") and st.session_state.parsed_resume.skills:
                    cand_skills = st.session_state.parsed_resume.skills
                elif st.session_state.get("user_profile") and st.session_state.user_profile.current_skills:
                    cand_skills = st.session_state.user_profile.current_skills
                else:
                    cand_skills = ["Python", "SQL", "Git"]

                target_role = (
                    st.session_state.user_profile.target_role
                    if st.session_state.get("user_profile")
                    else "Data Engineer"
                )

                jd_result = match_resume_to_jd(
                    user_skills=cand_skills,
                    jd_text=effective_jd,
                    target_role=target_role,
                )
                st.session_state["jd_match_result"] = jd_result

                if st.session_state.get("user_id"):
                    save_jd_match(st.session_state.user_id, jd_result)

    # Render JD Match Results
    if st.session_state.get("jd_match_result"):
        jd_res: JobDescriptionMatch = st.session_state.jd_match_result
        st.markdown("---")
        st.markdown(f"### 📊 Alignment Report for **{jd_res.job_title}**")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("JD Match Score", f"{jd_res.match_percentage:.1f}%")
        m2.metric("ATS Readiness Score", f"{jd_res.ats_score:.1f}%")
        m3.metric("Matched Skills", len(jd_res.matched_skills))
        m4.metric("Missing Essential Skills", len(jd_res.missing_required_skills))

        st.progress(jd_res.match_percentage / 100.0)

        c_req1, c_req2 = st.columns(2)
        with c_req1:
            st.success("##### ✅ Matched Skills in Your Profile")
            if jd_res.matched_skills:
                st.markdown(" ".join([f"`{s}`" for s in jd_res.matched_skills]))
            else:
                st.markdown("*No direct skill matches found in profile.*")

        with c_req2:
            st.error("##### 🎯 Missing Required Skills from JD")
            if jd_res.missing_required_skills:
                st.markdown(" ".join([f"`{s}`" for s in jd_res.missing_required_skills]))
            else:
                st.markdown("*All required skills are covered!*")

        if jd_res.missing_preferred_skills:
            st.warning(f"**Bonus / Preferred Skills to Consider**: {', '.join([f'`{s}`' for s in jd_res.missing_preferred_skills])}")

        with st.expander("🤖 **ATS Keyword & Readability Recommendations**", expanded=True):
            if jd_res.ats_missing_keywords:
                st.markdown(f"**High-Impact Keywords Missing from Your Profile**: {', '.join([f'`{kw}`' for kw in jd_res.ats_missing_keywords])}")
            for rec in jd_res.ats_recommendations:
                st.markdown(f"- 💡 {rec}")

        if jd_res.star_bullet_suggestions:
            st.markdown("### ✨ Tailored STAR-Method Resume Bullets")
            st.caption("Copy and customize these quantified achievement bullets for your resume to demonstrate hands-on experience in missing skills.")

            for s_idx, star in enumerate(jd_res.star_bullet_suggestions):
                with st.expander(f"📌 **{star.skill}** — High-Impact Resume Achievement", expanded=(s_idx == 0)):
                    st.markdown(f"- **Situation (Challenge)**: *{star.situation}*")
                    st.markdown(f"- **Task (Responsibility)**: *{star.task}*")
                    st.markdown(f"- **Action (Applied Method)**: *{star.action}*")
                    st.markdown(f"- **Result (Outcome)**: *{star.result}*")
                    st.markdown(f"**📋 Copyable Resume Bullet:**")
                    st.code(star.full_bullet, language="markdown")


# ----------------------------------------------------------------------------
# TAB 3: Skill Gaps Dashboard & Interactive DAG
# ----------------------------------------------------------------------------
with tab_gaps:
    # Auto-synthesize skill gaps if resume is present but analysis hasn't been triggered yet
    if not st.session_state.skill_gaps and st.session_state.get("parsed_resume"):
        res = st.session_state.parsed_resume
        role_to_use = st.session_state.get("form_role") or res.recommended_role or "Data Analyst"
        is_val, _, prof = validate_profile_inputs(
            name=res.name or "Learner",
            skills_str=", ".join(res.skills) if res.skills else "Python, SQL",
            experience=res.experience_level if res.experience_level not in ("Not Available", None, "") else "Fresher",
            target_role=role_to_use,
            study_hours=2.0,
            duration_weeks=8,
        )
        if is_val and prof:
            st.session_state.form_name = prof.name
            st.session_state.form_skills = ", ".join(prof.current_skills)
            st.session_state.form_exp = prof.experience
            st.session_state.form_role = prof.target_role
            run_and_save_profile_analysis(prof)
            st.rerun()
    elif not st.session_state.skill_gaps and st.session_state.get("user_profile"):
        run_and_save_profile_analysis(st.session_state.user_profile)
        st.rerun()

    if st.session_state.skill_gaps:
        gaps: List[SkillGap] = st.session_state.skill_gaps
        reqs = st.session_state.role_requirements or {}
        core_skills = reqs.get("core_skills", [])
        additional_skills = reqs.get("additional_skills", [])

        current_target_role = (
            st.session_state.user_profile.target_role
            if st.session_state.user_profile
            else (st.session_state.get("form_role") or "Data Analyst")
        )

        col_g_title, col_g_sel = st.columns([3, 2])
        with col_g_title:
            st.subheader(f"Skill Gap Benchmark for '{current_target_role}'")
        with col_g_sel:
            role_idx = AVAILABLE_ROLES.index(current_target_role) if current_target_role in AVAILABLE_ROLES else 0
            selected_gap_role = st.selectbox(
                "Benchmark Against Role",
                AVAILABLE_ROLES,
                index=role_idx,
                key="tab_gaps_role_selector",
                help="Switch role to immediately re-benchmark your skills and see gaps for that role",
            )
            if selected_gap_role != current_target_role:
                st.session_state.form_role = selected_gap_role
                if st.session_state.user_profile:
                    st.session_state.user_profile.target_role = selected_gap_role
                    run_and_save_profile_analysis(st.session_state.user_profile)
                elif st.session_state.get("parsed_resume"):
                    res = st.session_state.parsed_resume
                    is_val, _, new_prof = validate_profile_inputs(
                        name=res.name or "Learner",
                        skills_str=", ".join(res.skills) if res.skills else "Python, SQL",
                        experience=res.experience_level if res.experience_level not in ("Not Available", None, "") else "Fresher",
                        target_role=selected_gap_role,
                        study_hours=2.0,
                        duration_weeks=8,
                    )
                    if is_val and new_prof:
                        run_and_save_profile_analysis(new_prof)
                st.rerun()

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Required Skills", len(gaps))
        col2.metric("Core Must-Haves", len(core_skills))
        col3.metric("Additional Skills", len(additional_skills))
        claimed_count = sum(1 for g in gaps if g.current_level == "claimed")
        col4.metric("Claimed from Profile", claimed_count)

        st.markdown(
            "ℹ️ **Policy Note**: *`CLAIMED ≠ READY`*. Skills entered in your profile are marked as "
            "`Claimed (Unverified)` and must be validated through diagnostic assessment (Score $\\ge 7.0$) to contribute to Role Readiness."
        )

        # Strong Skills vs Priority Gaps Visual Comparison
        raw_vals = st.session_state.skill_validations or []
        val_map: Dict[str, Any] = {}
        if isinstance(raw_vals, dict):
            val_map = raw_vals
        elif isinstance(raw_vals, (list, tuple)):
            for v in raw_vals:
                skill_name = getattr(v, "skill", v.get("skill") if isinstance(v, dict) else str(v))
                if skill_name:
                    val_map[skill_name] = v

        strong_skills = [
            s for s, v in val_map.items()
            if getattr(v, "score", v.get("score") if isinstance(v, dict) else 0) is not None
            and getattr(v, "score", v.get("score") if isinstance(v, dict) else 0) >= 7.0
        ]
        weak_skills = [g.skill for g in gaps if g.skill not in strong_skills]

        c_str, c_wk = st.columns(2)
        with c_str:
            st.markdown("#### ✅ Validated Strengths (Score $\\ge 7.0$)")
            if strong_skills:
                for s in strong_skills:
                    v_item = val_map.get(s)
                    raw_sc = getattr(v_item, "score", v_item.get("score") if isinstance(v_item, dict) else 7.0)
                    sc = float(raw_sc) if raw_sc is not None else 7.0
                    st.markdown(f"**{s}** &mdash; `{sc:.1f}/10.0` (Validated)")
                    st.progress(min(1.0, max(0.0, sc / 10.0)))
            else:
                st.caption("No validated skills yet. Take a diagnostic assessment in Tab 6 to validate your claimed skills.")

        with c_wk:
            st.markdown("#### 🎯 Priority Skill Gaps to Bridge")
            if weak_skills:
                for s in weak_skills[:6]:
                    is_claimed = any(g.skill == s and g.current_level == "claimed" for g in gaps)
                    status_tag = "Claimed (Unverified)" if is_claimed else "Missing Gap"
                    col_sk1, col_sk2 = st.columns([3, 2])
                    with col_sk1:
                        st.markdown(f"**{s}** &mdash; *{status_tag}*")
                        st.progress(0.25 if is_claimed else 0.05)
                    with col_sk2:
                        if st.button(f"📚 View Courses", key=f"btn_course_gap_{s}", help=f"Explore verified courses for {s} in Skills & Courses tab"):
                            st.session_state.courses_search_query = s
                            st.session_state.courses_selected_skill = s
                            st.session_state.courses_filter_category = "All"
                            st.session_state.courses_filter_platform = "All"
                            st.session_state.courses_filter_difficulty = "All"
                            st.session_state.courses_filter_free = "All"
                            st.rerun()

                if st.session_state.get("courses_selected_skill"):
                    sel_s = st.session_state.courses_selected_skill
                    st.info(f"💡 Active filter: **{sel_s}**. Click the **📚 Skills & Courses** tab above to view tailored courses.")
            else:
                st.success("All required skills validated!")

        # Render Interactive Skill DAG Graph
        with st.expander("🗺️ **Interactive Skill Dependency & Mastery Graph (DAG)**", expanded=True):
            fig = build_skill_dependency_figure(
                target_role=st.session_state.user_profile.target_role,
                skill_gaps=st.session_state.skill_gaps,
                validations=st.session_state.skill_validations,
                progress=st.session_state.progress,
            )
            st.plotly_chart(fig, width="stretch")

        # Render structured table
        table_data = format_skill_gap_table(
            skill_gaps=gaps,
            skill_validations=st.session_state.skill_validations,
        )
        st.dataframe(table_data, width="stretch", hide_index=True)
    else:
        st.info("👈 Enter your profile details in the sidebar to view your curated skill gap analysis.")


# ----------------------------------------------------------------------------
# TAB 4: Personalized Learning Plan & Multi-Format Exporter
# ----------------------------------------------------------------------------
with tab_plan:
    if st.session_state.learning_plan:
        plan: LearningPlan = st.session_state.learning_plan
        col_hdr1, col_hdr2 = st.columns([3, 1])
        with col_hdr1:
            st.subheader(f"Personalized Roadmap for {st.session_state.user_profile.name if st.session_state.user_profile else 'Learner'}")
        with col_hdr2:
            if st.button("🔄 Regenerate Roadmap", width="stretch", key="tab_regen_plan_btn", help="Recompute personalized weekly roadmap based on current profile and skill gaps"):
                with st.spinner("Regenerating curriculum with AI..."):
                    if st.session_state.user_profile:
                        run_and_save_profile_analysis(st.session_state.user_profile)
                        st.success("Personalized roadmap refreshed successfully!")
                        st.rerun()

        col1, col2, col3 = st.columns(3)
        col1.metric("Target Role", plan.target_role)
        col2.metric("Duration", f"{plan.duration_weeks} Weeks")
        col3.metric("Total Study Hours", f"{plan.total_hours:.0f} Hours")

        # Export Learning Roadmap Section
        st.markdown("---")
        st.markdown("### 📥 Export Personalized Learning Roadmap")
        exp_col1, exp_col2, exp_col3 = st.columns(3)

        with exp_col1:
            ics_content = generate_ics_calendar(
                learning_plan=plan,
                study_hours_per_day=st.session_state.user_profile.study_hours_per_day if st.session_state.user_profile else 2.0,
            )
            st.download_button(
                label="📅 Download .ics Calendar Schedule",
                data=ics_content,
                file_name=f"learning_schedule_{plan.target_role.replace(' ', '_').lower()}.ics",
                mime="text/calendar",
                width="stretch",
                help="Import daily study blocks directly into Google Calendar, Apple Calendar, or Outlook."
            )

        with exp_col2:
            md_content = generate_markdown_roadmap(
                learning_plan=plan,
                user_profile=st.session_state.user_profile,
                readiness_result=st.session_state.readiness_result,
            )
            st.download_button(
                label="📄 Download Markdown Roadmap (.md)",
                data=md_content,
                file_name=f"learning_roadmap_{plan.target_role.replace(' ', '_').lower()}.md",
                mime="text/markdown",
                width="stretch",
                help="Download full study guide in Markdown format for Notion, Obsidian, or GitHub."
            )

        with exp_col3:
            pdf_bytes = generate_pdf_roadmap(
                learning_plan=plan,
                user_profile=st.session_state.user_profile,
                readiness_result=st.session_state.readiness_result,
            )
            st.download_button(
                label="📜 Download PDF Study Guide",
                data=pdf_bytes,
                file_name=f"learning_roadmap_{plan.target_role.replace(' ', '_').lower()}.pdf",
                mime="application/pdf",
                width="stretch",
                help="Download formatted, printable PDF study guide with curriculum table."
            )

        st.markdown("---")
        st.markdown("#### Weekly Modules & Practical Milestones")
        for w in plan.weeks:
            primary_topic = w.topics[0] if w.topics else f"Module {w.week}"
            subtopics_preview = f" — {', '.join(w.topics[1:3])}" if len(w.topics) > 1 else ""
            is_active_week = (w.week == 1)
            status_label = "🟢 Active Focus" if is_active_week else "🔵 Upcoming Milestone"
            with st.expander(f"📅 Week {w.week} ({status_label}): {primary_topic}{subtopics_preview}", expanded=(w.week <= 2)):
                st.markdown(f"**⏱️ Estimated Time**: `{w.estimated_hours:.1f} hours` &bull; **Status**: `{status_label}`")
                
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**🎯 Learning Objectives:**")
                    for obj in w.objectives:
                        st.markdown(f"- {obj}")

                with c2:
                    st.markdown("**🛠️ Hands-on Practice Tasks:**")
                    for task in w.practice_tasks:
                        st.markdown(f"- {task}")

                # Attached Verified Courses for Week
                all_catalog_ref = get_all_courses_catalog()
                uid_curr = st.session_state.get("user_id")
                ucp_ref = get_user_course_progress(uid_curr) if uid_curr else {}
                matched_week_courses = []
                for top in w.topics:
                    for c_cand in all_catalog_ref:
                        if top.lower() in c_cand.skill.lower() or c_cand.skill.lower() in top.lower():
                            if c_cand.course_id not in [m.course_id for m in matched_week_courses]:
                                matched_week_courses.append(c_cand)

                if matched_week_courses:
                    st.markdown("---")
                    st.markdown("**📚 Attached Courses for this Milestone:**")
                    for m_course in matched_week_courses[:2]:
                        p_rec = ucp_ref.get(m_course.course_id)
                        p_stat = p_rec.status if p_rec else "Not Started"
                        stat_color = "#10b981" if p_stat == "Completed" else ("#f59e0b" if p_stat == "In Progress" else "#94a3b8")
                        c_rc1, c_rc2 = st.columns([3, 1])
                        with c_rc1:
                            st.markdown(f"**[{m_course.title}]({m_course.url})** &bull; `{m_course.platform}` &bull; `{m_course.duration_hours:.1f} hrs`")
                            st.caption(f"Course Status: <span style='color: {stat_color}; font-weight: 600;'>{p_stat}</span>", unsafe_allow_html=True)
                        with c_rc2:
                            if p_stat != "Completed":
                                if st.button("✅ Mark Done", key=f"road_done_{w.week}_{m_course.course_id}"):
                                    if uid_curr:
                                        save_user_course_progress(uid_curr, m_course.course_id, "Completed", 100.0)
                                        st.rerun()
                            else:
                                st.markdown("✅ Completed")
    else:
        st.info("👈 Please upload your resume in the sidebar to extract your skills and generate your personalized learning roadmap.")


# ----------------------------------------------------------------------------
# TAB 5: Diagnostic Quiz Assessment
# ----------------------------------------------------------------------------
with tab_quiz:
    st.subheader("📝 Diagnostic Skill Assessment")
    st.markdown("Validate your technical skills with deterministic multiple-choice assessments.")

    # Determine topic choices
    topic_options = []
    if st.session_state.role_requirements:
        topic_options = (
            st.session_state.role_requirements.get("core_skills", []) +
            st.session_state.role_requirements.get("additional_skills", [])
        )
    if not topic_options:
        topic_options = ["ETL", "Python", "SQL", "Apache Spark", "Data Modeling", "Data Warehousing"]

    # Quiz Configuration Form
    c1, c2, c3, c4 = st.columns([3, 2, 2, 3])
    with c1:
        chosen_topic = st.selectbox(
            "Topic / Skill",
            topic_options,
            index=topic_options.index(st.session_state.current_topic) if st.session_state.current_topic in topic_options else 0,
        )
    with c2:
        chosen_diff = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=0)
    with c3:
        num_questions = st.number_input("Questions", min_value=1, max_value=10, value=5, step=1)
    with c4:
        st.write("")
        st.write("")
        gen_quiz_btn = st.button("⚡ Generate Quiz", type="secondary", width="stretch")

    if gen_quiz_btn:
        with st.spinner(f"Generating {chosen_diff} assessment for '{chosen_topic}'..."):
            user_lvl = st.session_state.user_profile.experience if st.session_state.user_profile else "Beginner"
            try:
                new_quiz = generate_quiz(
                    topic=chosen_topic,
                    difficulty=chosen_diff,
                    number_of_questions=int(num_questions),
                    user_level=user_lvl,
                    use_llm=True,
                )
                st.session_state.quiz = new_quiz
                st.session_state.current_topic = chosen_topic
                st.session_state.user_answers = {}
                st.session_state.assessment_result = None
                st.session_state.quiz_submitted = False
                st.success(f"Generated {len(new_quiz.questions)} questions for {chosen_topic}!")
            except Exception as e:
                st.error(f"Error generating quiz: {str(e)}")

    # Display Active Quiz
    if st.session_state.quiz:
        quiz: Quiz = st.session_state.quiz
        st.markdown("---")
        st.markdown(f"### 📝 Assessment: **{quiz.topic}** (Difficulty: `{quiz.difficulty}`)")

        with st.form(key="quiz_submission_form"):
            user_selections = {}
            total_q = len(quiz.questions)
            st.progress(1.0, text=f"Assessment active: {total_q} questions on {quiz.topic}")

            for idx, q in enumerate(quiz.questions):
                is_light_q = st.session_state.get("app_theme") == "light"
                q_box_bg = "#ffffff" if is_light_q else "#1e293b"
                q_box_border = "#e2e8f0" if is_light_q else "#334155"
                q_badge_color = "#4f46e5" if is_light_q else "#818cf8"

                st.markdown(
                    f"""
                    <div style="background: {q_box_bg}; border: 1px solid {q_box_border}; border-radius: 12px; padding: 14px 18px; margin-bottom: 12px;">
                        <div style="font-size: 0.78rem; font-weight: 700; color: {q_badge_color}; text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 4px;">
                            Question {idx + 1} of {total_q} &bull; Topic: {quiz.topic}
                        </div>
                        <div style="font-size: 1.02rem; font-weight: 600;">
                            {q.question}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                
                # Radio button with 1-based index keys
                selected_option = st.radio(
                    label=f"Choose answer for Q{idx + 1}:",
                    options=q.options,
                    key=f"q_radio_{idx}",
                    index=None,
                    label_visibility="collapsed",
                )
                user_selections[idx] = selected_option if selected_option is not None else st.session_state.get(f"q_radio_{idx}")
                st.write("")

            submit_quiz_btn = st.form_submit_button("📤 Submit Quiz Assessment", type="primary", width="stretch")

        if submit_quiz_btn:
            # Check unanswered
            unanswered = [idx + 1 for idx, ans in user_selections.items() if ans is None]
            if unanswered and len(unanswered) == len(quiz.questions):
                st.warning("Please select an answer before submitting the assessment.")
            else:
                with st.spinner("Evaluating answers deterministically and calculating adaptive response..."):
                    # Format user answers dict
                    formatted_answers = {
                        str(idx): (ans if ans is not None else "Unanswered")
                        for idx, ans in user_selections.items()
                    }
                    st.session_state.user_answers = formatted_answers

                    # Coerce learning plan to current LearningPlan class instance if needed
                    active_plan = st.session_state.learning_plan
                    if active_plan:
                        if isinstance(active_plan, dict):
                            try:
                                active_plan = LearningPlan(**active_plan)
                            except Exception:
                                pass
                        elif hasattr(active_plan, "model_dump") and not isinstance(active_plan, LearningPlan):
                            try:
                                active_plan = LearningPlan(**active_plan.model_dump())
                            except Exception:
                                pass
                        st.session_state.learning_plan = active_plan

                    # Run complete LangGraph assessment-progress workflow
                    eval_state = run_assessment_progress_flow(
                        quiz=quiz,
                        user_answers=formatted_answers,
                        user_profile=st.session_state.user_profile,
                        learning_plan=active_plan,
                        role_requirements=st.session_state.role_requirements,
                        skill_gaps=st.session_state.skill_gaps,
                        progress=st.session_state.progress,
                        skill_validations=st.session_state.skill_validations,
                    )

                    # Update session state with workflow results
                    st.session_state.assessment_result = eval_state.get("assessment_result")
                    st.session_state.adaptive_decision = eval_state.get("adaptive_decision")
                    st.session_state.progress = eval_state.get("progress")
                    st.session_state.progress_summary = eval_state.get("progress_summary")
                    st.session_state.skill_validations = eval_state.get("skill_validations")
                    st.session_state.readiness_result = eval_state.get("readiness_result")
                    if eval_state.get("learning_plan"):
                        st.session_state.learning_plan = eval_state.get("learning_plan")

                    st.session_state.quiz_submitted = True

                    # Persist assessment, progress, and adaptive state to SQLite
                    try:
                        if not st.session_state.user_id and st.session_state.user_profile:
                            st.session_state.user_id = get_or_create_user(st.session_state.user_profile)

                        uid = st.session_state.user_id
                        if uid:
                            # 1. Save quiz attempt & assessment result
                            evaluations = st.session_state.assessment_result
                            if evaluations:
                                current_prog = next(
                                    (p for p in (st.session_state.progress or []) if p.skill.lower() == quiz.topic.lower()),
                                    None,
                                )
                                attempt_num = current_prog.attempt_number if current_prog else 1
                                quiz_attempt_id = save_quiz_attempt(
                                    user_id=uid,
                                    topic=quiz.topic,
                                    difficulty=quiz.difficulty,
                                    attempt_number=attempt_num,
                                    assessment_result=evaluations,
                                )
                                save_assessment_result(quiz_attempt_id, evaluations)

                            # 2. Save progress records
                            if st.session_state.progress:
                                save_progress(uid, st.session_state.progress)

                            # 3. Save skill validations
                            if st.session_state.skill_validations:
                                save_skill_validations(uid, st.session_state.skill_validations)

                            # 4. Save adaptive decision
                            if st.session_state.adaptive_decision:
                                save_adaptive_decision(uid, st.session_state.adaptive_decision)

                            # 5. Save readiness result
                            if st.session_state.readiness_result:
                                save_readiness_result(uid, st.session_state.readiness_result)

                            # 6. Save updated learning plan
                            if st.session_state.learning_plan:
                                save_learning_plan(uid, st.session_state.learning_plan)

                            # 7. Generate & Save next resource recommendations
                            next_rec_topic = quiz.topic
                            if st.session_state.adaptive_decision and st.session_state.adaptive_decision.recommended_topics:
                                next_rec_topic = st.session_state.adaptive_decision.recommended_topics[0]

                            rec_state = run_resource_recommendation_flow(
                                topic=next_rec_topic,
                                user_profile=st.session_state.user_profile,
                                role_requirements=st.session_state.role_requirements,
                                skill_gaps=st.session_state.skill_gaps,
                                adaptive_decision=st.session_state.adaptive_decision,
                                progress=st.session_state.progress,
                                assessment_result=evaluations,
                            )
                            st.session_state.resource_recommendation = rec_state.get("resource_recommendation")
                            if st.session_state.resource_recommendation:
                                save_resource_recommendation(uid, st.session_state.resource_recommendation)

                            # 8. Compute and persist Next Best Action decision via Agent Router
                            post_quiz_state: Dict[str, Any] = {
                                "user_profile": st.session_state.user_profile,
                                "role_requirements": st.session_state.role_requirements,
                                "skill_gaps": st.session_state.skill_gaps,
                                "progress": st.session_state.progress,
                                "skill_validations": st.session_state.skill_validations,
                                "assessment_result": evaluations,
                                "adaptive_decision": st.session_state.adaptive_decision,
                                "current_topic": quiz.topic,
                            }
                            next_action = select_agent_action(post_quiz_state)
                            st.session_state.selected_action = next_action
                            save_agent_action(uid, next_action)
                    except Exception as db_err:
                        st.warning(f"Could not persist quiz results to SQLite: {str(db_err)}")

        # Render Assessment Results & Question Feedback
        if st.session_state.assessment_result:
            evaluations: List[AnswerEvaluation] = st.session_state.assessment_result
            summary_stats = calculate_quiz_summary(evaluations)

            st.markdown("---")
            st.markdown("### 📊 Assessment Performance Score")

            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Final Score", f"{summary_stats['average_score']:.1f} / 10.0")
            col2.metric("Percentage", f"{summary_stats['percentage']:.0f}%")
            col3.metric("Correct Answers", f"{summary_stats['number_correct']} / {len(evaluations)}")
            col4.metric("Coaching Verdict", summary_stats["recommended_action"])

            st.markdown("#### 🔍 Question-by-Question Detailed Feedback")
            for idx, ev in enumerate(evaluations):
                is_correct = ev.correct
                box_color = "✅" if is_correct else "❌"
                status_text = "Correct (+10 pts)" if is_correct else "Incorrect (0 pts)"

                with st.expander(f"{box_color} Q{idx + 1}: {ev.question} — **{status_text}**", expanded=(not is_correct)):
                    st.markdown(f"- **Your Answer**: `{ev.user_answer}`")
                    if idx < len(quiz.questions):
                        st.markdown(f"- **Correct Answer**: `{quiz.questions[idx].correct_answer}`")
                    st.markdown(f"- **Feedback**: {ev.feedback}")
                    if ev.missing_concepts:
                        st.markdown(f"- **Concepts to Review**: *{', '.join(ev.missing_concepts)}*")
                    if ev.recommended_action:
                        st.markdown(f"- **Recommended Action**: `{ev.recommended_action}`")
    else:
        st.info("Click **'⚡ Generate Quiz'** above to begin testing your skills.")


# ----------------------------------------------------------------------------
# TAB 5: Adaptive AI Recommendation
# ----------------------------------------------------------------------------
with tab_adaptive:
    # Modern AI Learning Coach Strategic Guidance
    prof_ad = st.session_state.get("user_profile")
    t_role_ad = prof_ad.target_role if prof_ad else "Data Engineer"
    r_pct_ad = st.session_state.readiness_result.readiness_percentage if st.session_state.readiness_result else 0.0
    is_light_ad = st.session_state.get("app_theme") == "light"

    st.markdown(
        f"""
        <div style="background: {'linear-gradient(135deg, rgba(79, 70, 229, 0.08), rgba(99, 102, 241, 0.04))' if is_light_ad else 'linear-gradient(135deg, rgba(79, 70, 229, 0.22), rgba(15, 23, 42, 0.7))'}; border: 1px solid {'#c7d2fe' if is_light_ad else '#4338ca'}; border-radius: 14px; padding: 18px 22px; margin-bottom: 18px;">
            <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 8px;">
                <span style="font-size: 1.5rem;">🤖</span>
                <span style="font-size: 1.15rem; font-weight: 700; color: {'#1e1b4b' if is_light_ad else '#f8fafc'};">AI Learning Coach Strategic Advisory</span>
            </div>
            <p style="margin: 0; color: {'#475569' if is_light_ad else '#cbd5e1'}; font-size: 0.95rem; line-height: 1.5;">
                Evaluating benchmark mastery for <strong>{t_role_ad}</strong> (Current Validated Readiness: <strong>{r_pct_ad:.1f}%</strong>). 
                Follow the autonomous action recommendations below to systematically eliminate high-priority skill gaps.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ------------------------------------------------------------------------
    # SECTION 1: Agent Decision Panel (Agentic Router & Tool Selection)
    # ------------------------------------------------------------------------
    st.subheader("🤖 Agent Decision & Next Best Action")
    st.caption("Deterministic multi-factor routing policy • Prerequisite protection • Autonomous tool execution")

    # If action is not computed yet, attempt to compute from current state
    if not st.session_state.selected_action and st.session_state.user_profile:
        current_state_ctx: Dict[str, Any] = {
            "user_profile": st.session_state.user_profile,
            "role_requirements": st.session_state.role_requirements,
            "skill_gaps": st.session_state.skill_gaps,
            "progress": st.session_state.progress,
            "skill_validations": st.session_state.skill_validations,
            "assessment_result": st.session_state.assessment_result,
            "adaptive_decision": st.session_state.adaptive_decision,
            "current_topic": st.session_state.current_topic,
        }
        st.session_state.selected_action = select_agent_action(current_state_ctx)

    if st.session_state.selected_action:
        act: AgentAction = st.session_state.selected_action

        action_badge_map = {
            "advance": ("🟢 ➡️ Advance", st.success),
            "revise": ("🔴 🔄 Foundational Revision", st.error),
            "practice": ("🟡 🎯 Targeted Practice", st.warning),
            "learn": ("📘 🚀 Initial Learning", st.info),
            "complete": ("🏆 🎉 Core Roadmap Completed", st.success),
            "quiz": ("📝 ⚡ Diagnostic Assessment", st.info),
            "resource_recommendation": ("📚 📖 Resource Study", st.info),
        }
        badge_label, alert_func = action_badge_map.get(act.action_type.lower(), (act.action_type.upper(), st.info))

        st.markdown(f"### Decision: `{badge_label}`")

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Target Topic", act.topic)
        c2.metric("Selected Tool", act.selected_tool.replace("_", " ").title())
        c3.metric("Difficulty Level", act.difficulty)
        c4.metric("Priority", act.priority)

        alert_func(f"**Educational Rationale**: {act.reason}")

        # Audit Decision Trace Expander
        if act.decision_trace:
            dt = act.decision_trace
            with st.expander("🔍 Agent Decision Audit Trace (Observable Facts & Rules)", expanded=False):
                st.markdown(f"- **Triggered Rule**: `{dt.selected_rule}`")
                st.markdown(f"- **Final Action Outcome**: {dt.final_action}")
                if dt.observed_state:
                    st.markdown("**Observable State Facts:**")
                    for fact in dt.observed_state:
                        st.markdown(f"  • {fact}")
                if dt.rules_considered:
                    st.markdown("**Rules Evaluated:**")
                    for r_name in dt.rules_considered:
                        st.markdown(f"  • {r_name}")

        # Execute Recommended Action Button
        exec_btn = st.button("▶️ Execute Recommended Action", type="primary", width="stretch")
        if exec_btn:
            with st.spinner(f"Agent Router executing '{act.action_type}' action for '{act.topic}'..."):
                current_state_to_execute: Dict[str, Any] = {
                    "user_profile": st.session_state.user_profile,
                    "role_requirements": st.session_state.role_requirements,
                    "skill_gaps": st.session_state.skill_gaps,
                    "progress": st.session_state.progress,
                    "skill_validations": st.session_state.skill_validations,
                    "current_topic": act.topic,
                    "difficulty": act.difficulty,
                    "assessment_result": st.session_state.assessment_result,
                    "adaptive_decision": st.session_state.adaptive_decision,
                }
                exec_state = execute_agent_action(act, current_state_to_execute)

                # Sync state
                st.session_state.current_topic = exec_state.get("current_topic", act.topic)
                st.session_state.resource_recommendation = exec_state.get("resource_recommendation")
                st.session_state.quiz = exec_state.get("quiz")
                st.session_state.user_answers = {}
                st.session_state.assessment_result = None
                st.session_state.quiz_submitted = False

                if st.session_state.user_id:
                    save_agent_action(st.session_state.user_id, act)
                    if st.session_state.resource_recommendation:
                        save_resource_recommendation(st.session_state.user_id, st.session_state.resource_recommendation)

                st.success(f"Action '{act.action_type.upper()}' executed for '{act.topic}'! Resources prepared below.")
                st.rerun()
    else:
        st.info("👈 Enter your profile details in the sidebar to generate intelligent agent routing decisions.")

    st.markdown("---")

    # ------------------------------------------------------------------------
    # SECTION 2: Adaptive Learning Decision Details (if available)
    # ------------------------------------------------------------------------
    if st.session_state.adaptive_decision:
        decision: AdaptiveLearningDecision = st.session_state.adaptive_decision
        st.subheader(f"Adaptive Assessment Evaluation for **{decision.topic}**")

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Assessment Score", f"{decision.score:.1f} / 10.0")
        c2.metric("Score Percentage", f"{decision.percentage:.0f}%")
        c3.metric("Ready to Advance", "Yes" if decision.should_advance else "No (Prerequisites/Review Needed)")
        c4.metric("Next Difficulty", decision.difficulty)

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("##### 📌 Recommended Next Focus Topics:")
            if decision.recommended_topics:
                for t in decision.recommended_topics:
                    st.markdown(f"- **{t}**")
            else:
                st.markdown(f"- **{decision.topic}**")

        with col_b:
            st.markdown("##### 🏋️ Action Items Added to Roadmap:")
            st.markdown(f"- **Additional Practice Exercises Scheduled**: `{decision.exercises_to_add}`")
            st.markdown(f"- **Reassessment Permitted**: `{'Yes' if decision.reassessment_allowed else 'Max Attempts (2) Reached'}`")
    else:
        st.info("Complete and submit a diagnostic assessment in the **'Diagnostic Assessment'** tab to generate dynamic adaptive coaching decisions.")

    # ------------------------------------------------------------------------
    # SECTION 3: Recommended Learning Resources
    # ------------------------------------------------------------------------
    st.subheader("📚 Recommended Learning Resources")

    # MCP Status Card
    try:
        from mcp_layer.registry import get_mcp_service
        mcp_svc = get_mcp_service()
        mcp_status = mcp_svc.get_status_summary()
    except Exception:
        mcp_status = {
            "mcp_layer": "Unavailable",
            "server": "Learning Resource MCP",
            "available_tools": 0,
            "last_tool": "None",
            "last_skill": "None",
            "status": "N/A",
            "fallback": "Yes",
            "latency_ms": 0.0,
            "is_healthy": False,
        }

    layer_color = "#38a169" if mcp_status["mcp_layer"] == "Active" else "#dd6b20"
    st.markdown(
        f"""
        <div style="background-color: #1a202c; border: 1px solid #2d3748; border-radius: 8px; padding: 12px 16px; margin-bottom: 12px;">
            <div style="display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px;">
                <div>
                    <span style="font-weight: 700; color: {layer_color};">🔌 MCP Layer: {mcp_status['mcp_layer']}</span>
                    &nbsp;&bull;&nbsp;
                    <span style="color: #e2e8f0;">Server: <strong>{mcp_status['server']}</strong></span>
                    &nbsp;&bull;&nbsp;
                    <span style="color: #e2e8f0;">Available Tools: <strong>{mcp_status['available_tools']}</strong></span>
                </div>
                <div>
                    <span style="color: #a0aec0; font-size: 0.9em;">Last Tool: <code>{mcp_status['last_tool']}</code></span>
                    &nbsp;&bull;&nbsp;
                    <span style="color: #a0aec0; font-size: 0.9em;">Skill: <code>{mcp_status['last_skill']}</code></span>
                    &nbsp;&bull;&nbsp;
                    <span style="color: {'#38a169' if mcp_status['status'] == 'Success' else '#e2e8f0'}; font-size: 0.9em;">Status: <strong>{mcp_status['status']}</strong></span>
                    &nbsp;&bull;&nbsp;
                    <span style="color: #a0aec0; font-size: 0.9em;">Fallback: <strong>{mcp_status['fallback']}</strong></span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Optional Developer/Debug Section: MCP Activity (collapsed by default)
    with st.expander("🛠️ MCP Activity", expanded=False):
        try:
            recent_logs = mcp_svc.get_recent_logs(limit=10)
            if recent_logs:
                st.caption("Recent MCP Invocations (SQLite Audited):")
                for log_item in recent_logs:
                    l_tool = log_item.get("tool_name", "tool")
                    l_skill = log_item.get("skill", "N/A")
                    l_status = log_item.get("status", "Success")
                    l_latency = float(log_item.get("latency_ms", 0.0))
                    l_fallback = "Fallback: Yes" if log_item.get("fallback_used") else "Fallback: No"
                    l_source = log_item.get("result_source", "Learning Resource MCP")
                    st.markdown(f"`{l_tool}` &nbsp;|&nbsp; **{l_skill}** &nbsp;|&nbsp; `{l_status}` &nbsp;|&nbsp; `{l_latency:.0f} ms` &nbsp;|&nbsp; *{l_source}* &nbsp;(`{l_fallback}`)")
            else:
                st.info("No MCP tool calls logged yet in this session.")
        except Exception as e:
            st.caption(f"Activity logs unavailable: {e}")

    if st.session_state.resource_recommendation:
        rec: ResourceRecommendation = st.session_state.resource_recommendation
        rec_source = getattr(rec, "source", "Learning Resource MCP") or "Learning Resource MCP"

        col_title, col_src = st.columns([3, 1])
        with col_title:
            st.markdown(f"#### Personalized Study Materials for **{rec.topic}** (`{rec.learner_level}` Level)")
        with col_src:
            st.markdown(f"**Source**: `{rec_source}`")
        
        if rec.learning_focus:
            st.markdown("##### 🎯 Learning Focus & Objectives:")
            for foc in rec.learning_focus:
                st.markdown(f"- {foc}")

        st.markdown("##### 📖 Curated & Ranked Resources:")
        for idx, item in enumerate(rec.recommended_resources):
            r = item.resource
            type_icons = {
                "documentation": "📄 Documentation",
                "tutorial": "📝 Tutorial",
                "practice": "💻 Hands-on Practice",
                "video": "🎥 Video",
                "project": "🚀 Challenge Project",
            }
            type_label = type_icons.get(r.resource_type.lower(), r.resource_type.capitalize())

            with st.container():
                col_r1, col_r2 = st.columns([3, 1])
                with col_r1:
                    st.markdown(f"**{item.recommended_order}. {r.title}**")
                    st.caption(f"{r.description}")
                    st.markdown(f"*Rationale*: `{item.reason}`")
                with col_r2:
                    st.markdown(f"`{type_label}`")
                    st.markdown(f"**Difficulty**: `{r.difficulty}` | **Time**: `{r.estimated_minutes} min`")
                    st.markdown(f"[🔗 Open Resource]({r.url})")
                st.markdown("---")

        c_time, c_step = st.columns([1, 2])
        with c_time:
            st.metric("⏱ Total Estimated Study Time", f"{rec.total_estimated_minutes} mins")
        with c_step:
            st.info(f"**📝 Next Actionable Step**: {rec.next_step}")

        # Start Learning button
        if st.button(f"▶️ Start Learning '{rec.topic}'", type="secondary", width="stretch"):
            st.session_state.current_topic = rec.topic
            st.session_state.quiz = None
            st.session_state.quiz_submitted = False
            st.session_state.user_answers = {}
            st.success(f"Focus topic switched to '{rec.topic}'. Navigate to '🧠 Diagnostic Assessment' tab to test your mastery!")
    else:
        st.info("Analyze your profile or submit an assessment to generate personalized learning resource recommendations.")



# ----------------------------------------------------------------------------
# TAB 8: Skills & Courses Module
# ----------------------------------------------------------------------------
with tab_courses:
    user_prof = st.session_state.get("user_profile")
    user_uid = st.session_state.get("user_id")
    has_active_role = user_prof and user_prof.target_role and user_prof.target_role not in ("Not Selected", "None", "")

    # Retrieve all verified courses
    all_courses_list = get_all_courses_catalog()

    # User Course Progress from SQLite
    user_course_progress_map = get_user_course_progress(user_uid) if user_uid else {}

    # Top Header
    st.subheader("📚 Verified Technical Skills & Courses")
    st.caption("Curated, production-aligned courses from premier learning platforms: Coursera, DeepLearning.AI, freeCodeCamp, Hugging Face, Microsoft Learn, and Google Cloud.")

    # -------------------------------------------------------------------------
    # 1. My Enrolled Courses & Progress Tracker (Displayed First)
    # -------------------------------------------------------------------------
    st.markdown("### 📈 My Enrolled Courses & Learning Progress")

    all_user_courses = list(user_course_progress_map.values())
    in_prog_list = [p for p in all_user_courses if p.status == "In Progress"]
    comp_list = [p for p in all_user_courses if p.status == "Completed"]
    total_enrolled = len(in_prog_list) + len(comp_list)

    if total_enrolled == 0:
        st.info("You haven't enrolled in any courses yet. Click **'🚀 Start'** on any recommended course below to track your learning journey.")
    else:
        completion_ratio = (len(comp_list) / total_enrolled) * 100.0 if total_enrolled > 0 else 0.0
        c_tr1, c_tr2, c_tr3 = st.columns(3)
        c_tr1.metric("Enrolled Courses", total_enrolled)
        c_tr2.metric("Completed", len(comp_list))
        c_tr3.metric("Completion Rate", f"{completion_ratio:.0f}%")

        st.progress(completion_ratio / 100.0)

        c_tab1, c_tab2 = st.tabs([f"⏳ In Progress ({len(in_prog_list)})", f"✅ Completed ({len(comp_list)})"])
        with c_tab1:
            if not in_prog_list:
                st.caption("No courses currently in progress.")
            else:
                for ip in in_prog_list:
                    crs_info = get_course(ip.course_id)
                    if crs_info:
                        col_ip1, col_ip2 = st.columns([3, 1])
                        with col_ip1:
                            st.markdown(f"**[{crs_info.title}]({crs_info.url})** &bull; `{crs_info.platform}` &bull; Skill: `{crs_info.skill}`")
                            st.caption(f"Started: `{ip.started_at[:10] if ip.started_at else 'Recently'}` &bull; Progress: `{ip.progress_percentage:.0f}%`")
                        with col_ip2:
                            if st.button("Mark Completed", key=f"my_comp_{ip.course_id}", width="stretch"):
                                if user_uid:
                                    save_user_course_progress(user_uid, ip.course_id, "Completed", 100.0)
                                    st.rerun()

        with c_tab2:
            if not comp_list:
                st.caption("No courses completed yet.")
            else:
                for cp in comp_list:
                    crs_info = get_course(cp.course_id)
                    if crs_info:
                        st.markdown(f"✅ **[{crs_info.title}]({crs_info.url})** &bull; `{crs_info.platform}` &bull; Skill: `{crs_info.skill}` &bull; Completed: `{cp.completed_at[:10] if cp.completed_at else 'Yes'}`")

    st.markdown("---")

    if not has_active_role:
        st.info("👈 **Please upload your resume or select your target role in the sidebar** to activate your personalized skills dashboard, gap analysis, and tailored course recommendations.")
        st.markdown("---")
        st.markdown("### 🌐 Explore Verified Course Catalog")
    else:
        target_role_name = user_prof.target_role
        reqs_data = st.session_state.get("role_requirements") or {}
        gaps_list = st.session_state.get("skill_gaps") or []
        vals_data = st.session_state.get("skill_validations") or []
        progs_data = st.session_state.get("progress") or []
        jd_match_data = st.session_state.get("jd_match_result")

        # ---------------------------------------------------------------------
        # 1. Skills Dashboard Overview Metrics
        # ---------------------------------------------------------------------
        core_reqs = reqs_data.get("core_skills", [])
        additional_reqs = reqs_data.get("additional_skills", [])
        total_req_count = len(core_reqs) + len(additional_reqs) if (core_reqs or additional_reqs) else len(gaps_list)

        # Count acquired/claimed vs missing
        claimed_count = sum(1 for g in gaps_list if g.current_level == "claimed")
        missing_count = sum(1 for g in gaps_list if g.current_level == "missing")
        
        # Count courses in progress & completed
        in_progress_courses = [p for p in user_course_progress_map.values() if p.status == "In Progress"]
        completed_courses = [p for p in user_course_progress_map.values() if p.status == "Completed"]
        
        readiness_score_str = "Not Assessed"
        if st.session_state.get("readiness_result"):
            readiness_score_str = f"{st.session_state.readiness_result.readiness_percentage:.1f}%"

        st.markdown("#### 📊 Role Skills Overview")
        col_m1, col_m2, col_m3, col_m4, col_m5 = st.columns(5)
        col_m1.metric("🎯 Target Role", target_role_name)
        col_m2.metric("📋 Total Skills Required", total_req_count)
        col_m3.metric("⚠️ Identified Skill Gaps", missing_count)
        col_m4.metric("🚀 Overall Readiness", readiness_score_str)
        col_m5.metric("📖 Courses In Progress", len(in_progress_courses))

        # Skills matrix with badges
        with st.expander("🔍 **View Detailed Skill Gap & Competency Breakdown**", expanded=False):
            if gaps_list:
                for gap_item in gaps_list:
                    is_gap = getattr(gap_item, "gap", "").lower() in ("missing", "high") or getattr(gap_item, "current_level", "").lower() in ("missing", "none")
                    c_badge = "🔴 Missing Gap" if is_gap else "🔵 Claimed (Unverified)"
                    req_lvl = getattr(gap_item, "required_level", None) or getattr(gap_item, "importance", "Intermediate")
                    cat_val = getattr(gap_item, "category", "Core")
                    c_col1, c_col2 = st.columns([3, 1])
                    with c_col1:
                        st.markdown(f"**{gap_item.skill}** &bull; Category: `{cat_val}` &bull; Benchmark: `{req_lvl}` &bull; *{c_badge}*")
                    with c_col2:
                        if st.button("Filter Courses", key=f"tbl_filter_{gap_item.skill}"):
                            st.session_state.courses_search_query = gap_item.skill
                            st.session_state.courses_selected_skill = gap_item.skill
                            st.rerun()

        st.markdown("---")

        # ---------------------------------------------------------------------
        # 2. Personalized Course Recommendations
        # ---------------------------------------------------------------------
        st.markdown("### 🎯 Recommended Courses for Your Skill Gaps")
        st.caption("Ranked deterministically using your target role requirements, diagnostic quiz results, and identified skill gaps.")

        recommendations = recommend_courses_for_learner(
            user_profile=user_prof,
            role_requirements=reqs_data,
            skill_gaps=gaps_list,
            skill_validations=vals_data,
            progress_records=progs_data,
            user_course_progress=user_course_progress_map,
            jd_match=jd_match_data,
            limit=6,
        )

        if recommendations:
            ai_guidance = generate_ai_course_guidance(user_prof, recommendations, target_role_name)
            st.info(ai_guidance)

            # Render recommendation cards in 2-column grid
            rec_cols = st.columns(2)
            for idx, rec in enumerate(recommendations):
                c = rec.course
                col_target = rec_cols[idx % 2]
                with col_target:
                    plat_style = get_platform_badge_style(c.platform)
                    diff_style = get_difficulty_badge_style(c.difficulty)
                    price_pill = (
                        '<span style="background: rgba(16, 185, 129, 0.16); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.35); border-radius: 5px; padding: 2px 7px; font-size: 0.74rem; font-weight: 700;">🟢 FREE</span>'
                        if c.is_free
                        else '<span style="background: rgba(14, 165, 233, 0.16); color: #38bdf8; border: 1px solid rgba(14, 165, 233, 0.35); border-radius: 5px; padding: 2px 7px; font-size: 0.74rem; font-weight: 700;">🔵 PAID</span>'
                    )
                    status_badge = rec.user_status
                    if status_badge == "Completed":
                        stat_pill = '<span style="background: rgba(16, 185, 129, 0.18); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.4); border-radius: 6px; padding: 2px 8px; font-size: 0.76rem; font-weight: 700;">✅ Completed</span>'
                    elif status_badge == "In Progress":
                        stat_pill = '<span style="background: rgba(245, 158, 11, 0.18); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.4); border-radius: 6px; padding: 2px 8px; font-size: 0.76rem; font-weight: 700;">⏳ In Progress</span>'
                    else:
                        stat_pill = '<span style="background: rgba(100, 116, 139, 0.18); color: #94a3b8; border: 1px solid rgba(100, 116, 139, 0.35); border-radius: 6px; padding: 2px 8px; font-size: 0.76rem; font-weight: 600;">⚪ Not Started</span>'

                    with st.container(border=True):
                        st.markdown(
                            f"""
                            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                                <span style="{plat_style}">{c.platform}</span>
                                <span style="{diff_style}">{c.difficulty}</span>
                            </div>
                            <div style="font-size: 1.05rem; font-weight: 700; color: #f8fafc; margin-bottom: 6px; line-height: 1.35; min-height: 2.8rem; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;">{c.title}</div>
                            <div style="display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-bottom: 8px;">
                                <span style="background: rgba(99, 102, 241, 0.15); color: #a5b4fc; border: 1px solid rgba(99, 102, 241, 0.3); border-radius: 5px; padding: 2px 7px; font-size: 0.74rem; font-weight: 600;">🎯 {c.skill}</span>
                                <span style="background: rgba(148, 163, 184, 0.12); color: #cbd5e1; border: 1px solid rgba(148, 163, 184, 0.25); border-radius: 5px; padding: 2px 7px; font-size: 0.74rem;">⏱️ {c.duration_hours:.1f} hrs</span>
                                {price_pill}
                                <span style="background: rgba(245, 158, 11, 0.12); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.25); border-radius: 5px; padding: 2px 7px; font-size: 0.74rem; font-weight: 600;">★ {c.rating}</span>
                            </div>
                            <div style="font-size: 0.86rem; color: #cbd5e1; margin-bottom: 10px; line-height: 1.5; min-height: 3.8rem; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden;">{c.description}</div>
                            <div style="font-size: 0.80rem; color: #e2e8f0; line-height: 1.45; background: rgba(99, 102, 241, 0.08); border-left: 3px solid #6366f1; border-radius: 6px; padding: 8px 12px; margin-bottom: 12px;">
                                <span style="color: #a5b4fc; font-weight: 700;">💡 Match Rationale:</span> {rec.reason}
                            </div>
                            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                                <div>{stat_pill}</div>
                                <div style="font-size: 0.82rem; font-weight: 600; color: #cbd5e1;">{rec.progress_percentage:.0f}%</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                        st.progress(rec.progress_percentage / 100.0)

                        btn_c1, btn_c2, btn_c3 = st.columns([1, 1, 1])
                        with btn_c1:
                            if status_badge != "In Progress" and status_badge != "Completed":
                                if st.button("🚀 Start", key=f"btn_start_rec_{c.course_id}", width="stretch", help="Mark as In Progress and start learning"):
                                    if user_uid:
                                        save_user_course_progress(user_uid, c.course_id, "In Progress", 25.0)
                                        st.rerun()
                            elif status_badge == "In Progress":
                                if st.button("▶️ Resume", key=f"btn_resume_rec_{c.course_id}", width="stretch", help="Continue course"):
                                    st.markdown(f"[Go to Course ↗]({c.url})")
                        with btn_c2:
                            if status_badge != "Completed":
                                if st.button("✅ Complete", key=f"btn_comp_rec_{c.course_id}", width="stretch", help="Mark course as 100% completed"):
                                    if user_uid:
                                        save_user_course_progress(user_uid, c.course_id, "Completed", 100.0)
                                        st.rerun()
                            else:
                                st.caption("🎉 Done!")
                        with btn_c3:
                            st.link_button("🔗 Open", c.url, width="stretch", help=f"Open verified course on {c.platform}")

        st.markdown("---")

    # -------------------------------------------------------------------------
    # 3. Course Search, Multi-Filter & Full Catalog
    # -------------------------------------------------------------------------
    st.markdown("### 🔍 Search & Filter Verified Course Catalog")

    # Active filter notification if pre-filtered from Skill Gap tab
    current_search_default = st.session_state.get("courses_search_query", "")
    if current_search_default:
        col_flt_info, col_flt_clr = st.columns([4, 1])
        with col_flt_info:
            st.info(f"💡 Showing courses filtered for: **`{current_search_default}`**")
        with col_flt_clr:
            if st.button("❌ Clear Filter", key="btn_clear_course_filter", width="stretch"):
                st.session_state.courses_search_query = ""
                st.session_state.courses_selected_skill = None
                st.rerun()

    # Search bar
    search_term = st.text_input(
        "Search Courses by Title, Skill, or Topic",
        value=st.session_state.get("courses_search_query", ""),
        placeholder="e.g. LangGraph, RAG, PyTorch, Docker, Apache Spark, SQL...",
        key="course_search_input",
    )

    f_col1, f_col2, f_col3, f_col4, f_col5 = st.columns(5)
    with f_col1:
        difficulty_filter = st.selectbox("Difficulty", ["All", "Beginner", "Intermediate", "Advanced"], index=0, key="c_diff_filter")
    with f_col2:
        cost_filter = st.selectbox("Cost", ["All", "Free Only", "Paid Only"], index=0, key="c_cost_filter")
    with f_col3:
        all_categories = ["All"] + sorted(list({c.category for c in all_courses_list}))
        category_filter = st.selectbox("Category", all_categories, index=0, key="c_cat_filter")
    with f_col4:
        all_platforms = ["All"] + sorted(list({c.platform for c in all_courses_list}))
        platform_filter = st.selectbox("Platform", all_platforms, index=0, key="c_plat_filter")
    with f_col5:
        sort_choice = st.selectbox("Sort By", ["Relevance & Rating", "Duration: Low to High", "Duration: High to Low", "Rating: High to Low"], index=0, key="c_sort_filter")

    sort_param_map = {
        "Relevance & Rating": "relevance",
        "Duration: Low to High": "duration_asc",
        "Duration: High to Low": "duration_desc",
        "Rating: High to Low": "rating",
    }

    filtered_courses = filter_and_sort_courses(
        courses=all_courses_list,
        search_query=search_term,
        difficulty=difficulty_filter,
        free_or_paid=cost_filter,
        category=category_filter,
        platform=platform_filter,
        sort_by=sort_param_map.get(sort_choice, "relevance"),
    )

    st.caption(f"Showing **{len(filtered_courses)}** verified courses matching current criteria.")

    if not filtered_courses:
        st.warning("No courses found matching the selected search query and filters. Try clearing your search term or selecting 'All' for filters.")
        if st.button("🔄 Reset All Filters", key="reset_catalog_filters_btn"):
            st.session_state["c_diff_filter"] = "All"
            st.session_state["c_cost_filter"] = "All"
            st.session_state["c_cat_filter"] = "All"
            st.session_state["c_plat_filter"] = "All"
            st.session_state["course_search_input"] = ""
            st.session_state["courses_search_query"] = ""
            st.rerun()
    else:
        grid_cols = st.columns(2)
        for idx_c, crs in enumerate(filtered_courses):
            col_dest = grid_cols[idx_c % 2]
            with col_dest:
                p_style = get_platform_badge_style(crs.platform)
                d_style = get_difficulty_badge_style(crs.difficulty)
                prc_pill = (
                    '<span style="background: rgba(16, 185, 129, 0.16); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.35); border-radius: 5px; padding: 2px 7px; font-size: 0.74rem; font-weight: 700;">🟢 FREE</span>'
                    if crs.is_free
                    else '<span style="background: rgba(14, 165, 233, 0.16); color: #38bdf8; border: 1px solid rgba(14, 165, 233, 0.35); border-radius: 5px; padding: 2px 7px; font-size: 0.74rem; font-weight: 700;">🔵 PAID</span>'
                )
                u_rec = user_course_progress_map.get(crs.course_id)
                u_stat = u_rec.status if u_rec else "Not Started"
                u_pct = u_rec.progress_percentage if u_rec else 0.0

                if u_stat == "Completed":
                    cat_stat_pill = '<span style="background: rgba(16, 185, 129, 0.18); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.4); border-radius: 6px; padding: 2px 8px; font-size: 0.76rem; font-weight: 700;">✅ Completed</span>'
                elif u_stat == "In Progress":
                    cat_stat_pill = '<span style="background: rgba(245, 158, 11, 0.18); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.4); border-radius: 6px; padding: 2px 8px; font-size: 0.76rem; font-weight: 700;">⏳ In Progress</span>'
                else:
                    cat_stat_pill = '<span style="background: rgba(100, 116, 139, 0.18); color: #94a3b8; border: 1px solid rgba(100, 116, 139, 0.35); border-radius: 6px; padding: 2px 8px; font-size: 0.76rem; font-weight: 600;">⚪ Not Started</span>'

                with st.container(border=True):
                    st.markdown(
                        f"""
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                            <span style="{p_style}">{crs.platform}</span>
                            <span style="{d_style}">{crs.difficulty}</span>
                        </div>
                        <div style="font-size: 1.05rem; font-weight: 700; color: #f8fafc; margin-bottom: 6px; line-height: 1.35; min-height: 2.8rem; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;">{crs.title}</div>
                        <div style="display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-bottom: 8px;">
                            <span style="background: rgba(99, 102, 241, 0.15); color: #a5b4fc; border: 1px solid rgba(99, 102, 241, 0.3); border-radius: 5px; padding: 2px 7px; font-size: 0.74rem; font-weight: 600;">🎯 {crs.skill}</span>
                            <span style="background: rgba(100, 116, 139, 0.12); color: #cbd5e1; border: 1px solid rgba(100, 116, 139, 0.25); border-radius: 5px; padding: 2px 7px; font-size: 0.74rem;">🏷️ {crs.category}</span>
                            <span style="background: rgba(148, 163, 184, 0.12); color: #cbd5e1; border: 1px solid rgba(148, 163, 184, 0.25); border-radius: 5px; padding: 2px 7px; font-size: 0.74rem;">⏱️ {crs.duration_hours:.1f} hrs</span>
                            {prc_pill}
                            <span style="background: rgba(245, 158, 11, 0.12); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.25); border-radius: 5px; padding: 2px 7px; font-size: 0.74rem; font-weight: 600;">★ {crs.rating}</span>
                        </div>
                        <div style="font-size: 0.86rem; color: #cbd5e1; margin-bottom: 12px; line-height: 1.5; min-height: 3.8rem; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden;">{crs.description}</div>
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                            <div>{cat_stat_pill}</div>
                            <div style="font-size: 0.82rem; font-weight: 600; color: #cbd5e1;">{u_pct:.0f}%</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    st.progress(u_pct / 100.0)

                    btn_col1, btn_col2, btn_col3 = st.columns([1, 1, 1])
                    with btn_col1:
                        if u_stat != "In Progress" and u_stat != "Completed":
                            if st.button("🚀 Start", key=f"cat_start_{crs.course_id}", width="stretch", help="Enroll and mark In Progress"):
                                if user_uid:
                                    save_user_course_progress(user_uid, crs.course_id, "In Progress", 25.0)
                                    st.rerun()
                        elif u_stat == "In Progress":
                            st.caption("🟢 Active")
                    with btn_col2:
                        if u_stat != "Completed":
                            if st.button("✅ Done", key=f"cat_done_{crs.course_id}", width="stretch", help="Mark course completed (100%)"):
                                if user_uid:
                                    save_user_course_progress(user_uid, crs.course_id, "Completed", 100.0)
                                    st.rerun()
                        else:
                            st.caption("🎉 Complete")
                    with btn_col3:
                        st.link_button("🔗 Link", crs.url, width="stretch", help=f"Open verified course on {crs.platform}")

    st.markdown("---")

    # -------------------------------------------------------------------------
    # 5. Preserved Practical Project Code Review (GitHub MCP)
    # -------------------------------------------------------------------------
    with st.expander("🛠️ **Practical Project Review & Code Inspection (GitHub MCP)**", expanded=False):
        st.markdown(
            """
            Evaluate practical student projects as verifiable evidence of skill competency.
            The **GitHub Project Review MCP** performs read-only static code and manifest inspection.
            """
        )
        col_in1, col_in2 = st.columns([1, 2])
        with col_in1:
            target_skill_input = st.text_input(
                "Target Skill",
                value=st.session_state.get("project_review_skill", "Apache Spark"),
                key="proj_rev_skill_input",
                help="Skill being validated through repository evidence (e.g. Apache Spark, Python, Docker)",
            )
        with col_in2:
            repo_url_input = st.text_input(
                "GitHub Repository URL",
                value=st.session_state.get("project_review_repo", "https://github.com/rahul-data/spark-sales-pipeline"),
                key="proj_rev_url_input",
                help="Public GitHub repository URL (e.g. https://github.com/rahul-data/spark-sales-pipeline)",
            )

        col_btn, col_btn_info = st.columns([1, 3])
        with col_btn:
            analyze_clicked = st.button("🔍 Analyze Project", type="primary", width="stretch", key="proj_rev_btn")
        with col_btn_info:
            st.caption("Inspects manifests, imports, and AST patterns via GitHub MCP (read-only, sandboxed, zero code execution).")

        if analyze_clicked:
            with st.spinner("Extracting repository evidence via GitHub MCP & evaluating practical competency..."):
                try:
                    st.session_state.project_review_skill = target_skill_input.strip()
                    st.session_state.project_review_repo = repo_url_input.strip()

                    final_state = run_project_review(
                        repository_url=repo_url_input.strip(),
                        target_skill=target_skill_input.strip(),
                        user_profile=st.session_state.get("user_profile"),
                        learning_plan=st.session_state.get("learning_plan"),
                        skill_validations=st.session_state.get("skill_validations"),
                        progress=st.session_state.get("progress"),
                        role_requirements=st.session_state.get("role_requirements"),
                        user_id=st.session_state.get("user_id"),
                    )

                    st.session_state.project_evidence = final_state.get("project_evidence")
                    st.session_state.project_review = final_state.get("project_review")
                    if final_state.get("learning_plan"):
                        st.session_state.learning_plan = final_state["learning_plan"]
                    if final_state.get("skill_validations"):
                        st.session_state.skill_validations = final_state["skill_validations"]
                    if final_state.get("progress"):
                        st.session_state.progress = final_state["progress"]
                    if final_state.get("progress_summary"):
                        st.session_state.progress_summary = final_state["progress_summary"]
                    if final_state.get("readiness_result"):
                        st.session_state.readiness_result = final_state["readiness_result"]

                    st.success("✅ Practical project review complete! Roadmap and skill evidence updated.")
                except Exception as e:
                    st.error(f"Project review failed: {e}")

        # Display Project Review Result
        if st.session_state.get("project_review"):
            rev: ProjectReview = st.session_state.project_review
            ev: Optional[ProjectEvidence] = st.session_state.get("project_evidence")

            st.markdown("---")
            st.markdown("### 📊 Project Review Evaluation")

            c_sc, c_stat, c_conf = st.columns(3)
            with c_sc:
                st.metric("Project Score", f"{rev.score:.1f} / 10", f"{rev.percentage:.0f}%")
            with c_stat:
                val_status = "Project Validated" if rev.score >= 7.0 else "Developing / Needs Revision"
                st.metric("Skill Evidence", val_status)
            with c_conf:
                st.metric("Confidence", rev.confidence)



# ----------------------------------------------------------------------------
# TAB 9: Progress & Readiness Dashboard
# ----------------------------------------------------------------------------
with tab_progress:
    st.subheader("Learner Progress & Role Readiness")

    # Section A: Progress Tracking Metrics
    st.markdown("#### 📈 Learning Progress Across Tracked Skills")
    if st.session_state.progress_summary and st.session_state.progress_summary.total_skills > 0:
        ps: ProgressSummary = st.session_state.progress_summary

        c1, c2, c3, c4, c5, c6 = st.columns(6)
        c1.metric("Total Tracked", ps.total_skills)
        c2.metric("Mastered (Passed)", ps.completed_skills)
        c3.metric("In Progress", ps.in_progress_skills)
        c4.metric("Needs Revision", ps.needs_revision_skills)
        c5.metric("Average Score", f"{ps.average_score:.1f} / 10")
        c6.metric("Completion", f"{ps.completion_percentage:.1f}%")

        col_s, col_w = st.columns(2)
        with col_s:
            st.success(f"**Strongest Skills**: {', '.join(ps.strongest_skills) if ps.strongest_skills else 'None validated yet'}")
        with col_w:
            st.warning(f"**Weakest Skills**: {', '.join(ps.weakest_skills) if ps.weakest_skills else 'None identified'}")

        st.markdown("##### Assessment History Log")
        prog_table = format_progress_table(st.session_state.progress)
        st.dataframe(prog_table, width="stretch", hide_index=True)

        st.markdown("##### 🛡️ Skill Evidence Breakdown (Self-Reported vs Quiz vs Project)")
        if st.session_state.skill_validations:
            val_rows = []
            for sv in st.session_state.skill_validations:
                val_item = sv if isinstance(sv, SkillValidation) else SkillValidation(**sv)
                val_rows.append({
                    "Skill": val_item.skill,
                    "Self-Reported": "Yes" if val_item.claimed else "No",
                    "Quiz Score": f"{val_item.score:.1f}/10" if val_item.score is not None else "Not Taken",
                    "Quiz Validated": "✅ Passed" if val_item.validated else "❌ Unvalidated",
                    "Project Score": f"{val_item.project_score:.1f}/10" if val_item.project_score is not None else "Not Submitted",
                    "Project Validated": "✅ Verified" if val_item.project_validated else "❌ Not Verified",
                    "Status": val_item.validation_status,
                })
            st.dataframe(val_rows, width="stretch", hide_index=True)
    else:
        st.info("No skill assessment progress recorded yet. Complete quizzes to populate progress metrics.")

    st.markdown("---")

    # Section B: Deterministic Role Readiness
    st.markdown("#### 🎯 Target Role Readiness Evaluation")
    if st.session_state.readiness_result:
        readiness: ReadinessResult = st.session_state.readiness_result

        col_r1, col_r2 = st.columns([1, 3])
        with col_r1:
            st.metric(f"Readiness ({readiness.target_role})", f"{readiness.readiness_percentage:.1f}%")
        with col_r2:
            st.write("")
            st.progress(max(0.0, min(1.0, readiness.readiness_percentage / 100.0)))
            st.caption(f"Role Readiness: {readiness.readiness_percentage:.1f}% based on validated core competencies.")

        st.info(f"**Coaching Recommendation**: {readiness.recommendation}")

        c_val, c_weak, c_miss = st.columns(3)
        with c_val:
            st.success("##### 🟢 Validated Core Skills (Score $\\ge 7$)")
            if readiness.validated_skills:
                for s in readiness.validated_skills:
                    st.markdown(f"- **{s}**")
            else:
                st.markdown("*None validated yet.*")

        with c_weak:
            st.warning("##### 🟡 Weak Core Skills (Score $< 7$)")
            if readiness.weak_skills:
                for s in readiness.weak_skills:
                    st.markdown(f"- **{s}**")
            else:
                st.markdown("*None missing!*")
    else:
        st.info("Analyze your profile to calculate your baseline role readiness.")
