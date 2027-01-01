"""Tool Registry and Execution Layer for Agentic Action Execution."""
from typing import Dict, Any, Callable, Optional, List
from langchain_core.messages import AIMessage, SystemMessage

from agent.state import AgentState
from models.schemas import (
    UserProfile,
    AgentAction,
    Quiz,
    AnswerEvaluation,
    AdaptiveLearningDecision,
    ProgressRecord,
    ReadinessResult,
    ResourceRecommendation,
    RecommendedResource,
)
from tools.resource_tools import recommend_learning_resources
from tools.quiz_tools import generate_quiz
from tools.learning_tools import calculate_readiness
from tools.skill_tools import get_role_requirements


# ============================================================================
# Centralized Tool Registry
# ============================================================================
TOOL_REGISTRY: Dict[str, Dict[str, Any]] = {
    "profile_analysis": {
        "name": "profile_analysis",
        "description": "Analyzes learner profile, normalizes technical skills, and identifies claimed background.",
        "category": "analysis",
    },
    "role_requirements": {
        "name": "role_requirements",
        "description": "Retrieves curated target-role benchmark requirements, core skills, and dependency graphs.",
        "category": "knowledge",
    },
    "skill_gap_analysis": {
        "name": "skill_gap_analysis",
        "description": "Compares claimed skills against role benchmarks to identify missing competencies.",
        "category": "analysis",
    },
    "learning_plan": {
        "name": "learning_plan",
        "description": "Generates a personalized, week-by-week curriculum respecting study hours and dependencies.",
        "category": "curriculum",
    },
    "resource_recommendation": {
        "name": "resource_recommendation",
        "description": "Retrieves, ranks, and personalizes verified learning resources for the focus topic.",
        "category": "coaching",
    },
    "quiz_generation": {
        "name": "quiz_generation",
        "description": "Generates targeted, multiple-choice diagnostic assessments at specific difficulty levels.",
        "category": "assessment",
    },
    "answer_evaluation": {
        "name": "answer_evaluation",
        "description": "Evaluates submitted answers against benchmark solutions and computes diagnostic scores.",
        "category": "evaluation",
    },
    "adaptive_learning": {
        "name": "adaptive_learning",
        "description": "Applies adaptive educational policy to decide progression, practice, or foundational revision.",
        "category": "adaptation",
    },
    "progress_tracking": {
        "name": "progress_tracking",
        "description": "Maintains persistent assessment history, attempts, and claimed vs validated skills.",
        "category": "tracking",
    },
    "readiness_calculation": {
        "name": "readiness_calculation",
        "description": "Deterministically evaluates candidate target-role readiness based strictly on validated skills.",
        "category": "evaluation",
    },
    "agent_router": {
        "name": "agent_router",
        "description": "Intelligently observes candidate state and routes to the Next Best Action and tool.",
        "category": "orchestration",
    },
    "mcp_learning_resources": {
        "name": "mcp_learning_resources",
        "description": "Standardized MCP tool: searches verified learning resources and documentation.",
        "category": "mcp",
    },
    "mcp_exercises": {
        "name": "mcp_exercises",
        "description": "Standardized MCP tool: retrieves verified interactive coding exercises and challenges.",
        "category": "mcp",
    },
    "mcp_project_ideas": {
        "name": "mcp_project_ideas",
        "description": "Standardized MCP tool: retrieves verified capstone project ideas and lab specifications.",
        "category": "mcp",
    },
    "mcp_resource_details": {
        "name": "mcp_resource_details",
        "description": "Standardized MCP tool: looks up verified metadata and direct URLs by resource ID.",
        "category": "mcp",
    },
}


