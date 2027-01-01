import os
import sys

# Ensure repository root is on sys.path for direct script execution
_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from typing import Dict, Any, Optional, List, Union, Tuple
from langgraph.graph import StateGraph, START, END

from agent.state import AgentState
from agent.nodes import (
    profile_analysis_node,
    role_requirements_node,
    skill_gap_node,
    profile_insight_node,
    learning_plan_node,
    quiz_generation_node,
    answer_evaluation_node,
    adaptive_learning_node,
    progress_tracking_node,
    readiness_node,
    resource_recommendation_node,
    router_node,
    executor_node,
    project_review_node,
    select_next_skill_node,
    learning_resources_mcp_node,
    practice_node,
    assessment_node,
    evaluation_node,
    adaptive_decision_node,
    remediation_resources_node,
    remediation_practice_node,
    skill_validation_node,
    pause_human_review_node,
    mini_project_node,
    mock_interview_node,
    final_readiness_node,
)
from models.schemas import (
    UserProfile,
    Quiz,
    AnswerEvaluation,
    LearningPlan,
    ProgressRecord,
    ProgressSummary,
    SkillValidation,
    ReadinessResult,
    RecommendedResource,
    ResourceRecommendation,
    AgentAction,
    NextBestAction,
    AgentDecisionTrace,
    AutonomousLoopResult,
    ProjectEvidence,
    ProjectReview,
)


def build_graph():
    """
    Construct, wire, and compile the LangGraph workflow.

    Workflow topology:
    START
    → profile_analysis_node
    → role_requirements_node
    → skill_gap_node
    → profile_insight_node
    → learning_plan_node
    → END
    """
    workflow = StateGraph(AgentState)

    # Register individual workflow nodes
    workflow.add_node("profile_analysis_node", profile_analysis_node)
    workflow.add_node("role_requirements_node", role_requirements_node)
    workflow.add_node("skill_gap_node", skill_gap_node)
    workflow.add_node("profile_insight_node", profile_insight_node)
    workflow.add_node("learning_plan_node", learning_plan_node)

    # Define sequential execution flow
    workflow.add_edge(START, "profile_analysis_node")
    workflow.add_edge("profile_analysis_node", "role_requirements_node")
    workflow.add_edge("role_requirements_node", "skill_gap_node")
    workflow.add_edge("skill_gap_node", "profile_insight_node")
    workflow.add_edge("profile_insight_node", "learning_plan_node")
    workflow.add_edge("learning_plan_node", END)

    return workflow.compile()


def run_initial_analysis(user_profile: UserProfile) -> AgentState:
    """
    Execute the full initial analysis and curriculum generation workflow for a given UserProfile.

    Args:
        user_profile: User profile containing current skills, experience, target role, etc.

    Returns:
        AgentState: Final agent state containing known_skills, role_requirements, skill_gaps,
                   profile_insight, and learning_plan.
    """
    graph = build_graph()
    initial_state: AgentState = {
        "user_profile": user_profile,
    }
    return graph.invoke(initial_state)


def build_quiz_graph():
    """
    Construct, wire, and compile a standalone LangGraph quiz assessment workflow.

    Workflow topology:
    START → quiz_generation_node → END
    """
    workflow = StateGraph(AgentState)
    workflow.add_node("quiz_generation_node", quiz_generation_node)
    workflow.add_edge(START, "quiz_generation_node")
    workflow.add_edge("quiz_generation_node", END)
    return workflow.compile()


def run_quiz(
    topic: str,
    difficulty: str = "Easy",
    number_of_questions: int = 5,
    user_profile: Optional[UserProfile] = None,
    previous_performance: Optional[float] = None,
) -> AgentState:
    """
    Execute the quiz assessment workflow for a specific topic and learner profile.

    Args:
        topic: Technical skill or topic to assess (e.g. 'ETL', 'Python').
        difficulty: Desired difficulty level ('Easy', 'Medium', 'Hard').
        number_of_questions: Number of questions (default: 5).
        user_profile: Optional UserProfile object.
        previous_performance: Optional score out of 10 from previous attempt.

    Returns:
        AgentState: Final agent state containing the generated Quiz in state['quiz'].
    """
    graph = build_quiz_graph()
    initial_state: AgentState = {
        "current_topic": topic,
        "difficulty": difficulty,
        "number_of_questions": number_of_questions,
        "user_profile": user_profile,
    }
    if previous_performance is not None:
        initial_state["assessment_result"] = AnswerEvaluation(
            question="Previous Assessment Baseline",
            user_answer="",
            score=float(previous_performance),
            feedback=f"Previous performance score: {previous_performance}",
            correct=(previous_performance >= 5.0),
            missing_concepts=[],
            recommended_action="",
        )

    return graph.invoke(initial_state)




