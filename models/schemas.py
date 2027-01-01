"""Pydantic data schemas for Agentic Learning Coach."""
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator


# ============================================================================
# 1. User Profile
# ============================================================================
class UserProfile(BaseModel):
    """Represents a learner's background profile and study constraints."""
    name: str = Field(..., description="User's full name (cannot be empty)")
    current_skills: List[str] = Field(..., description="List of skills the user already has (at least 1 required)")
    experience: str = Field(default="Fresher", description="Experience level (e.g., Fresher, Junior, Mid-Level, Senior)")
    target_role: str = Field(..., description="The target job role the user aims to achieve")
    study_hours_per_day: float = Field(default=2.0, gt=0, le=24.0, description="Daily available study time in hours (must be > 0)")
    target_duration_weeks: int = Field(default=8, gt=0, le=104, description="Target timeline in weeks (must be > 0)")

    @field_validator("name")
    @classmethod
    def validate_name_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Name cannot be empty")
        return v.strip()

    @field_validator("current_skills")
    @classmethod
    def validate_current_skills_not_empty(cls, v: List[str]) -> List[str]:
        cleaned = [s.strip() for s in v if s and s.strip()]
        if not cleaned:
            raise ValueError("current_skills must contain at least one valid skill")
        return cleaned

    @field_validator("target_role")
    @classmethod
    def validate_target_role_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("target_role cannot be empty")
        return v.strip()


# ============================================================================
# 2. Skill Gap
# ============================================================================
class SkillGap(BaseModel):
    """Represents an identified gap for a specific skill."""
    skill: str = Field(..., min_length=1, description="Name of the skill")
    category: str = Field(default="Core", description="Category (e.g., Core, Additional, Tool, Database)")
    importance: str = Field(default="High", description="Importance level (e.g., High, Medium, Low, Must-Have, Good-to-Have)")
    current_level: str = Field(default="None", description="Current level (e.g., None, Beginner, Intermediate, Advanced)")
    required_level: Optional[str] = Field(default="Intermediate", description="Expected benchmark mastery level")
    gap: str = Field(default="Missing", description="Gap status (e.g., Missing, Partial, None, High, Medium, Low)")
    gap_severity: Optional[str] = Field(default=None, description="Optional gap severity alias")
    reason: str = Field(default="", description="Reason or justification for the gap analysis")
    dependencies: List[str] = Field(default_factory=list, description="Prerequisite skills needed before learning this skill")

    @field_validator("skill")
    @classmethod
    def validate_skill_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("skill cannot be empty")
        return v.strip()


# ============================================================================
# 3. Learning Week
# ============================================================================
class LearningWeek(BaseModel):
    """Represents a single week module in the personalized learning roadmap."""
    week: int = Field(..., gt=0, description="Week index (must be > 0)")
    topics: List[str] = Field(default_factory=list, description="List of topics covered in this week")
    objectives: List[str] = Field(default_factory=list, description="List of learning objectives for the week")
    estimated_hours: float = Field(..., gt=0, description="Estimated study hours for this week (must be > 0)")
    practice_tasks: List[str] = Field(default_factory=list, description="Hands-on practice exercises or projects")


# ============================================================================
# 4. Learning Plan
# ============================================================================
class LearningPlan(BaseModel):
    """Complete personalized learning roadmap for the target role."""
    target_role: str = Field(..., min_length=1, description="Target job role")
    duration_weeks: int = Field(..., gt=0, description="Total duration in weeks (must be > 0)")
    total_hours: float = Field(..., gt=0, description="Total study hours across all weeks (must be > 0)")
    weeks: List[LearningWeek] = Field(..., min_length=1, description="Weekly learning modules (must not be empty)")

    @field_validator("target_role")
    @classmethod
    def validate_target_role_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("target_role cannot be empty")
        return v.strip()


# ============================================================================
# 5. Quiz Question
# ============================================================================
class QuizQuestion(BaseModel):
    """Individual multiple-choice assessment question."""
    question: str = Field(..., min_length=1, description="Question prompt text")
    options: List[str] = Field(..., min_length=2, description="List of multiple-choice answer options (at least 2)")
    correct_answer: str = Field(..., min_length=1, description="The correct answer text or option label")
    explanation: str = Field(default="", description="Explanation of why the correct answer is right")
    difficulty: str = Field(default="medium", description="Difficulty level (e.g., easy, medium, hard)")
    topic: str = Field(..., min_length=1, description="Topic or skill tested by this question")

    @field_validator("question", "correct_answer", "topic")
    @classmethod
    def validate_string_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("String field cannot be empty")
        return v.strip()


# ============================================================================
# 6. Quiz
# ============================================================================
class Quiz(BaseModel):
    """Assessment quiz bundle containing a list of questions."""
    topic: str = Field(..., min_length=1, description="Topic or skill evaluated in this quiz")
    difficulty: str = Field(default="medium", description="Difficulty rating of the quiz")
    questions: List[QuizQuestion] = Field(..., min_length=1, description="List of quiz questions (must not be empty)")

    @field_validator("topic")
    @classmethod
    def validate_topic_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("topic cannot be empty")
        return v.strip()


# ============================================================================
# 7. Answer Evaluation
# ============================================================================
class AnswerEvaluation(BaseModel):
    """Diagnostic evaluation and scoring of a user's answer."""
    question: str = Field(..., min_length=1, description="The question that was answered")
    user_answer: str = Field(..., description="The user's submitted answer")
    score: float = Field(..., ge=0.0, le=10.0, description="Score achieved between 0.0 and 10.0")
    feedback: str = Field(default="", description="Constructive feedback for the user")
    correct: bool = Field(..., description="Whether the answer is evaluated as correct")
    missing_concepts: List[str] = Field(default_factory=list, description="Concepts or nuances missed by the user")
    recommended_action: str = Field(default="", description="Recommended learning or review action")


