"""
Closed-Loop Autonomous Learning Agent Engine.

Continuously executes the Agentic AI cycle:
OBSERVE
   ↓
DECIDE (Agent Router)
   ↓
SELECT TOOL
   ↓
EXECUTE (Tool Executor)
   ↓
ASSESS (Deterministic / User-Input Guard)
   ↓
ADAPT (Adaptive Policy)
   ↓
TRACK PROGRESS
   ↓
CALCULATE READINESS
   ↓
OBSERVE AGAIN
   ↓
DECIDE NEXT ACTION

Safeguards:
1. Max iterations ceiling (default: 10).
2. Repetition detection without measurable progress.
3. Target readiness / all core skills completed (capstone recommendation).
4. Human-in-the-loop assessment boundary (never fakes user answers).
5. State validity checks.
"""
import uuid
from typing import Dict, Any, List, Optional, Tuple, Union

from agent.state import AgentState
from agent.router import select_agent_action
from agent.executor import execute_agent_action
from models.schemas import (
    UserProfile,
    SkillGap,
    ProgressRecord,
    SkillValidation,
    ProgressSummary,
    ReadinessResult,
    AdaptiveLearningDecision,
    ResourceRecommendation,
    AgentAction,
    AutonomousLoopResult,
    Quiz,
    AnswerEvaluation,
)
from tools.learning_tools import (
    calculate_readiness,
    calculate_progress_summary,
    initialize_skill_validations,
    adapt_learning,
    record_progress,
    update_progress_history,
    canonicalize_skill,
)
from tools.quiz_tools import (
    generate_quiz,
    evaluate_quiz,
    calculate_quiz_summary,
)
from tools.skill_tools import get_role_requirements
from database.database import (
    save_autonomous_run,
    save_agent_action,
    save_progress,
    save_skill_validations,
    save_readiness_result,
    save_adaptive_decision,
    save_resource_recommendation,
    get_or_create_user,
)


def _extract_scores_map(progress_list: List[ProgressRecord], validations_list: List[SkillValidation]) -> Dict[str, float]:
    """Map canonical lowercase skill names to latest assessment scores."""
    scores: Dict[str, float] = {}
    for p in progress_list:
        scores[canonicalize_skill(p.skill).lower()] = p.score
    for v in validations_list:
        k = canonicalize_skill(v.skill).lower()
        if v.score is not None and k not in scores:
            scores[k] = v.score
    return scores


