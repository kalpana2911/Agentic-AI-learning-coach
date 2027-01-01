

"""LangGraph workflow node implementations for Agentic Learning Coach."""
import os
from datetime import datetime
from typing import Dict, Any, List, Optional
from langchain_core.messages import SystemMessage, AIMessage

from agent.state import AgentState
from models.schemas import (
    UserProfile,
    SkillGap,
    ProfileInsight,
    LearningPlan,
    Quiz,
    AnswerEvaluation,
    ProgressRecord,
    AdaptiveLearningDecision,
    ProgressSummary,
    SkillValidation,
    ReadinessResult,
    RecommendedResource,
    ResourceRecommendation,
    AgentAction,
    NextBestAction,
    ProjectEvidence,
    ProjectReview,
    AutonomousLoopResult,
    LearnerCheckpoint,
    MockInterviewFeedback,
)
from tools.project_tools import (
    evaluate_project_evidence,
    adapt_learning_from_project_review,
    update_skill_validation_with_project,
)
from tools.interview_tools import (
    update_skill_validations_with_interview,
    generate_mock_interview_questions,
    create_mock_interview_session,
    evaluate_mock_interview,
)
from database.database import save_learner_checkpoint
from mcp_layer.client import get_mcp_service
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
    canonicalize_skill,
    SKILL_ALIASES,
)
from tools.quiz_tools import (
    generate_quiz,
    evaluate_quiz,
    calculate_quiz_summary,
    get_recommended_action,
)
from tools.resource_tools import (
    get_learning_resources,
    recommend_learning_resources,
)

SKILL_CANONICAL_MAP = SKILL_ALIASES


def normalize_skill_name(skill: str) -> str:
    """Normalize a user-provided skill string to its canonical representation."""
    return canonicalize_skill(skill)


def profile_analysis_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 1: Analyzes user profile, normalizes input skills deterministically without LLM,
    and stores them in known_skills.
    """
    user_profile = state.get("user_profile")
    if not user_profile:
        raise ValueError("Missing 'user_profile' in AgentState.")

    # Handle both UserProfile instance and dictionary
    raw_skills = user_profile.current_skills if isinstance(user_profile, UserProfile) else user_profile.get("current_skills", [])
    user_name = user_profile.name if isinstance(user_profile, UserProfile) else user_profile.get("name", "Learner")
    target_role = user_profile.target_role if isinstance(user_profile, UserProfile) else user_profile.get("target_role", "")

    # Normalize skill names without hallucinating or inventing new skills
    normalized_skills = [normalize_skill_name(s) for s in raw_skills if s and s.strip()]

    msg = f"Profile analyzed for {user_name}. Identified {len(normalized_skills)} claimed skills for target role '{target_role}'."

    return {
        "known_skills": normalized_skills,
        "messages": [SystemMessage(content=msg)],
    }


def role_requirements_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 2: Deterministically fetches curated role requirements from data/roles.json
    using get_role_requirements() without using an LLM.
    """
    user_profile = state.get("user_profile")
    if not user_profile:
        raise ValueError("Missing 'user_profile' in AgentState.")

    target_role = user_profile.target_role if isinstance(user_profile, UserProfile) else user_profile.get("target_role", "")

    # Deterministic lookup from curated knowledge base
    requirements = get_role_requirements(target_role)

    msg = f"Retrieved curated requirements for '{target_role}': {len(requirements.get('core_skills', []))} core skills, {len(requirements.get('additional_skills', []))} additional skills."

    return {
        "role_requirements": requirements,
        "messages": [SystemMessage(content=msg)],
    }