def build_evaluation_graph():
    """
    Construct, wire, and compile the standalone LangGraph answer evaluation workflow.

    Workflow topology:
    START → answer_evaluation_node → END
    """
    workflow = StateGraph(AgentState)
    workflow.add_node("answer_evaluation_node", answer_evaluation_node)
    workflow.add_edge(START, "answer_evaluation_node")
    workflow.add_edge("answer_evaluation_node", END)
    return workflow.compile()


def evaluate_current_quiz(state: AgentState) -> AgentState:
    """
    Execute answer evaluation workflow on an existing AgentState containing 'quiz' and 'user_answers'.

    Args:
        state: AgentState containing 'quiz' and 'user_answers'.

    Returns:
        AgentState: Final agent state with evaluated 'assessment_result' and updated 'progress'.
    """
    graph = build_evaluation_graph()
    return graph.invoke(state)


def run_quiz_evaluation(
    quiz: Quiz,
    user_answers: Any,
    user_profile: Optional[UserProfile] = None,
) -> AgentState:
    """
    Helper function to execute quiz evaluation workflow for a given Quiz and user answers.

    Args:
        quiz: Quiz object.
        user_answers: Dictionary or list of submitted answers.
        user_profile: Optional UserProfile.

    Returns:
        AgentState: Final state containing 'assessment_result' and 'progress'.
    """
    initial_state: AgentState = {
        "quiz": quiz,
        "user_answers": user_answers,
        "user_profile": user_profile,
        "current_topic": quiz.topic,
    }
    return evaluate_current_quiz(initial_state)


def build_adaptive_graph():
    """
    Construct, wire, and compile the adaptive evaluation and learning decision workflow.

    Workflow topology:
    START → answer_evaluation_node → adaptive_learning_node → END
    """
    workflow = StateGraph(AgentState)
    workflow.add_node("answer_evaluation_node", answer_evaluation_node)
    workflow.add_node("adaptive_learning_node", adaptive_learning_node)

    workflow.add_edge(START, "answer_evaluation_node")
    workflow.add_edge("answer_evaluation_node", "adaptive_learning_node")
    workflow.add_edge("adaptive_learning_node", END)

    return workflow.compile()


def build_standalone_adaptive_graph():
    """
    Construct, wire, and compile a standalone adaptive learning node workflow.

    Workflow topology:
    START → adaptive_learning_node → END
    """
    workflow = StateGraph(AgentState)
    workflow.add_node("adaptive_learning_node", adaptive_learning_node)
    workflow.add_edge(START, "adaptive_learning_node")
    workflow.add_edge("adaptive_learning_node", END)
    return workflow.compile()


def run_adaptive_learning(state: AgentState) -> AgentState:
    """
    Execute the adaptive learning workflow.
    If 'user_answers' and 'quiz' are present and unevaluated, runs the full adaptive graph;
    otherwise executes the standalone adaptive learning decision node.

    Args:
        state: AgentState containing assessment data.

    Returns:
        AgentState: State updated with 'adaptive_decision' and adapted 'learning_plan'.
    """
    if state.get("quiz") and state.get("user_answers") and not state.get("assessment_result"):
        graph = build_adaptive_graph()
    else:
        graph = build_standalone_adaptive_graph()
    return graph.invoke(state)