# ============================================================================
# 8. Progress Record
# ============================================================================
class ProgressRecord(BaseModel):
    """Tracks learner progress and assessment performance on an individual skill."""
    skill: str = Field(..., min_length=1, description="Skill name being tracked")
    score: float = Field(..., ge=0.0, le=10.0, description="Score achieved on the skill (0.0 to 10.0)")
    status: str = Field(default="in_progress", description="Status ('not_started', 'in_progress', 'passed', 'needs_revision')")
    attempt_number: int = Field(default=1, ge=1, description="Attempt number for this skill assessment (must be >= 1)")
    completed: bool = Field(default=False, description="Whether the skill has been completed/mastered")

    @property
    def attempts(self) -> int:
        return self.attempt_number

    @field_validator("skill")
    @classmethod
    def validate_skill_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("skill cannot be empty")
        return v.strip()

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        allowed = {"not_started", "in_progress", "passed", "needs_revision", "needs_review"}
        cleaned = v.strip().lower() if v else "in_progress"
        if cleaned not in allowed:
            raise ValueError(f"Invalid status '{v}'. Allowed status: {sorted(allowed)}")
        return cleaned


# ============================================================================
# 9. Profile Insight
# ============================================================================
class ProfileInsight(BaseModel):
    """LLM-generated qualitative explanation and recommendations for a learner's profile."""
    summary: str = Field(..., description="High-level narrative summary of user's current readiness")
    strengths: List[str] = Field(default_factory=list, description="Key relevant strengths and claimed competencies")
    priority_gaps: List[str] = Field(default_factory=list, description="Top critical skill gaps to bridge first")
    recommendation: str = Field(..., description="Actionable advice on study sequencing and initial focus")


# ============================================================================
# 10. Adaptive Learning Decision
# ============================================================================
class AdaptiveLearningDecision(BaseModel):
    """Represents an agentic adaptive decision determining learner's next study action."""
    topic: str = Field(..., min_length=1, description="Topic or skill evaluated")
    score: float = Field(..., ge=0.0, le=10.0, description="Score achieved on the topic (0.0 to 10.0)")
    percentage: float = Field(..., ge=0.0, le=100.0, description="Percentage score (0.0 to 100.0)")
    attempt_number: int = Field(..., ge=1, description="Assessment attempt number (>= 1)")
    action: str = Field(..., description="Action category: 'revision', 'practice', 'progress', 'advanced'")
    reason: str = Field(default="", description="Educational rationale for the decision")
    recommended_topics: List[str] = Field(default_factory=list, description="Recommended next or review topics")
    exercises_to_add: int = Field(default=0, ge=0, description="Number of additional practice exercises to schedule")
    should_advance: bool = Field(..., description="Whether learner is ready to advance to dependent or next topics")
    difficulty: str = Field(..., description="Recommended difficulty for subsequent study/assessments: 'Easy', 'Medium', 'Hard'")
    reassessment_allowed: bool = Field(default=True, description="Whether another reassessment attempt is permitted (max 2)")

    @field_validator("action")
    @classmethod
    def validate_action(cls, v: str) -> str:
        allowed = {"revision", "practice", "progress", "advanced"}
        if not v or v.strip().lower() not in allowed:
            raise ValueError(f"Invalid action '{v}'. Allowed actions: {sorted(allowed)}")
        return v.strip().lower()

    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls, v: str) -> str:
        allowed = {"Easy", "Medium", "Hard"}
        cleaned = v.strip().capitalize() if v else ""
        if cleaned not in allowed:
            raise ValueError(f"Invalid difficulty '{v}'. Allowed difficulties: {sorted(allowed)}")
        return cleaned

    @field_validator("topic")
    @classmethod
    def validate_topic_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("topic cannot be empty")
        return v.strip()


# ============================================================================
# 11. Progress Summary
# ============================================================================
class ProgressSummary(BaseModel):
    """High-level deterministic aggregated summary across all tracked skills."""
    total_skills: int = Field(..., ge=0, description="Total number of tracked skills")
    completed_skills: int = Field(..., ge=0, description="Number of mastered / passed skills")
    in_progress_skills: int = Field(..., ge=0, description="Number of skills currently in progress")
    needs_revision_skills: int = Field(..., ge=0, description="Number of skills requiring revision")
    completion_percentage: float = Field(..., ge=0.0, le=100.0, description="Overall completion percentage (0.0 to 100.0)")
    average_score: float = Field(..., ge=0.0, le=10.0, description="Average score across latest attempts (0.0 to 10.0)")
    strongest_skills: List[str] = Field(default_factory=list, description="Top performing mastered skills")
    weakest_skills: List[str] = Field(default_factory=list, description="Skills with lowest assessment scores")