def skill_gap_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 3: Compares known_skills with role_requirements to identify missing skills,
    constructing SkillGap models deterministically.
    """
    known_skills = state.get("known_skills", [])
    role_requirements = state.get("role_requirements", {})

    if not role_requirements:
        raise ValueError("Missing 'role_requirements' in AgentState for skill gap analysis.")

    core_skills = role_requirements.get("core_skills", [])
    additional_skills = role_requirements.get("additional_skills", [])
    learning_order = role_requirements.get("learning_order", core_skills + additional_skills)
    dependencies_map = role_requirements.get("skill_dependencies", {})

    known_lower = {s.strip().lower() for s in known_skills}

    skill_gaps: List[SkillGap] = []
    missing_count = 0
    claimed_count = 0

    for skill in learning_order:
        skill_lower = skill.strip().lower()
        is_core = skill in core_skills
        category = "Core" if is_core else "Additional"
        importance = "Must-Have" if is_core else "Good-to-Have"
        deps = dependencies_map.get(skill, [])

        if skill_lower in known_lower:
            # Skill claimed by user: not treated as automatically mastered, marked as claimed
            claimed_count += 1
            gap_item = SkillGap(
                skill=skill,
                category=category,
                importance=importance,
                current_level="claimed",
                gap="claimed_unverified",
                reason=f"Skill provided by user in profile; requires diagnostic assessment.",
                dependencies=deps,
            )
        else:
            # Skill is missing from user profile: classified as a gap
            missing_count += 1
            gap_item = SkillGap(
                skill=skill,
                category=category,
                importance=importance,
                current_level="none",
                gap="missing",
                reason=f"Missing {category.lower()} competency required for target role.",
                dependencies=deps,
            )

        skill_gaps.append(gap_item)

    msg = f"Skill gap analysis completed: {claimed_count} claimed skills, {missing_count} missing skills identified."

    return {
        "skill_gaps": skill_gaps,
        "messages": [SystemMessage(content=msg)],
    }


def profile_insight_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 4: Uses OpenRouter LLM to generate qualitative ProfileInsight based strictly
    on the deterministic user profile and skill gap data.
    """
    user_profile = state.get("user_profile")
    skill_gaps = state.get("skill_gaps", [])
    role_requirements = state.get("role_requirements", {})

    target_role = user_profile.target_role if isinstance(user_profile, UserProfile) else user_profile.get("target_role", "")
    user_name = user_profile.name if isinstance(user_profile, UserProfile) else user_profile.get("name", "Learner")
    experience = user_profile.experience if isinstance(user_profile, UserProfile) else user_profile.get("experience", "Fresher")

    claimed_skills = [g.skill for g in skill_gaps if g.current_level == "claimed"]
    missing_core = [g.skill for g in skill_gaps if g.gap == "missing" and g.category == "Core"]
    missing_additional = [g.skill for g in skill_gaps if g.gap == "missing" and g.category != "Core"]

    # Check if OpenRouter credentials are configured
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    is_key_configured = bool(api_key and api_key != "your_openrouter_api_key")

    insight: ProfileInsight

    if is_key_configured:
        try:
            from utils.llm import get_llm
            llm = get_llm(temperature=0.2)
            structured_llm = llm.with_structured_output(ProfileInsight)

            prompt = (
                f"You are an expert AI Career and Skill-Gap Coach.\n"
                f"Analyze the following verified candidate profile and deterministic skill-gap assessment for the role '{target_role}'.\n\n"
                f"CANDIDATE PROFILE:\n"
                f"- Name: {user_name}\n"
                f"- Experience: {experience}\n"
                f"- Target Role: {target_role}\n\n"
                f"DETERMINISTIC VERIFIED DATA (DO NOT INVENT ANY SKILLS OR REQUIREMENTS):\n"
                f"- Claimed Skills (from profile): {', '.join(claimed_skills) if claimed_skills else 'None'}\n"
                f"- Missing Core Competencies: {', '.join(missing_core) if missing_core else 'None'}\n"
                f"- Missing Additional Skills: {', '.join(missing_additional) if missing_additional else 'None'}\n"
                f"- Learning Order: {', '.join(role_requirements.get('learning_order', []))}\n"
                f"- Prerequisites & Dependencies: {role_requirements.get('skill_dependencies', {})}\n\n"
                f"INSTRUCTIONS:\n"
                f"1. Explain what the learner already knows and their strongest relevant skills.\n"
                f"2. Detail their major skill gaps and identify which gaps are most critical for '{target_role}'.\n"
                f"3. Provide a concise, actionable recommendation for what to focus on first.\n"
                f"Strictly adhere to the provided skill names and requirements."
            )

            response = structured_llm.invoke(prompt)
            if isinstance(response, ProfileInsight):
                insight = response
            elif isinstance(response, dict):
                insight = ProfileInsight(**response)
            else:
                insight = ProfileInsight(
                    summary=str(response),
                    strengths=claimed_skills,
                    priority_gaps=missing_core[:3],
                    recommendation=f"Begin by building foundational core skills ({', '.join(missing_core[:2])})."
                )
        except Exception:
            # Fallback if API call fails
            insight = _generate_deterministic_insight(user_name, target_role, claimed_skills, missing_core)
    else:
        # Fallback when running in deterministic/offline mode without API key
        insight = _generate_deterministic_insight(user_name, target_role, claimed_skills, missing_core)

    msg = f"Profile insight generated for {user_name}: {insight.summary}"

    return {
        "profile_insight": insight,
        "messages": [AIMessage(content=insight.summary)],
    }


def _generate_deterministic_insight(
    user_name: str,
    target_role: str,
    claimed_skills: List[str],
    missing_core: List[str]
) -> ProfileInsight:
    """Deterministic fallback for ProfileInsight generation."""
    strengths_str = ", ".join(claimed_skills) if claimed_skills else "Foundational aptitude"
    top_gaps = missing_core[:3] if missing_core else ["Advanced Architecture"]
    
    summary = (
        f"{user_name} possesses a good foundation in {strengths_str}, "
        f"with {len(missing_core)} core skill gaps identified for the '{target_role}' role."
    )
    recommendation = (
        f"Start by mastering the highest priority foundational gaps: {', '.join(top_gaps[:2])}."
    )
    return ProfileInsight(
        summary=summary,
        strengths=claimed_skills,
        priority_gaps=top_gaps,
        recommendation=recommendation,
    )


def learning_plan_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 5: Generates a personalized LearningPlan adhering to target duration,
    study hours budget, and curated prerequisite sequences.
    """
    user_profile = state.get("user_profile")
    if not user_profile:
        raise ValueError("Missing 'user_profile' in AgentState for learning plan generation.")

    role_requirements = state.get("role_requirements")
    if not role_requirements:
        raise ValueError("Missing 'role_requirements' in AgentState for learning plan generation.")

    skill_gaps = state.get("skill_gaps")
    if not skill_gaps:
        raise ValueError("Missing 'skill_gaps' in AgentState for learning plan generation.")

    # Call learning plan tool
    learning_plan = generate_learning_plan(
        user_profile=user_profile,
        role_requirements=role_requirements,
        skill_gaps=skill_gaps,
        use_llm=True,
    )

    msg = (
        f"Generated {learning_plan.duration_weeks}-week personalized learning plan "
        f"({learning_plan.total_hours} total hours) for {user_profile.target_role}."
    )

    return {
        "learning_plan": learning_plan,
        "messages": [AIMessage(content=msg)],
    }


def quiz_generation_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 6: Generates a targeted assessment Quiz for current_topic based on
    learner experience level and previous assessment results.
    """
    current_topic = state.get("current_topic")
    if not current_topic or not current_topic.strip():
        raise ValueError("Missing 'current_topic' in AgentState for quiz generation.")

    user_profile = state.get("user_profile")
    user_level = user_profile.experience if isinstance(user_profile, UserProfile) else "Beginner"

    # Extract previous score if available
    previous_performance = None
    assessment_result = state.get("assessment_result")
    if isinstance(assessment_result, AnswerEvaluation):
        previous_performance = assessment_result.score
    elif isinstance(assessment_result, list) and assessment_result:
        scores = [a.score for a in assessment_result if isinstance(a, AnswerEvaluation)]
        if scores:
            previous_performance = sum(scores) / len(scores)

    # Determine difficulty: prioritize explicit state difficulty, then previous score, then user level
    explicit_diff = state.get("difficulty")
    if explicit_diff:
        difficulty = explicit_diff
    elif previous_performance is not None:
        difficulty = "Hard" if previous_performance >= 8.0 else ("Medium" if previous_performance >= 5.0 else "Easy")
    else:
        difficulty = "Easy" if "fresher" in user_level.lower() or "beginner" in user_level.lower() else "Medium"

    number_of_questions = state.get("number_of_questions", 5)

    quiz = generate_quiz(
        topic=current_topic,
        difficulty=difficulty,
        number_of_questions=number_of_questions,
        user_level=user_level,
        previous_performance=previous_performance,
        use_llm=True,
    )

    msg = f"Generated {len(quiz.questions)}-question assessment quiz for topic '{current_topic}' (Difficulty: {quiz.difficulty})."

    return {
        "quiz": quiz,
        "messages": [AIMessage(content=msg)],
    }


