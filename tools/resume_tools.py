"""Resume ingestion, text extraction, skill parsing, and role compatibility scoring tools."""
import io
import os
import re
import zipfile
import xml.etree.ElementTree as ET
from typing import Dict, Any, List, Optional, Tuple, Set

from models.schemas import ParsedResume, RoleMatchScore
from tools.learning_tools import canonicalize_skill, SKILL_ALIASES
from utils.helpers import load_roles_data


# ============================================================================
# 1. Comprehensive Technical Skill Lexicon with Canonical Nomenclatures
# ============================================================================
TECHNICAL_SKILL_LEXICON: Dict[str, str] = {
    # Programming Languages
    "python": "Python",
    "python3": "Python",
    "py": "Python",
    "sql": "SQL",
    "structured query language": "SQL",
    "java": "Java",
    "c++": "C++",
    "cpp": "C++",
    "c#": "C#",
    "csharp": "C#",
    "javascript": "JavaScript",
    "js": "JavaScript",
    "typescript": "TypeScript",
    "ts": "TypeScript",
    "golang": "Go",
    "go": "Go",
    "rust": "Rust",
    "ruby": "Ruby",
    "php": "PHP",
    "scala": "Scala",
    "kotlin": "Kotlin",
    "r": "R",
    "swift": "Swift",
    "dart": "Dart",
    "bash": "Bash",
    "shell": "Shell",
    "powershell": "PowerShell",
    "html": "HTML",
    "html5": "HTML",
    "css": "CSS",
    "css3": "CSS",
    "sass": "Sass",
    "scss": "SCSS",
    "pl/sql": "PL/SQL",
    "plsql": "PL/SQL",
    "tsql": "T-SQL",
    "t-sql": "T-SQL",

    # Web & Backend Frameworks
    "fastapi": "FastAPI",
    "flask": "Flask",
    "django": "Django",
    "react": "React",
    "react.js": "React",
    "reactjs": "React",
    "next.js": "Next.js",
    "nextjs": "Next.js",
    "vue": "Vue.js",
    "vue.js": "Vue.js",
    "vuejs": "Vue.js",
    "angular": "Angular",
    "angularjs": "Angular",
    "node.js": "Node.js",
    "nodejs": "Node.js",
    "node": "Node.js",
    "express": "Express.js",
    "express.js": "Express.js",
    "expressjs": "Express.js",
    "spring": "Spring Boot",
    "spring boot": "Spring Boot",
    "asp.net": "ASP.NET",
    ".net": ".NET",
    ".net core": ".NET Core",
    "dotnet": ".NET",
    "ruby on rails": "Ruby on Rails",
    "rails": "Ruby on Rails",
    "nestjs": "NestJS",
    "svelte": "Svelte",
    "jquery": "jQuery",
    "bootstrap": "Bootstrap",
    "tailwind": "Tailwind CSS",
    "tailwind css": "Tailwind CSS",
    "graphql": "GraphQL",
    "rest apis": "REST APIs",
    "rest api": "REST APIs",
    "restful": "REST APIs",
    "restful apis": "REST APIs",
    "api design": "REST APIs",
    "grpc": "gRPC",
    "websockets": "WebSockets",

    # Databases & Storage
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "mysql": "MySQL",
    "sqlite": "SQLite",
    "mongodb": "MongoDB",
    "mongo": "MongoDB",
    "redis": "Redis",
    "cassandra": "Cassandra",
    "dynamodb": "DynamoDB",
    "oracle": "Oracle",
    "mariadb": "MariaDB",
    "neo4j": "Neo4j",
    "elasticsearch": "Elasticsearch",
    "snowflake": "Snowflake",
    "bigquery": "BigQuery",
    "redshift": "Amazon Redshift",
    "amazon redshift": "Amazon Redshift",
    "clickhouse": "ClickHouse",
    "firebase": "Firebase",
    "supabase": "Supabase",
    "couchbase": "Couchbase",
    "memcached": "Memcached",
    "nosql": "NoSQL",
    "database design": "Database Design",
    "schema design": "Database Design",
    "rdbms": "Database Design",

    # Data Engineering & Big Data
    "etl": "ETL",
    "elt": "ETL",
    "dbt": "dbt",
    "data pipeline": "ETL",
    "data pipelines": "ETL",
    "data extraction": "ETL",
    "apache spark": "Apache Spark",
    "spark": "Apache Spark",
    "pyspark": "PySpark",
    "spark sql": "Spark SQL",
    "spark streaming": "Spark Streaming",
    "apache kafka": "Apache Kafka",
    "kafka": "Apache Kafka",
    "apache airflow": "Apache Airflow",
    "airflow": "Apache Airflow",
    "prefect": "Apache Airflow",
    "dagster": "Dagster",
    "data modeling": "Data Modeling",
    "dimensional modeling": "Data Modeling",
    "star schema": "Data Modeling",
    "snowflake schema": "Data Modeling",
    "data warehousing": "Data Warehousing",
    "data warehouse": "Data Warehousing",
    "data lake": "Data Lake",
    "hadoop": "Apache Hadoop",
    "apache hadoop": "Apache Hadoop",
    "hive": "Apache Hive",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "polars": "Polars",
    "dask": "Dask",
    "apache flink": "Apache Flink",
    "flink": "Apache Flink",

    # Cloud Technologies & Infrastructure
    "aws": "AWS",
    "amazon web services": "AWS",
    "azure": "Azure",
    "microsoft azure": "Azure",
    "gcp": "GCP",
    "google cloud": "GCP",
    "google cloud platform": "GCP",
    "cloud fundamentals": "Cloud Fundamentals",
    "cloud computing": "Cloud Fundamentals",
    "terraform": "Terraform",
    "ansible": "Ansible",
    "serverless": "Serverless",
    "cloudformation": "CloudFormation",
    "lambda": "AWS Lambda",
    "aws lambda": "AWS Lambda",
    "s3": "AWS S3",
    "ec2": "AWS EC2",

    # DevOps, Containers & CI/CD
    "docker": "Docker",
    "docker compose": "Docker Compose",
    "containers": "Docker",
    "containerization": "Docker",
    "kubernetes": "Kubernetes",
    "k8s": "Kubernetes",
    "helm": "Helm",
    "jenkins": "Jenkins",
    "github actions": "GitHub Actions",
    "gitlab ci": "GitLab CI",
    "ci/cd": "CI/CD",
    "cicd": "CI/CD",
    "continuous integration": "CI/CD",
    "linux": "Linux",
    "unix": "Unix",
    "nginx": "Nginx",
    "apache http server": "Apache",
    "apache web server": "Apache",
    "apache httpd": "Apache",
    "microservices": "Microservices",

    # Machine Learning & AI
    "machine learning": "Machine Learning",
    "machine learning algorithms": "Machine Learning Algorithms",
    "ml": "Machine Learning",
    "deep learning": "Deep Learning",
    "scikit-learn": "Scikit-Learn",
    "sklearn": "Scikit-Learn",
    "pytorch": "PyTorch",
    "tensorflow": "TensorFlow",
    "tf": "TensorFlow",
    "keras": "Keras",
    "xgboost": "XGBoost",
    "lightgbm": "LightGBM",
    "catboost": "CatBoost",
    "random forest": "Random Forest",
    "linear regression": "Machine Learning",
    "logistic regression": "Machine Learning",
    "neural networks": "Deep Learning",
    "cnn": "Deep Learning",
    "rnn": "Deep Learning",
    "lstm": "Deep Learning",
    "opencv": "OpenCV",
    "hugging face": "Hugging Face",
    "huggingface": "Hugging Face",
    "transformers": "Transformers",
    "nlp": "NLP",
    "natural language processing": "NLP",
    "computer vision": "Computer Vision",
    "large language models": "Large Language Models",
    "llms": "Large Language Models",
    "llm": "Large Language Models",
    "generative ai": "Generative AI",
    "genai": "Generative AI",
    "openai": "OpenAI",
    "gpt": "GPT",
    "prompt engineering": "Prompt Engineering",
    "rag systems": "RAG Systems",
    "rag": "RAG Systems",
    "retrieval augmented generation": "RAG Systems",
    "retrieval-augmented generation": "RAG Systems",
    "langchain": "LangChain",
    "langgraph": "LangGraph",
    "langchain / langgraph": "LangChain / LangGraph",
    "llamaindex": "LlamaIndex",
    "ollama": "Ollama",
    "mlops": "MLOps",
    "mlflow": "MLflow",
    "kubeflow": "Kubeflow",
    "model deployment": "Model Deployment",
    "sagemaker": "Cloud AI Platforms",
    "vertex ai": "Cloud AI Platforms",
    "cloud ai platforms": "Cloud AI Platforms",

    # Vector Databases
    "vector databases": "Vector Databases",
    "vector database": "Vector Databases",
    "chromadb": "ChromaDB",
    "chroma": "ChromaDB",
    "pinecone": "Pinecone",
    "faiss": "FAISS",
    "weaviate": "Weaviate",
    "qdrant": "Qdrant",
    "milvus": "Milvus",

    # Analytics, BI & Statistics
    "excel": "Excel",
    "ms excel": "Excel",
    "advanced excel": "Excel",
    "vlookup": "Excel",
    "pivot tables": "Excel",
    "power bi": "Power BI",
    "power bi / tableau": "Power BI / Tableau",
    "powerbi": "Power BI",
    "tableau": "Tableau",
    "looker": "Looker",
    "data visualization": "Data Visualization",
    "visualization": "Data Visualization",
    "matplotlib": "Matplotlib",
    "seaborn": "Seaborn",
    "plotly": "Plotly",
    "exploratory data analysis": "Exploratory Data Analysis",
    "eda": "Exploratory Data Analysis",
    "statistics": "Statistics",
    "statistical modeling": "Statistics",
    "inferential statistics": "Statistics",
    "descriptive statistics": "Statistics",
    "linear algebra": "Linear Algebra & Statistics",
    "linear algebra & statistics": "Linear Algebra & Statistics",
    "a/b testing": "A/B Testing",
    "ab testing": "A/B Testing",
    "hypothesis testing": "A/B Testing",
    "business metrics": "Business Metrics",
    "kpi": "Business Metrics",
    "kpis": "Business Metrics",
    "business intelligence": "Business Metrics",

    # Software Engineering, Architecture & Testing
    "git": "Git",
    "github": "GitHub",
    "gitlab": "GitLab",
    "bitbucket": "Bitbucket",
    "jira": "JIRA",
    "agile": "Agile",
    "scrum": "Scrum",
    "unit testing": "Unit Testing",
    "pytest": "Pytest",
    "junit": "JUnit",
    "tdd": "TDD",
    "oop": "Object-Oriented Programming",
    "object-oriented programming": "Object-Oriented Programming",
    "system design": "System Design",
    "data structures": "Data Structures & Algorithms",
    "algorithms": "Data Structures & Algorithms",
    "dsa": "Data Structures & Algorithms",
    "data structures & algorithms": "Data Structures & Algorithms",
    "authentication & security": "Authentication & Security",
    "oauth": "Authentication & Security",
    "jwt": "Authentication & Security",
    "security": "Authentication & Security",
    "caching": "Redis / Caching",
    "redis / caching": "Redis / Caching",
    "api integration": "API Integration",
    "evaluation & benchmarking": "Evaluation & Benchmarking",
    "ragas": "Evaluation & Benchmarking",
}