def execute_agent_action(action: AgentAction, state: AgentState) -> AgentState:
    """
    Executes the selected AgentAction by dispatching to the appropriate underlying
    deterministic tool or node, updating the AgentState without code duplication.

    Args:
        action: The validated AgentAction decided by select_agent_action().
        state: The current AgentState.

    Returns:
        AgentState: The updated AgentState reflecting tool execution results.
    """
    updated_state: AgentState = dict(state)

    # 1. Update State Meta-fields
    updated_state["selected_action"] = action
    updated_state["selected_tool"] = action.selected_tool
    updated_state["routing_reason"] = action.reason
    updated_state["routing_priority"] = action.priority
    updated_state["current_topic"] = action.topic
    updated_state["difficulty"] = action.difficulty

    user_profile = updated_state.get("user_profile")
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

    role_requirements = updated_state.get("role_requirements")
    if not role_requirements:
        role_requirements = get_role_requirements(user_profile.target_role)

    skill_gaps = updated_state.get("skill_gaps") or []
    progress_history = updated_state.get("progress") or []
    adaptive_decision = updated_state.get("adaptive_decision")

    # 2. Dispatch based on action_type & selected_tool
    action_type = action.action_type.lower()

    if action_type in ("revise", "practice", "learn", "advance", "resource_recommendation"):
        # Execute Resource Recommendation Tool for the target topic
        assessment_result = updated_state.get("assessment_result")
        current_score = None
        if isinstance(assessment_result, list) and assessment_result:
            current_score = sum(ev.score for ev in assessment_result) / len(assessment_result)
        elif isinstance(assessment_result, AnswerEvaluation):
            current_score = assessment_result.score

        recommendation = recommend_learning_resources(
            topic=action.topic,
            user_profile=user_profile,
            role_requirements=role_requirements,
            skill_gaps=skill_gaps,
            current_assessment_score=current_score,
            adaptive_decision=adaptive_decision,
            progress_history=progress_history,
        )

        updated_state["resource_recommendation"] = recommendation
        updated_state["recommended_resources"] = recommendation.recommended_resources

        # Reset active quiz if moving to a different or newly scheduled topic
        updated_state["quiz"] = None
        updated_state["user_answers"] = {}
        updated_state["assessment_result"] = None

        action_label_map = {
            "revise": "🔴 REVISION",
            "practice": "🟡 PRACTICE",
            "learn": "📘 INITIAL LEARNING",
            "advance": "🟢 ADVANCE",
            "resource_recommendation": "📚 RESOURCE STUDY",
        }
        badge = action_label_map.get(action_type, action_type.upper())
        msg = (
            f"Executed Agent Action [{badge}] for '{action.topic}' (Difficulty: {action.difficulty}, Priority: {action.priority}). "
            f"Retrieved {len(recommendation.recommended_resources)} curated resources ({recommendation.total_estimated_minutes} min). "
            f"Rationale: {action.reason}"
        )
        updated_state.setdefault("messages", []).append(AIMessage(content=msg))

    elif action_type == "quiz":
        # Execute Quiz Generation Tool
        num_q = updated_state.get("number_of_questions", 5)
        user_lvl = user_profile.experience if user_profile else "Beginner"

        quiz = generate_quiz(
            topic=action.topic,
            difficulty=action.difficulty,
            number_of_questions=num_q,
            user_level=user_lvl,
            use_llm=True,
        )
        updated_state["quiz"] = quiz
        msg = f"Executed Quiz Generation for '{action.topic}' (Difficulty: {quiz.difficulty}, Questions: {len(quiz.questions)})."
        updated_state.setdefault("messages", []).append(AIMessage(content=msg))

    elif action_type == "complete":
        # Execute Final Readiness / Capstone Action
        skill_validations = updated_state.get("skill_validations") or []
        readiness_result = calculate_readiness(
            target_role=user_profile.target_role,
            role_requirements=role_requirements,
            progress_records=progress_history,
            skill_validations=skill_validations,
        )
        updated_state["readiness_result"] = readiness_result
        msg = (
            f"Executed Role Milestone Completion for '{user_profile.target_role}'. "
            f"Final Readiness: {readiness_result.readiness_percentage:.1f}%. "
            f"All core skills validated! Recommendation: {readiness_result.recommendation}"
        )
        updated_state.setdefault("messages", []).append(AIMessage(content=msg))

    return updated_state