def answer_evaluation_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 7: Evaluates user-submitted answers against current Quiz,
    records detailed AnswerEvaluation items in assessment_result,
    and updates the learner's skill progress tracking.
    """
    quiz = state.get("quiz")
    if not quiz or not isinstance(quiz, Quiz):
        raise ValueError("Missing 'quiz' in AgentState for answer evaluation.")

    user_answers = state.get("user_answers")
    if user_answers is None:
        raise ValueError("Missing 'user_answers' in AgentState for answer evaluation.")

    # Evaluate answers deterministically using quiz tools
    evaluations = evaluate_quiz(
        quiz=quiz,
        user_answers=user_answers,
        use_llm=False,
    )

    # Compute summary metrics
    summary = calculate_quiz_summary(evaluations)
    total_q = len(evaluations)
    num_correct = summary["number_correct"]
    percentage = summary["percentage"]
    avg_score = summary["average_score"]
    action = summary["recommended_action"]

    # Update progress records
    existing_progress: List[ProgressRecord] = list(state.get("progress") or [])
    topic = quiz.topic

    # Calculate attempt number for this topic
    topic_attempts = sum(1 for p in existing_progress if p.skill.lower() == topic.lower())
    new_attempt = topic_attempts + 1

    is_completed = avg_score >= 7.0
    status = "passed" if is_completed else "needs_review"

    new_record = ProgressRecord(
        skill=topic,
        score=avg_score,
        status=status,
        attempt_number=new_attempt,
        completed=is_completed,
    )
    existing_progress.append(new_record)

    msg = (
        f"Evaluation completed for '{topic}': {num_correct}/{total_q} correct ({percentage:.1f}%). "
        f"Average score: {avg_score:.1f}/10. Coaching assessment: {action}."
    )

    return {
        "assessment_result": evaluations,
        "progress": existing_progress,
        "messages": [AIMessage(content=msg)],
    }


def adaptive_learning_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 8: Analyzes the latest assessment results and progress history,
    applies the agentic adaptive learning policy to determine next actions,
    and updates the learning plan.
    """
    assessment_result = state.get("assessment_result")
    quiz = state.get("quiz")
    topic = state.get("current_topic") or (quiz.topic if quiz else None)

    # Calculate score & percentage from assessment_result
    score = 0.0
    percentage = 0.0

    if isinstance(assessment_result, list) and assessment_result:
        summary = calculate_quiz_summary(assessment_result)
        score = summary["average_score"]
        percentage = summary["percentage"]
        if not topic and assessment_result[0].question:
            topic = state.get("current_topic", "General")
    elif isinstance(assessment_result, AnswerEvaluation):
        score = assessment_result.score
        percentage = assessment_result.score * 10.0
    elif state.get("progress"):
        progress_list = state.get("progress", [])
        if progress_list:
            score = progress_list[-1].score
            percentage = progress_list[-1].score * 10.0
            if not topic:
                topic = progress_list[-1].skill

    if not topic:
        topic = "General"

    # Determine attempt number for this topic
    progress = state.get("progress") or []
    topic_attempts = sum(1 for p in progress if p.skill.lower() == topic.lower())
    attempt_number = max(1, topic_attempts)

    role_requirements = state.get("role_requirements")
    skill_gaps = state.get("skill_gaps")
    current_learning_plan = state.get("learning_plan")

    # Run deterministic adaptive policy
    decision = adapt_learning(
        topic=topic,
        score=score,
        percentage=percentage,
        attempt_number=attempt_number,
        current_learning_plan=current_learning_plan,
        skill_gaps=skill_gaps,
        role_requirements=role_requirements,
        progress_history=progress,
    )

    result: Dict[str, Any] = {
        "adaptive_decision": decision,
    }

    # Incrementally adapt learning plan if present
    if current_learning_plan:
        try:
            if isinstance(current_learning_plan, dict):
                current_learning_plan = LearningPlan(**current_learning_plan)
            elif hasattr(current_learning_plan, "model_dump") and not isinstance(current_learning_plan, LearningPlan):
                current_learning_plan = LearningPlan(**current_learning_plan.model_dump())
            updated_plan = modify_learning_plan(current_learning_plan, decision)
            result["learning_plan"] = updated_plan
        except Exception:
            result["learning_plan"] = current_learning_plan

    msg = (
        f"Adaptive Learning Decision for '{topic}': Action='{decision.action.upper()}', "
        f"Difficulty='{decision.difficulty}', Should Advance={decision.should_advance}. {decision.reason}"
    )
    result["messages"] = [AIMessage(content=msg)]

    return result