# ============================================================================
# 2. Benchmark Competency Satisfaction Mapping (Role Benchmarks Alignment)
# ============================================================================
BENCHMARK_SKILL_SATISFIERS: Dict[str, Set[str]] = {
    # Data Engineer
    "Python": {"python", "pyspark", "fastapi", "flask", "django", "pandas", "numpy", "pytorch"},
    "SQL": {"sql", "postgresql", "postgres", "mysql", "sqlite", "oracle", "mariadb", "tsql", "t-sql", "pl/sql", "spark sql"},
    "Data Modeling": {"data modeling", "dimensional modeling", "star schema", "snowflake schema", "database design"},
    "ETL": {"etl", "elt", "dbt", "data pipelines", "data pipeline", "pyspark", "data extraction"},
    "Apache Spark": {"apache spark", "spark", "pyspark", "spark sql", "spark streaming"},
    "Data Warehousing": {"data warehousing", "data warehouse", "snowflake", "bigquery", "amazon redshift", "redshift", "clickhouse", "data lake"},
    "Apache Airflow": {"apache airflow", "airflow", "prefect", "dagster"},
    "Cloud Fundamentals": {"cloud fundamentals", "aws", "amazon web services", "azure", "microsoft azure", "gcp", "google cloud", "google cloud platform", "cloud computing"},
    "Docker": {"docker", "docker compose", "containers", "containerization"},
    "Git": {"git", "github", "gitlab", "bitbucket"},

    # Data Analyst
    "Excel": {"excel", "ms excel", "advanced excel", "vlookup", "pivot tables"},
    "Data Visualization": {"data visualization", "matplotlib", "seaborn", "plotly", "tableau", "power bi", "powerbi", "looker", "visualization"},
    "Exploratory Data Analysis": {"exploratory data analysis", "eda", "pandas", "numpy", "polars", "scipy"},
    "Statistics": {"statistics", "statistical modeling", "inferential statistics", "descriptive statistics"},
    "Power BI / Tableau": {"power bi / tableau", "power bi", "powerbi", "tableau", "looker"},
    "Business Metrics": {"business metrics", "kpi", "kpis", "business intelligence"},
    "A/B Testing": {"a/b testing", "ab testing", "hypothesis testing"},

    # ML Engineer
    "Linear Algebra & Statistics": {"linear algebra & statistics", "linear algebra", "statistics"},
    "Machine Learning Algorithms": {"machine learning algorithms", "machine learning", "scikit-learn", "sklearn", "xgboost", "lightgbm", "random forest", "catboost"},
    "Deep Learning": {"deep learning", "pytorch", "tensorflow", "keras", "neural networks", "cnn", "rnn"},
    "FastAPI": {"fastapi"},
    "Model Deployment": {"model deployment", "fastapi", "flask", "sagemaker", "mlflow"},
    "MLOps": {"mlops", "mlflow", "kubeflow"},
    "Cloud AI Platforms": {"cloud ai platforms", "sagemaker", "vertex ai", "azure ml"},

    # Backend Developer
    "Data Structures & Algorithms": {"data structures & algorithms", "data structures", "algorithms", "dsa"},
    "Database Design": {"database design", "postgresql", "postgres", "mysql", "mongodb", "cassandra", "nosql", "dynamodb", "sqlite", "schema design"},
    "REST APIs": {"rest apis", "rest api", "fastapi", "flask", "django", "express.js", "express", "spring boot", "restful", "restful apis"},
    "Authentication & Security": {"authentication & security", "oauth", "jwt", "security"},
    "Redis / Caching": {"redis / caching", "redis", "caching", "memcached"},
    "CI/CD": {"ci/cd", "continuous integration", "jenkins", "github actions", "gitlab ci"},

    # AI Engineer
    "Prompt Engineering": {"prompt engineering", "prompts"},
    "Large Language Models": {"large language models", "llms", "llm", "generative ai", "genai", "gpt", "openai", "hugging face", "transformers"},
    "RAG Systems": {"rag systems", "rag", "retrieval augmented generation", "retrieval-augmented generation"},
    "Vector Databases": {"vector databases", "vector database", "chromadb", "chroma", "pinecone", "faiss", "weaviate", "qdrant", "milvus"},
    "LangChain / LangGraph": {"langchain / langgraph", "langchain", "langgraph", "llamaindex"},
    "API Integration": {"api integration", "rest apis", "rest api", "fastapi", "graphql"},
    "Evaluation & Benchmarking": {"evaluation & benchmarking", "ragas", "benchmarking"},
}