def run_full_assessment_flow(
    quiz: Quiz,
    user_answers: Any,
    user_profile: Optional[UserProfile] = None,
    learning_plan: Optional[LearningPlan] = None,
    role_requirements: Optional[Dict[str, Any]] = None,
    skill_gaps: Optional[List[Any]] = None,
) -> AgentState:
    """
    Complete end-to-end assessment flow:
    Quiz + User Answers → Answer Evaluation → Adaptive Decision → Learning Plan Adaptation.

    Args:
        quiz: Quiz object.
        user_answers: User answers dictionary or list.
        user_profile: Optional UserProfile.
        learning_plan: Optional existing LearningPlan to adapt.
        role_requirements: Optional role benchmark requirements.
        skill_gaps: Optional skill gaps list.

    Returns:
        AgentState: Final state containing assessment_result, progress, adaptive_decision, and modified learning_plan.
    """
    graph = build_adaptive_graph()
    initial_state: AgentState = {
        "quiz": quiz,
        "user_answers": user_answers,
        "user_profile": user_profile,
        "current_topic": quiz.topic,
        "learning_plan": learning_plan,
        "role_requirements": role_requirements,
        "skill_gaps": skill_gaps,
    }
    return graph.invoke(initial_state)


def build_assessment_progress_graph():
    """
    Construct, wire, and compile the full Assessment, Adaptive Learning,
    Progress Tracking, and Role Readiness LangGraph workflow.

    Workflow topology:
    START
    → answer_evaluation_node
    → adaptive_learning_node
    → progress_tracking_node
    → readiness_node
    → END
    """
    workflow = StateGraph(AgentState)

    workflow.add_node("answer_evaluation_node", answer_evaluation_node)
    workflow.add_node("adaptive_learning_node", adaptive_learning_node)
    workflow.add_node("progress_tracking_node", progress_tracking_node)
    workflow.add_node("readiness_node", readiness_node)

    workflow.add_edge(START, "answer_evaluation_node")
    workflow.add_edge("answer_evaluation_node", "adaptive_learning_node")
    workflow.add_edge("adaptive_learning_node", "progress_tracking_node")
    workflow.add_edge("progress_tracking_node", "readiness_node")
    workflow.add_edge("readiness_node", END)

    return workflow.compile()


def build_progress_readiness_graph():
    """
    Construct, wire, and compile a standalone progress tracking and readiness workflow.

    Workflow topology:
    START → progress_tracking_node → readiness_node → END
    """
    workflow = StateGraph(AgentState)

    workflow.add_node("progress_tracking_node", progress_tracking_node)
    workflow.add_node("readiness_node", readiness_node)

    workflow.add_edge(START, "progress_tracking_node")
    workflow.add_edge("progress_tracking_node", "readiness_node")
    workflow.add_edge("readiness_node", END)

    return workflow.compile()


def run_assessment_progress_flow(
    quiz: Quiz,
    user_answers: Any,
    user_profile: Optional[UserProfile] = None,
    learning_plan: Optional[LearningPlan] = None,
    role_requirements: Optional[Dict[str, Any]] = None,
    skill_gaps: Optional[List[Any]] = None,
    progress: Optional[List[ProgressRecord]] = None,
    skill_validations: Optional[List[SkillValidation]] = None,
) -> AgentState:
    """
    Execute the complete assessment-to-readiness end-to-end workflow:
    Quiz + Answers → Evaluation → Adaptive Decision → Progress Tracking → Role Readiness.

    Args:
        quiz: Quiz object.
        user_answers: User answers submitted.
        user_profile: Optional UserProfile.
        learning_plan: Optional LearningPlan.
        role_requirements: Optional role benchmark requirements.
        skill_gaps: Optional skill gaps list.
        progress: Optional existing progress records.
        skill_validations: Optional existing skill validations.

    Returns:
        AgentState: Final state containing assessment_result, adaptive_decision, learning_plan,
                   progress, progress_summary, skill_validations, and readiness_result.
    """
    graph = build_assessment_progress_graph()
    initial_state: AgentState = {
        "quiz": quiz,
        "user_answers": user_answers,
        "user_profile": user_profile,
        "current_topic": quiz.topic,
        "learning_plan": learning_plan,
        "role_requirements": role_requirements,
        "skill_gaps": skill_gaps,
        "progress": progress,
        "skill_validations": skill_validations,
    }
    return graph.invoke(initial_state)


def run_readiness_evaluation(state: AgentState) -> AgentState:
    """
    Execute progress tracking summary calculation and role readiness evaluation on an existing state.

    Args:
        state: AgentState containing user_profile, progress, or skill_validations.

    Returns:
        AgentState: Updated state with progress_summary and readiness_result.
    """
    graph = build_progress_readiness_graph()
    return graph.invoke(state)


