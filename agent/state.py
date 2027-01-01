"""State definitions for LangGraph agent workflow."""
from typing import TypedDict, Optional, Dict, Any, List, Union, Sequence, Annotated
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages

from models.schemas import (
    UserProfile,
    SkillGap,
    LearningPlan,
    Quiz,
    AnswerEvaluation,
    ProgressRecord,
    ProfileInsight,
    AdaptiveLearningDecision,
    ProgressSummary,
    SkillValidation,
    ReadinessResult,
    LearningResource,
    RecommendedResource,
    ResourceRecommendation,
    AgentAction,
    NextBestAction,
    AutonomousLoopResult,
    ProjectEvidence,
    ProjectReview,
)


class AgentState(TypedDict, total=False):
    """
    Typed shared state dictionary passed across LangGraph agent workflow nodes.

    Workflow Progression:
    User Profile
    → Role Requirements
    → Skill Gap Analysis
    → Profile Insight (LLM)
    → Learning Plan
    → Agent Router / Next Best Action
    → Tool Executor (Learning Resource Recommendation / Quiz)
    → Answer Evaluation
    → Adaptive Learning
    → Progress Tracking
    → Readiness Foundation
    → Autonomous Closed-Loop Orchestration
    """
    # 1. User Profile
    user_profile: Optional[UserProfile]

    # 2. Curated Role Requirements
    role_requirements: Optional[Dict[str, Any]]

    # 3. Known Skills of the user
    known_skills: Optional[List[str]]

    # 4. Identified Skill Gaps
    skill_gaps: Optional[List[SkillGap]]

    # 5. LLM Profile Insight / Qualitative Explanation
    profile_insight: Optional[Union[ProfileInsight, str]]

    # 6. Personalized Learning Plan Roadmap
    learning_plan: Optional[LearningPlan]

    # 7. Current Topic / Focus Skill & Quiz Parameters
    current_topic: Optional[str]
    difficulty: Optional[str]
    number_of_questions: Optional[int]

    # 8. Learning Resource Recommendations
    recommended_resources: Optional[List[RecommendedResource]]
    resource_recommendation: Optional[ResourceRecommendation]

    # 9. Diagnostic Assessment Quiz
    quiz: Optional[Quiz]

    # 10. User Submitted Answers
    user_answers: Optional[Dict[str, str]]

    # 11. Assessment & Evaluation Result
    assessment_result: Optional[Union[AnswerEvaluation, List[AnswerEvaluation]]]

    # 12. Progress Tracking Records
    progress: Optional[List[ProgressRecord]]

    # 13. Aggregated Progress Summary Metrics
    progress_summary: Optional[ProgressSummary]

    # 14. Claimed vs Validated Skill Records
    skill_validations: Optional[List[SkillValidation]]

    # 15. Deterministic Role Readiness Result
    readiness_result: Optional[ReadinessResult]

    # 16. Adaptive Learning Policy Decision
    adaptive_decision: Optional[AdaptiveLearningDecision]

    # 17. Agentic Router & Tool Execution Fields
    selected_action: Optional[Union[AgentAction, Dict[str, Any]]]
    selected_tool: Optional[str]
    routing_reason: Optional[str]
    routing_priority: Optional[str]

    # 18. Communication & Agent Messages (supports LangGraph add_messages reducer)
    messages: Annotated[List[Union[BaseMessage, str, Dict[str, Any]]], add_messages]

    # 19. Autonomous Closed-Loop Execution Tracking
    autonomous_mode: Optional[bool]
    loop_iteration: Optional[int]
    actions_executed: Optional[List[str]]
    loop_stop_reason: Optional[str]
    visited_actions: Optional[List[Dict[str, Any]]]
    autonomous_result: Optional[AutonomousLoopResult]

    # 20. GitHub Practical Project Review MCP Integration
    repository_url: Optional[str]
    project_evidence: Optional[ProjectEvidence]
    project_review: Optional[ProjectReview]

    # 21. Closed-Loop Autonomous Learning Engine Fields
    current_skill: Optional[str]
    current_module: Optional[int]
    retry_counts: Optional[Dict[str, int]]
    human_checkpoint: Optional[str]
    mock_interview_session: Optional[Any]
    mock_interview_feedback: Optional[Any]
    decision_history: Optional[List[Dict[str, Any]]]
    db_checkpoint_id: Optional[int]