# Words that should never be considered candidate names
IGNORED_NAME_TOKENS = {
    "resume", "curriculum", "vitae", "cv", "profile", "contact", "information",
    "email", "phone", "mobile", "tel", "cell", "address", "location", "summary",
    "experience", "education", "skills", "projects", "objective", "page", "portfolio",
    "github", "linkedin", "header", "footer", "title", "name", "candidate", "applicant",
    "engineer", "developer", "analyst", "scientist", "architect", "lead", "senior",
    "junior", "fresher", "intern", "student", "graduate", "manager", "specialist",
    "consultant", "software", "backend", "frontend", "fullstack", "data", "machine",
    "learning", "cloud", "devops", "web", "technologies", "tools", "languages",
    "certifications", "achievements", "work", "history", "details", "pdf", "pdf17",
    "declaration", "hobbies", "interests", "personal", "professional", "qualification",
    "academic", "career", "technical", "competencies", "strengths", "about"
}


# ============================================================================
# 3. Document Text Extraction (Multi-format: PDF, DOCX, TXT)
# ============================================================================
def _extract_docx_xml_fallback(file_bytes: bytes) -> str:
    """Zero-dependency fallback: extract text from DOCX document.xml using zipfile and standard ElementTree."""
    try:
        with zipfile.ZipFile(io.BytesIO(file_bytes)) as z:
            if "word/document.xml" in z.namelist():
                xml_content = z.read("word/document.xml")
                root = ET.fromstring(xml_content)
                texts = [elem.text for elem in root.iter() if elem.tag.endswith("}t") and elem.text]
                if texts:
                    return " ".join(texts).strip()
    except Exception:
        pass
    return ""