# ============================================================================
# 12. Skill Validation
# ============================================================================
class SkillValidation(BaseModel):
    """Explicitly distinguishes claimed profile skills from assessment-validated, project-validated, and interview-validated skills."""
    skill: str = Field(..., min_length=1, description="Skill name")
    claimed: bool = Field(default=True, description="Whether the skill was claimed in the user profile")
    self_reported_level: Optional[str] = Field(default=None, description="Self-reported proficiency: Beginner, Intermediate, Advanced")
    validated: bool = Field(default=False, description="Whether the skill has been verified through assessment")
    score: Optional[float] = Field(default=None, ge=0.0, le=10.0, description="Latest verified assessment score")
    last_attempt: Optional[int] = Field(default=None, ge=1, description="Latest assessment attempt number")
    project_validated: bool = Field(default=False, description="Whether the skill has been verified through GitHub practical project review")
    project_score: Optional[float] = Field(default=None, ge=0.0, le=10.0, description="Latest verified practical project score")
    interview_validated: bool = Field(default=False, description="Whether the skill has been verified through AI mock interview")
    interview_score: Optional[float] = Field(default=None, ge=0.0, le=10.0, description="Latest verified mock interview score (out of 10)")
    confidence: str = Field(default="Medium", description="Evaluation confidence level: Low, Medium, High")

    @field_validator("skill")
    @classmethod
    def validate_skill_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("skill cannot be empty")
        return v.strip()

    @property
    def confidence_level(self) -> str:
        return self.confidence

    @property
    def validation_status(self) -> str:
        if self.validated and self.project_validated and self.interview_validated:
            return "Fully Validated"
        elif self.validated and self.project_validated:
            return "Fully Validated"
        elif self.project_validated:
            return "Project Validated"
        elif self.interview_validated:
            return "Interview Validated"
        elif self.validated:
            return "Quiz Validated"
        elif self.claimed:
            return "Self-Reported"
        return "Unvalidated"


# ============================================================================
# 13. Readiness Result
# ============================================================================
class ReadinessResult(BaseModel):
    """Deterministic role readiness evaluation based strictly on validated performance."""
    target_role: str = Field(..., min_length=1, description="Target job role")
    readiness_percentage: float = Field(..., ge=0.0, le=100.0, description="Calculated role readiness percentage (0.0 to 100.0)")
    validated_skills: List[str] = Field(default_factory=list, description="Core skills validated with score >= 7.0")
    missing_skills: List[str] = Field(default_factory=list, description="Core skills that are unvalidated or missing")
    weak_skills: List[str] = Field(default_factory=list, description="Core skills with developing/weak assessment scores (< 7.0)")
    recommendation: str = Field(default="", description="Deterministic readiness category advice")
    explanation: str = Field(default="", description="Explainable deterministic breakdown of how readiness was calculated")
    evidence_breakdown: Dict[str, Any] = Field(default_factory=dict, description="Detailed evidence contribution metrics")

    @field_validator("target_role")
    @classmethod
    def validate_role_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("target_role cannot be empty")
        return v.strip()


# ============================================================================
# 14. Learning Resource
# ============================================================================
class LearningResource(BaseModel):
    """Represents a curated learning resource for a technical skill."""
    resource_id: str = Field(..., min_length=1, description="Unique identifier for the resource")
    skill: str = Field(..., min_length=1, description="Skill or competency associated with the resource")
    title: str = Field(..., min_length=1, description="Title of the learning resource")
    description: str = Field(default="", description="Summary of what the resource covers")
    resource_type: str = Field(default="documentation", description="Type of resource ('documentation', 'tutorial', 'video', 'practice', 'project')")
    url: str = Field(..., min_length=1, description="Direct URL to access the resource")
    difficulty: str = Field(default="Medium", description="Difficulty level ('Easy', 'Medium', 'Hard', 'Beginner', 'Intermediate', 'Advanced')")
    learner_level: List[str] = Field(default_factory=lambda: ["Fresher", "Junior"], description="Target learner experience levels")
    estimated_minutes: int = Field(..., gt=0, description="Estimated time in minutes to complete (must be > 0)")
    learning_objectives: List[str] = Field(default_factory=list, description="Key skills and concepts taught by the resource")
    prerequisites: List[str] = Field(default_factory=list, description="Foundational prerequisite skills needed")

    @field_validator("resource_id", "skill", "title", "url")
    @classmethod
    def validate_non_empty_strings(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("String field cannot be empty")
        return v.strip()


# ============================================================================
# 15. Recommended Resource
# ============================================================================
class RecommendedResource(BaseModel):
    """Represents a ranked and personalized recommendation of a learning resource."""
    resource: LearningResource = Field(..., description="The curated learning resource")
    relevance_score: float = Field(..., ge=0.0, le=1.0, description="Relevance and ranking score (0.0 to 1.0)")
    reason: str = Field(default="", description="Educational rationale for why this resource was recommended")
    recommended_order: int = Field(..., ge=1, description="1-indexed sequence order to study the resource")


# ============================================================================
# 16. Resource Recommendation Bundle
# ============================================================================
class ResourceRecommendation(BaseModel):
    """Complete personalized learning resource recommendation bundle for a topic."""
    topic: str = Field(..., min_length=1, description="Topic or skill for which resources are recommended")
    learner_level: str = Field(default="Fresher", description="Target learner experience level")
    recommended_resources: List[RecommendedResource] = Field(default_factory=list, description="List of ranked and ordered resources")
    total_estimated_minutes: int = Field(default=0, ge=0, description="Total estimated study time across all recommended resources")
    learning_focus: List[str] = Field(default_factory=list, description="Core learning topics and objectives to prioritize")
    next_step: str = Field(default="Take a diagnostic assessment after studying.", description="Next actionable step for the learner")
    source: str = Field(default="Learning Resource MCP", description="Source of recommendations: 'Learning Resource MCP' or 'Local Catalog'")

    @field_validator("topic")
    @classmethod
    def validate_topic_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("topic cannot be empty")
        return v.strip()


# ============================================================================
# 17. Agent Decision Trace
# ============================================================================
class AgentDecisionTrace(BaseModel):
    """
    Structured audit trace capturing deterministic agent routing decisions.
    Contains strictly observable facts and rule names without exposing chain-of-thought.
    """
    observed_state: List[str] = Field(default_factory=list, description="Observable state facts (topic, score, prerequisites, attempts)")
    rules_considered: List[str] = Field(default_factory=list, description="Deterministic rule names evaluated during routing")
    selected_rule: str = Field(default="", description="The specific routing rule triggered")
    final_action: str = Field(default="", description="High-level description of selected action outcome")


# ============================================================================
# 18. Agent Action / Next Best Action
# ============================================================================
class AgentAction(BaseModel):
    """
    Represents a structured, deterministic agentic action selected by the Agent Router.
    """
    action_type: str = Field(..., description="Action type: 'revise', 'practice', 'learn', 'quiz', 'resource_recommendation', 'advance', 'complete'")
    topic: str = Field(..., min_length=1, description="Target technical skill or topic for this action")
    difficulty: str = Field(default="Medium", description="Target difficulty level: 'Easy', 'Medium', 'Hard'")
    priority: str = Field(default="High", description="Execution priority: 'Critical', 'High', 'Medium', 'Low'")
    reason: str = Field(default="", description="Educational rationale for this action decision")
    selected_tool: str = Field(default="resource_recommendation", description="Target capability or tool to execute")
    decision_trace: Optional[AgentDecisionTrace] = Field(default=None, description="Auditable decision trace")
    recommended_order: Optional[int] = Field(default=1, ge=1, description="Sequential ordering index")

    @field_validator("action_type")
    @classmethod
    def validate_action_type(cls, v: str) -> str:
        allowed = {"revise", "practice", "learn", "quiz", "resource_recommendation", "advance", "complete"}
        cleaned = v.strip().lower() if v else ""
        if cleaned not in allowed:
            raise ValueError(f"Invalid action_type '{v}'. Allowed actions: {sorted(allowed)}")
        return cleaned

    @field_validator("difficulty")
    @classmethod
    def validate_difficulty(cls, v: str) -> str:
        allowed = {"Easy", "Medium", "Hard"}
        cleaned = v.strip().capitalize() if v else "Medium"
        if cleaned not in allowed:
            raise ValueError(f"Invalid difficulty '{v}'. Allowed difficulties: {sorted(allowed)}")
        return cleaned

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: str) -> str:
        allowed = {"Critical", "High", "Medium", "Low"}
        cleaned = v.strip().capitalize() if v else "High"
        if cleaned not in allowed:
            raise ValueError(f"Invalid priority '{v}'. Allowed priorities: {sorted(allowed)}")
        return cleaned

    @field_validator("topic")
    @classmethod
    def validate_topic_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("topic cannot be empty")
        return v.strip()