def build_resource_recommendation_graph():
    """
    Construct, wire, and compile the standalone resource recommendation LangGraph workflow.

    Workflow topology:
    START → resource_recommendation_node → END
    """
    workflow = StateGraph(AgentState)
    workflow.add_node("resource_recommendation_node", resource_recommendation_node)
    workflow.add_edge(START, "resource_recommendation_node")
    workflow.add_edge("resource_recommendation_node", END)
    return workflow.compile()


def run_resource_recommendation_flow(
    topic: str,
    user_profile: Optional[UserProfile] = None,
    role_requirements: Optional[Dict[str, Any]] = None,
    skill_gaps: Optional[List[Any]] = None,
    adaptive_decision: Optional[Any] = None,
    progress: Optional[List[Any]] = None,
    assessment_result: Optional[Any] = None,
) -> AgentState:
    """
    Execute the resource recommendation workflow for a topic and learner state.

    Args:
        topic: Focus skill or Next Best Action topic.
        user_profile: Optional UserProfile.
        role_requirements: Optional role benchmark requirements.
        skill_gaps: Optional list of skill gaps.
        adaptive_decision: Optional latest AdaptiveLearningDecision.
        progress: Optional progress records list.
        assessment_result: Optional latest AnswerEvaluation list/object.

    Returns:
        AgentState: State containing resource_recommendation and recommended_resources.
    """
    graph = build_resource_recommendation_graph()
    initial_state: AgentState = {
        "current_topic": topic,
        "user_profile": user_profile,
        "role_requirements": role_requirements,
        "skill_gaps": skill_gaps,
        "adaptive_decision": adaptive_decision,
        "progress": progress,
        "assessment_result": assessment_result,
    }
    return graph.invoke(initial_state)


def build_router_graph():
    """
    Construct, wire, and compile the standalone agent router LangGraph workflow.

    Workflow topology:
    START → router_node → END
    """
    workflow = StateGraph(AgentState)
    workflow.add_node("router_node", router_node)
    workflow.add_edge(START, "router_node")
    workflow.add_edge("router_node", END)
    return workflow.compile()


def run_agent_router(state: AgentState) -> AgentState:
    """
    Execute the intelligent Agent Router on a candidate state to observe and decide Next Best Action.

    Args:
        state: AgentState containing user profile, progress history, assessment scores, etc.

    Returns:
        AgentState: State populated with selected_action, selected_tool, routing_reason, and routing_priority.
    """
    graph = build_router_graph()
    return graph.invoke(state)


def build_agentic_loop_graph():
    """
    Construct, wire, and compile the full Agentic Observe -> Route -> Execute loop workflow.

    Workflow topology:
    START → router_node → executor_node → END
    """
    workflow = StateGraph(AgentState)
    workflow.add_node("router_node", router_node)
    workflow.add_node("executor_node", executor_node)

    workflow.add_edge(START, "router_node")
    workflow.add_edge("router_node", "executor_node")
    workflow.add_edge("executor_node", END)

    return workflow.compile()


def should_continue_autonomous_loop(state: AgentState) -> str:
    """
    Deterministic conditional router checking safe termination conditions:
    1. Maximum iterations reached.
    2. All core skills completed (action_type == 'complete').
    3. Human assessment required (awaiting user answers for active quiz).
    4. Target readiness achieved.
    5. Loop repetition / stagnation detected.

    Returns:
        str: 'continue' to route back to router_node, or 'end' to terminate.
    """
    loop_iter = state.get("loop_iteration", 0)
    if loop_iter >= 10:
        return "end"

    stop_reason = state.get("loop_stop_reason")
    if stop_reason in (
        "awaiting_user_assessment",
        "all_core_skills_completed",
        "target_readiness_reached",
        "repeated_action_without_progress",
    ):
        return "end"

    selected_action = state.get("selected_action")
    if isinstance(selected_action, AgentAction) and selected_action.action_type.lower() == "complete":
        return "end"
    elif isinstance(selected_action, dict) and selected_action.get("action_type", "").lower() == "complete":
        return "end"

    # Human-in-the-loop: if a quiz exists without answers or evaluation, stop for human input
    if state.get("quiz") and not state.get("user_answers") and not state.get("assessment_result"):
        return "end"

    return "continue"


