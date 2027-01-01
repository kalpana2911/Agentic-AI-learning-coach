"""User profile parsing and validation tools."""
from typing import Dict, Any, List
from models.schemas import UserProfile


def validate_and_normalize_profile(data: Dict[str, Any]) -> UserProfile:
    """Validate raw dictionary data and return a normalized UserProfile instance."""
    raw_skills = data.get("current_skills", [])
    if isinstance(raw_skills, str):
        # Allow comma separated string input
        skills_list = [s.strip() for s in raw_skills.split(",") if s.strip()]
    else:
        skills_list = [str(s).strip() for s in raw_skills if str(s).strip()]

    return UserProfile(
        name=data.get("name", "Learner").strip(),
        current_skills=skills_list,
        experience_level=data.get("experience_level", "Fresher").strip(),
        target_role=data.get("target_role", "").strip(),
        study_hours_per_day=float(data.get("study_hours_per_day", 2.0)),
        target_duration_weeks=int(data.get("target_duration_weeks", 8)),
    )


def summarize_user_profile(profile: UserProfile) -> str:
    """Generate a readable textual summary of the user's profile."""
    skills_formatted = ", ".join(profile.current_skills) if profile.current_skills else "None specified"
    total_hours = profile.study_hours_per_day * 7 * profile.target_duration_weeks
    return (
        f"👤 Candidate: {profile.name}\n"
        f"🎯 Target Role: {profile.target_role}\n"
        f"📊 Experience Level: {profile.experience_level}\n"
        f"🛠️ Current Skills: {skills_formatted}\n"
        f"⏰ Study Commitment: {profile.study_hours_per_day} hrs/day (~{profile.study_hours_per_day * 7:.1f} hrs/week)\n"
        f"📅 Target Timeline: {profile.target_duration_weeks} weeks (Total Budget: ~{total_hours:.0f} hours)"
    )