# ============================================================================
# 19. Autonomous Loop Result
# ============================================================================
class AutonomousLoopResult(BaseModel):
    """
    Structured outcome of a closed-loop autonomous learning agent session.
    Encapsulates iterations completed, actions executed, stop conditions,
    and verified readiness without exposing hidden chain-of-thought.
    """
    iterations_completed: int = Field(..., ge=0, description="Total number of autonomous loop iterations completed")
    actions_executed: List[str] = Field(default_factory=list, description="Chronological log of agent actions executed")
    stop_reason: str = Field(..., min_length=1, description="Reason why the autonomous loop stopped")
    readiness_percentage: float = Field(..., ge=0.0, le=100.0, description="Calculated role readiness percentage at loop completion (0.0 to 100.0)")
    skills_completed: List[str] = Field(default_factory=list, description="List of core skills validated with score >= 7.0")
    next_recommended_action: Optional[str] = Field(default=None, description="Next recommended action or learning focus")
    autonomous_mode: bool = Field(default=True, description="Flag indicating autonomous execution mode was active")

    @field_validator("stop_reason")
    @classmethod
    def validate_stop_reason_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("stop_reason cannot be empty")
        return v.strip()


# ============================================================================
# 20. Agent Evaluation & Scenario Models
# ============================================================================
class AgentEvaluationScenario(BaseModel):
    """Deterministic benchmark scenario definition for evaluating Agentic Router decisions."""
    scenario_id: str = Field(..., min_length=1, description="Unique scenario identifier (e.g. SCENARIO_01)")
    role: str = Field(..., min_length=1, description="Target career role (e.g. Data Engineer, ML Engineer)")
    target_role: Optional[str] = Field(default=None, description="Alias for role")
    description: str = Field(default="", description="Educational intent and context of the test scenario")
    initial_state: Dict[str, Any] = Field(default_factory=dict, description="AgentState input payload")
    expected_action: str = Field(..., description="Expected router action: 'learn', 'revise', 'practice', 'advance', 'complete', 'quiz'")
    expected_topic: Optional[str] = Field(default=None, description="Expected target skill / topic")
    expected_tool: Optional[str] = Field(default=None, description="Expected tool to be selected")
    expected_difficulty: Optional[str] = Field(default=None, description="Expected difficulty level")
    expected_priority: Optional[str] = Field(default=None, description="Expected priority level")

    def model_post_init(self, __context: Any) -> None:
        if self.target_role is None:
            self.target_role = self.role