def build_autonomous_learning_graph():
    """
    Construct, wire, and compile the full closed-loop Autonomous Learning Graph.

    Workflow topology:
    START
      ↓
    router_node (Observe & Decide)
      ↓
    executor_node (Tool Dispatch)
      ↓
    adaptive_learning_node (Adaptive Decision)
      ↓
    progress_tracking_node (Progress Metrics)
      ↓
    readiness_node (Role Readiness)
      ↓
    should_continue_autonomous_loop?
      ├── 'continue' → router_node (Observe Again)
      └── 'end'      → END
    """
    workflow = StateGraph(AgentState)

    workflow.add_node("router_node", router_node)
    workflow.add_node("executor_node", executor_node)
    workflow.add_node("adaptive_learning_node", adaptive_learning_node)
    workflow.add_node("progress_tracking_node", progress_tracking_node)
    workflow.add_node("readiness_node", readiness_node)

    workflow.add_edge(START, "router_node")
    workflow.add_edge("router_node", "executor_node")
    workflow.add_edge("executor_node", "adaptive_learning_node")
    workflow.add_edge("adaptive_learning_node", "progress_tracking_node")
    workflow.add_edge("progress_tracking_node", "readiness_node")

    workflow.add_conditional_edges(
        "readiness_node",
        should_continue_autonomous_loop,
        {
            "continue": "router_node",
            "end": END,
        },
    )

    return workflow.compile()


def run_autonomous_graph(
    state: AgentState,
    max_iterations: int = 10,
    db_path: Optional[str] = None,
) -> AgentState:
    """
    Execute the closed-loop autonomous learning agent workflow on an AgentState.

    Args:
        state: Initial AgentState.
        max_iterations: Maximum loop iterations (default: 10).
        db_path: Optional SQLite database file path.

    Returns:
        AgentState: Updated state containing autonomous_result and all execution outputs.
    """
    from agent.loop import run_autonomous_learning_loop
    return run_autonomous_learning_loop(
        state=state,
        max_iterations=max_iterations,
        db_path=db_path,
    )


def run_execute_action(action: AgentAction, state: AgentState) -> AgentState:
    """
    Execute an AgentAction directly via the tool executor layer within a LangGraph workflow.

    Args:
        action: AgentAction model to execute.
        state: Current AgentState.

    Returns:
        AgentState: State updated with the output of the executed tool.
    """
    workflow = StateGraph(AgentState)
    workflow.add_node("executor_node", executor_node)
    workflow.add_edge(START, "executor_node")
    workflow.add_edge("executor_node", END)
    graph = workflow.compile()

    state_with_action = dict(state)
    state_with_action["selected_action"] = action
    return graph.invoke(state_with_action)


def build_project_review_graph():
    """
    Construct, wire, and compile the GitHub Project Review LangGraph workflow.

    Workflow topology:
    START → project_review_node → END
    """
    workflow = StateGraph(AgentState)
    workflow.add_node("project_review_node", project_review_node)
    workflow.add_edge(START, "project_review_node")
    workflow.add_edge("project_review_node", END)
    return workflow.compile()


def run_project_review(
    repository_url: str,
    target_skill: str,
    user_profile: Optional[UserProfile] = None,
    learning_plan: Optional[LearningPlan] = None,
    skill_validations: Optional[List[SkillValidation]] = None,
    progress: Optional[List[ProgressRecord]] = None,
    role_requirements: Optional[Dict[str, Any]] = None,
    user_id: Optional[int] = None,
    db_path: Optional[str] = None,
) -> AgentState:
    """
    Execute the GitHub Project Review workflow:
    Repository URL + Target Skill
    → GitHub Project Review MCP (Read-only static evidence extraction)
    → Project Review Agent (Evaluation & reasoning)
    → Skill Evidence Recording (Claimed vs Quiz-Validated vs Project-Validated)
    → Adaptive Learning Engine (Targeted drills without repeating basic foundations)
    → Persistence to SQLite.

    Args:
        repository_url: GitHub repository URL.
        target_skill: Skill evaluated against (e.g. 'Apache Spark').
        user_profile: Optional UserProfile.
        learning_plan: Optional current LearningPlan to adapt.
        skill_validations: Optional existing SkillValidation items.
        progress: Optional existing ProgressRecords.
        role_requirements: Optional role requirements benchmark.
        user_id: Optional database user ID for persistence.
        db_path: Optional database path.

    Returns:
        AgentState: State containing project_evidence, project_review, updated skill_validations,
                   updated learning_plan, updated progress, and readiness_result.
    """
    graph = build_project_review_graph()
    initial_state: AgentState = {
        "repository_url": repository_url,
        "current_topic": target_skill,
        "user_profile": user_profile,
        "learning_plan": learning_plan,
        "skill_validations": list(skill_validations) if skill_validations else [],
        "progress": list(progress) if progress else [],
        "role_requirements": role_requirements,
    }
    final_state = graph.invoke(initial_state)

    # Optional SQLite persistence
    if user_id is not None and final_state.get("project_review"):
        try:
            from database.database import (
                save_project_review,
                save_skill_validations,
                save_learning_plan,
                save_progress,
            )
            rev = final_state["project_review"]
            ev = final_state.get("project_evidence")
            save_project_review(
                user_id=user_id,
                review=rev,
                evidence=ev,
                db_path=db_path,
            )
            if final_state.get("skill_validations"):
                save_skill_validations(user_id=user_id, validations=final_state["skill_validations"], db_path=db_path)
            if final_state.get("learning_plan"):
                save_learning_plan(user_id=user_id, plan=final_state["learning_plan"], db_path=db_path)
            if final_state.get("progress"):
                for p in final_state["progress"]:
                    save_progress(user_id=user_id, progress=p, db_path=db_path)
        except Exception:
            pass

    return final_state



