"""Job Description Matching, ATS Keyword Optimization, and STAR Bullet Generation Tools."""
import re
from typing import Dict, Any, List, Optional, Tuple, Set

from models.schemas import JobDescriptionMatch, STARBulletSuggestion
from tools.skill_tools import get_role_requirements
from tools.learning_tools import canonicalize_skill
from tools.resume_tools import extract_skills_from_text


COMMON_ATS_KEYWORDS = [
    "Agile", "Scrum", "CI/CD", "Git", "REST APIs", "Microservices",
    "Cloud Architecture", "Unit Testing", "Scalability", "High Availability",
    "Distributed Systems", "Performance Optimization", "Data Governance",
    "Containerization", "Code Review", "Cross-functional Collaboration",
    "Production Deployment", "Object-Oriented Programming", "Design Patterns",
    "Monitoring & Logging", "ETL Pipelines", "Data Modeling", "Automation"
]

CURATED_STAR_TEMPLATES: Dict[str, Dict[str, str]] = {
    "PySpark": {
        "situation": "Legacy single-node batch processing jobs were bottlenecking daily analytics with 6+ hours runtime.",
        "task": "Migrate and optimize heavy data transformations to a scalable distributed computing framework.",
        "action": "Engineered distributed PySpark transformation pipelines on Apache Spark with custom partition pruning and broadcast joins.",
        "result": "Reduced batch pipeline execution latency by 68% and enabled real-time processing of 250M+ daily events.",
    },
    "Spark": {
        "situation": "High-volume clickstream logs exceeded single-server ingestion throughput, causing data pipeline delays.",
        "task": "Design a resilient, fault-tolerant distributed streaming and batch aggregation system.",
        "action": "Built scalable Apache Spark batch processing jobs using Spark SQL and DataFrame optimizations on a 16-node cluster.",
        "result": "Cut daily ingestion time from 4.5 hours to 45 minutes while achieving 99.9% pipeline reliability.",
    },
    "Airflow": {
        "situation": "Uncoordinated cron jobs resulted in silent dependency failures and unmonitored data ingestion outages.",
        "task": "Establish a centralized workflow orchestration platform with automated failure retries and alerting.",
        "action": "Developed modular, parameterized Apache Airflow DAGs with custom Slack webhook alerts, automated SLA checks, and retry policies.",
        "result": "Eliminated manual intervention across 40+ production ETL pipelines and reduced MTTR (mean time to resolution) by 55%.",
    },
    "Kafka": {
        "situation": "Monolithic batch transfers caused multi-hour data latency between transactional databases and the analytics warehouse.",
        "task": "Implement an asynchronous event-driven streaming backbone for real-time telemetry.",
        "action": "Configured Apache Kafka event topics with multi-broker replication, Schema Registry validation, and consumer group scaling.",
        "result": "Achieved sub-second data streaming latency across 1.2M events/minute with zero data loss.",
    },
    "Docker": {
        "situation": "Inconsistent development and staging environments caused frequent deployment failures and 'works on my machine' defects.",
        "task": "Standardize local development and production container packaging across engineering teams.",
        "action": "Authored multi-stage Dockerfiles and Docker Compose orchestration manifests optimizing image size from 1.2GB down to 180MB.",
        "result": "Accelerated developer onboarding from 3 days to under 1 hour and eliminated 95% of environment mismatch deployment errors.",
    },
    "Kubernetes": {
        "situation": "Microservices experienced unpredictable downtime and manual scaling delays during peak promotional traffic spikes.",
        "task": "Containerize microservices and deploy automated horizontal pod autoscaling in production.",
        "action": "Implemented Kubernetes deployment manifests with Horizontal Pod Autoscaling (HPA), liveness/readiness probes, and Helm charts.",
        "result": "Maintained 99.99% service availability during a 4x traffic surge while optimizing cloud cluster compute costs by 28%.",
    },
    "AWS": {
        "situation": "On-premise infrastructure lacked automated backups and could not dynamically scale with growing data volumes.",
        "task": "Architect a secure, highly available cloud analytics data lake on AWS.",
        "action": "Deployed serverless infrastructure leveraging AWS S3, Glue, Lambda, and IAM least-privilege security policies with Terraform.",
        "result": "Reduced monthly infrastructure overhead by 35% while ensuring SOC2-compliant encryption at rest and in transit.",
    },
    "Data Warehousing": {
        "situation": "Transactional MySQL database was buckling under heavy ad-hoc BI analytics queries, degrading user transaction speeds.",
        "task": "Design and build an enterprise analytical data warehouse optimized for complex OLAP aggregation.",
        "action": "Architected a dimensional star-schema data warehouse in Snowflake/BigQuery with partitioned fact and dimension tables.",
        "result": "Sped up executive BI dashboard rendering by 12x and offloaded 100% of analytical query load from the operational database.",
    },
    "Data Modeling": {
        "situation": "Ad-hoc table structures caused redundant data duplication and confusing join queries for downstream analytics.",
        "task": "Normalize core transactional models and construct dimensional star schemas for enterprise reporting.",
        "action": "Constructed standardized Kimball star schemas with slowly changing dimensions (SCD Type 2) and surrogate keys.",
        "result": "Decreased reporting query complexity by 40% and improved cross-department data consistency.",
    },
    "FastAPI": {
        "situation": "Legacy synchronous API endpoints suffered high response latency under concurrent ML inference requests.",
        "task": "Develop a lightweight, high-performance asynchronous REST microservice for low-latency model inference.",
        "action": "Built asynchronous REST APIs using FastAPI with Pydantic schema validation, JWT auth, and OpenAPI documentation.",
        "result": "Handled 1,500+ requests/second at sub-20ms p95 latency while reducing server CPU utilization by 40%.",
    },
    "PostgreSQL": {
        "situation": "Complex analytics queries experienced severe bottlenecks due to lack of indexing and unoptimized table scans.",
        "task": "Optimize relational database performance, indexing strategies, and connection pooling.",
        "action": "Refactored queries using composite B-tree and GIN indexes, EXPLAIN ANALYZE tuning, and PgBouncer connection pooling.",
        "result": "Reduced median query response time from 3.2s to 45ms and increased database throughput by 4x.",
    },
    "Machine Learning": {
        "situation": "Customer churn was only detected after account cancellation, leading to a 14% annual revenue loss.",
        "task": "Develop and deploy an end-to-end predictive customer churn classification model.",
        "action": "Trained XGBoost and Random Forest classifiers with Scikit-learn, optimizing hyper-parameters via 5-fold cross-validation.",
        "result": "Achieved 89% precision and 0.92 ROC-AUC, enabling retention teams to proactively save $450K in recurring ARR.",
    },
    "CI/CD": {
        "situation": "Manual FTP/SSH deployments led to frequent release bugs and prolonged rollback cycles.",
        "task": "Automate continuous integration and continuous deployment pipelines for zero-downtime releases.",
        "action": "Configured GitHub Actions CI/CD workflows executing automated linting, unit tests, Docker builds, and automated staging deploys.",
        "result": "Cut deployment release cycles from bi-weekly to daily with 100% automated test coverage gatekeeping.",
    },
    "GraphQL": {
        "situation": "Mobile clients suffered from over-fetching and multiple waterfall network requests on REST endpoints.",
        "task": "Implement a flexible GraphQL API layer unifying data across multiple backend microservices.",
        "action": "Designed a unified Apollo GraphQL schema with DataLoader batching to eliminate N+1 query bottlenecks.",
        "result": "Reduced mobile network payload size by 62% and halved initial screen loading times.",
    },
    "Redis": {
        "situation": "High database read contention on frequently requested user session and leaderboard queries.",
        "task": "Introduce an in-memory caching tier to alleviate primary database load.",
        "action": "Implemented a Redis cache-aside caching pattern with TTL expiration policies and distributed lock synchronization.",
        "result": "Reduced primary database read IOPS by 75% and achieved sub-5ms response times for top endpoints.",
    }
}