def extract_text_from_file(file_bytes: bytes, filename: str) -> str:
    """
    Extract clean textual content from uploaded PDF, DOCX, or TXT resume files.
    Safely prevents raw binary streams from ever being decoded as Latin-1 string garbage.

    Args:
        file_bytes: Raw binary content of the uploaded file.
        filename: Name of the uploaded file including extension.

    Returns:
        str: Extracted plain text string.
    """
    if not file_bytes:
        return ""

    name_lower = filename.lower().strip()
    is_pdf = name_lower.endswith(".pdf") or file_bytes.startswith(b"%PDF")
    is_docx = name_lower.endswith((".docx", ".doc")) or file_bytes.startswith(b"PK\x03\x04")

    # 1. Handle PDF documents
    if is_pdf:
        # Try pypdf first
        try:
            import pypdf
            reader = pypdf.PdfReader(io.BytesIO(file_bytes))
            text_chunks = []
            for page in reader.pages:
                p_text = page.extract_text()
                if p_text and p_text.strip():
                    text_chunks.append(p_text.strip())
            if text_chunks:
                return "\n".join(text_chunks).strip()
        except Exception:
            pass

        # Try pdfplumber as backup
        try:
            import pdfplumber
            text_chunks = []
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                for page in pdf.pages:
                    p_text = page.extract_text()
                    if p_text and p_text.strip():
                        text_chunks.append(p_text.strip())
            if text_chunks:
                return "\n".join(text_chunks).strip()
        except Exception:
            pass

        # If PDF extraction failed, DO NOT fall back to Latin-1 decoding!
        return ""

    # 2. Handle DOCX documents
    if is_docx:
        # Try python-docx
        try:
            import docx
            doc = docx.Document(io.BytesIO(file_bytes))
            text_chunks = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        text_chunks.append(row_text)
            if text_chunks:
                return "\n".join(text_chunks).strip()
        except Exception:
            pass

        # Built-in zipfile XML fallback
        docx_text = _extract_docx_xml_fallback(file_bytes)
        if docx_text:
            return docx_text

        # If DOCX extraction failed, DO NOT decode zip binary stream!
        return ""

    # 3. Handle plain text files (TXT, MD, CSV, etc.)
    for encoding in ("utf-8", "utf-16", "cp1252", "latin-1"):
        try:
            decoded = file_bytes.decode(encoding).strip()
            # Safety check: if text contains null bytes or binary PDF markers, reject
            if "\x00" not in decoded and not decoded.startswith("%PDF"):
                return decoded
        except UnicodeDecodeError:
            continue

    return ""


