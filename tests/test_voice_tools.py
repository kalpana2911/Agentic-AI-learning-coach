"""Unit and Integration Tests for Voice Tools (TTS and STT)."""
import io
import pytest
from tools.voice_tools import (
    generate_interviewer_speech,
    transcribe_candidate_audio,
    generate_voice_avatar_html,
    _get_text_hash,
)
from models.schemas import (
    MockInterviewTurn,
    MockInterviewSession,
    MockInterviewQuestion,
)
from tools.interview_tools import record_candidate_answer, create_mock_interview_session


def test_text_hash_deterministic():
    h1 = _get_text_hash("Hello World")
    h2 = _get_text_hash("Hello World")
    h3 = _get_text_hash("Different Text")
    assert h1 == h2
    assert h1 != h3


def test_generate_interviewer_speech_valid():
    text = "Hello candidate, explain how you handle distributed data pipelines."
    audio_bytes = generate_interviewer_speech(text)
    assert audio_bytes is not None
    assert len(audio_bytes) > 1000
    # Test caching
    audio_bytes_cached = generate_interviewer_speech(text, use_cache=True)
    assert audio_bytes == audio_bytes_cached


def test_generate_interviewer_speech_empty_or_whitespace():
    assert generate_interviewer_speech("") is None
    assert generate_interviewer_speech("   ") is None


def test_generate_voice_avatar_html_structure():
    html = generate_voice_avatar_html(
        interviewer_name="Staff Hiring Lead",
        role_title="Principal Architect",
        is_speaking=True,
    )
    assert "Staff Hiring Lead" in html
    assert "Principal Architect" in html
    assert "ACTIVE VOICE" in html
    assert "keyframes bounce" in html


def test_transcribe_candidate_audio_empty_or_short():
    assert transcribe_candidate_audio(b"") == ""
    assert transcribe_candidate_audio(b"short") == ""


def test_record_candidate_answer_with_voice_flag():
    session = create_mock_interview_session(
        target_role="Data Engineer",
        focus_topic="Full Role Interview",
        difficulty="Mid-Level",
        num_questions=2,
        use_llm=False,
    )
    updated, remark = record_candidate_answer(
        session,
        "I utilize Apache Spark with Delta Lake for ACID transaction logging.",
        is_voice=True,
    )
    assert len(updated.turns) == 1
    assert updated.turns[0].is_voice_response is True
    assert updated.turns[0].candidate_answer == "I utilize Apache Spark with Delta Lake for ACID transaction logging."
    assert "Spark" in updated.turns[0].candidate_answer or "Delta Lake" in updated.turns[0].candidate_answer
    assert updated.current_question_idx == 1


def test_get_interviewer_image_b64():
    from tools.voice_tools import get_interviewer_image_b64
    b64 = get_interviewer_image_b64()
    assert b64 is not None
    assert len(b64) > 1000


def test_ten_questions_supported_for_all_roles():
    from tools.interview_tools import generate_mock_interview_questions, CURATED_INTERVIEW_BANKS
    roles = ["Data Engineer", "Data Analyst", "ML Engineer", "Backend Developer", "AI Engineer"]
    for role in roles:
        qs = generate_mock_interview_questions(
            target_role=role,
            focus_topic="Full Role Interview",
            difficulty="Senior",
            num_questions=10,
            use_llm=False,
        )
        assert len(qs) == 10, f"Role {role} should generate 10 questions, got {len(qs)}"
        assert len(CURATED_INTERVIEW_BANKS[role]) >= 10, f"Role {role} bank must have at least 10 questions"

