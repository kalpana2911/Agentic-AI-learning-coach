"""Automated tests for Resume Ingestion, Skill Extraction, and Role Compatibility."""
import io
import pytest
from tools.resume_tools import (
    extract_text_from_file,
    extract_skills_from_text,
    extract_candidate_metadata,
    calculate_role_compatibility,
    parse_resume,
    TECHNICAL_SKILL_LEXICON,
)
from models.schemas import ParsedResume, RoleMatchScore


SAMPLE_RESUME_TEXT = """
Rahul Sharma
Email: rahul.sharma@example.com | Phone: +1-555-123-4567
LinkedIn: linkedin.com/in/rahulsharma | GitHub: github.com/rahulsharma

Professional Summary:
Aspiring Data Engineer with 2 years of experience building data pipelines and ETL workflows.
Skilled in Python, SQL, PostgreSQL, Apache Spark, and Docker.

Education:
B.Tech in Computer Science and Engineering - 2020 to 2024

Technical Skills:
- Programming: Python, SQL, PostgreSQL
- Data Engineering: ETL, Apache Spark, PySpark, Data Modeling, Snowflake
- Tools & Cloud: Docker, Git, AWS S3, Apache Airflow

Work Experience:
Junior Data Engineer | DataCorp (2024 - Present)
- Developed and maintained automated ETL data pipelines using PySpark and PostgreSQL.
- Optimized analytical queries in Snowflake and scheduled DAGs using Apache Airflow.
"""


def test_extract_text_from_txt():
    """Test raw byte decoding for text files."""
    raw_bytes = SAMPLE_RESUME_TEXT.encode("utf-8")
    extracted = extract_text_from_file(raw_bytes, "resume.txt")
    assert "Rahul Sharma" in extracted
    assert "Apache Spark" in extracted


def test_extract_skills_zero_false_positives():
    """Verify that short tokens like 'r', 'c', 'git' do not trigger false substring matches."""
    text = "Experienced software engineer working with Docker, PySpark, Python, and SQL."
    skills = extract_skills_from_text(text)
    
    assert "Docker" in skills
    assert "Apache Spark" in skills
    assert "Python" in skills
    assert "SQL" in skills
    # Ensure no false positive on unrelated skills
    assert "Excel" not in skills
    assert "FastAPI" not in skills


def test_extract_candidate_metadata():
    """Test extraction of candidate name, email, phone, and experience level."""
    meta = extract_candidate_metadata(SAMPLE_RESUME_TEXT)
    
    assert "Rahul" in meta["name"]
    assert meta["email"] == "rahul.sharma@example.com"
    assert meta["phone"] is not None
    assert meta["experience_level"] in ("Fresher", "Junior (1-2 yrs)", "Mid-Level (3-5 yrs)")
    assert len(meta["education"]) > 0


def test_calculate_role_compatibility():
    """Test ranking of roles based on candidate skill set."""
    skills = ["Python", "SQL", "Apache Spark", "ETL", "Data Modeling", "Data Warehousing", "Docker", "Git"]
    scores = calculate_role_compatibility(skills)
    
    assert len(scores) >= 5
    # Data Engineer should be the top match
    assert scores[0].role_name == "Data Engineer"
    assert scores[0].match_percentage > 70.0
    assert "Python" in scores[0].matched_core_skills
    assert "Apache Spark" in scores[0].matched_core_skills


def test_parse_resume_end_to_end():
    """Test full parse_resume function returning validated ParsedResume schema."""
    parsed = parse_resume(raw_text=SAMPLE_RESUME_TEXT, use_llm=False)
    
    assert isinstance(parsed, ParsedResume)
    assert "Rahul" in parsed.name
    assert parsed.email == "rahul.sharma@example.com"
    assert "Python" in parsed.skills
    assert "SQL" in parsed.skills
    assert "Apache Spark" in parsed.skills
    assert parsed.recommended_role == "Data Engineer"
    assert len(parsed.role_match_scores) == 5
    assert len(parsed.summary) > 10