# ============================================================================
# Closed-Loop Autonomous Learning Graph & Conditional Routing
# ============================================================================

def route_select_next_skill(state: AgentState) -> str:
    """Route to learning resources if active skill exists, otherwise proceed to mini-project."""
    if state.get("current_skill"):
        return "learning_resources"
    return "mini_project"


def route_after_assessment(state: AgentState) -> str:
    """Pause if waiting for human quiz answers, otherwise evaluate."""
    if state.get("human_checkpoint") == "awaiting_quiz_submission":
        return "pause"
    return "evaluation"


def route_adaptive_decision(state: AgentState) -> str:
    """
    Deterministic conditional routing based on assessment performance:
    - needs_human_review -> pause_human_review (loop protection triggered)
    - revise (< 50%) -> remediation_resources
    - practice (50-69%) -> remediation_practice
    - advance (>= 70%) -> skill_validation
    """
    action = state.get("decision_action", "advance")
    if action == "needs_human_review":
        return "pause_human_review"
    elif action == "revise":
        return "remediation_resources"
    elif action == "practice":
        return "remediation_practice"
    return "skill_validation"


def route_after_validation(state: AgentState) -> str:
    """
    Check if any remaining core skills are unvalidated.
    If yes -> select next skill.
    If all core skills validated -> advance to mini-project.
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

    core_skills = role_req.get("core_skills", role_req.get("learning_order", []))
    validations = state.get("skill_validations") or []
    validated_set = {canonicalize_skill(v.skill).lower() for v in validations if v.validated}

    remaining = [s for s in core_skills if canonicalize_skill(s).lower() not in validated_set]
    if remaining:
        return "select_next_skill"
    return "mini_project"


def route_after_mini_project(state: AgentState) -> str:
    """Pause if waiting for human repository submission, otherwise review project."""
    if state.get("human_checkpoint") == "awaiting_project_submission":
        return "pause"
    return "project_review"


def route_after_mock_interview(state: AgentState) -> str:
    """Pause if waiting for human interview responses, otherwise evaluate readiness."""
    if state.get("human_checkpoint") == "awaiting_mock_interview":
        return "pause"
    return "final_readiness"


def build_closed_loop_learning_graph():
    """
    Construct, wire, and compile the full closed-loop autonomous learning graph.
    Orchestrates the complete learning cycle with deterministic threshold-based conditional routing,
    loop protection, and human-in-the-loop checkpoints.
    """
    workflow = StateGraph(AgentState)

    # Core curriculum nodes
    workflow.add_node("profile_analysis_node", profile_analysis_node)
    workflow.add_node("role_requirements_node", role_requirements_node)
    workflow.add_node("skill_gap_node", skill_gap_node)
    workflow.add_node("learning_plan_node", learning_plan_node)
    workflow.add_node("select_next_skill_node", select_next_skill_node)

    # Skill learning cycle nodes
    workflow.add_node("learning_resources_mcp_node", learning_resources_mcp_node)
    workflow.add_node("practice_node", practice_node)
    workflow.add_node("assessment_node", assessment_node)
    workflow.add_node("evaluation_node", evaluation_node)
    workflow.add_node("adaptive_decision_node", adaptive_decision_node)
    workflow.add_node("remediation_resources_node", remediation_resources_node)
    workflow.add_node("remediation_practice_node", remediation_practice_node)
    workflow.add_node("skill_validation_node", skill_validation_node)
    workflow.add_node("pause_human_review_node", pause_human_review_node)

    # Project and interview validation nodes
    workflow.add_node("mini_project_node", mini_project_node)
    workflow.add_node("project_review_node", project_review_node)
    workflow.add_node("mock_interview_node", mock_interview_node)
    workflow.add_node("final_readiness_node", final_readiness_node)

    # Entry pipeline
    workflow.add_edge(START, "profile_analysis_node")
    workflow.add_edge("profile_analysis_node", "role_requirements_node")
    workflow.add_edge("role_requirements_node", "skill_gap_node")
    workflow.add_edge("skill_gap_node", "learning_plan_node")
    workflow.add_edge("learning_plan_node", "select_next_skill_node")

    # Routing from select_next_skill: more skills vs mini_project
    workflow.add_conditional_edges(
        "select_next_skill_node",
        route_select_next_skill,
        {
            "learning_resources": "learning_resources_mcp_node",
            "mini_project": "mini_project_node",
        },
    )

    # Study cycle
    workflow.add_edge("learning_resources_mcp_node", "practice_node")
    workflow.add_edge("practice_node", "assessment_node")

    # Assessment: pause if waiting for answers vs evaluate
    workflow.add_conditional_edges(
        "assessment_node",
        route_after_assessment,
        {
            "pause": END,
            "evaluation": "evaluation_node",
        },
    )

    workflow.add_edge("evaluation_node", "adaptive_decision_node")

    # Adaptive decision conditional routing: REVISE vs PRACTICE vs ADVANCE vs HUMAN_REVIEW
    workflow.add_conditional_edges(
        "adaptive_decision_node",
        route_adaptive_decision,
        {
            "pause_human_review": "pause_human_review_node",
            "remediation_resources": "remediation_resources_node",
            "remediation_practice": "remediation_practice_node",
            "skill_validation": "skill_validation_node",
        },
    )

    # Loop protection termination
    workflow.add_edge("pause_human_review_node", END)

    # Remediation loops back to assessment (via practice)
    workflow.add_edge("remediation_resources_node", "practice_node")
    workflow.add_edge("remediation_practice_node", "assessment_node")

    # Skill validation conditional routing: next skill vs mini-project
    workflow.add_conditional_edges(
        "skill_validation_node",
        route_after_validation,
        {
            "select_next_skill": "select_next_skill_node",
            "mini_project": "mini_project_node",
        },
    )

    # Mini Project routing: pause if waiting for repo vs review
    workflow.add_conditional_edges(
        "mini_project_node",
        route_after_mini_project,
        {
            "pause": END,
            "project_review": "project_review_node",
        },
    )

    # Project review proceeds to mock interview
    workflow.add_edge("project_review_node", "mock_interview_node")

    # Mock Interview routing: pause if waiting for answers vs final readiness
    workflow.add_conditional_edges(
        "mock_interview_node",
        route_after_mock_interview,
        {
            "pause": END,
            "final_readiness": "final_readiness_node",
        },
    )

    # Final readiness evaluation completes cycle
    workflow.add_edge("final_readiness_node", END)

    return workflow.compile()


def run_closed_loop_cycle(
    state: AgentState,
    db_path: Optional[str] = None,
    user_id: Optional[int] = None,
) -> AgentState:
    """
    Executes the closed-loop autonomous learning graph on an AgentState,
    persisting checkpoints to SQLite before and after pauses.
    """
    graph = build_closed_loop_learning_graph()

    current_state = dict(state)
    if "retry_counts" not in current_state or current_state["retry_counts"] is None:
        current_state["retry_counts"] = {}
    if "decision_history" not in current_state or current_state["decision_history"] is None:
        current_state["decision_history"] = []

    final_state = graph.invoke(current_state)

    # Persist checkpoint to SQLite if user_id and db_path provided
    effective_user_id = user_id or final_state.get("user_id")
    if effective_user_id and db_path:
        try:
            from database.database import (
                save_learner_checkpoint,
                save_progress,
                save_skill_validations,
            )

            u_prof = final_state.get("user_profile")
            role_str = (
                u_prof.target_role
                if isinstance(u_prof, UserProfile)
                else (u_prof.get("target_role") if isinstance(u_prof, dict) else "Data Engineer")
            )
            readiness_obj = final_state.get("readiness_result")
            readiness_pct = readiness_obj.readiness_percentage if readiness_obj else 0.0

            save_learner_checkpoint(
                user_id=effective_user_id,
                target_role=role_str,
                current_skill=final_state.get("current_skill") or "Complete",
                status=final_state.get("status", "In Progress"),
                readiness_percentage=readiness_pct,
                next_action_type=final_state.get("decision_action", "learn"),
                next_action_topic=final_state.get("current_skill", ""),
                next_action_reason=final_state.get("next_action", ""),
                human_checkpoint=final_state.get("human_checkpoint"),
                retry_counts=final_state.get("retry_counts", {}),
                state_snapshot=final_state,
                db_path=db_path,
            )
            if final_state.get("progress"):
                save_progress(effective_user_id, final_state["progress"], db_path=db_path)
            if final_state.get("skill_validations"):
                save_skill_validations(effective_user_id, final_state["skill_validations"], db_path=db_path)
        except Exception:
            pass

    return final_state


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    print("=" * 80)
    print("🤖 AGENTIC AI LEARNING COACH — LANGGRAPH WORKFLOW EXECUTION")
    print("=" * 80)

    # 1. Define candidate profile
    demo_profile = UserProfile(
        name="Rahul",
        current_skills=["Python", "SQL", "Git"],
        experience="Fresher",
        target_role="Data Engineer",
        study_hours_per_day=2.0,
        target_duration_weeks=8,
    )
    print(f"\n👤 Candidate Profile:")
    print(f"   • Name:           {demo_profile.name}")
    print(f"   • Target Role:    {demo_profile.target_role}")
    print(f"   • Experience:     {demo_profile.experience}")
    print(f"   • Claimed Skills: {', '.join(demo_profile.current_skills)}")
    print(f"   • Schedule:       {demo_profile.study_hours_per_day} hrs/day ({demo_profile.target_duration_weeks} weeks)")

    # 2. Run initial analysis graph
    print("\n🔄 [1/2] Executing Initial Curriculum Analysis Graph...")
    initial_state = run_initial_analysis(demo_profile)

    known = initial_state.get("known_skills", [])
    gaps = initial_state.get("skill_gaps", [])
    plan = initial_state.get("learning_plan")

    print("   ✓ Profile analyzed & normalized skills:", known)
    print(f"   ✓ Skill Gaps Identified ({len(gaps)} total):")
    for g in gaps[:6]:
        lvl = getattr(g, "current_level", "unknown")
        print(f"     - {g.skill:18} | level={lvl:8} | gap={g.gap:8} | importance={getattr(g, 'importance', 'High')}")
    if len(gaps) > 6:
        print(f"     ... and {len(gaps) - 6} more")

    if plan:
        print(f"\n   ✓ Learning Plan Generated: {len(plan.weeks)} weeks ({plan.total_hours} total study hours)")
        if plan.weeks:
            first_w = plan.weeks[0]
            topics_str = ", ".join(first_w.topics) if first_w.topics else "Foundations"
            print(f"     - Week {first_w.week} Topics: {topics_str} ({first_w.estimated_hours} hrs)")

    # 3. Run Deterministic Router
    print("\n🧭 [2/2] Running Deterministic Router for Next Best Action...")
    router_state = run_agent_router(initial_state)
    action: Optional[AgentAction] = router_state.get("selected_action")

    if action:
        print(f"   ✓ Selected Action: {action.action_type.upper()}")
        print(f"   ✓ Target Topic:    {action.topic} (Difficulty: {action.difficulty})")
        print(f"   ✓ Tool Triggered:  {action.selected_tool}")
        print(f"   ✓ Reason:          {action.reason}")
        if action.decision_trace:
            print(f"   ✓ Rule Applied:    {action.decision_trace.selected_rule}")

    print("\n" + "=" * 80)
    print("✅ LangGraph Workflow Executed Successfully!")
    print("💡 To launch the interactive web dashboard:")
    print("   streamlit run app.py")
    print("=" * 80)








