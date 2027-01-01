"""Spaced Repetition Flashcard Engine implementing the SuperMemo SM-2 Algorithm."""
import datetime
from typing import List, Dict, Any, Optional, Tuple

from models.schemas import Flashcard, FlashcardReview
from tools.skill_tools import canonicalize_skill


CURATED_FLASHCARD_BANK: List[Dict[str, Any]] = [
    # --- Python ---
    {
        "card_id": "FC_PY_01",
        "topic": "Python",
        "front": "What is the difference between `deepcopy` and `copy` (shallow copy) in Python?",
        "back": "A shallow copy (`copy.copy()`) creates a new object but inserts references into it to the original elements. A deep copy (`copy.deepcopy()`) recursively copies all nested objects, creating completely independent data structures.",
        "difficulty": "Medium",
        "role": "Data Engineer",
    },
    {
        "card_id": "FC_PY_02",
        "topic": "Python",
        "front": "What are Python Generators and what is the key advantage of using `yield` over `return`?",
        "back": "Generators produce items on-the-fly (lazy evaluation) using `yield` without holding the entire collection in RAM. This provides O(1) memory overhead when streaming large files or dataset rows.",
        "difficulty": "Easy",
        "role": "Data Engineer",
    },
    {
        "card_id": "FC_PY_03",
        "topic": "Python",
        "front": "How does Python's Global Interpreter Lock (GIL) impact multi-threading vs multi-processing?",
        "back": "The GIL allows only one native thread to execute Python bytecode at a time, making multi-threading ineffective for CPU-bound tasks. CPU-bound work requires `multiprocessing` to bypass the GIL, while I/O-bound tasks benefit from threading or `asyncio`.",
        "difficulty": "Hard",
        "role": "Backend Developer",
    },
    # --- SQL ---
    {
        "card_id": "FC_SQL_01",
        "topic": "SQL",
        "front": "What is the operational difference between `RANK()`, `DENSE_RANK()`, and `ROW_NUMBER()` in SQL window functions?",
        "back": "• `ROW_NUMBER()` assigns strictly unique sequential integers (1, 2, 3, 4)\n• `RANK()` assigns identical values for ties and skips subsequent ranks (1, 2, 2, 4)\n• `DENSE_RANK()` assigns identical values for ties without skipping ranks (1, 2, 2, 3).",
        "difficulty": "Medium",
        "role": "Data Engineer",
    },
    {
        "card_id": "FC_SQL_02",
        "topic": "SQL",
        "front": "Why is `WHERE` executed before `HAVING` in the SQL order of execution?",
        "back": "`WHERE` filters individual rows BEFORE aggregate grouping (`GROUP BY`). `HAVING` filters aggregated group calculations AFTER `GROUP BY` has evaluated aggregate functions (SUM, COUNT, AVG).",
        "difficulty": "Easy",
        "role": "Data Analyst",
    },
    {
        "card_id": "FC_SQL_03",
        "topic": "SQL",
        "front": "What is the difference between a Clustered Index and a Non-Clustered Index?",
        "back": "A Clustered Index physically reorders the actual table rows on disk (only 1 per table). A Non-Clustered Index creates a separate B-tree pointer structure containing indexed keys and row locators (multiple per table allowed).",
        "difficulty": "Hard",
        "role": "Data Engineer",
    },
    # --- Data Modeling ---
    {
        "card_id": "FC_DM_01",
        "topic": "Data Modeling",
        "front": "What is the difference between a Star Schema and a Snowflake Schema in Kimball dimensional modeling?",
        "back": "• Star Schema: Fact table connected directly to denormalized dimension tables (fewer joins, faster OLAP query performance).\n• Snowflake Schema: Dimension tables are normalized into sub-dimension tables (reduces data redundancy, requires more joins).",
        "difficulty": "Medium",
        "role": "Data Engineer",
    },
    {
        "card_id": "FC_DM_02",
        "topic": "Data Modeling",
        "front": "What is a Slowly Changing Dimension Type 2 (SCD Type 2) and how is history preserved?",
        "back": "SCD Type 2 tracks historical changes by inserting a new record with a new surrogate key whenever attributes change, maintaining `start_date`, `end_date`, and an `is_current` boolean flag.",
        "difficulty": "Hard",
        "role": "Data Engineer",
    },
    # --- PySpark / Spark ---
    {
        "card_id": "FC_SPK_01",
        "topic": "PySpark",
        "front": "What is the difference between Transformations and Actions in Apache Spark?",
        "back": "• Transformations (e.g. `map()`, `filter()`, `groupBy()`): Lazily evaluated and return a new DataFrame/RDD without computing immediately.\n• Actions (e.g. `count()`, `collect()`, `write()`): Trigger actual cluster execution and computation across partitions.",
        "difficulty": "Easy",
        "role": "Data Engineer",
    },
    {
        "card_id": "FC_SPK_02",
        "topic": "PySpark",
        "front": "What is Broadcast Join in Spark and when should it be used?",
        "back": "A Broadcast Hash Join copies a small DataFrame to all executor worker nodes, eliminating expensive shuffle network traffic across the cluster. Used when joining a large dataset with a small lookup table (<10MB-100MB).",
        "difficulty": "Medium",
        "role": "Data Engineer",
    },
    # --- Airflow ---
    {
        "card_id": "FC_AF_01",
        "topic": "Airflow",
        "front": "Why is idempotent DAG task design critical in Apache Airflow ETL pipelines?",
        "back": "Idempotence guarantees that re-running a task with the same parameters produces the exact same state without creating duplicate records or corrupted partial data.",
        "difficulty": "Medium",
        "role": "Data Engineer",
    },
    # --- Kafka ---
    {
        "card_id": "FC_KFK_01",
        "topic": "Kafka",
        "front": "How does Kafka ensure message ordering and how does partitioning affect it?",
        "back": "Kafka guarantees strict FIFO message ordering ONLY within an individual partition, not across an entire topic. Messages with the same partition key are routed to the same partition.",
        "difficulty": "Hard",
        "role": "Data Engineer",
    },
    # --- Docker ---
    {
        "card_id": "FC_DKR_01",
        "topic": "Docker",
        "front": "What is the difference between `CMD` and `ENTRYPOINT` in a Dockerfile?",
        "back": "• `ENTRYPOINT` defines the fixed executable that always runs when the container starts.\n• `CMD` provides default arguments to `ENTRYPOINT` that can be easily overridden from the command line.",
        "difficulty": "Medium",
        "role": "DevOps Engineer",
    },
    # --- FastAPI ---
    {
        "card_id": "FC_FST_01",
        "topic": "FastAPI",
        "front": "Why is `async def` preferred for I/O-bound endpoints in FastAPI?",
        "back": "`async def` allows the event loop to yield execution to other concurrent requests while awaiting database queries or external network calls, handling high concurrency with minimal threads.",
        "difficulty": "Medium",
        "role": "Backend Developer",
    },
    # --- Machine Learning ---
    {
        "card_id": "FC_ML_01",
        "topic": "Machine Learning",
        "front": "Explain the Bias-Variance tradeoff and what symptoms indicate High Bias vs High Variance.",
        "back": "• High Bias (Underfitting): Model is overly simplistic and performs poorly on both training and test data.\n• High Variance (Overfitting): Model memorizes training noise and generalizes poorly on unseen test data.",
        "difficulty": "Easy",
        "role": "Data Scientist",
    },
]


