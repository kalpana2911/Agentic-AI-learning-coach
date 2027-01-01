"""Skill analysis and curated role requirement tools."""
from typing import Dict, Any, List, Optional
from utils.helpers import load_roles_data
from models.schemas import RoleRequirement, SkillItem, SkillGapAnalysis
from tools.learning_tools import canonicalize_skill


def validate_role_structure(role_name: str, role_data: Dict[str, Any]) -> None:
    """
    Validate that a role's requirement dictionary contains all mandatory keys
    and that all skill dependencies reference valid, declared skills.

    Raises:
        ValueError: If any validation rule is violated.
    """
    required_keys = ["core_skills", "additional_skills", "learning_order", "skill_dependencies"]
    for key in required_keys:
        if key not in role_data:
            raise ValueError(f"Role '{role_name}' is missing required key: '{key}'")
        if not isinstance(role_data[key], (list, dict)):
            raise ValueError(f"Role '{role_name}' key '{key}' must be a list or dict")

    core_skills = role_data.get("core_skills", [])
    additional_skills = role_data.get("additional_skills", [])
    learning_order = role_data.get("learning_order", [])
    skill_dependencies = role_data.get("skill_dependencies", {})

    if not isinstance(core_skills, list) or len(core_skills) == 0:
        raise ValueError(f"Role '{role_name}' must have a non-empty list of 'core_skills'")

    if not isinstance(additional_skills, list):
        raise ValueError(f"Role '{role_name}' 'additional_skills' must be a list")

    if not isinstance(learning_order, list) or len(learning_order) == 0:
        raise ValueError(f"Role '{role_name}' must have a non-empty list of 'learning_order'")

    if not isinstance(skill_dependencies, dict):
        raise ValueError(f"Role '{role_name}' 'skill_dependencies' must be a dictionary")

    # Complete list of skills declared for this role
    all_declared_skills = set(core_skills + additional_skills)

    # Validate that every skill in dependencies exists in the role's skill set
    for skill, deps in skill_dependencies.items():
        if skill not in all_declared_skills:
            raise ValueError(
                f"Role '{role_name}': dependency key skill '{skill}' is not in declared skills list."
            )
        if not isinstance(deps, list):
            raise ValueError(
                f"Role '{role_name}': dependencies for '{skill}' must be a list."
            )
        for dep in deps:
            if dep not in all_declared_skills:
                raise ValueError(
                    f"Role '{role_name}': prerequisite '{dep}' for skill '{skill}' is not in declared skills list."
                )


def validate_all_roles(filepath: Optional[str] = None) -> None:
    """Validate all roles present in the roles knowledge base."""
    roles = load_roles_data(filepath)
    if not roles:
        raise ValueError("Roles knowledge base is empty or could not be loaded.")
    for role_name, role_data in roles.items():
        validate_role_structure(role_name, role_data)


def get_role_requirements(role: str, filepath: Optional[str] = None) -> Dict[str, Any]:
    """
    Deterministic retrieval of curated role requirements from local dataset.

    Args:
        role: The name of the target role (e.g., 'Data Engineer').
        filepath: Optional path to roles.json file.

    Returns:
        Dict[str, Any]: Curated requirements containing core_skills, additional_skills,
                       learning_order, and skill_dependencies.

    Raises:
        ValueError: If the role is unknown or missing from roles.json, or if requirements are invalid.
    """
    if not role or not role.strip():
        raise ValueError("Role name cannot be empty.")

    roles = load_roles_data(filepath)
    if not roles:
        raise ValueError("Roles knowledge base is empty or could not be loaded.")

    target = role.strip().lower()
    matched_role_name: Optional[str] = None
    matched_role_data: Optional[Dict[str, Any]] = None

    for name, data in roles.items():
        if name.strip().lower() == target:
            matched_role_name = name
            matched_role_data = data
            break

    if not matched_role_data or not matched_role_name:
        available_roles = list(roles.keys())
        raise ValueError(
            f"Role '{role}' not found in curated roles knowledge base. "
            f"Available roles: {', '.join(available_roles)}"
        )

    # Validate the structure before returning
    validate_role_structure(matched_role_name, matched_role_data)

    return matched_role_data


def retrieve_curated_role_requirements(target_role: str) -> Optional[RoleRequirement]:
    """
    Helper adapter to return structured RoleRequirement model.
    """
    try:
        role_data = get_role_requirements(target_role)
    except ValueError:
        return None

    core_skills = role_data.get("core_skills", [])
    additional_skills = role_data.get("additional_skills", [])
    dependencies = role_data.get("skill_dependencies", {})

    skills: List[SkillItem] = []
    for skill_name in core_skills:
        skills.append(
            SkillItem(
                name=skill_name,
                category="Core Competency",
                importance="Must-Have",
                priority=1,
                dependencies=dependencies.get(skill_name, []),
            )
        )
    for skill_name in additional_skills:
        skills.append(
            SkillItem(
                name=skill_name,
                category="Additional Skill",
                importance="Good-to-Have",
                priority=2,
                dependencies=dependencies.get(skill_name, []),
            )
        )

    return RoleRequirement(
        role_id=target_role.lower().replace(" ", "_"),
        role_name=target_role,
        description=f"Curated requirements for {target_role}",
        prerequisites=[],
        required_skills=skills,
    )


def calculate_skill_gaps(current_skills: List[str], role_req: RoleRequirement) -> SkillGapAnalysis:
    """
    Compare user skills against role requirements to identify missing skills,
    satisfied skills, dependencies, and prioritized learning needs.
    """
    user_skills_normalized = {canonicalize_skill(s).strip().lower() for s in current_skills if s and s.strip()}
    
    matched: List[str] = []
    missing: List[str] = []
    
    # Sort role skills by priority
    sorted_skills = sorted(role_req.required_skills, key=lambda s: s.priority)

    for skill in sorted_skills:
        skill_canonical = canonicalize_skill(skill.name).strip().lower()
        if skill_canonical in user_skills_normalized:
            matched.append(skill.name)
        else:
            missing.append(skill.name)

    total_skills_count = len(role_req.required_skills)
    ready_percentage = (len(matched) / total_skills_count * 100.0) if total_skills_count > 0 else 0.0

    priority_ordered = [s.name for s in sorted_skills if s.name in missing]

    summary = (
        f"You have satisfied {len(matched)} of {total_skills_count} required skills "
        f"({ready_percentage:.1f}% role readiness). "
        f"Identified {len(missing)} key skill gaps to address for '{role_req.role_name}'."
    )

    return SkillGapAnalysis(
        target_role=role_req.role_name,
        matched_skills=matched,
        missing_skills=missing,
        partial_skills=[],
        priority_skills=priority_ordered,
        ready_percentage=ready_percentage,
        summary=summary,
    )