def parse_job_description(jd_text: str) -> Dict[str, Any]:
    """
    Parse job description text to extract job title, required skills, preferred skills,
    and ATS keywords.
    """
    if not jd_text or not jd_text.strip():
        return {
            "job_title": "Target Position",
            "company_name": None,
            "required_skills": [],
            "preferred_skills": [],
            "ats_keywords": [],
        }

    lines = [line.strip() for line in jd_text.strip().splitlines() if line.strip()]
    
    # 1. Infer Job Title
    job_title = "Target Position"
    title_regex = re.compile(
        r"(?:Job Title|Position|Role|Looking for(?: an?)?|Hiring(?: for)?)\s*[:\-]?\s*([A-Za-z0-9\s\/\+\#\-]+)",
        re.IGNORECASE
    )
    for line in lines[:8]:
        match = title_regex.search(line)
        if match:
            cand_title = match.group(1).strip()
            if 3 < len(cand_title) < 60:
                job_title = cand_title
                break
        for known_role in ["Data Engineer", "Data Scientist", "Machine Learning Engineer", "ML Engineer", "Backend Developer", "DevOps Engineer", "AI Engineer", "Software Engineer", "Full Stack Developer"]:
            if known_role.lower() in line.lower():
                job_title = line[:60]
                break
        if job_title != "Target Position":
            break

    # 2. Section Partitioning (Required vs Preferred)
    req_parts = []
    pref_parts = []

    sections = re.split(r"\n\s*(?=(?:Requirements?|Qualifications?|Responsibilities?|What You'll Need|Must Have|Required Skills?|Preferred Qualifications?|Nice to Have|Bonus Points?|What We Look For)\b)", jd_text, flags=re.IGNORECASE)

    for sec in sections:
        sec_header = sec.split("\n", 1)[0].lower()
        if any(h in sec_header for h in ["preferred", "nice to have", "bonus", "plus", "desirable"]):
            pref_parts.append(sec)
        elif any(h in sec_header for h in ["require", "qualification", "must have", "what you'll need", "look for", "responsibilit"]):
            req_parts.append(sec)
        else:
            req_parts.append(sec)

    required_text = "\n".join(req_parts) if req_parts else jd_text
    preferred_text = "\n".join(pref_parts)

    # 3. Extract Skills
    all_extracted_skills = extract_skills_from_text(jd_text)
    if pref_parts:
        pref_skills = extract_skills_from_text(preferred_text)
        pref_canon = {canonicalize_skill(s) for s in pref_skills}
        req_skills = [s for s in all_extracted_skills if canonicalize_skill(s) not in pref_canon]
        pref_clean = [s for s in pref_skills if canonicalize_skill(s) not in {canonicalize_skill(r) for r in req_skills}]
    else:
        req_skills = all_extracted_skills
        pref_clean = []

    # 4. Extract ATS Keywords
    found_ats_keywords = []
    for kw in COMMON_ATS_KEYWORDS:
        pattern = rf"(?<!\w){re.escape(kw)}(?!\w)"
        if re.search(pattern, jd_text, re.IGNORECASE):
            found_ats_keywords.append(kw)

    return {
        "job_title": job_title,
        "company_name": None,
        "required_skills": req_skills,
        "preferred_skills": pref_clean,
        "ats_keywords": found_ats_keywords,
    }