class AgentEvaluationResult(BaseModel):
    """Structured evaluation result comparing actual agent decision against scenario expectations."""
    scenario_id: str = Field(..., min_length=1, description="Unique scenario identifier")
    passed: bool = Field(..., description="Whether all evaluation assertions passed")
    target_role: Optional[str] = Field(default=None, description="Target career role")
    expected_action: str = Field(..., description="Expected router action")
    actual_action: Optional[str] = Field(default=None, description="Actual router action selected")
    expected_topic: Optional[str] = Field(default=None, description="Expected target skill topic")
    actual_topic: Optional[str] = Field(default=None, description="Actual target skill topic")
    expected_tool: Optional[str] = Field(default=None, description="Expected tool selected")
    actual_tool: Optional[str] = Field(default=None, description="Actual tool selected")
    expected_difficulty: Optional[str] = Field(default=None, description="Expected difficulty level")
    actual_difficulty: Optional[str] = Field(default=None, description="Actual difficulty level")
    expected_priority: Optional[str] = Field(default=None, description="Expected priority level")
    actual_priority: Optional[str] = Field(default=None, description="Actual priority level")
    prerequisite_violation: bool = Field(default=False, description="Flag indicating if a weak prerequisite was bypassed")
    trace_valid: bool = Field(default=True, description="Flag indicating if the decision trace is valid and contains required facts")
    execution_time_ms: float = Field(default=0.0, ge=0.0, description="Execution latency in milliseconds")
    error: Optional[str] = Field(default=None, description="Execution error message if scenario evaluation failed")
    notes: Optional[str] = Field(default=None, description="Additional evaluation context or diagnostic notes")


class EvaluationMetricsSummary(BaseModel):
    """Aggregate quality and safety metrics across all evaluated scenarios and autonomous runs."""
    total_scenarios: int = Field(default=0, ge=0, description="Total benchmark scenarios evaluated")
    passed_scenarios: int = Field(default=0, ge=0, description="Number of passing evaluation scenarios")
    failed_scenarios: int = Field(default=0, ge=0, description="Number of failing evaluation scenarios")
    routing_accuracy: float = Field(default=0.0, ge=0.0, le=100.0, description="Percentage of correct routing decisions (0.0 to 100.0)")
    routing_accuracy_pct: float = Field(default=0.0, ge=0.0, le=100.0, description="Percentage of correct routing decisions (0.0 to 100.0)")
    tool_selection_accuracy: float = Field(default=0.0, ge=0.0, le=100.0, description="Percentage of correct tool selections (0.0 to 100.0)")
    tool_selection_accuracy_pct: float = Field(default=0.0, ge=0.0, le=100.0, description="Percentage of correct tool selections (0.0 to 100.0)")
    difficulty_accuracy: float = Field(default=0.0, ge=0.0, le=100.0, description="Percentage of correct difficulty assignments (0.0 to 100.0)")
    priority_accuracy: float = Field(default=0.0, ge=0.0, le=100.0, description="Percentage of correct priority assignments (0.0 to 100.0)")
    prerequisite_safety_rate: float = Field(default=100.0, ge=0.0, le=100.0, description="Percentage of runs with zero prerequisite safety violations")
    prerequisite_safety_rate_pct: float = Field(default=100.0, ge=0.0, le=100.0, description="Percentage of runs with zero prerequisite safety violations")
    trace_validity_rate: float = Field(default=100.0, ge=0.0, le=100.0, description="Percentage of decisions with valid observable traces")
    trace_validity_rate_pct: float = Field(default=100.0, ge=0.0, le=100.0, description="Percentage of decisions with valid observable traces")
    safe_termination_rate: float = Field(default=100.0, ge=0.0, le=100.0, description="Percentage of autonomous runs terminating safely within bounds")
    safe_termination_rate_pct: float = Field(default=100.0, ge=0.0, le=100.0, description="Percentage of autonomous runs terminating safely within bounds")
    average_iterations: float = Field(default=0.0, ge=0.0, description="Average iterations completed per autonomous session")
    average_execution_time_ms: float = Field(default=0.0, ge=0.0, description="Average benchmark execution latency in ms")
    progress_rate: float = Field(default=0.0, ge=0.0, le=100.0, description="Percentage of eligible runs producing measurable progress")
    readiness_improvement_rate: float = Field(default=0.0, ge=0.0, le=100.0, description="Percentage of runs where role readiness improved")


class StateValidationResult(BaseModel):
    """Structured result of deterministic AgentState integrity and safety auditing."""
    is_valid: bool = Field(..., description="True if state satisfies all integrity and safety rules")
    errors: List[str] = Field(default_factory=list, description="List of fatal integrity violations preventing safe agent execution")
    warnings: List[str] = Field(default_factory=list, description="List of non-fatal state anomalies or diagnostic warnings")


# ============================================================================
# 18. Resume Parsing & Role Match Scoring
# ============================================================================
class RoleMatchScore(BaseModel):
    """Evaluates candidate skill alignment against a specific job role."""
    role_name: str = Field(..., description="Name of the target role")
    match_percentage: float = Field(..., ge=0.0, le=100.0, description="Overall skill match percentage (0.0 to 100.0)")
    matched_core_skills: List[str] = Field(default_factory=list, description="Core role skills possessed by the candidate")
    missing_core_skills: List[str] = Field(default_factory=list, description="Core role skills missing from candidate background")
    matched_additional_skills: List[str] = Field(default_factory=list, description="Additional role skills possessed by candidate")
    missing_additional_skills: List[str] = Field(default_factory=list, description="Additional role skills missing from candidate background")


class ParsedResume(BaseModel):
    """Structured candidate profile extracted from uploaded resume document."""
    name: str = Field(default="Candidate", description="Extracted candidate name")
    email: Optional[str] = Field(default=None, description="Extracted candidate email address")
    phone: Optional[str] = Field(default=None, description="Extracted phone number")
    experience_years: float = Field(default=0.0, ge=0.0, description="Estimated total professional experience in years")
    experience_level: str = Field(default="Fresher", description="Estimated experience tier: Fresher, Junior (1-2 yrs), Mid-Level (3-5 yrs), Senior (5+ yrs)")
    education: List[str] = Field(default_factory=list, description="Extracted degrees, academic disciplines, or certifications")
    skills: List[str] = Field(default_factory=list, description="List of canonical technical skills extracted from resume")
    role_match_scores: List[RoleMatchScore] = Field(default_factory=list, description="Alignment breakdown across all benchmark roles")
    recommended_role: str = Field(default="Data Engineer", description="Top recommended target role based on skill overlap")
    summary: str = Field(default="", description="Qualitative summary of candidate qualifications and profile highlights")



