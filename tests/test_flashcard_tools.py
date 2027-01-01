"""Unit tests for Spaced Repetition Flashcard Engine (SuperMemo SM-2 Algorithm)."""
import pytest
from tools.flashcard_tools import (
    calculate_sm2_interval,
    get_flashcards_for_topic,
    get_all_flashcards,
    review_flashcard,
)
from models.schemas import Flashcard


def test_sm2_algorithm_perfect_score_progression():
    # Attempt 1: quality = 5 (reps: 0 -> 1, interval: 1 day)
    reps, interval, ef, next_date = calculate_sm2_interval(quality=5, repetitions=0, previous_interval=1, easiness_factor=2.5)
    assert reps == 1
    assert interval == 1
    assert ef >= 2.5

    # Attempt 2: quality = 5 (reps: 1 -> 2, interval: 6 days)
    reps2, interval2, ef2, _ = calculate_sm2_interval(quality=5, repetitions=reps, previous_interval=interval, easiness_factor=ef)
    assert reps2 == 2
    assert interval2 == 6
    assert ef2 >= ef

    # Attempt 3: quality = 5 (reps: 2 -> 3, interval: round(6 * ef2))
    reps3, interval3, ef3, _ = calculate_sm2_interval(quality=5, repetitions=reps2, previous_interval=interval2, easiness_factor=ef2)
    assert reps3 == 3
    assert interval3 >= 15


def test_sm2_algorithm_failure_resets_interval():
    # Quality = 1 (failure) should reset repetitions to 0 and interval to 1 day
    reps, interval, ef, _ = calculate_sm2_interval(quality=1, repetitions=4, previous_interval=30, easiness_factor=2.6)
    assert reps == 0
    assert interval == 1
    assert ef < 2.6
    assert ef >= 1.3 # minimum boundary


def test_get_flashcards_for_topic_and_role():
    py_cards = get_flashcards_for_topic("Python")
    assert len(py_cards) >= 1
    assert any("Python" in c.topic for c in py_cards)

    all_cards = get_all_flashcards()
    assert len(all_cards) >= 10


def test_review_flashcard_helper():
    card = Flashcard(
        card_id="TEST_01",
        topic="Python",
        front="Test Question",
        back="Test Answer",
        repetitions=0,
        interval_days=1,
        easiness_factor=2.5,
    )
    updated = review_flashcard(card, quality=5)
    assert updated.repetitions == 1
    assert updated.interval_days == 1
    assert updated.last_reviewed is not None
    assert updated.next_review_date is not None