# ============================================================================
# 4. Technical Skill Extraction & Normalization
# ============================================================================
def extract_skills_from_text(text: str, candidate_name: Optional[str] = None) -> List[str]:
    """
    Extract all identifiable technical skills mentioned in the resume text.
    Identifies programming languages, frameworks, databases, AI/ML tools,
    cloud technologies, and dev tools without false positives.

    Args:
        text: Plain text content of resume.
        candidate_name: Optional candidate name to prevent name collision with tools.

    Returns:
        List[str]: Deduplicated, canonical list of extracted technical skills.
    """
    if not text:
        return []

    text_lower = text.lower()
    matched_skills: Set[str] = set()

    # Pre-calculate candidate name tokens to prevent collision with names like Jenkins, Cassandra, etc.
    cand_name_tokens: Set[str] = set()
    if candidate_name and candidate_name.lower() != "candidate":
        cand_name_tokens = {w.lower() for w in re.split(r'\W+', candidate_name) if len(w) >= 3}

    # Sort lexicon terms by length descending to match multi-word phrases first
    sorted_terms = sorted(TECHNICAL_SKILL_LEXICON.keys(), key=len, reverse=True)

    for term in sorted_terms:
        canonical = TECHNICAL_SKILL_LEXICON[term]

        # Name collision guard: if term matches a word in the candidate's name (e.g. 'jenkins', 'cassandra')
        if cand_name_tokens and term in cand_name_tokens:
            body_without_name = text_lower.replace(candidate_name.lower(), "")
            body_without_name = re.sub(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+', '', body_without_name)
            pattern_check = rf"(?<![a-zA-Z0-9_-]){re.escape(term)}(?![a-zA-Z0-9_-])"
            if not re.search(pattern_check, body_without_name):
                continue

        # Single letter special handling to avoid false positives (e.g. 'c' or 'r')
        if term == "c":
            pattern = r"(?<![a-zA-Z0-9#+])c\s*(?:language|programming|/\s*c\+\+)(?![a-zA-Z0-9#+])|\b(?:c,\s*c\+\+)\b"
        elif term == "r":
            pattern = r"(?<![a-zA-Z0-9])r\s*(?:language|programming|package|script)(?![a-zA-Z0-9])|\b(?:python|sql|c\+\+)\s*,\s*r\b"
        elif term == "go":
            pattern = r"(?<![a-zA-Z0-9])golang(?![a-zA-Z0-9])|\bgo\s*(?:language|programming)\b|\b(?:python|rust|c\+\+|java)\s*,\s*go\b"
        elif term in ("c++", "cpp"):
            pattern = r"(?<![a-zA-Z0-9#+])(?:c\+\+|cpp)(?![a-zA-Z0-9#+])"
        elif term in ("c#", "csharp"):
            pattern = r"(?<![a-zA-Z0-9#+])(?:c#|csharp)(?![a-zA-Z0-9#+])"
        elif term == ".net":
            pattern = r"(?<![a-zA-Z0-9])\.net(?![a-zA-Z0-9])"
        elif term in ("ci/cd", "cicd"):
            pattern = r"(?<![a-zA-Z0-9])(?:ci/cd|cicd)(?![a-zA-Z0-9])"
        elif "/" in term:
            pattern = re.escape(term)
        else:
            escaped_term = re.escape(term)
            pattern = rf"(?<![a-zA-Z0-9_-]){escaped_term}(?![a-zA-Z0-9_-])"

        if re.search(pattern, text_lower):
            matched_skills.add(canonical)
            # If PySpark is identified, also ensure Apache Spark is recognized for role DAG matching
            if canonical == "PySpark":
                matched_skills.add("Apache Spark")

    return sorted(list(matched_skills))


# ============================================================================
# 5. Candidate Metadata & Accurate Name Extraction
# ============================================================================
def _clean_name_string(raw: str) -> Optional[str]:
    """
    Validate and format a potential candidate name string.
    Rejects numbers, binary markers, URLs, file paths, section headings, and job titles.
    """
    if not raw:
        return None

    raw_clean = raw.strip().strip("-:|•*#").strip()

    # Reject any strings containing digits (completely eliminates 'PDF17', dates, years, phone numbers)
    if re.search(r'\d', raw_clean):
        return None

    # Reject URLs, emails, or file paths
    if "@" in raw_clean or "http" in raw_clean.lower() or "www" in raw_clean.lower() or ".com" in raw_clean.lower() or "/" in raw_clean:
        return None

    words = [w.strip(".,;:|()[]{}") for w in raw_clean.split() if w.strip(".,;:|()[]{}")]
    if not (1 <= len(words) <= 4):
        return None

    for w in words:
        w_lower = w.lower()
        if w_lower in IGNORED_NAME_TOKENS:
            return None
        # Word must be alphabetic (allowing hyphens and apostrophes for compound/celtic names)
        clean_w = w.replace("-", "").replace("'", "")
        if not clean_w.isalpha():
            return None
        if len(clean_w) < 2 and not w.endswith("."):
            return None
        # Word must be Title Case (e.g. Rahul) or ALL CAPS (e.g. RAHUL)
        if not (w.istitle() or w.isupper()):
            return None

    # Title-case cleanly while respecting apostrophes
    formatted_name = " ".join(words).title()
    return formatted_name


def extract_candidate_metadata(text: str) -> Dict[str, Any]:
    """
    Extract candidate name, contact details, estimated experience, and education
    accurately from resume content, preventing filename or PDF artifact leakage.

    Args:
        text: Plain text of resume.

    Returns:
        Dict[str, Any]: Extracted metadata fields.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    # Filter out raw PDF/Postscript comment lines or object tags
    clean_lines = [
        l for l in lines
        if not l.startswith(("%PDF", "%EOF", "obj", "endobj", "stream", "xref", "trailer"))
    ]

    # 1. Extract Email
    email_pattern = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    email_match = re.search(email_pattern, text)
    email = email_match.group(0) if email_match else None

    # 2. Extract Phone Number
    phone_pattern = r'(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
    phone_match = re.search(phone_pattern, text)
    phone = phone_match.group(0) if phone_match else None

    # 3. Extract Candidate Name
    candidate_name = "Candidate"

    # Strategy A: Explicit Label Matching (e.g. "Name: Rahul Sharma", "Candidate Name: Jane Doe")
    explicit_label_patterns = [
        r'(?i)(?:^|\n)\s*(?:Candidate(?:\s*Name)?|Full\s*Name|Name|Applicant)\s*[:\-\|]\s*([A-Za-z\s.\'-]{2,50})',
    ]
    for pattern in explicit_label_patterns:
        match = re.search(pattern, text)
        if match:
            cleaned = _clean_name_string(match.group(1))
            if cleaned:
                candidate_name = cleaned
                break

    # Strategy B: Top Lines of Resume (Scanning header area before standard sections)
    if candidate_name == "Candidate":
        for line in clean_lines[:15]:
            line_l = line.lower()
            # Stop if we enter core section headings
            if any(sec in line_l for sec in (
                "education", "technical skills", "work experience", "professional experience",
                "projects", "certifications", "summary", "objective"
            )):
                break
            # Skip contact lines containing email or phone
            if email and email in line:
                continue
            if phone and phone in line:
                continue

            cleaned = _clean_name_string(line)
            if cleaned:
                candidate_name = cleaned
                break

    # Strategy C: Email Prefix Heuristic Fallback
    if candidate_name == "Candidate" and email:
        prefix = email.split("@")[0]
        prefix_no_digits = re.sub(r'\d+', '', prefix)
        parts = [p.capitalize() for p in re.split(r'[._-]', prefix_no_digits) if len(p) >= 2 and p.isalpha() and p.lower() not in IGNORED_NAME_TOKENS]
        if 2 <= len(parts) <= 3:
            candidate_name = " ".join(parts)

    # 4. Extract Education
    education_keywords = [
        "bachelor", "master", "phd", "doctorate", "b.tech", "btech", "m.tech", "mtech",
        "b.e", "be", "b.s", "bs", "m.s", "ms", "b.sc", "m.sc", "mca", "bca",
        "computer science", "information technology", "data science", "engineering",
        "university", "institute", "college", "degree", "diploma", "school",
        "high school", "secondary", "higher secondary", "intermediate", "junior college",
        "ssc", "hsc", "cbse", "icse", "matriculation", "pu college", "pre-university",
        "academics", "education", "class x", "class xii", "10th", "12th"
    ]
    extracted_edu = []
    for line in clean_lines:
        line_l = line.lower()
        if any(kw in line_l for kw in education_keywords):
            if len(line) <= 120 and line not in extracted_edu:
                extracted_edu.append(line)
                if len(extracted_edu) >= 3:
                    break

    # 5. Estimate Professional Experience
    total_years = 0.0
    current_year = 2026

    # Check for explicit phrases like "2 years of experience", "3+ yrs experience"
    exp_phrase_pattern = r'(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?\s+experience'
    phrase_match = re.search(exp_phrase_pattern, text, re.IGNORECASE)
    if phrase_match:
        try:
            total_years = float(phrase_match.group(1))
        except Exception:
            total_years = 0.0

    if total_years == 0.0:
        # Scan non-education lines for work experience year ranges
        year_range_pattern = r'\b(20\d{2}|19\d{2})\s*(?:-|–|to)\s*(20\d{2}|present|current)\b'
        non_work_keywords = (
            "intern", "internship", "trainee", "student", "fellow", "apprentice",
            "project", "academic", "coursework", "hackathon", "certif", "training",
            "school", "intermediate", "ssc", "hsc", "cbse", "icse", "matriculation",
            "education", "university", "college", "institute", "degree", "bachelor",
            "b.tech", "btech", "m.tech", "mtech", "b.e", "be", "b.s", "bs",
            "class x", "class xii", "10th", "12th", "cgpa", "gpa"
        )
        current_section = "general"
        for line in clean_lines:
            line_l = line.lower().strip()
            # Update section context if entering common resume headings
            if any(sec in line_l for sec in ("education", "academics", "qualifications")):
                current_section = "education"
                continue
            elif any(sec in line_l for sec in ("projects", "academic projects", "personal projects")):
                current_section = "projects"
                continue
            elif any(sec in line_l for sec in ("certifications", "licenses", "courses")):
                current_section = "certifications"
                continue
            elif any(sec in line_l for sec in ("work experience", "professional experience", "employment history", "experience")):
                current_section = "experience"
                continue
            elif any(sec in line_l for sec in ("technical skills", "skills", "summary", "objective")):
                current_section = "other"
                continue

            # Skip lines in non-work sections or containing educational/internship keywords
            if current_section in ("education", "projects", "certifications", "other"):
                continue
            if any(kw in line_l for kw in education_keywords) or any(nw in line_l for nw in non_work_keywords):
                continue

            matches = re.findall(year_range_pattern, line, re.IGNORECASE)
            for start_str, end_str in matches:
                try:
                    start_yr = int(start_str)
                    end_yr = current_year if end_str.lower() in ("present", "current") else int(end_str)
                    span = max(0, end_yr - start_yr)
                    if 0 < span <= 30:
                        total_years += span
                except Exception:
                    continue

    total_years = min(total_years, 25.0)

    # Determine experience level tier
    text_lower = text.lower()
    is_fresher_candidate = any(
        kw in text_lower for kw in (
            "fresher", "fresh graduate", "student", "entry-level", "entry level",
            "seeking entry", "no experience", "0 years", "seeking an entry-level"
        )
    )

    has_work_exp_evidence = (
        phrase_match is not None
        or total_years > 0.0
        or is_fresher_candidate
        or any(
            sec in text_lower
            for sec in (
                "work experience",
                "professional experience",
                "employment history",
                "experience:",
                "experience\n",
                "work history",
                "career history",
            )
        )
    )

    if not text.strip() or not has_work_exp_evidence:
        experience_level = "Not Available"
        total_years = 0.0
    elif is_fresher_candidate and total_years <= 2.0:
        experience_level = "Fresher"
        total_years = 0.0
    elif total_years > 5.5:
        experience_level = "Senior (5+ yrs)"
    elif total_years > 2.5:
        experience_level = "Mid-Level (3-5 yrs)"
    elif total_years > 0.5:
        experience_level = "Junior (1-2 yrs)"
    elif is_fresher_candidate or ("intern" in text_lower and total_years <= 1.0):
        experience_level = "Fresher"
        total_years = 0.0
    elif any(
        sec in text_lower
        for sec in ("work experience", "professional experience", "employment history")
    ):
        experience_level = "Fresher"
        total_years = 0.0
    else:
        experience_level = "Not Available"
        total_years = 0.0

    # Hard guardrail: A Fresher by definition has 0.0 years of full-time professional experience
    if experience_level == "Fresher":
        total_years = 0.0

    return {
        "name": candidate_name,
        "email": email,
        "phone": phone,
        "experience_years": round(total_years, 1),
        "experience_level": experience_level,
        "education": extracted_edu,
    }


# ============================================================================
# 6. Skill-Based Role Compatibility Recalculation
# ============================================================================
def calculate_role_compatibility(
    extracted_skills: List[str],
    roles_data: Optional[Dict[str, Any]] = None,
) -> List[RoleMatchScore]:
    """
    Score candidate skills against all curated roles by evaluating exact skill
    matches and competency satisfaction technologies.

    Args:
        extracted_skills: List of candidate skills.
        roles_data: Optional dictionary of roles from roles.json.

    Returns:
        List[RoleMatchScore]: Ranked list of role compatibility scores.
    """
    roles = roles_data or load_roles_data()
    if not roles:
        return []

    # Map candidate skills to lowercase set for fast matching
    user_skills_lower = {s.strip().lower() for s in extracted_skills if s and s.strip()}

    scores: List[RoleMatchScore] = []

    for role_name, reqs in roles.items():
        core_skills: List[str] = reqs.get("core_skills", [])
        additional_skills: List[str] = reqs.get("additional_skills", [])

        matched_core = []
        missing_core = []
        for req in core_skills:
            req_clean = req.strip()
            req_lower = req_clean.lower()
            satisfiers = BENCHMARK_SKILL_SATISFIERS.get(req_clean, {req_lower})
            # Check direct match or competency satisfaction
            if req_lower in user_skills_lower or any(sat in user_skills_lower for sat in satisfiers):
                matched_core.append(req_clean)
            else:
                missing_core.append(req_clean)

        matched_add = []
        missing_add = []
        for req in additional_skills:
            req_clean = req.strip()
            req_lower = req_clean.lower()
            satisfiers = BENCHMARK_SKILL_SATISFIERS.get(req_clean, {req_lower})
            if req_lower in user_skills_lower or any(sat in user_skills_lower for sat in satisfiers):
                matched_add.append(req_clean)
            else:
                missing_add.append(req_clean)

        core_score = (len(matched_core) / len(core_skills)) if core_skills else 0.0
        add_score = (len(matched_add) / len(additional_skills)) if additional_skills else 0.0

        # Weighted match formula: 70% Core + 30% Additional
        if additional_skills:
            overall_pct = (core_score * 0.70 + add_score * 0.30) * 100.0
        else:
            overall_pct = core_score * 100.0

        scores.append(
            RoleMatchScore(
                role_name=role_name,
                match_percentage=round(overall_pct, 1),
                matched_core_skills=matched_core,
                missing_core_skills=missing_core,
                matched_additional_skills=matched_add,
                missing_additional_skills=missing_add,
            )
        )

    # Sort descending by match percentage
    scores.sort(key=lambda s: s.match_percentage, reverse=True)
    return scores


# ============================================================================
# 7. End-to-End Resume Parsing Pipeline
# ============================================================================
def parse_resume(
    file_bytes: Optional[bytes] = None,
    filename: str = "resume.txt",
    raw_text: Optional[str] = None,
    use_llm: bool = True,
) -> ParsedResume:
    """
    Comprehensive resume parser: extracts text, metadata, all technical skills,
    recalculates role compatibility matrix, and constructs a validated ParsedResume.

    Args:
        file_bytes: Binary document content (PDF/DOCX/TXT).
        filename: Uploaded file name.
        raw_text: Optional direct text string.
        use_llm: Whether to attempt OpenRouter LLM enrichment when API key is available.

    Returns:
        ParsedResume: Fully populated, structured candidate resume model.
    """
    # 1. Extract text
    if raw_text is not None and raw_text != "":
        text = raw_text.strip()
    elif file_bytes:
        text = extract_text_from_file(file_bytes, filename)
    else:
        text = ""

    if not text:
        return ParsedResume(
            name="Candidate",
            skills=["Python", "SQL"],
            role_match_scores=[],
            recommended_role="Data Engineer",
            summary="Could not extract readable text from uploaded file. Please verify file format.",
        )

    # 2. Extract metadata & technical skills deterministically
    meta = extract_candidate_metadata(text)
    skills = extract_skills_from_text(text, candidate_name=meta.get("name"))
    if not skills:
        skills = ["Python"]

    # 3. Calculate role compatibility matrix
    role_scores = calculate_role_compatibility(skills)
    recommended_role = role_scores[0].role_name if role_scores else "Data Engineer"

    if meta.get("experience_level") == "Not Available":
        summary_text = (
            f"{meta['name']} possesses proficiency in {len(skills)} technical skills "
            f"including {', '.join(skills[:5])} (experience information not specified in resume). "
            f"Top recommended career path: {recommended_role} "
            f"({role_scores[0].match_percentage if role_scores else 0.0}% benchmark alignment)."
        )
    else:
        summary_text = (
            f"{meta['name']} possesses {meta['experience_years']} years of experience "
            f"({meta['experience_level']}) with proficiency in {len(skills)} technical skills "
            f"including {', '.join(skills[:5])}. Top recommended career path: {recommended_role} "
            f"({role_scores[0].match_percentage if role_scores else 0.0}% benchmark alignment)."
        )

    # 4. Optional OpenRouter LLM enrichment
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    is_key_configured = bool(
        api_key
        and api_key != "your_openrouter_api_key"
        and not api_key.startswith("sk-or-v1-your")
    )

    if use_llm and is_key_configured and len(text) > 50:
        try:
            from utils.llm import get_llm
            from pydantic import BaseModel, Field

            class LLMResumeInsights(BaseModel):
                candidate_name: str = Field(default="Candidate", description="Actual candidate full name")
                summary: str = Field(default="", description="Professional executive summary")
                technical_skills: List[str] = Field(default_factory=list, description="All technical skills found in resume")

            llm = get_llm(temperature=0.2)
            structured_llm = llm.with_structured_output(LLMResumeInsights)

            prompt = (
                f"You are an expert Technical Recruiter and Career Coach.\n"
                f"Analyze the candidate's resume text below and extract their accurate details.\n\n"
                f"RESUME TEXT:\n{text[:3000]}\n\n"
                f"HEURISTIC EXTRACTED SKILLS: {', '.join(skills)}\n\n"
                f"INSTRUCTIONS:\n"
                f"1. Extract the candidate's actual personal name (DO NOT use 'Candidate', filenames, or labels).\n"
                f"2. Write a 2-3 sentence executive summary highlighting their primary strengths.\n"
                f"3. List all technical programming languages, frameworks, databases, and tools explicitly in the resume."
            )

            result = structured_llm.invoke(prompt)
            if isinstance(result, LLMResumeInsights):
                # Validate LLM name
                if result.candidate_name:
                    llm_cleaned = _clean_name_string(result.candidate_name)
                    if llm_cleaned and llm_cleaned.lower() != "candidate":
                        meta["name"] = llm_cleaned

                if result.summary:
                    summary_text = result.summary.strip()

                # Merge any valid skills identified by LLM
                if result.technical_skills:
                    for s in result.technical_skills:
                        s_clean = s.strip()
                        s_lower = s_clean.lower()
                        if s_lower in TECHNICAL_SKILL_LEXICON:
                            canon = TECHNICAL_SKILL_LEXICON[s_lower]
                            if canon not in skills:
                                skills.append(canon)
                    skills = sorted(list(set(skills)))
                    role_scores = calculate_role_compatibility(skills)
                    recommended_role = role_scores[0].role_name if role_scores else "Data Engineer"
        except Exception:
            pass

    return ParsedResume(
        name=meta["name"],
        email=meta["email"],
        phone=meta["phone"],
        experience_years=meta["experience_years"],
        experience_level=meta["experience_level"],
        education=meta["education"],
        skills=skills,
        role_match_scores=role_scores,
        recommended_role=recommended_role,
        summary=summary_text,
    )
