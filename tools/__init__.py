"""Tools package initialization."""
from .profile_tools import validate_and_normalize_profile, summarize_user_profile
from .skill_tools import (
    get_role_requirements,
    validate_role_structure,
    validate_all_roles,
    retrieve_curated_role_requirements,
    calculate_skill_gaps,
)
from .learning_tools import (
    generate_learning_plan,
    generate_roadmap_structure,
    adapt_roadmap,
    adapt_learning,
    modify_learning_plan,
    record_progress,
    update_progress_history,
    calculate_progress_summary,
    initialize_skill_validations,
    calculate_readiness,
)
from .quiz_tools import (
    generate_quiz,
    validate_quiz_quality,
    create_quiz_template,
    evaluate_answer,
    evaluate_quiz,
    evaluate_quiz_answers,
    calculate_quiz_summary,
    get_recommended_action,
)
from .resource_tools import (
    load_all_learning_resources,
    get_learning_resources,
    rank_learning_resources,
    recommend_learning_resources,
)
from .resume_tools import (
    extract_text_from_file,
    extract_skills_from_text,
    extract_candidate_metadata,
    calculate_role_compatibility,
    parse_resume,
)
from .interview_tools import (
    generate_mock_interview_questions,
    generate_interviewer_acknowledgment,
    create_mock_interview_session,
    record_candidate_answer,
    evaluate_mock_interview,
    format_interview_markdown_report,
    update_skill_validations_with_interview,
    CURATED_INTERVIEW_BANKS,
)

from .voice_tools import (
    generate_interviewer_speech,
    transcribe_candidate_audio,
    generate_voice_avatar_html,
    get_interviewer_image_b64,
)

__all__ = [
    "validate_and_normalize_profile",
    "summarize_user_profile",
    "get_role_requirements",
    "validate_role_structure",
    "validate_all_roles",
    "retrieve_curated_role_requirements",
    "calculate_skill_gaps",
    "generate_learning_plan",
    "generate_roadmap_structure",
    "adapt_roadmap",
    "adapt_learning",
    "modify_learning_plan",
    "record_progress",
    "update_progress_history",
    "calculate_progress_summary",
    "initialize_skill_validations",
    "calculate_readiness",
    "generate_quiz",
    "validate_quiz_quality",
    "create_quiz_template",
    "evaluate_answer",
    "evaluate_quiz",
    "evaluate_quiz_answers",
    "calculate_quiz_summary",
    "get_recommended_action",
    "load_all_learning_resources",
    "get_learning_resources",
    "rank_learning_resources",
    "recommend_learning_resources",
    "extract_text_from_file",
    "extract_skills_from_text",
    "extract_candidate_metadata",
    "calculate_role_compatibility",
    "parse_resume",
    "generate_mock_interview_questions",
    "generate_interviewer_acknowledgment",
    "create_mock_interview_session",
    "record_candidate_answer",
    "evaluate_mock_interview",
    "format_interview_markdown_report",
    "update_skill_validations_with_interview",
    "CURATED_INTERVIEW_BANKS",
    "generate_interviewer_speech",
    "transcribe_candidate_audio",
    "generate_voice_avatar_html",
    "get_interviewer_image_b64",
]