def test_empty_resume_handling():
    """Verify safe fallback on empty inputs."""
    parsed = parse_resume(raw_text="", use_llm=False)
    assert isinstance(parsed, ParsedResume)
    assert parsed.name == "Candidate"
    assert len(parsed.skills) > 0


def test_candidate_name_never_extracts_pdf_artifacts():
    """Verify candidate name extractor never extracts 'PDF17' or binary PDF stream headers."""
    raw_pdf_stream = "%PDF-1.7\n1 0 obj\n<< /Title (Confidential) >>\nendobj"
    meta = extract_candidate_metadata(raw_pdf_stream)
    assert meta["name"] != "PDF17"
    assert meta["name"] == "Candidate"


def test_candidate_name_all_caps():
    """Verify all-caps candidate names are cleanly parsed into Title Case."""
    text = "VIKRAM MALHOTRA\nvikram@engineering.com | +91 98765 43210\nSenior Backend Developer"
    meta = extract_candidate_metadata(text)
    assert meta["name"] == "Vikram Malhotra"


def test_candidate_name_explicit_label():
    """Verify names with explicit labels are extracted accurately."""
    text = "Curriculum Vitae\nCandidate Name: Anita Roy\nEmail: anita.roy@data.org\nSkills: Python, SQL"
    meta = extract_candidate_metadata(text)
    assert meta["name"] == "Anita Roy"


def test_candidate_name_email_fallback():
    """Verify email prefix fallback when no header name line is present."""
    text = "Contact: priya.nair@enterprise.com | +1 555-0199\nSummary: Data Analyst with 3 years experience."
    meta = extract_candidate_metadata(text)
    assert meta["name"] == "Priya Nair"


def test_multi_format_pdf_extraction():
    """Verify real PDF document generation and parsing without binary corruption."""
    from reportlab.pdfgen import canvas
    packet = io.BytesIO()
    can = canvas.Canvas(packet)
    can.drawString(50, 750, "David Miller")
    can.drawString(50, 730, "david.miller@dataforge.io | (555) 345-6789")
    can.drawString(50, 710, "Summary: Data Engineer with expertise in distributed big data pipelines.")
    can.drawString(50, 690, "Skills: Python, SQL, PostgreSQL, PySpark, Apache Airflow, Docker, AWS")
    can.save()
    packet.seek(0)
    pdf_bytes = packet.getvalue()

    parsed = parse_resume(file_bytes=pdf_bytes, filename="David_Miller.pdf", use_llm=False)
    assert parsed.name == "David Miller"
    assert "Python" in parsed.skills
    assert "PostgreSQL" in parsed.skills
    assert "PySpark" in parsed.skills
    assert "Docker" in parsed.skills
    assert "AWS" in parsed.skills
    assert parsed.recommended_role == "Data Engineer"


def test_multi_format_docx_extraction():
    """Verify real DOCX document generation and parsing."""
    import docx
    doc = docx.Document()
    doc.add_paragraph("Sarah Jenkins")
    doc.add_paragraph("sarah.jenkins@aimodels.net | +1 555-876-5432")
    doc.add_paragraph("AI and ML Specialist with 4 years experience.")
    doc.add_paragraph("Skills: Python, PyTorch, TensorFlow, Scikit-Learn, Pandas, Docker, FastAPI")
    docx_packet = io.BytesIO()
    doc.save(docx_packet)
    docx_packet.seek(0)
    docx_bytes = docx_packet.getvalue()

    parsed = parse_resume(file_bytes=docx_bytes, filename="Sarah_Jenkins.docx", use_llm=False)
    assert parsed.name == "Sarah Jenkins"
    assert "PyTorch" in parsed.skills
    assert "TensorFlow" in parsed.skills
    assert "FastAPI" in parsed.skills
    assert "Pandas" in parsed.skills
    # Ensure 'Jenkins' was NOT falsely added to skills just because of the candidate's last name
    assert "Jenkins" not in parsed.skills
    assert parsed.recommended_role == "ML Engineer"