def run_autonomous_learning_loop(
    state: Optional[Union[AgentState, Dict[str, Any]]] = None,
    max_iterations: int = 10,
    readiness_target: float = 100.0,
    user_id: Optional[int] = None,
    run_id: Optional[str] = None,
    db_path: Optional[str] = None,
) -> AgentState:
    """
    Executes a controlled closed-loop autonomous learning agent session.

    Args:
        state: Initial AgentState dictionary or None.
        max_iterations: Maximum loop iterations permitted (default: 10).
        readiness_target: Target role readiness percentage (default: 100.0).
        user_id: Optional SQLite user ID for database persistence.
        run_id: Optional unique run identifier string.
        db_path: Optional SQLite database file path.

    Returns:
        AgentState: Updated AgentState containing autonomous_result, progress, and readiness.
    """
    # 1. State Normalization & Safeguards
    if not state or not isinstance(state, dict) or not state.get("user_profile"):
        result = AutonomousLoopResult(
            iterations_completed=0,
            actions_executed=[],
            stop_reason="invalid_state",
            readiness_percentage=0.0,
            skills_completed=[],
            next_recommended_action="Please provide a valid user profile and target role to begin.",
            autonomous_mode=False,
        )
        invalid_state: AgentState = {
            "autonomous_mode": False,
            "loop_iteration": 0,
            "actions_executed": [],
            "loop_stop_reason": "invalid_state",
            "autonomous_result": result,
        }
        return invalid_state

    current_state: AgentState = dict(state)
    current_state["autonomous_mode"] = True

    effective_run_id = run_id or str(uuid.uuid4())[:8]
    effective_max_iterations = max(1, int(max_iterations))

    user_profile = current_state.get("user_profile")
    if isinstance(user_profile, dict):
        user_profile = UserProfile(**user_profile)
    current_state["user_profile"] = user_profile

    role_requirements = current_state.get("role_requirements")
    if not role_requirements:
        role_requirements = get_role_requirements(user_profile.target_role)
    current_state["role_requirements"] = role_requirements

    core_skills = role_requirements.get("core_skills", [])
    learning_order = role_requirements.get("learning_order", core_skills)

    # Resolve or create persistent user_id if SQLite persistence requested
    effective_user_id = user_id
    if effective_user_id is None:
        effective_user_id = current_state.get("user_id")
    if effective_user_id is None and db_path is not None:
        try:
            effective_user_id = get_or_create_user(user_profile, db_path=db_path)
            current_state["user_id"] = effective_user_id
        except Exception:
            effective_user_id = None

    # Initialize progress and validations
    progress_list: List[ProgressRecord] = [
        p if isinstance(p, ProgressRecord) else ProgressRecord(**p)
        for p in (current_state.get("progress") or [])
    ]
    current_state["progress"] = progress_list

    skill_validations: List[SkillValidation] = [
        v if isinstance(v, SkillValidation) else SkillValidation(**v)
        for v in (current_state.get("skill_validations") or [])
    ]
    if not skill_validations:
        skill_validations = initialize_skill_validations(
            user_profile=user_profile,
            role_requirements=role_requirements,
            progress_records=progress_list,
        )
    current_state["skill_validations"] = skill_validations

    # Compute baseline readiness
    initial_readiness = calculate_readiness(
        target_role=user_profile.target_role,
        role_requirements=role_requirements,
        progress_records=progress_list,
        skill_validations=skill_validations,
    )
    current_state["readiness_result"] = initial_readiness

    # Loop Tracking Structures
    initial_iteration = int(current_state.get("loop_iteration") or 0)
    iterations_completed = 0
    actions_executed: List[str] = list(current_state.get("actions_executed") or [])
    visited_actions: List[Dict[str, Any]] = list(current_state.get("visited_actions") or [])
    stop_reason: Optional[str] = None

    # =========================================================================
    # 2. Main Closed-Loop Execution
    # =========================================================================
    while iterations_completed < effective_max_iterations:
        iter_num = initial_iteration + iterations_completed + 1

        # A. OBSERVE: Current State & Readiness
        current_readiness: ReadinessResult = current_state.get("readiness_result") or calculate_readiness(
            target_role=user_profile.target_role,
            role_requirements=role_requirements,
            progress_records=current_state.get("progress") or [],
            skill_validations=current_state.get("skill_validations") or [],
        )
        current_state["readiness_result"] = current_readiness
        readiness_before = current_readiness.readiness_percentage
        scores_map_before = _extract_scores_map(
            current_state.get("progress") or [],
            current_state.get("skill_validations") or []
        )
        validated_count_before = len(current_readiness.validated_skills)

        # Check early exit on readiness target reaching 100% or threshold
        if readiness_before >= float(readiness_target) and len(current_readiness.validated_skills) == len(core_skills):
            stop_reason = "target_readiness_reached"
            break

        # B. DECIDE: Agent Router (Pure Deterministic Routing)
        action: AgentAction = select_agent_action(current_state)
        current_state["selected_action"] = action
        action_type = action.action_type.lower()
        action_summary = f"{action.action_type.upper()}: {action.topic} ({action.difficulty})"

        # Handle 'complete' action (All Core Skills Validated)
        if action_type == "complete":
            actions_executed.append(action_summary)
            current_state = execute_agent_action(action, current_state)
            iterations_completed += 1
            stop_reason = "all_core_skills_completed"

            # Persist completion run step
            if effective_user_id and db_path:
                try:
                    save_autonomous_run(
                        user_id=effective_user_id,
                        run_id=effective_run_id,
                        iteration=iter_num,
                        action_type=action_type,
                        topic=action.topic,
                        difficulty=action.difficulty,
                        readiness_before=readiness_before,
                        readiness_after=current_state["readiness_result"].readiness_percentage,
                        progress_made=True,
                        stop_reason=stop_reason,
                        db_path=db_path,
                    )
                    save_agent_action(effective_user_id, action, db_path=db_path)
                except Exception:
                    pass
            break

        # C. SAFEGUARD: Repetition & Stagnation Detection
        # Action key includes action type, canonical topic, and difficulty
        topic_key = canonicalize_skill(action.topic).lower()
        action_key = f"{action_type}:{topic_key}:{action.difficulty.lower()}"

        # Find prior visits of this exact action
        prior_visits = []
        for v in visited_actions:
            if isinstance(v, dict) and v.get("key") == action_key:
                prior_visits.append(v)
            elif isinstance(v, (tuple, list)) and len(v) >= 3:
                v_act, v_top, v_diff = v[0], v[1], v[2]
                v_key = f"{str(v_act).lower()}:{canonicalize_skill(str(v_top)).lower()}:{str(v_diff).lower()}"
                if v_key == action_key:
                    prior_visits.append({
                        "key": action_key,
                        "readiness": 0.0,
                        "score": 0.0,
                        "validated_count": 0,
                    })
        if prior_visits:
            # Check if measurable improvement has occurred since the last visit
            last_visit = prior_visits[-1]
            last_readiness = last_visit.get("readiness", 0.0)
            last_score = last_visit.get("score", 0.0)
            last_val_count = last_visit.get("validated_count", 0)

            current_topic_score = scores_map_before.get(topic_key, 0.0)

            has_progress_since_last = (
                (readiness_before > last_readiness)
                or (validated_count_before > last_val_count)
                or (current_topic_score > last_score)
            )

            if not has_progress_since_last:
                stop_reason = "repeated_action_without_progress"
                # Persist stagnation step
                if effective_user_id and db_path:
                    try:
                        save_autonomous_run(
                            user_id=effective_user_id,
                            run_id=effective_run_id,
                            iteration=iter_num,
                            action_type=action_type,
                            topic=action.topic,
                            difficulty=action.difficulty,
                            readiness_before=readiness_before,
                            readiness_after=readiness_before,
                            progress_made=False,
                            stop_reason=stop_reason,
                            db_path=db_path,
                        )
                    except Exception:
                        pass
                break

        # D. EXECUTE: Tool Executor Layer
        updated_state = execute_agent_action(action, current_state)
        actions_executed.append(action_summary)

        # E. HUMAN-IN-THE-LOOP ASSESSMENT BOUNDARY
        # When action requires taking a quiz / assessment:
        # - Do not fabricate answers
        # - Generate quiz if needed, then safely halt with 'awaiting_user_assessment'
        if action_type in ("practice", "revise", "learn"):
            num_q = updated_state.get("number_of_questions", 5)
            user_lvl = user_profile.experience
            practice_quiz = generate_quiz(
                topic=action.topic,
                difficulty=action.difficulty,
                number_of_questions=num_q,
                user_level=user_lvl,
                use_llm=True,
            )
            updated_state["quiz"] = practice_quiz
            updated_state["current_topic"] = action.topic
            updated_state["difficulty"] = action.difficulty
            stop_reason = "awaiting_user_assessment"

        elif action_type == "quiz":
            # Diagnostic quiz generated: wait for user submission
            stop_reason = "awaiting_user_assessment"

        # F. EVALUATE & ADAPT (If user answers were submitted prior to loop execution)
        if updated_state.get("quiz") and updated_state.get("user_answers") and not updated_state.get("assessment_result"):
            evals = evaluate_quiz(
                quiz=updated_state["quiz"],
                user_answers=updated_state["user_answers"],
                use_llm=True,
            )
            updated_state["assessment_result"] = evals
            eval_summary = calculate_quiz_summary(evals)
            score = eval_summary["average_score"]
            percentage = eval_summary["percentage"]

            # Adapt learning
            dec = adapt_learning(
                topic=updated_state["quiz"].topic,
                score=score,
                percentage=percentage,
                attempt_number=1,
                role_requirements=role_requirements,
                progress_history=updated_state.get("progress") or [],
            )
            updated_state["adaptive_decision"] = dec

            # Record progress
            new_record = record_progress(
                progress=updated_state.get("progress") or [],
                topic=updated_state["quiz"].topic,
                score=score,
                attempt_number=1,
            )
            updated_prog = update_progress_history(
                existing_progress=updated_state.get("progress") or [],
                new_record=new_record,
            )
            updated_state["progress"] = updated_prog
            updated_state["skill_validations"] = initialize_skill_validations(
                user_profile=user_profile,
                role_requirements=role_requirements,
                progress_records=updated_prog,
                existing_validations=updated_state.get("skill_validations"),
            )
            updated_state["progress_summary"] = calculate_progress_summary(updated_prog)

        # G. CALCULATE PROGRESS & READINESS AFTER STEP
        readiness_after_res = calculate_readiness(
            target_role=user_profile.target_role,
            role_requirements=role_requirements,
            progress_records=updated_state.get("progress") or [],
            skill_validations=updated_state.get("skill_validations") or [],
        )
        updated_state["readiness_result"] = readiness_after_res
        readiness_after = readiness_after_res.readiness_percentage
        validated_count_after = len(readiness_after_res.validated_skills)
        scores_map_after = _extract_scores_map(
            updated_state.get("progress") or [],
            updated_state.get("skill_validations") or []
        )
        topic_score_after = scores_map_after.get(topic_key, 0.0)

        # Improvement metric
        progress_made = (
            (readiness_after > readiness_before)
            or (validated_count_after > validated_count_before)
            or (topic_score_after > scores_map_before.get(topic_key, 0.0))
            or (action_type in ("learn", "advance", "resource_recommendation"))  # Curriculum forward step
        )

        # H. PERSISTENCE
        step_stop_reason = stop_reason or "ongoing"
        if effective_user_id and db_path:
            try:
                save_autonomous_run(
                    user_id=effective_user_id,
                    run_id=effective_run_id,
                    iteration=iter_num,
                    action_type=action_type,
                    topic=action.topic,
                    difficulty=action.difficulty,
                    readiness_before=readiness_before,
                    readiness_after=readiness_after,
                    progress_made=progress_made,
                    stop_reason=step_stop_reason,
                    db_path=db_path,
                )
                save_agent_action(effective_user_id, action, db_path=db_path)
                if updated_state.get("progress"):
                    save_progress(effective_user_id, updated_state["progress"], db_path=db_path)
                if updated_state.get("skill_validations"):
                    save_skill_validations(effective_user_id, updated_state["skill_validations"], db_path=db_path)
                if updated_state.get("readiness_result"):
                    save_readiness_result(effective_user_id, updated_state["readiness_result"], db_path=db_path)
                if updated_state.get("adaptive_decision"):
                    save_adaptive_decision(effective_user_id, updated_state["adaptive_decision"], db_path=db_path)
                if updated_state.get("resource_recommendation"):
                    save_resource_recommendation(effective_user_id, updated_state["resource_recommendation"], db_path=db_path)
            except Exception:
                pass

        # I. RECORD VISITED ACTION SNAPSHOT
        visited_actions.append({
            "key": action_key,
            "action_type": action_type,
            "topic": action.topic,
            "difficulty": action.difficulty,
            "readiness": readiness_after,
            "score": topic_score_after,
            "validated_count": validated_count_after,
            "iteration": iter_num,
        })

        iterations_completed += 1
        current_state = updated_state
        current_state["visited_actions"] = visited_actions
        current_state["actions_executed"] = actions_executed
        current_state["loop_iteration"] = initial_iteration + iterations_completed

        # If safe stop condition encountered during this step, break loop
        if stop_reason in ("awaiting_user_assessment", "all_core_skills_completed", "target_readiness_reached"):
            break

    # =========================================================================
    # 3. Finalize Loop Result
    # =========================================================================
    if not stop_reason:
        if iterations_completed >= effective_max_iterations:
            stop_reason = "max_iterations_reached"
        else:
            stop_reason = "no_further_actions"

    final_readiness: ReadinessResult = current_state.get("readiness_result") or calculate_readiness(
        target_role=user_profile.target_role,
        role_requirements=role_requirements,
        progress_records=current_state.get("progress") or [],
        skill_validations=current_state.get("skill_validations") or [],
    )
    current_state["readiness_result"] = final_readiness

    # Compute completed skills
    skills_completed = [
        v.skill for v in (current_state.get("skill_validations") or [])
        if v.validated and (v.score is not None and v.score >= 7.0)
    ]

    # Determine recommended next step
    next_action_str: Optional[str] = None
    if stop_reason == "awaiting_user_assessment":
        topic_name = current_state.get("current_topic") or "Active Skill"
        next_action_str = f"Complete diagnostic assessment for '{topic_name}'"
    elif stop_reason in ("all_core_skills_completed", "target_readiness_reached"):
        next_action_str = f"Complete {user_profile.target_role} Capstone Integration Project and interview preparation."
    elif stop_reason == "repeated_action_without_progress":
        topic_name = current_state.get("current_topic") or "Active Skill"
        next_action_str = f"Review foundational tutorial materials and seek expert guidance on '{topic_name}'."
    elif current_state.get("selected_action"):
        act_obj = current_state["selected_action"]
        act_reason = act_obj.reason if isinstance(act_obj, AgentAction) else act_obj.get("reason", "")
        next_action_str = act_reason or "Continue scheduled curriculum roadmap."

    normalized_actions_executed: List[str] = []
    for a in actions_executed:
        if isinstance(a, dict):
            act_t = a.get("action_type", "ACTION").upper()
            top = a.get("topic", "")
            diff = a.get("difficulty", "")
            diff_str = f" ({diff})" if diff else ""
            normalized_actions_executed.append(f"{act_t}: {top}{diff_str}".strip())
        else:
            normalized_actions_executed.append(str(a))

    result = AutonomousLoopResult(
        iterations_completed=initial_iteration + iterations_completed,
        actions_executed=normalized_actions_executed,
        stop_reason=stop_reason,
        readiness_percentage=final_readiness.readiness_percentage,
        skills_completed=skills_completed,
        next_recommended_action=next_action_str,
        autonomous_mode=True,
    )

    current_state["autonomous_result"] = result
    current_state["loop_stop_reason"] = stop_reason
    return current_state