def progress_tracking_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 9: Deterministically tracks learner progress across multiple attempts,
    maintains updated ProgressRecord items, calculates aggregate ProgressSummary metrics,
    and maintains claimed vs validated skill records.
    """
    assessment_result = state.get("assessment_result")
    quiz = state.get("quiz")
    current_topic = state.get("current_topic") or (quiz.topic if quiz else None)
    existing_progress = list(state.get("progress") or [])
    user_profile = state.get("user_profile")
    role_requirements = state.get("role_requirements")
    existing_validations = state.get("skill_validations")

    score = 0.0
    if isinstance(assessment_result, list) and assessment_result:
        summary = calculate_quiz_summary(assessment_result)
        score = summary["average_score"]
        if not current_topic and assessment_result[0].question:
            current_topic = state.get("current_topic", "General")
    elif isinstance(assessment_result, AnswerEvaluation):
        score = assessment_result.score
        if not current_topic:
            current_topic = state.get("current_topic", "General")
    elif existing_progress:
        score = existing_progress[-1].score
        if not current_topic:
            current_topic = existing_progress[-1].skill

    if not current_topic:
        current_topic = "General"

    # Calculate attempt number for current topic
    topic_attempts = sum(1 for p in existing_progress if p.skill.lower() == current_topic.lower())
    attempt_num = max(1, topic_attempts if topic_attempts > 0 else 1)

    new_record = record_progress(
        progress=existing_progress,
        topic=current_topic,
        score=score,
        attempt_number=attempt_num,
    )

    # Update progress history preserving unique active topics and attempts
    updated_progress = update_progress_history(
        existing_progress=existing_progress,
        new_record=new_record,
    )

    # Maintain claimed vs validated skill records
    updated_validations = initialize_skill_validations(
        user_profile=user_profile,
        role_requirements=role_requirements,
        progress_records=updated_progress,
        existing_validations=existing_validations,
    )

    # Compute aggregate progress summary metrics
    progress_summary = calculate_progress_summary(updated_progress)

    msg = (
        f"Progress updated for '{current_topic}': Score={score:.1f}/10 (Status: {new_record.status}, Attempt #{new_record.attempt_number}). "
        f"Mastery: {progress_summary.completed_skills}/{progress_summary.total_skills} skills completed "
        f"({progress_summary.completion_percentage:.1f}%, Avg Score: {progress_summary.average_score:.1f}/10)."
    )

    return {
        "progress": updated_progress,
        "progress_summary": progress_summary,
        "skill_validations": updated_validations,
        "messages": [AIMessage(content=msg)],
    }


def readiness_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 10: Deterministically evaluates candidate job role readiness based strictly on
    validated core skill competencies (Claimed != Ready).
    """
    user_profile = state.get("user_profile")
    target_role = ""
    if isinstance(user_profile, UserProfile):
        target_role = user_profile.target_role
    elif isinstance(user_profile, dict):
        target_role = user_profile.get("target_role", "")

    if not target_role:
        target_role = "Data Engineer"

    role_requirements = state.get("role_requirements")
    if not role_requirements:
        role_requirements = get_role_requirements(target_role)

    progress = state.get("progress") or []
    skill_validations = state.get("skill_validations") or []

    readiness_result = calculate_readiness(
        target_role=target_role,
        role_requirements=role_requirements,
        progress_records=progress,
        skill_validations=skill_validations,
    )

    msg = (
        f"Deterministic Readiness Evaluation for '{target_role}': {readiness_result.readiness_percentage:.1f}%. "
        f"Validated Skills: {', '.join(readiness_result.validated_skills) if readiness_result.validated_skills else 'None'}. "
        f"Weak Skills: {', '.join(readiness_result.weak_skills) if readiness_result.weak_skills else 'None'}. "
        f"Missing Skills: {', '.join(readiness_result.missing_skills) if readiness_result.missing_skills else 'None'}. "
        f"Recommendation: {readiness_result.recommendation}"
    )

    return {
        "readiness_result": readiness_result,
        "messages": [AIMessage(content=msg)],
    }


def resource_recommendation_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 11: Generates personalized, dependency-aware learning resource recommendations
    aligned with the learner's Next Best Action, current topic, and skill level.
    """
    user_profile = state.get("user_profile")
    if isinstance(user_profile, dict):
        user_profile = UserProfile(**user_profile)
    elif not isinstance(user_profile, UserProfile):
        user_profile = UserProfile(
            name="Learner",
            current_skills=["Python"],
            experience="Fresher",
            target_role="Data Engineer",
            study_hours_per_day=2.0,
            target_duration_weeks=8,
        )

    role_requirements = state.get("role_requirements")
    if not role_requirements:
        role_requirements = get_role_requirements(user_profile.target_role)

    skill_gaps = state.get("skill_gaps") or []
    progress_history = state.get("progress") or []
    adaptive_decision = state.get("adaptive_decision")

    # Determine focus topic
    current_topic = state.get("current_topic")
    if adaptive_decision and adaptive_decision.recommended_topics:
        current_topic = adaptive_decision.recommended_topics[0]
    elif not current_topic:
        missing_skills = [g.skill for g in skill_gaps if g.gap == "missing"]
        current_topic = missing_skills[0] if missing_skills else "Python"

    assessment_result = state.get("assessment_result")
    current_score = None
    if isinstance(assessment_result, list) and assessment_result:
        current_score = sum(ev.score for ev in assessment_result) / len(assessment_result)
    elif isinstance(assessment_result, AnswerEvaluation):
        current_score = assessment_result.score

    recommendation = recommend_learning_resources(
        topic=current_topic,
        user_profile=user_profile,
        role_requirements=role_requirements,
        skill_gaps=skill_gaps,
        current_assessment_score=current_score,
        adaptive_decision=adaptive_decision,
        progress_history=progress_history,
    )

    mcp_tag = " [🔌 MCP Layer]"
    try:
        from mcp_layer.registry import get_mcp_service
        if not get_mcp_service().is_enabled():
            mcp_tag = " [Local Fallback]"
    except Exception:
        mcp_tag = ""

    resource_names = [f"'{r.resource.title}' ({r.resource.resource_type}, {r.resource.estimated_minutes} min)" for r in recommendation.recommended_resources]
    msg = (
        f"Personalized Resource Recommendations for '{current_topic}'{mcp_tag}: "
        f"Total Time: {recommendation.total_estimated_minutes} min. "
        f"Resources: {', '.join(resource_names)}. "
        f"Next: {recommendation.next_step}"
    )

    return {
        "resource_recommendation": recommendation,
        "recommended_resources": recommendation.recommended_resources,
        "current_topic": current_topic,
        "messages": [AIMessage(content=msg)],
    }


def router_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 12: Deterministically inspects candidate state, evaluates prerequisite and score
    rules, and selects the Next Best Action and tool.
    """
    from agent.router import select_agent_action

    action = select_agent_action(state)

    msg = (
        f"🤖 Agent Router Selected Action: [{action.action_type.upper()}] on '{action.topic}' "
        f"(Difficulty: {action.difficulty}, Priority: {action.priority}, Tool: {action.selected_tool}). "
        f"Reason: {action.reason}"
    )

    return {
        "selected_action": action,
        "selected_tool": action.selected_tool,
        "routing_reason": action.reason,
        "routing_priority": action.priority,
        "current_topic": action.topic,
        "difficulty": action.difficulty,
        "messages": [AIMessage(content=msg)],
    }