# ============================================================================
# 19. Job Description Matching & ATS Optimization
# ============================================================================
class STARBulletSuggestion(BaseModel):
    """Structured STAR-format resume bullet point recommendation to address skill gaps."""
    skill: str = Field(..., description="Target technical skill being showcased")
    situation: str = Field(..., description="Context / engineering challenge")
    task: str = Field(..., description="Specific technical responsibility or deliverable")
    action: str = Field(..., description="Concrete technologies, architecture, or methods applied")
    result: str = Field(..., description="Quantified business or technical outcome")
    full_bullet: str = Field(..., description="Polished, copyable resume bullet point")


class JobDescriptionMatch(BaseModel):
    """Detailed candidate-to-job-description alignment analysis and ATS feedback."""
    job_title: str = Field(default="Target Position", description="Extracted or inferred job title")
    company_name: Optional[str] = Field(default=None, description="Company name if mentioned in JD")
    match_percentage: float = Field(..., ge=0.0, le=100.0, description="Overall match score against JD requirements (0.0 to 100.0)")
    matched_skills: List[str] = Field(default_factory=list, description="Skills present in both candidate profile and JD")
    missing_required_skills: List[str] = Field(default_factory=list, description="Essential skills mentioned in JD that candidate lacks")
    missing_preferred_skills: List[str] = Field(default_factory=list, description="Bonus/preferred skills mentioned in JD that candidate lacks")
    ats_score: float = Field(default=0.0, ge=0.0, le=100.0, description="Estimated ATS readability & keyword match score (0.0 to 100.0)")
    ats_missing_keywords: List[str] = Field(default_factory=list, description="High-frequency industry keywords missing from profile")
    ats_recommendations: List[str] = Field(default_factory=list, description="Actionable recommendations to pass ATS filtering")
    star_bullet_suggestions: List[STARBulletSuggestion] = Field(default_factory=list, description="Tailored STAR resume bullet suggestions")


# ============================================================================
# 20. Spaced Repetition Flashcards (SuperMemo SM-2)
# ============================================================================
class Flashcard(BaseModel):
    """Spaced repetition technical flashcard tracked with SuperMemo SM-2 algorithm."""
    card_id: str = Field(..., min_length=1, description="Unique flashcard identifier")
    topic: str = Field(..., min_length=1, description="Technical topic or skill (e.g., SQL, Python, Spark)")
    front: str = Field(..., min_length=1, description="Question, scenario, or concept prompt")
    back: str = Field(..., min_length=1, description="Explanation, key architecture principle, or code snippet")
    difficulty: str = Field(default="Medium", description="Difficulty tier ('Easy', 'Medium', 'Hard')")
    role: Optional[str] = Field(default=None, description="Associated career path (e.g., Data Engineer)")
    repetitions: int = Field(default=0, ge=0, description="Consecutive successful review repetitions")
    interval_days: int = Field(default=1, ge=1, description="Current scheduled review interval in days")
    easiness_factor: float = Field(default=2.5, ge=1.3, description="SuperMemo SM-2 Easiness Factor (EF, min 1.3)")
    last_reviewed: Optional[str] = Field(default=None, description="ISO timestamp of latest review")
    next_review_date: Optional[str] = Field(default=None, description="ISO date when next review is due (YYYY-MM-DD)")


class FlashcardReview(BaseModel):
    """User review response for calculating updated SM-2 interval."""
    card_id: str = Field(..., min_length=1, description="Flashcard ID reviewed")
    quality: int = Field(..., ge=0, le=5, description="Recall quality rating: 0 (blackout) to 5 (perfect recall)")
    timestamp: Optional[str] = Field(default=None, description="ISO timestamp of review")


# ============================================================================
# 21. Interactive AI Mock Interviewer
# ============================================================================
class MockInterviewQuestion(BaseModel):
    """Represents an individual interview question in an AI mock interview session."""
    question_id: str = Field(..., min_length=1, description="Unique question identifier")
    topic: str = Field(..., min_length=1, description="Technical skill or competency area (e.g. Python, SQL, System Design, Behavioral)")
    question_type: str = Field(default="Technical", description="Question category: Technical, System Design, Behavioral/STAR, Scenario, Coding")
    difficulty: str = Field(default="Medium", description="Difficulty tier ('Easy', 'Medium', 'Hard', 'Junior', 'Mid-Level', 'Senior')")
    question_text: str = Field(..., min_length=5, description="Full human-like interviewer question prompt")
    context: Optional[str] = Field(default=None, description="Background scenario context or company use case")
    ideal_key_points: List[str] = Field(default_factory=list, description="Key concepts or keywords expected in a top-tier answer")


class MockInterviewTurn(BaseModel):
    """Represents a single conversational turn (question and candidate answer)."""
    question_index: int = Field(..., ge=0, description="0-indexed sequence of the question")
    question_id: str = Field(..., min_length=1, description="Question ID")
    question_text: str = Field(..., min_length=1, description="Question asked by the AI")
    topic: str = Field(..., description="Target topic or skill")
    question_type: str = Field(default="Technical", description="Question category")
    difficulty: str = Field(default="Medium", description="Question difficulty")
    candidate_answer: str = Field(default="", description="Candidate's submitted response")
    interviewer_remark: Optional[str] = Field(default=None, description="Conversational acknowledgment or transition remark from interviewer")
    is_voice_response: bool = Field(default=False, description="Whether the response was delivered orally via microphone")
    timestamp: Optional[str] = Field(default=None, description="ISO timestamp when answered")