def calculate_sm2_interval(
    quality: int,
    repetitions: int,
    previous_interval: int,
    easiness_factor: float
) -> Tuple[int, int, float, str]:
    """
    SuperMemo SM-2 Spaced Repetition Algorithm.

    Args:
        quality: User recall quality (0 to 5)
            5 - Perfect response
            4 - Correct response after hesitation
            3 - Correct response recalled with serious difficulty
            2 - Incorrect response; where the correct one seemed easy to recall
            1 - Incorrect response; the correct one remembered
            0 - Complete blackout
        repetitions: Consecutive successful recall attempts
        previous_interval: Previous scheduled interval in days
        easiness_factor: Current easiness factor (EF >= 1.3)

    Returns:
        Tuple of (new_repetitions, new_interval_days, new_easiness_factor, next_review_date_iso)
    """
    quality = max(0, min(5, quality))
    
    # Calculate new Easiness Factor (EF)
    # EF' = EF + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    new_ef = easiness_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    new_ef = max(1.3, round(new_ef, 2))

    if quality < 3:
        # Failed recall - reset repetitions to 0 and interval to 1 day
        new_reps = 0
        new_interval = 1
    else:
        # Successful recall
        if repetitions == 0:
            new_interval = 1
        elif repetitions == 1:
            new_interval = 6
        else:
            new_interval = max(1, int(round(previous_interval * new_ef)))
        new_reps = repetitions + 1

    next_date = (datetime.date.today() + datetime.timedelta(days=new_interval)).isoformat()
    return new_reps, new_interval, new_ef, next_date


def get_flashcards_for_topic(topic: str) -> List[Flashcard]:
    """Retrieve flashcards matching a specific technical topic."""
    canon = canonicalize_skill(topic)
    cards: List[Flashcard] = []
    
    for item in CURATED_FLASHCARD_BANK:
        if canonicalize_skill(item["topic"]) == canon or canon in canonicalize_skill(item["topic"]):
            cards.append(Flashcard(**item))
            
    # If no exact match, fallback to general skill cards
    if not cards:
        cards = [Flashcard(**item) for item in CURATED_FLASHCARD_BANK[:4]]
        
    return cards


def get_all_flashcards(target_role: Optional[str] = None) -> List[Flashcard]:
    """Retrieve all available flashcards, optionally filtered by target role."""
    cards: List[Flashcard] = []
    for item in CURATED_FLASHCARD_BANK:
        if target_role is None or item.get("role") == target_role or not item.get("role"):
            cards.append(Flashcard(**item))
    return cards if cards else [Flashcard(**item) for item in CURATED_FLASHCARD_BANK]


def review_flashcard(card: Flashcard, quality: int) -> Flashcard:
    """Apply SM-2 algorithm update to a Flashcard instance."""
    new_reps, new_interval, new_ef, next_date = calculate_sm2_interval(
        quality=quality,
        repetitions=card.repetitions,
        previous_interval=card.interval_days,
        easiness_factor=card.easiness_factor,
    )
    
    return Flashcard(
        card_id=card.card_id,
        topic=card.topic,
        front=card.front,
        back=card.back,
        difficulty=card.difficulty,
        role=card.role,
        repetitions=new_reps,
        interval_days=new_interval,
        easiness_factor=new_ef,
        last_reviewed=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        next_review_date=next_date,
    )