def executor_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 13: Executes the selected AgentAction by invoking the corresponding tool
    from the centralized tool registry, updating AgentState.
    """
    from agent.router import select_agent_action
    from agent.executor import execute_agent_action

    action = state.get("selected_action")
    if not action:
        action = select_agent_action(state)

    if isinstance(action, dict):
        action = AgentAction(**action)

    updated_state = execute_agent_action(action, state)

    # Return modified delta dictionary for LangGraph state update
    return {
        "selected_action": updated_state.get("selected_action"),
        "selected_tool": updated_state.get("selected_tool"),
        "routing_reason": updated_state.get("routing_reason"),
        "routing_priority": updated_state.get("routing_priority"),
        "current_topic": updated_state.get("current_topic"),
        "difficulty": updated_state.get("difficulty"),
        "resource_recommendation": updated_state.get("resource_recommendation"),
        "recommended_resources": updated_state.get("recommended_resources"),
        "quiz": updated_state.get("quiz"),
        "user_answers": updated_state.get("user_answers"),
        "assessment_result": updated_state.get("assessment_result"),
        "readiness_result": updated_state.get("readiness_result"),
        "messages": updated_state.get("messages", []),
    }


def project_review_node(state: AgentState) -> Dict[str, Any]:
    """
    Node 14: Practical GitHub Project Review & Skill Evidence Evaluation.
    Separates repository evidence extraction (MCP) from evaluation & adaptive reasoning (LangGraph).
    
    1. MCP Layer retrieves structured project evidence (read-only, sandboxed, code never executed).
    2. LangGraph project review agent evaluates evidence against grounded scoring rubric.
    3. Distinct skill evidence recorded (self-reported vs quiz-validated vs project-validated).
    4. Adaptive Learning Engine adapts roadmap: reinforces weaknesses without repeating passed basics.
    5. Role readiness recalculated.
    """
    repository_url = state.get("repository_url") or ""
    current_topic = state.get("current_topic") or "Apache Spark"
    target_skill = canonicalize_skill(current_topic)

    user_profile = state.get("user_profile")
    learner_level = "Fresher"
    if isinstance(user_profile, UserProfile):
        learner_level = user_profile.experience
    elif isinstance(user_profile, dict):
        learner_level = user_profile.get("experience", "Fresher")

    # Step 1: Retrieve structured ProjectEvidence via MCP client
    mcp_svc = get_mcp_service()
    raw_evidence = mcp_svc.get_project_evidence(
        repository_url=repository_url,
        target_skill=target_skill,
    )

    if isinstance(raw_evidence, ProjectEvidence):
        project_evidence = raw_evidence
    elif isinstance(raw_evidence, dict):
        project_evidence = ProjectEvidence(**raw_evidence)
    else:
        project_evidence = ProjectEvidence(
            repository_name="unknown",
            repository_url=repository_url,
            target_skill=target_skill,
            error=f"Unexpected MCP response: {raw_evidence}",
        )

    # Step 2: Project Review Agent performs evaluation and reasoning
    project_review = evaluate_project_evidence(
        evidence=project_evidence,
        target_skill=target_skill,
        learner_level=learner_level,
    )

    # Step 3: Update SkillValidation, keeping distinctions between claimed, quiz-validated, and project-validated
    existing_validations = state.get("skill_validations") or []
    updated_validations = update_skill_validation_with_project(
        skill_validations=existing_validations,
        target_skill=target_skill,
        project_review=project_review,
    )

    # Step 4: Record progress record & summary
    existing_progress = state.get("progress") or []
    prog_rec = record_progress(
        skill=target_skill,
        score=project_review.score,
        attempt_number=1,
        passing_threshold=7.0,
    )
    updated_progress = update_progress_history(existing_progress, prog_rec)
    updated_summary = calculate_progress_summary(updated_progress)

    # Step 5: Adaptive Learning Engine - update learning plan roadmap
    current_plan = state.get("learning_plan")
    updated_plan = current_plan
    if current_plan:
        updated_plan = adapt_learning_from_project_review(
            project_review=project_review,
            learning_plan=current_plan,
        )

    # Step 6: Recalculate readiness
    role_requirements = state.get("role_requirements")
    target_role = user_profile.target_role if isinstance(user_profile, UserProfile) else (
        user_profile.get("target_role", "Data Engineer") if isinstance(user_profile, dict) else "Data Engineer"
    )
    if not role_requirements:
        role_requirements = get_role_requirements(target_role)

    readiness = calculate_readiness(
        target_role=target_role,
        role_requirements=role_requirements,
        progress_records=updated_progress,
        skill_validations=updated_validations,
    )

    validation_label = "Project Validated" if project_review.score >= 7.0 else "Needs Improvement"
    msg = (
        f"🛠️ GitHub Project Review Complete for '{target_skill}' ({project_review.repository_url}):\n"
        f"Score: {project_review.score}/10 ({project_review.percentage}%)\n"
        f"Strengths: {', '.join(project_review.strengths[:3]) if project_review.strengths else 'None'}\n"
        f"Weaknesses: {', '.join(project_review.weaknesses[:3]) if project_review.weaknesses else 'None'}\n"
        f"Confidence: {project_review.confidence}\n"
        f"Validation Status: {validation_label}"
    )

    return {
        "project_evidence": project_evidence,
        "project_review": project_review,
        "skill_validations": updated_validations,
        "progress": updated_progress,
        "progress_summary": updated_summary,
        "learning_plan": updated_plan,
        "readiness_result": readiness,
        "messages": [AIMessage(content=msg)],
    }


# ============================================================================
# Closed-Loop Autonomous Learning Agent Nodes
# ============================================================================

def select_next_skill_node(state: AgentState) -> Dict[str, Any]:
    """
    Selects the next unvalidated skill from curriculum/learning order.
    Sets current_skill, current_topic, and current_module.
    """
    role_req = state.get("role_requirements")
    user_prof = state.get("user_profile")
    target_role = (
        user_prof.target_role
        if isinstance(user_prof, UserProfile)
        else (user_prof.get("target_role") if isinstance(user_prof, dict) else "Data Engineer")
    )
    if not role_req:
        role_req = get_role_requirements(target_role)

    learning_order = role_req.get("learning_order", role_req.get("core_skills", []))
    validations = state.get("skill_validations") or []
    validated_skills = {canonicalize_skill(v.skill).lower() for v in validations if v.validated}

    # If current_skill is already set and not yet validated, maintain focus on it
    current_active = state.get("current_skill")
    selected_skill = None
    if current_active and canonicalize_skill(current_active).lower() not in validated_skills:
        selected_skill = canonicalize_skill(current_active)
    else:
        # Find first unvalidated skill in sequence
        for s in learning_order:
            if canonicalize_skill(s).lower() not in validated_skills:
                selected_skill = canonicalize_skill(s)
                break

    # If all in learning_order validated, check skill_gaps
    if not selected_skill:
        gaps = state.get("skill_gaps") or []
        for g in gaps:
            g_skill = g.skill if isinstance(g, SkillGap) else g.get("skill")
            if canonicalize_skill(g_skill).lower() not in validated_skills:
                selected_skill = canonicalize_skill(g_skill)
                break

    msg = (
        f"Selected '{selected_skill}' as next active skill."
        if selected_skill
        else "All core skills validated! Ready for capstone/mini-project."
    )

    return {
        "current_skill": selected_skill,
        "current_topic": selected_skill,
        "human_checkpoint": None,
        "messages": [AIMessage(content=msg)],
    }


def learning_resources_mcp_node(state: AgentState) -> Dict[str, Any]:
    """
    Fetches curated foundational learning resources for current_skill via Learning Resource MCP.
    """
    current_skill = state.get("current_skill") or state.get("current_topic") or "Python"
    mcp_svc = get_mcp_service()

    resources = mcp_svc.get_resources(skill=current_skill, level="beginner")
    msg = f"Retrieved {len(resources)} learning resources for '{current_skill}' via Learning Resource MCP."

    return {
        "recommended_resources": resources,
        "messages": [AIMessage(content=msg)],
    }


def practice_node(state: AgentState) -> Dict[str, Any]:
    """
    Retrieves practical exercises for current_skill via Learning Resource MCP.
    """
    current_skill = state.get("current_skill") or state.get("current_topic") or "Python"
    mcp_svc = get_mcp_service()

    exercises = mcp_svc.get_exercises(skill=current_skill, difficulty="beginner")
    msg = f"Retrieved {len(exercises)} practice exercises for '{current_skill}' via Learning Resource MCP."

    return {
        "practice_exercises": exercises,
        "messages": [AIMessage(content=msg)],
    }


def assessment_node(state: AgentState) -> Dict[str, Any]:
    """
    Prepares diagnostic/mastery quiz.
    If user_answers is missing, pauses autonomous flow at human-in-the-loop checkpoint.
    If user_answers is present, evaluates answers.
    """
    current_skill = state.get("current_skill") or state.get("current_topic") or "Python"
    user_profile = state.get("user_profile")
    user_level = user_profile.experience if isinstance(user_profile, UserProfile) else "Beginner"

    quiz = state.get("quiz")
    if not quiz or canonicalize_skill(quiz.topic).lower() != canonicalize_skill(current_skill).lower():
        quiz = generate_quiz(
            topic=current_skill,
            difficulty="Medium",
            number_of_questions=state.get("number_of_questions", 5),
            user_level=user_level,
            use_llm=True,
        )

    user_answers = state.get("user_answers")
    if user_answers is None:
        return {
            "quiz": quiz,
            "human_checkpoint": "awaiting_quiz_submission",
            "messages": [
                AIMessage(content=f"Assessment ready for '{current_skill}'. Awaiting candidate quiz answers.")
            ],
        }

    evaluations = evaluate_quiz(
        quiz=quiz,
        user_answers=user_answers,
        use_llm=True,
    )
    return {
        "quiz": quiz,
        "assessment_result": evaluations,
        "human_checkpoint": None,
        "messages": [AIMessage(content=f"Evaluated assessment for '{current_skill}'.")],
    }


def evaluation_node(state: AgentState) -> Dict[str, Any]:
    """
    Evaluates quiz summary metrics and updates progress history.
    """
    current_skill = state.get("current_skill") or state.get("current_topic") or "Python"
    assessment_result = state.get("assessment_result") or []

    score = 0.0
    percentage = 0.0
    if isinstance(assessment_result, list) and assessment_result:
        summary = calculate_quiz_summary(assessment_result)
        score = summary["average_score"]
        percentage = summary["percentage"]
    elif isinstance(assessment_result, AnswerEvaluation):
        score = assessment_result.score
        percentage = score * 10.0

    existing_progress = list(state.get("progress") or [])
    attempts = sum(
        1
        for p in existing_progress
        if canonicalize_skill(p.skill).lower() == canonicalize_skill(current_skill).lower()
    )

    new_record = record_progress(
        skill=current_skill,
        score=score,
        attempt_number=attempts + 1,
        passing_threshold=7.0,
    )
    updated_progress = update_progress_history(existing_progress, new_record)
    summary_metrics = calculate_progress_summary(updated_progress)

    return {
        "progress": updated_progress,
        "progress_summary": summary_metrics,
        "assessment_score": score,
        "assessment_percentage": percentage,
        "messages": [
            AIMessage(content=f"Recorded score {score:.1f}/10 ({percentage:.1f}%) for '{current_skill}'.")
        ],
    }


def adaptive_decision_node(state: AgentState) -> Dict[str, Any]:
    """
    Autonomous deterministic decision layer based on assessment performance:
    - Score < 50% (< 5.0) -> REVISE
    - Score 50–69% (5.0 - 6.9) -> PRACTICE
    - Score >= 70% (>= 7.0) -> ADVANCE

    Loop Protection:
    MAX_RETRIES_PER_SKILL = 3.
    If retry count reaches 3 without passing, marks skill as 'Needs Human Review' and pauses.
    """
    current_skill = state.get("current_skill") or state.get("current_topic") or "Python"
    percentage = state.get("assessment_percentage", 0.0)
    score = state.get("assessment_score", percentage / 10.0)

    retry_counts = dict(state.get("retry_counts") or {})
    current_retries = retry_counts.get(current_skill, 0)

    # 1. Loop protection ceiling: 3 retries
    if current_retries >= 3 and percentage < 70.0:
        action = "needs_human_review"
        decision_label = "NEEDS_HUMAN_REVIEW"
        reason = (
            f"Skill '{current_skill}' reached maximum retry attempts ({current_retries}/3) without passing. "
            f"Pausing for human coaching review."
        )
        next_action = f"1-on-1 human review & remediation for {current_skill}"
    elif percentage < 50.0:
        action = "revise"
        decision_label = "REVISE"
        reason = (
            f"Score {percentage:.1f}% is below 50% threshold. "
            f"Additional foundational resources and remediation required."
        )
        next_action = f"Review foundational resources for {current_skill}"
    elif percentage < 70.0:
        action = "practice"
        decision_label = "PRACTICE"
        reason = (
            f"Score {percentage:.1f}% is in 50-69% range. "
            f"Additional targeted exercises required before reassessment."
        )
        next_action = f"Complete practice exercises for {current_skill}"
    else:
        action = "advance"
        decision_label = "ADVANCE"
        reason = f"Score {percentage:.1f}% meets validation threshold (>=70%). Skill validated."
        next_action = f"Validate {current_skill} and advance"

    decision = AdaptiveLearningDecision(
        action="revision" if action == "revise" else ("practice" if action == "practice" else "progress"),
        difficulty="Easy" if action == "revise" else ("Medium" if action == "practice" else "Hard"),
        reassessment_allowed=(action != "needs_human_review"),
        reason=reason,
        recommended_topics=[current_skill],
        topic=current_skill,
        should_advance=(action == "advance"),
    )

    decision_entry = {
        "skill": current_skill,
        "score": round(score, 1),
        "percentage": round(percentage, 1),
        "decision": decision_label,
        "reason": reason,
        "next_action": next_action,
        "attempt": current_retries + 1,
        "timestamp": datetime.now().isoformat(),
    }
    history = list(state.get("decision_history") or [])
    history.append(decision_entry)

    return {
        "adaptive_decision": decision,
        "decision_action": action,
        "decision_history": history,
        "next_action": next_action,
        "messages": [AIMessage(content=f"Decision: [{decision_label}] on '{current_skill}'. {reason}")],
    }


def remediation_resources_node(state: AgentState) -> Dict[str, Any]:
    """
    REVISE: Invokes Learning Resource MCP for additional remediation resources.
    Increments retry count for current_skill. Clears user_answers for reassessment.
    """
    current_skill = state.get("current_skill") or state.get("current_topic") or "Python"
    retry_counts = dict(state.get("retry_counts") or {})
    retry_counts[current_skill] = retry_counts.get(current_skill, 0) + 1

    mcp_svc = get_mcp_service()
    extra_resources = mcp_svc.get_resources(skill=current_skill, level="beginner")

    # Update plan with revision tasks
    plan = state.get("learning_plan")
    if plan and hasattr(plan, "weeks") and plan.weeks:
        plan.weeks[0].practice_tasks.insert(
            0, f"Remediation: Review {current_skill} cheat sheets and core documentation"
        )

    return {
        "retry_counts": retry_counts,
        "remediation_resources": extra_resources,
        "learning_plan": plan,
        "user_answers": None,
        "assessment_result": None,
        "messages": [
            AIMessage(
                content=f"Retrieved {len(extra_resources)} remediation resources for '{current_skill}' (Attempt #{retry_counts[current_skill]})."
            )
        ],
    }


def remediation_practice_node(state: AgentState) -> Dict[str, Any]:
    """
    PRACTICE: Invokes Learning Resource MCP for additional exercises.
    Increments retry count for current_skill if not already incremented in this cycle.
    Clears user_answers for reassessment.
    """
    current_skill = state.get("current_skill") or state.get("current_topic") or "Python"
    retry_counts = dict(state.get("retry_counts") or {})
    if state.get("decision_action") == "practice":
        retry_counts[current_skill] = retry_counts.get(current_skill, 0) + 1

    mcp_svc = get_mcp_service()
    exercises = mcp_svc.get_exercises(skill=current_skill, difficulty="intermediate")

    return {
        "retry_counts": retry_counts,
        "practice_exercises": exercises,
        "user_answers": None,
        "assessment_result": None,
        "messages": [
            AIMessage(content=f"Retrieved {len(exercises)} practice drills for '{current_skill}' via MCP.")
        ],
    }


def skill_validation_node(state: AgentState) -> Dict[str, Any]:
    """
    ADVANCE: Validates the skill, records evidence, resets retry count for this skill,
    and updates readiness.
    """
    current_skill = state.get("current_skill") or state.get("current_topic") or "Python"
    score = state.get("assessment_score", 8.0)

    existing_validations = list(state.get("skill_validations") or [])
    val_map = {canonicalize_skill(v.skill).lower(): v for v in existing_validations}

    canonical_key = canonicalize_skill(current_skill).lower()
    if canonical_key in val_map:
        val = val_map[canonical_key]
        val.validated = True
        val.score = max(score, val.score or 0.0)
        val.last_attempt = (val.last_attempt or 0) + 1
    else:
        new_val = SkillValidation(
            skill=canonicalize_skill(current_skill),
            claimed=True,
            validated=True,
            score=score,
            last_attempt=1,
        )
        existing_validations.append(new_val)

    # Reset retry count for this validated skill
    retry_counts = dict(state.get("retry_counts") or {})
    retry_counts[current_skill] = 0

    # Calculate interim readiness
    user_prof = state.get("user_profile")
    target_role = user_prof.target_role if isinstance(user_prof, UserProfile) else "Data Engineer"
    role_req = state.get("role_requirements") or get_role_requirements(target_role)
    readiness = calculate_readiness(
        target_role=target_role,
        role_requirements=role_req,
        progress_records=state.get("progress") or [],
        skill_validations=existing_validations,
    )

    return {
        "skill_validations": existing_validations,
        "retry_counts": retry_counts,
        "readiness_result": readiness,
        "quiz": None,
        "user_answers": None,
        "assessment_result": None,
        "messages": [
            AIMessage(
                content=f"✅ Skill '{current_skill}' validated with score {score:.1f}/10! Role readiness: {readiness.readiness_percentage:.1f}%."
            )
        ],
    }


def pause_human_review_node(state: AgentState) -> Dict[str, Any]:
    """
    Pauses autonomous loop safely when max retries exceeded on a skill.
    """
    current_skill = state.get("current_skill") or state.get("current_topic") or "Active Skill"
    msg = f"⚠️ Maximum retries reached for '{current_skill}'. Marked as 'Needs Human Review'. Autonomous progression paused."
    return {
        "human_checkpoint": "needs_human_review",
        "status": "Needs Human Review",
        "messages": [AIMessage(content=msg)],
    }


def mini_project_node(state: AgentState) -> Dict[str, Any]:
    """
    Mini Project stage after major core skills are validated.
    Pauses if candidate has not yet submitted a GitHub repository.
    """
    repo_url = state.get("repository_url")
    if not repo_url or not str(repo_url).strip():
        return {
            "human_checkpoint": "awaiting_project_submission",
            "messages": [
                AIMessage(
                    content="Major skills validated! Please submit your GitHub project repository URL for practical validation."
                )
            ],
        }
    return {
        "human_checkpoint": None,
        "messages": [AIMessage(content=f"Repository URL '{repo_url}' ready for GitHub Project Review MCP.")],
    }


def mock_interview_node(state: AgentState) -> Dict[str, Any]:
    """
    Mock Interview stage after project validation.
    Pauses if candidate has not completed interview.
    Evaluates interview when candidate responses are provided.
    """
    user_prof = state.get("user_profile")
    target_role = user_prof.target_role if isinstance(user_prof, UserProfile) else "Data Engineer"

    # Check if interview feedback already exists
    feedback = state.get("mock_interview_feedback")
    if feedback:
        validations = state.get("skill_validations") or []
        updated_validations = update_skill_validations_with_interview(validations, feedback)
        return {
            "skill_validations": updated_validations,
            "human_checkpoint": None,
            "messages": [
                AIMessage(
                    content=f"Mock Interview already completed (Score: {feedback.overall_score:.1f}/10). Skill evidence recorded."
                )
            ],
        }

    # Check if candidate provided interview answers
    interview_answers = state.get("mock_interview_answers")
    session = state.get("mock_interview_session")

    if interview_answers and session:
        feedback = evaluate_mock_interview(session=session, answers=interview_answers)
        validations = state.get("skill_validations") or []
        updated_validations = update_skill_validations_with_interview(validations, feedback)
        return {
            "mock_interview_feedback": feedback,
            "skill_validations": updated_validations,
            "human_checkpoint": None,
            "messages": [
                AIMessage(
                    content=f"Mock interview evaluated! Overall Score: {feedback.overall_score:.1f}/10 ({feedback.readiness_verdict})."
                )
            ],
        }

    # Otherwise generate interview session and pause for user input
    if not session:
        questions = generate_mock_interview_questions(target_role=target_role, num_questions=3)
        session = create_mock_interview_session(target_role=target_role, questions=questions)

    return {
        "mock_interview_session": session,
        "human_checkpoint": "awaiting_mock_interview",
        "messages": [
            AIMessage(
                content=f"AI Mock Interview generated for {target_role}. Awaiting candidate interview responses."
            )
        ],
    }


def final_readiness_node(state: AgentState) -> Dict[str, Any]:
    """
    Computes final explainable job-readiness score across all 4 evidence types:
    Self Reported, Quiz Validated, Project Validated, Interview Validated.
    Persists checkpoint to SQLite.
    """
    user_prof = state.get("user_profile")
    target_role = user_prof.target_role if isinstance(user_prof, UserProfile) else "Data Engineer"
    role_req = state.get("role_requirements") or get_role_requirements(target_role)

    fb = state.get("mock_interview_feedback")
    mock_score = fb.overall_score if fb else None

    readiness = calculate_readiness(
        target_role=target_role,
        role_requirements=role_req,
        progress_records=state.get("progress") or [],
        skill_validations=state.get("skill_validations") or [],
        mock_interview_score=mock_score,
    )

    auto_result = AutonomousLoopResult(
        iterations_completed=int(state.get("loop_iteration") or 1),
        actions_executed=[f"Validated: {', '.join(readiness.validated_skills)}"],
        stop_reason="curriculum_completed",
        readiness_percentage=readiness.readiness_percentage,
        skills_completed=readiness.validated_skills,
        next_recommended_action="Apply for target role positions or complete advanced electives.",
        autonomous_mode=True,
    )

    # Save checkpoint to SQLite if user_id is set
    user_id = state.get("user_id")
    if user_id:
        try:
            save_learner_checkpoint(
                user_id=user_id,
                target_role=target_role,
                current_skill=state.get("current_skill", "Complete"),
                status="Complete" if readiness.readiness_percentage >= 70.0 else "In Progress",
                readiness_percentage=readiness.readiness_percentage,
                next_action_type="apply",
                next_action_topic="Target Role",
                next_action_reason="Curriculum and evidence validation complete",
                human_checkpoint=None,
                retry_counts=state.get("retry_counts", {}),
                state_snapshot=state,
            )
        except Exception:
            pass

    return {
        "readiness_result": readiness,
        "autonomous_result": auto_result,
        "human_checkpoint": None,
        "messages": [
            AIMessage(
                content=f"🎉 Final Job Readiness: {readiness.readiness_percentage:.1f}%. {readiness.recommendation}"
            )
        ],
    }