class QuestionFeedback(BaseModel):
    """Detailed rubric evaluation and model answer for an individual interview question."""
    question_index: int = Field(..., ge=0, description="0-indexed sequence of the question")
    question_text: str = Field(..., description="Question asked")
    topic: str = Field(..., description="Topic or competency evaluated")
    candidate_answer: str = Field(..., description="Submitted candidate answer")
    score: float = Field(..., ge=0.0, le=10.0, description="Score on 0.0-10.0 scale")
    strengths: List[str] = Field(default_factory=list, description="Specific strengths demonstrated in the response")
    improvements: List[str] = Field(default_factory=list, description="Specific missing nuances or areas for improvement")
    model_answer: str = Field(..., description="Exemplary 'Staff Engineer' model answer showing optimal structure and depth")


class MockInterviewFeedback(BaseModel):
    """Comprehensive holistic evaluation debrief for a completed mock interview session."""
    overall_score: float = Field(..., ge=0.0, le=10.0, description="Overall performance score (0.0 to 10.0)")
    technical_score: float = Field(..., ge=0.0, le=10.0, description="Technical accuracy and depth score (0.0 to 10.0)")
    communication_score: float = Field(..., ge=0.0, le=10.0, description="Communication clarity and conciseness score (0.0 to 10.0)")
    problem_solving_score: float = Field(..., ge=0.0, le=10.0, description="Problem-solving approach and architecture score (0.0 to 10.0)")
    structure_score: float = Field(..., ge=0.0, le=10.0, description="Answer structure and STAR method score (0.0 to 10.0)")
    readiness_verdict: str = Field(..., description="Hiring manager decision verdict (e.g., 'Strong Hire', 'Hire', 'Borderline / Needs Practice', 'Not Yet Ready')")
    summary: str = Field(..., description="Executive summary of the candidate's interview performance")
    strengths_summary: List[str] = Field(default_factory=list, description="Key standout competencies identified")
    weaknesses_summary: List[str] = Field(default_factory=list, description="High-priority technical or delivery gaps to address")
    recommendations: List[str] = Field(default_factory=list, description="Actionable study recommendations linked to the learning coach")
    question_feedbacks: List[QuestionFeedback] = Field(default_factory=list, description="Detailed per-question breakdown")


class MockInterviewSession(BaseModel):
    """Complete mock interview state machine session."""
    session_id: str = Field(..., min_length=1, description="Unique session UUID")
    user_id: Optional[int] = Field(default=None, description="Associated database user ID")
    target_role: str = Field(..., min_length=1, description="Target career role")
    focus_topic: str = Field(default="Full Role Interview", description="Specific topic focus or full role interview")
    difficulty: str = Field(default="Mid-Level", description="Interview difficulty tier (Junior, Mid-Level, Senior)")
    interviewer_persona: str = Field(default="Senior Technical Lead", description="Interviewer persona and tone")
    questions: List[MockInterviewQuestion] = Field(default_factory=list, description="Ordered list of questions in the interview")
    turns: List[MockInterviewTurn] = Field(default_factory=list, description="Recorded conversational turns with candidate answers")
    current_question_idx: int = Field(default=0, ge=0, description="Index of currently active question (0 to len(questions)-1)")
    is_completed: bool = Field(default=False, description="Whether the interview session has completed and been evaluated")
    feedback: Optional[MockInterviewFeedback] = Field(default=None, description="Holistic evaluation results if completed")
    created_at: str = Field(..., description="ISO creation timestamp")
    completed_at: Optional[str] = Field(default=None, description="ISO completion timestamp")


# ============================================================================
# 28. GitHub Practical Project Evidence & Review Models
# ============================================================================
class ProjectEvidence(BaseModel):
    """Structured evidence of practical competencies extracted from a GitHub repository."""
    repository_name: str = Field(..., description="Repository name, e.g. 'spark-sales-pipeline'")
    repository_url: str = Field(..., description="Canonical validated GitHub repository URL")
    target_skill: str = Field(..., description="Target technical skill being evaluated, e.g. 'Apache Spark'")
    languages: List[str] = Field(default_factory=list, description="Primary programming languages identified")
    file_count: int = Field(default=0, ge=0, description="Total relevant code/config files analyzed")
    important_files: List[str] = Field(default_factory=list, description="Key architecture files found (e.g. README, requirements.txt, Dockerfile)")
    readme_present: bool = Field(default=False, description="Whether a descriptive README exists")
    requirements_present: bool = Field(default=False, description="Whether dependency manifests exist (requirements.txt, pyproject.toml, etc.)")
    tests_present: bool = Field(default=False, description="Whether automated tests are present in the repository")
    dockerfile_present: bool = Field(default=False, description="Whether containerization config exists")
    relevant_files: List[str] = Field(default_factory=list, description="Specific files inspected for skill evidence")
    frameworks_detected: List[str] = Field(default_factory=list, description="Frameworks and libraries detected from imports")
    skill_indicators: Dict[str, Any] = Field(
        default_factory=dict,
        description="Detailed observed competency indicators (found patterns vs missing patterns)"
    )
    evidence_summary: str = Field(default="", description="High-level factual summary of repository findings")
    error: Optional[str] = Field(default=None, description="Error message if repository inspection encountered an issue")