def generate_star_bullet_suggestions(
    missing_skills: List[str],
    target_role: str = "Data Engineer"
) -> List[STARBulletSuggestion]:
    """
    Generate tailored STAR-method resume bullet points for skills missing from candidate's profile.
    """
    suggestions: List[STARBulletSuggestion] = []
    
    for skill in missing_skills:
        canon = canonicalize_skill(skill)
        template = CURATED_STAR_TEMPLATES.get(canon)
        if not template:
            # Fallback dynamic template
            template = {
                "situation": f"Engineering initiatives required production adoption of {skill} to scale system reliability.",
                "task": f"Architect and implement production-grade modules leveraging {skill}.",
                "action": f"Designed and deployed standardized {skill} implementations with comprehensive unit testing and CI/CD automation.",
                "result": f"Improved team development velocity by 30% and achieved 99.9% operational uptime.",
            }

        full_bullet = f"{template['action']} {template['result']}"
        suggestions.append(STARBulletSuggestion(
            skill=skill,
            situation=template["situation"],
            task=template["task"],
            action=template["action"],
            result=template["result"],
            full_bullet=full_bullet,
        ))

    return suggestions


def match_resume_to_jd(
    user_skills: List[str],
    jd_text: str,
    target_role: str = "Data Engineer"
) -> JobDescriptionMatch:
    """
    Deterministically compare candidate skills with job description requirements,
    calculating match percentage, ATS optimization feedback, and STAR bullet recommendations.
    """
    parsed_jd = parse_job_description(jd_text)
    user_canon_set = {canonicalize_skill(s) for s in user_skills if s.strip()}

    req_skills = parsed_jd["required_skills"]
    pref_skills = parsed_jd["preferred_skills"]

    matched_skills = []
    missing_req = []
    missing_pref = []

    for s in req_skills:
        if canonicalize_skill(s) in user_canon_set:
            matched_skills.append(s)
        else:
            missing_req.append(s)

    for s in pref_skills:
        if canonicalize_skill(s) in user_canon_set:
            if s not in matched_skills:
                matched_skills.append(s)
        else:
            missing_pref.append(s)

    # Calculate Weighted Match Percentage
    # Required skills weight = 75%, Preferred skills weight = 25%
    total_req = len(req_skills)
    total_pref = len(pref_skills)

    if total_req + total_pref == 0:
        match_pct = 0.0
    elif total_pref == 0:
        match_pct = (len(req_skills) - len(missing_req)) / total_req * 100.0
    elif total_req == 0:
        match_pct = (len(pref_skills) - len(missing_pref)) / total_pref * 100.0
    else:
        req_score = (total_req - len(missing_req)) / total_req
        pref_score = (total_pref - len(missing_pref)) / total_pref
        match_pct = (req_score * 75.0) + (pref_score * 25.0)

    match_pct = round(max(0.0, min(100.0, match_pct)), 1)

    # ATS Keyword Gap Analysis
    ats_keywords_in_jd = parsed_jd["ats_keywords"]
    missing_ats = []
    for kw in ats_keywords_in_jd:
        kw_canon = canonicalize_skill(kw)
        if kw_canon not in user_canon_set and kw.lower() not in {s.lower() for s in user_skills}:
            missing_ats.append(kw)

    # ATS Score calculation (70% skill match + 30% ATS keywords present)
    if ats_keywords_in_jd:
        ats_kw_rate = (len(ats_keywords_in_jd) - len(missing_ats)) / len(ats_keywords_in_jd)
    else:
        ats_kw_rate = 1.0
    ats_score = round((match_pct * 0.7) + (ats_kw_rate * 30.0), 1)

    # ATS Recommendations
    ats_recommendations = []
    if missing_req:
        ats_recommendations.append(f"Add critical missing skills to your Skills section: {', '.join(missing_req[:4])}.")
    if missing_ats:
        ats_recommendations.append(f"Incorporate industry ATS keywords in your experience summaries: {', '.join(missing_ats[:4])}.")
    if match_pct < 60.0:
        ats_recommendations.append("Tailor your summary statement to mirror the specific terminology used in the job requirements.")
    else:
        ats_recommendations.append("Strong keyword density. Ensure metrics and impact numbers are front-loaded in bullet points.")

    # Generate STAR bullet points for top missing skills
    star_bullets = generate_star_bullet_suggestions(missing_req[:5], target_role=target_role)

    return JobDescriptionMatch(
        job_title=parsed_jd["job_title"],
        company_name=parsed_jd["company_name"],
        match_percentage=match_pct,
        matched_skills=matched_skills,
        missing_required_skills=missing_req,
        missing_preferred_skills=missing_pref,
        ats_score=ats_score,
        ats_missing_keywords=missing_ats,
        ats_recommendations=ats_recommendations,
        star_bullet_suggestions=star_bullets,
    )