def test_broad_technical_skills_extraction():
    """Verify extraction across languages, databases, web, cloud, and AI tools."""
    text = """
    Alex Mercer
    alex@tech.io
    Core Skills:
    Languages: Python, Go, TypeScript, C++
    Web Frameworks: FastAPI, React, Node.js, GraphQL
    Databases: PostgreSQL, MongoDB, Redis, Snowflake
    Cloud & DevOps: AWS, Kubernetes, Terraform, CI/CD
    AI & ML: PyTorch, LangChain, ChromaDB, RAG Systems
    """
    skills = extract_skills_from_text(text, candidate_name="Alex Mercer")
    expected = [
        "Python", "Go", "TypeScript", "C++",
        "FastAPI", "React", "Node.js", "GraphQL",
        "PostgreSQL", "MongoDB", "Redis", "Snowflake",
        "AWS", "Kubernetes", "Terraform", "CI/CD",
        "PyTorch", "LangChain", "ChromaDB", "RAG Systems"
    ]
    for exp in expected:
        assert exp in skills, f"Expected '{exp}' to be in extracted skills: {skills}"


def test_role_compatibility_recalculation_with_rich_skills():
    """Verify that specific technical skills accurately satisfy role competencies."""
    # Candidate with modern backend stack
    skills = ["Python", "PostgreSQL", "FastAPI", "Redis", "Docker", "Git", "CI/CD"]
    scores = calculate_role_compatibility(skills)
    assert scores[0].role_name == "Backend Developer"
    assert "Python" in scores[0].matched_core_skills
    assert "SQL" in scores[0].matched_core_skills
    assert "Database Design" in scores[0].matched_core_skills
    assert "REST APIs" in scores[0].matched_core_skills
    assert "Redis / Caching" in scores[0].matched_additional_skills
    assert "CI/CD" in scores[0].matched_additional_skills


def test_fresher_experience_is_strictly_zero_years():
    """Verify that a candidate classified as a Fresher always has exactly 0.0 years experience."""
    fresher_resume = """
    Mattamadugu Kalpana
    mattamadugukalpana@gmail.com | +91 93900 79363
    
    Professional Summary:
    Motivated Computer Science Engineering student with strong interest in software development.
    Seeking an entry-level opportunity in the IT industry.
    
    Experience:
    FDE Consultant — Wysele Technologies (July 2026 - Present)
    Undergoing hands-on training in AI/ML deployment.
    
    Technical Skills:
    Python, SQL, HTML, CSS, JavaScript, Git, Power BI, Excel
    
    Education:
    BTech in CSE — Vignan Institute of Technology (2022 - 2026)
    Intermediate in MPC — Narayana Junior College (2020 - 2022)
    SSC — Bhashyam High School (2019 - 2020)
    """
    parsed = parse_resume(raw_text=fresher_resume, use_llm=False)
    assert parsed.name == "Mattamadugu Kalpana"
    assert parsed.experience_level == "Fresher"
    assert parsed.experience_years == 0.0
    assert "0.0 years of experience (Fresher)" in parsed.summary


def test_resume_with_missing_experience_information():
    """Verify that a resume without experience section or fresher keywords reports Not Available."""
    resume_without_exp = """
    Aarav Patel
    aarav.patel@example.com | +91 98765 12345

    Technical Skills:
    Python, SQL, PostgreSQL, Docker, Git

    Education:
    B.Tech in Information Technology - 2024
    """
    meta = extract_candidate_metadata(resume_without_exp)
    assert meta["experience_level"] == "Not Available"
    assert meta["experience_years"] == 0.0

    parsed = parse_resume(raw_text=resume_without_exp, use_llm=False)
    assert parsed.name == "Aarav Patel"
    assert parsed.experience_level == "Not Available"
    assert "experience information not specified" in parsed.summary.lower()