class ProjectReview(BaseModel):
    """Grounded evaluation of a practical student project by the Project Review Agent."""
    target_skill: str = Field(..., description="Target skill evaluated, e.g. 'Apache Spark'")
    repository_url: str = Field(default="", description="GitHub repository URL reviewed")
    score: float = Field(..., ge=0.0, le=10.0, description="Evaluated practical competency score out of 10.0")
    percentage: float = Field(default=0.0, ge=0.0, le=100.0, description="Score as a percentage (0.0 to 100.0)")
    strengths: List[str] = Field(default_factory=list, description="Specific demonstrated strengths grounded in code evidence")
    weaknesses: List[str] = Field(default_factory=list, description="Specific gaps or missing patterns observed in the repository")
    evidence: List[str] = Field(default_factory=list, description="Direct factual evidence snippets or statements from repository inspection")
    recommendations: List[str] = Field(default_factory=list, description="Actionable next learning steps to address weaknesses")
    confidence: str = Field(default="High", description="Review confidence tier: 'High', 'Medium', or 'Low'")
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat(), description="ISO evaluation timestamp")


# NextBestAction alias for unified backward & forward compatibility
NextBestAction = AgentAction

# Backward compatibility aliases for existing helper modules
SkillItem = SkillGap
SkillGapAnalysis = SkillGap
LearningModule = LearningWeek
PersonalizedLearningPlan = LearningPlan
UserQuizSubmission = AnswerEvaluation
QuizEvaluationResult = AnswerEvaluation
ProgressState = ProgressRecord
RoleRequirement = BaseModel


class LearnerCheckpoint(BaseModel):
    """Persistent learner state checkpoint for closed-loop autonomous learning."""
    user_id: int = Field(..., description="User ID in database")
    target_role: str = Field(..., description="Target role name")
    current_skill: str = Field(..., description="Active skill being learned/assessed")
    status: str = Field(default="In Progress", description="Status: In Progress, Practice, Validated, Needs Human Review, Complete")
    readiness_percentage: float = Field(default=0.0, description="Current role readiness percentage")
    next_action_type: str = Field(default="learn", description="Next action type: learn, practice, revise, quiz, project, interview, complete")
    next_action_topic: str = Field(default="", description="Topic for next action")
    next_action_reason: str = Field(default="", description="Explanation of why this action was chosen")
    human_checkpoint: Optional[str] = Field(default=None, description="Pause condition if waiting for user input")
    retry_counts: Dict[str, int] = Field(default_factory=dict, description="Retry / attempt counts per skill")
    updated_at: str = Field(default_factory=lambda: datetime.now().isoformat(), description="Checkpoint timestamp")





# ============================================================================
# 36. Verified Course Catalog & User Course Progress
# ============================================================================
class Course(BaseModel):
    """Represents a verified technical learning course from a trusted platform."""
    course_id: str = Field(..., min_length=1, description="Unique identifier for the course")
    title: str = Field(..., min_length=1, description="Course title")
    platform: str = Field(..., min_length=1, description="Learning platform (e.g. Coursera, DeepLearning.AI, freeCodeCamp, Hugging Face, Microsoft Learn, Google Cloud, Udemy)")
    skill: str = Field(..., min_length=1, description="Primary technical skill covered")
    category: str = Field(default="Core Technical", description="Skill category, e.g. Core AI, Data Engineering, Backend & DevOps, Machine Learning, Analytics")
    description: str = Field(default="", description="Summary of course curriculum and outcomes")
    difficulty: str = Field(default="Beginner", description="Difficulty level ('Beginner', 'Intermediate', 'Advanced')")
    duration_hours: float = Field(default=5.0, gt=0, description="Estimated duration in hours")
    is_free: bool = Field(default=True, description="Whether the course is free or paid")
    url: str = Field(..., min_length=1, description="Verified course URL")
    rating: float = Field(default=4.8, ge=0.0, le=5.0, description="Platform student rating")
    prerequisites: List[str] = Field(default_factory=list, description="Foundational prerequisite skills")

    @field_validator("course_id", "title", "platform", "skill", "url")
    @classmethod
    def validate_non_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Field cannot be empty")
        return v.strip()


class UserCourseProgress(BaseModel):
    """Tracks a user's enrollment and progress through a specific course."""
    course_id: str = Field(..., min_length=1, description="Unique identifier of the course")
    user_id: int = Field(..., description="User ID in database")
    status: str = Field(default="Not Started", description="Course status: 'Not Started', 'In Progress', 'Completed'")
    progress_percentage: float = Field(default=0.0, ge=0.0, le=100.0, description="Completion percentage (0 to 100)")
    started_at: Optional[str] = Field(default=None, description="ISO timestamp when course was started")
    completed_at: Optional[str] = Field(default=None, description="ISO timestamp when course was completed")
    updated_at: str = Field(default_factory=lambda: datetime.now().isoformat(), description="Last update timestamp")

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        allowed = {"Not Started", "In Progress", "Completed"}
        clean = v.strip().title()
        if clean not in allowed:
            if "complete" in clean.lower():
                return "Completed"
            if "progress" in clean.lower():
                return "In Progress"
            return "Not Started"
        return clean


class CourseRecommendation(BaseModel):
    """Ranked personalized recommendation of a course with matching rationale."""
    course: Course = Field(..., description="The verified course object")
    relevance_score: float = Field(default=0.85, ge=0.0, le=1.0, description="Relevance and ranking score (0.0 to 1.0)")
    reason: str = Field(default="", description="Educational rationale for why this course was recommended")
    is_missing_skill: bool = Field(default=True, description="Whether this course directly bridges an identified missing skill")
    user_status: str = Field(default="Not Started", description="User's current progress status in this course")
    progress_percentage: float = Field(default=0.0, ge=0.0, le=100.0, description="User's current progress percentage")
