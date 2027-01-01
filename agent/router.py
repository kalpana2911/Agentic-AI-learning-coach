"""Deterministic Agent Router for Intelligent Tool Selection and Next Action Routing."""
from typing import Dict, Any, List, Optional, Tuple, Union

from agent.state import AgentState
from models.schemas import (
    UserProfile,
    SkillGap,
    ProgressRecord,
    SkillValidation,
    AnswerEvaluation,
    AdaptiveLearningDecision,
    AgentAction,
    AgentDecisionTrace,
    NextBestAction,
)
from tools.skill_tools import get_role_requirements
from tools.learning_tools import canonicalize_skill


def select_agent_action(state: AgentState) -> AgentAction:
    """
    Observes current learner state (profile, progress, validated skills, dependencies,
    latest assessment score) and deterministically selects the Next Best Action and tool.

    Deterministic Rules in Priority Order:
    1. Rule 7 — All Core Skills Validated (Score >= 7.0): Action = 'complete'
    2. Rule 2–5 — Current Topic Assessment Evaluation:
       - Score < 4.0: Action = 'revise', Difficulty = 'Easy', Priority = 'High'
       - Score 4.0–6.9: Action = 'practice', Difficulty = 'Medium', Priority = 'High'
       - Score 7.0–8.9: Action = 'advance', Difficulty = 'Medium', Priority = 'High'
       - Score 9.0–10.0: Action = 'advance', Difficulty = 'Hard', Priority = 'High'
    3. Rule 1 — Prerequisite Protection: Action = 'revise', Target = weak prerequisite, Priority = 'Critical'
    4. Rule 6 — No Current Assessment: Action = 'learn', Priority = 'High'

    Args:
        state: Current AgentState dictionary.

    Returns:
        AgentAction: Structured action containing action_type, topic, difficulty,
                    priority, reason, selected_tool, and decision_trace.
    """
    observed_state: List[str] = []
    rules_considered: List[str] = []

    # 1. Extract Profile & Target Role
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

    target_role = user_profile.target_role
    learner_exp = user_profile.experience
    claimed_skills_lower = {canonicalize_skill(s).lower() for s in user_profile.current_skills}

    # 2. Extract Role Requirements & Dependency Map
    role_requirements = state.get("role_requirements")
    if not role_requirements:
        role_requirements = get_role_requirements(target_role)

    core_skills: List[str] = role_requirements.get("core_skills", [])
    learning_order: List[str] = role_requirements.get("learning_order", core_skills)
    dependency_map: Dict[str, List[str]] = role_requirements.get("skill_dependencies", {})
    skill_gaps = state.get("skill_gaps") or []

    # 3. Extract Progress History & Validations Map
    progress_list: List[ProgressRecord] = [
        p if isinstance(p, ProgressRecord) else ProgressRecord(**p)
        for p in (state.get("progress") or [])
    ]
    validations_list: List[SkillValidation] = [
        v if isinstance(v, SkillValidation) else SkillValidation(**v)
        for v in (state.get("skill_validations") or [])
    ]

    # Map canonical lower-cased skill to latest score & attempt count
    scores_map: Dict[str, float] = {}
    attempts_map: Dict[str, int] = {}

    for p in progress_list:
        k = canonicalize_skill(p.skill).lower()
        scores_map[k] = p.score
        attempts_map[k] = p.attempt_number

    for v in validations_list:
        k = canonicalize_skill(v.skill).lower()
        if v.score is not None and k not in scores_map:
            scores_map[k] = v.score
        if v.last_attempt is not None and k not in attempts_map:
            attempts_map[k] = v.last_attempt

    # 4. Extract Current Topic & Latest Assessment
    current_topic = state.get("current_topic")
    assessment_result = state.get("assessment_result")

    current_score: Optional[float] = None
    if isinstance(assessment_result, list) and assessment_result:
        evals = [e if isinstance(e, AnswerEvaluation) else AnswerEvaluation(**e) for e in assessment_result]
        current_score = sum(e.score for e in evals) / len(evals)
    elif isinstance(assessment_result, AnswerEvaluation):
        current_score = assessment_result.score
    elif current_topic:
        current_score = scores_map.get(canonicalize_skill(current_topic).lower())

    # Build Observable Facts
    observed_state.append(f"Learner: {user_profile.name} (Role: {target_role}, Level: {learner_exp})")
    if current_topic:
        observed_state.append(f"Current Topic: {current_topic}")
    if current_score is not None:
        observed_state.append(f"Latest Assessment Score: {current_score:.1f}/10")
    else:
        observed_state.append("No active assessment score for current topic.")

    validated_core = [s for s in core_skills if scores_map.get(canonicalize_skill(s).lower(), 0.0) >= 7.0]
    observed_state.append(f"Validated Core Skills: {len(validated_core)}/{len(core_skills)} ({', '.join(validated_core) if validated_core else 'None'})")

    # =========================================================================
    # RULE 7 — ALL CORE SKILLS VALIDATED
    # =========================================================================
    rules_considered.append("Rule 7: Check if all core role skills are validated (Score >= 7.0)")
    if core_skills and len(validated_core) == len(core_skills):
        selected_rule = "Rule 7 — All Core Skills Validated"
        action_desc = f"Complete core roadmap for '{target_role}' and initiate Capstone Assessment."
        trace = AgentDecisionTrace(
            observed_state=observed_state,
            rules_considered=rules_considered,
            selected_rule=selected_rule,
            final_action=action_desc,
        )
        return AgentAction(
            action_type="complete",
            topic=f"{target_role} Capstone",
            difficulty="Hard",
            priority="High",
            reason=f"All {len(core_skills)} core skills for '{target_role}' are validated with scores >= 7.0. Recommend comprehensive capstone project and interview preparation.",
            selected_tool="readiness_calculation",
            decision_trace=trace,
            recommended_order=len(learning_order) + 1,
        )

    # =========================================================================
    # PREREQUISITE HELPER FUNCTION
    # =========================================================================
    def _find_weak_prerequisite(skill: str) -> Optional[Tuple[str, float]]:
        """Returns (weak_prereq_name, score) if any prerequisite is unvalidated (< 7.0)."""
        prereqs = dependency_map.get(skill, [])
        for pr in prereqs:
            pr_key = canonicalize_skill(pr).lower()
            if pr_key in scores_map:
                pr_score = scores_map[pr_key]
                if pr_score < 7.0:
                    return (pr, pr_score)
            else:
                # If not assessed, check if it was missing in skill gaps or unclaimed
                is_claimed = pr_key in claimed_skills_lower
                if not is_claimed:
                    return (pr, 0.0)
                # If claimed but has missing gap flag
                if skill_gaps:
                    for g in skill_gaps:
                        if canonicalize_skill(g.skill).lower() == pr_key and g.gap == "missing":
                            return (pr, 0.0)
        return None

    # =========================================================================
    # RULES 2 TO 5 — CURRENT TOPIC ASSESSMENT EVALUATION
    # =========================================================================
    if current_topic and current_score is not None:
        topic_attempts = attempts_map.get(canonicalize_skill(current_topic).lower(), 1)

        # Loop and attempt limit protection (Requirement 16)
        if topic_attempts >= 2 and current_score < 7.0:
            rules_considered.append("Rule 16: Max assessment attempts threshold check (Attempts >= 2)")
            selected_rule = "Rule 16 — Extended Practice & Intervention"
            action_desc = f"Schedule extended hands-on practice for '{current_topic}' after {topic_attempts} assessment attempts."
            trace = AgentDecisionTrace(
                observed_state=observed_state,
                rules_considered=rules_considered,
                selected_rule=selected_rule,
                final_action=action_desc,
            )
            return AgentAction(
                action_type="practice",
                topic=current_topic,
                difficulty="Medium",
                priority="High",
                reason=f"Maximum standard assessment attempts ({topic_attempts}) reached for '{current_topic}' with score {current_score:.1f}/10. Scheduling extended hands-on practice and targeted tutorial review.",
                selected_tool="resource_recommendation",
                decision_trace=trace,
                recommended_order=1,
            )

        # RULE 2: Score < 4.0
        rules_considered.append("Rule 2: Current topic score < 4.0 check")
        if current_score < 4.0:
            selected_rule = "Rule 2 — Low Score Foundational Revision"
            action_desc = f"Recommend Easy revision resources and diagnostic re-assessment for '{current_topic}'."
            trace = AgentDecisionTrace(
                observed_state=observed_state,
                rules_considered=rules_considered,
                selected_rule=selected_rule,
                final_action=action_desc,
            )
            return AgentAction(
                action_type="revise",
                topic=current_topic,
                difficulty="Easy",
                priority="High",
                reason=f"Score on '{current_topic}' is {current_score:.1f}/10 (< 4.0). Requires foundational revision with easy resources and core concept reinforcement.",
                selected_tool="resource_recommendation",
                decision_trace=trace,
                recommended_order=1,
            )

        # RULE 3: Score 4.0 to 6.9 (4–6)
        rules_considered.append("Rule 3: Current topic score 4.0–6.9 check")
        if current_score < 7.0:
            selected_rule = "Rule 3 — Developing Skill Targeted Practice"
            action_desc = f"Recommend Medium practice resources and diagnostic re-assessment for '{current_topic}'."
            trace = AgentDecisionTrace(
                observed_state=observed_state,
                rules_considered=rules_considered,
                selected_rule=selected_rule,
                final_action=action_desc,
            )
            return AgentAction(
                action_type="practice",
                topic=current_topic,
                difficulty="Medium",
                priority="High",
                reason=f"Score on '{current_topic}' is {current_score:.1f}/10 (4.0–6.9). Demonstrates developing competency; requires targeted exercises and practice before advancement.",
                selected_tool="resource_recommendation",
                decision_trace=trace,
                recommended_order=1,
            )

        # RULE 4 & 5: Score >= 7.0 (Validated -> Advance to next skill)
        rules_considered.append("Rule 4 & 5: Current topic validated (Score >= 7.0) -> Sequential advance check")
        
        # Find next unvalidated skill in learning order following current_topic
        curr_idx = -1
        for idx, item in enumerate(learning_order):
            if item.lower() == current_topic.lower():
                curr_idx = idx
                break

        next_skill = None
        if curr_idx >= 0:
            for s in learning_order[curr_idx + 1:]:
                s_key = canonicalize_skill(s).lower()
                if scores_map.get(s_key, 0.0) < 7.0:
                    next_skill = s
                    break

        if next_skill is None:
            # Check any remaining unvalidated skill in entire learning order
            for s in learning_order:
                s_key = canonicalize_skill(s).lower()
                if scores_map.get(s_key, 0.0) < 7.0:
                    next_skill = s
                    break

        if next_skill is None:
            # All skills in learning order validated
            selected_rule = "Rule 7 — All Role Skills Validated"
            action_desc = f"All curriculum topics validated. Trigger '{target_role}' Capstone."
            trace = AgentDecisionTrace(
                observed_state=observed_state,
                rules_considered=rules_considered,
                selected_rule=selected_rule,
                final_action=action_desc,
            )
            return AgentAction(
                action_type="complete",
                topic=f"{target_role} Capstone",
                difficulty="Hard",
                priority="High",
                reason=f"All curriculum skills for '{target_role}' have been validated (score >= 7.0). Candidate is prepared for capstone integration project.",
                selected_tool="readiness_calculation",
                decision_trace=trace,
                recommended_order=len(learning_order) + 1,
            )

        # Check prerequisites for next_skill
        next_weak_prereq_info = _find_weak_prerequisite(next_skill)
        if next_weak_prereq_info is not None:
            weak_prereq, weak_score = next_weak_prereq_info
            selected_rule = "Rule 1 — Prerequisite Protection on Next Topic"
            action_desc = f"Route to prerequisite '{weak_prereq}' before advancing to '{next_skill}'."
            trace = AgentDecisionTrace(
                observed_state=observed_state,
                rules_considered=rules_considered,
                selected_rule=selected_rule,
                final_action=action_desc,
            )
            return AgentAction(
                action_type="revise",
                topic=weak_prereq,
                difficulty="Easy",
                priority="Critical",
                reason=f"Current skill '{current_topic}' is validated, but subsequent skill '{next_skill}' requires prerequisite '{weak_prereq}' (score {weak_score:.1f}/10 < 7.0).",
                selected_tool="resource_recommendation",
                decision_trace=trace,
                recommended_order=1,
            )

        # High score vs Mastery score
        if current_score >= 9.0:
            selected_rule = "Rule 5 — Mastery Advancement"
            action_desc = f"Advance from mastered '{current_topic}' ({current_score:.1f}/10) to '{next_skill}' with Hard/Advanced resources."
            trace = AgentDecisionTrace(
                observed_state=observed_state,
                rules_considered=rules_considered,
                selected_rule=selected_rule,
                final_action=action_desc,
            )
            return AgentAction(
                action_type="advance",
                topic=next_skill,
                difficulty="Hard",
                priority="High",
                reason=f"Mastery demonstrated on '{current_topic}' ({current_score:.1f}/10 >= 9.0). Advance to '{next_skill}' with advanced learning materials and challenging assessment.",
                selected_tool="resource_recommendation",
                decision_trace=trace,
                recommended_order=learning_order.index(next_skill) + 1 if next_skill in learning_order else 1,
            )
        else:
            selected_rule = "Rule 4 — Standard Advancement"
            action_desc = f"Advance from validated '{current_topic}' ({current_score:.1f}/10) to '{next_skill}' with Medium learning resources."
            trace = AgentDecisionTrace(
                observed_state=observed_state,
                rules_considered=rules_considered,
                selected_rule=selected_rule,
                final_action=action_desc,
            )
            return AgentAction(
                action_type="advance",
                topic=next_skill,
                difficulty="Medium",
                priority="High",
                reason=f"'{current_topic}' is validated (score {current_score:.1f}/10 >= 7.0). Prerequisites satisfied for next skill '{next_skill}'.",
                selected_tool="resource_recommendation",
                decision_trace=trace,
                recommended_order=learning_order.index(next_skill) + 1 if next_skill in learning_order else 1,
            )

    # =========================================================================
    # RULE 1 — WEAK PREREQUISITE PROTECTION (When current_topic has not been assessed yet)
    # =========================================================================
    rules_considered.append("Rule 1: Check prerequisite satisfaction for active focus skill")
    if current_topic:
        weak_prereq_info = _find_weak_prerequisite(current_topic)
        if weak_prereq_info is not None:
            weak_prereq, weak_score = weak_prereq_info
            observed_state.append(f"Prerequisite '{weak_prereq}' for '{current_topic}' has score {weak_score:.1f}/10 (< 7.0).")
            selected_rule = "Rule 1 — Prerequisite Protection"
            action_desc = f"Block progression on '{current_topic}' and route to foundational revision of '{weak_prereq}'."
            trace = AgentDecisionTrace(
                observed_state=observed_state,
                rules_considered=rules_considered,
                selected_rule=selected_rule,
                final_action=action_desc,
            )
            return AgentAction(
                action_type="revise",
                topic=weak_prereq,
                difficulty="Easy",
                priority="Critical",
                reason=f"Prerequisite '{weak_prereq}' is not validated (score {weak_score:.1f}/10 < 7.0). Must master foundational prerequisites before learning '{current_topic}'.",
                selected_tool="resource_recommendation",
                decision_trace=trace,
                recommended_order=1,
            )

    # =========================================================================
    # RULE 6 — NO CURRENT ASSESSMENT (Initial Study / Unassessed State)
    # =========================================================================
    rules_considered.append("Rule 6: Initial unassessed skill discovery in learning order")

    # If current_topic is specified and its prerequisites are satisfied, prioritize current_topic
    candidate_skill = None
    if current_topic:
        weak_prereq_info = _find_weak_prerequisite(current_topic)
        if weak_prereq_info is None:
            candidate_skill = current_topic

    # Otherwise find first unvalidated skill with satisfied prerequisites
    if not candidate_skill:
        for s in learning_order:
            s_key = canonicalize_skill(s).lower()
            if scores_map.get(s_key, 0.0) < 7.0:
                weak_prereq_info = _find_weak_prerequisite(s)
                if weak_prereq_info is None:
                    candidate_skill = s
                    break

    if not candidate_skill:
        # Fallback to first skill in learning order or current_topic
        candidate_skill = current_topic or (learning_order[0] if learning_order else "Python")

    diff = "Easy" if "fresher" in learner_exp.lower() or "beginner" in learner_exp.lower() else "Medium"
    selected_rule = "Rule 6 — Initial Skill Learning Step"
    action_desc = f"Begin initial study and resource recommendation for '{candidate_skill}'."
    trace = AgentDecisionTrace(
        observed_state=observed_state,
        rules_considered=rules_considered,
        selected_rule=selected_rule,
        final_action=action_desc,
    )
    return AgentAction(
        action_type="learn",
        topic=candidate_skill,
        difficulty=diff,
        priority="High",
        reason=f"Initial learning step for '{candidate_skill}'. Prerequisites are satisfied; recommend curated learning resources and prepare diagnostic assessment.",
        selected_tool="resource_recommendation",
        decision_trace=trace,
        recommended_order=learning_order.index(candidate_skill) + 1 if candidate_skill in learning_order else 1,
    )
