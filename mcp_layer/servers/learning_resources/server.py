"""Learning Resource MCP Server.

Standardized MCP server exposing verified learning resources, exercises,
project ideas, and resource details from the curated knowledge catalog.
"""
import os
import json
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from mcp.server.fastmcp import FastMCP

from models.schemas import LearningResource
from tools.resource_tools import (
    load_all_learning_resources,
    get_local_learning_resources,
)


# Initialize FastMCP Server
mcp_server = FastMCP(
    name="learning-resources-server",
    instructions="Provides standardized, verified technical learning resources, exercises, projects, and curriculum details without hallucinations.",
)


# ============================================================================
# Response Schemas for Pydantic Validation
# ============================================================================
class ResourceSummary(BaseModel):
    """Structured representation of a verified learning resource."""
    resource_id: str
    skill: str
    title: str
    description: str
    resource_type: str
    url: str
    difficulty: str
    learner_level: List[str]
    estimated_minutes: int
    learning_objectives: List[str]
    prerequisites: List[str]


class ExerciseSummary(BaseModel):
    """Structured representation of a practice exercise."""
    resource_id: str
    skill: str
    title: str
    description: str
    url: str
    difficulty: str
    estimated_minutes: int
    learning_objectives: List[str]


class ProjectIdeaSummary(BaseModel):
    """Structured representation of a practical project or capstone."""
    resource_id: str
    skill: str
    title: str
    description: str
    url: str
    difficulty: str
    learner_level: List[str]
    estimated_minutes: int
    learning_objectives: List[str]


# ============================================================================
# Helper Functions
# ============================================================================
def _to_summary_dict(res: LearningResource) -> Dict[str, Any]:
    """Convert LearningResource Pydantic model to clean dictionary."""
    return {
        "resource_id": res.resource_id,
        "skill": res.skill,
        "title": res.title,
        "description": res.description,
        "resource_type": res.resource_type,
        "url": res.url,
        "difficulty": res.difficulty,
        "learner_level": res.learner_level,
        "estimated_minutes": res.estimated_minutes,
        "learning_objectives": res.learning_objectives,
        "prerequisites": res.prerequisites,
    }


# ============================================================================
# MCP Tools
# ============================================================================
@mcp_server.tool()
def search_learning_resources(
    skill: str,
    level: Optional[str] = None,
    difficulty: Optional[str] = None,
    max_results: int = 5,
) -> List[Dict[str, Any]]:
    """
    Search curated and verified learning resources for a specific technical skill.

    Args:
        skill: The skill or topic to search (e.g. 'Python', 'SQL', 'ETL', 'Apache Spark').
        level: Optional learner level ('Fresher', 'Junior', 'Mid-Level', 'Senior').
        difficulty: Optional difficulty ('Easy', 'Medium', 'Hard').
        max_results: Maximum number of resources to return (default: 5).

    Returns:
        List of verified learning resource dictionaries containing real URLs and metadata.
    """
    if not skill or not str(skill).strip():
        return []

    resources = get_local_learning_resources(
        topic=skill.strip(),
        learner_level=level.strip() if level else None,
        difficulty=difficulty.strip() if difficulty else None,
        max_results=max(1, min(max_results, 20)),
    )
    return [_to_summary_dict(r) for r in resources]


@mcp_server.tool()
def get_exercises(
    skill: str,
    difficulty: Optional[str] = None,
    max_results: int = 5,
) -> List[Dict[str, Any]]:
    """
    Retrieve hands-on coding exercises, problem sets, and practice tutorials for a skill.

    Args:
        skill: The technical skill (e.g., 'SQL', 'Python', 'ETL').
        difficulty: Desired difficulty ('Easy', 'Medium', 'Hard').
        max_results: Maximum exercises to return (default: 5).

    Returns:
        List of practice exercises and interactive labs from verified sources.
    """
    if not skill or not str(skill).strip():
        return []

    # First attempt: search specifically for 'practice' resource_type
    practice_resources = get_local_learning_resources(
        topic=skill.strip(),
        difficulty=difficulty.strip() if difficulty else None,
        resource_type="practice",
        max_results=max(1, min(max_results, 10)),
    )

    # Fallback to 'tutorial' if insufficient practice items
    if len(practice_resources) < max_results:
        tutorials = get_local_learning_resources(
            topic=skill.strip(),
            difficulty=difficulty.strip() if difficulty else None,
            resource_type="tutorial",
            max_results=max_results - len(practice_resources),
        )
        for t in tutorials:
            if t.resource_id not in [p.resource_id for p in practice_resources]:
                practice_resources.append(t)

    results = []
    for r in practice_resources[:max_results]:
        results.append({
            "resource_id": r.resource_id,
            "skill": r.skill,
            "title": r.title,
            "description": r.description,
            "url": r.url,
            "difficulty": r.difficulty,
            "estimated_minutes": r.estimated_minutes,
            "learning_objectives": r.learning_objectives,
        })
    return results


@mcp_server.tool()
def get_project_ideas(
    skill: str,
    level: Optional[str] = None,
    max_results: int = 5,
) -> List[Dict[str, Any]]:
    """
    Retrieve real-world project ideas and capstones tailored for a technical skill.

    Args:
        skill: The technical skill (e.g., 'Apache Spark', 'Data Warehousing', 'ETL').
        level: Optional target experience level ('Fresher', 'Junior', 'Mid-Level', 'Senior').
        max_results: Maximum project ideas to return (default: 5).

    Returns:
        List of verified project specifications and architecture labs.
    """
    if not skill or not str(skill).strip():
        return []

    # 1. Search for project resource type
    projects = get_local_learning_resources(
        topic=skill.strip(),
        learner_level=level.strip() if level else None,
        resource_type="project",
        max_results=max(1, min(max_results, 10)),
    )

    # 2. If fewer projects found, include advanced practice labs
    if len(projects) < max_results:
        advanced_practice = get_local_learning_resources(
            topic=skill.strip(),
            difficulty="Hard",
            max_results=max_results - len(projects),
        )
        for p in advanced_practice:
            if p.resource_id not in [pr.resource_id for pr in projects]:
                projects.append(p)

    results = []
    for r in projects[:max_results]:
        results.append({
            "resource_id": r.resource_id,
            "skill": r.skill,
            "title": r.title,
            "description": r.description,
            "url": r.url,
            "difficulty": r.difficulty,
            "learner_level": r.learner_level,
            "estimated_minutes": r.estimated_minutes,
            "learning_objectives": r.learning_objectives,
        })
    return results


@mcp_server.tool()
def get_resource_details(resource_id: str) -> Dict[str, Any]:
    """
    Retrieve complete verified details and learning objectives for a specific resource ID.

    Args:
        resource_id: Unique identifier of the resource (e.g., 'python_001', 'spark_003').

    Returns:
        Full metadata dictionary for the resource, or an error payload if not found.
    """
    if not resource_id or not str(resource_id).strip():
        return {"error": "resource_id cannot be empty", "found": False}

    all_resources = load_all_learning_resources()
    target_id = resource_id.strip().lower()

    for r in all_resources:
        if r.resource_id.lower() == target_id:
            summary = _to_summary_dict(r)
            summary["found"] = True
            return summary

    return {
        "error": f"Resource with ID '{resource_id}' not found in verified catalog.",
        "found": False,
        "resource_id": resource_id,
    }


def get_server_instance() -> FastMCP:
    """Return the FastMCP server instance for in-process or stdio mounting."""
    return mcp_server


if __name__ == "__main__":
    # Allows starting this MCP server directly via `python -m mcp_layer.servers.learning_resources.server`
    mcp_server.run()
