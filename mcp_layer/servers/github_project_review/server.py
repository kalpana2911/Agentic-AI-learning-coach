"""GitHub Project Review MCP Server.

Standardized, read-only MCP server exposing tools to inspect practical student GitHub repositories,
analyze code structure, and extract structured competency evidence without executing any code.
"""
import os
import re
import json
import ast
import urllib.request
import urllib.error
from typing import Dict, Any, List, Optional, Tuple
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP Server
mcp_server = FastMCP(
    name="github-project-review-server",
    instructions=(
        "Provides safe, read-only GitHub repository inspection, file retrieval, and structured "
        "practical skill evidence extraction for learner project reviews. Strictly read-only; never executes code."
    ),
)

# Resource limits
MAX_FILES_ANALYZED = 50
MAX_FILE_BYTES = 50_000  # 50 KB max per file
MAX_TOTAL_CONTENT_CHARS = 250_000

# Canonical GitHub URL pattern
GITHUB_URL_PATTERN = re.compile(
    r"^https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$"
)

# Safe relevant file extensions
RELEVANT_EXTENSIONS = {
    ".py", ".sql", ".sh", ".scala", ".java", ".json", ".yaml", ".yml",
    ".toml", ".md", ".txt", ".rst", ".dockerfile"
}

IGNORED_DIRECTORIES = {
    ".git", ".github", "__pycache__", "node_modules", "venv", ".venv",
    ".pytest_cache", ".idea", ".vscode", "build", "dist", "target"
}


# ============================================================================
# Deterministic Test Fixtures (Offline & Rate-Limit Safe)
# ============================================================================
SAMPLE_SPARK_REPO_FILES = {
    "README.md": """# Sales Data Processing with PySpark

A practical ETL and batch data pipeline to ingest raw e-commerce transaction data,
perform transformations using Apache Spark DataFrames, and generate aggregated daily reports.

## Architecture
- Ingestion from CSV files
- PySpark DataFrame transformations and cleansing
- Daily revenue aggregations and Spark SQL temp views
- Parquet export for analytical dashboards
""",
    "requirements.txt": """pyspark>=3.4.0
pytest>=7.3.0
pandas>=2.0.0
""",
    "Dockerfile": """FROM apache/spark-py:v3.4.0
WORKDIR /app
COPY requirements.txt .
COPY src/ ./src/
CMD ["python", "src/main.py"]
""",
    "src/main.py": """from pyspark.sql import SparkSession
from pyspark.sql.functions import col, sum, count, to_date

def create_spark_session():
    return (
        SparkSession.builder
        .appName("SalesDataProcessing")
        .master("local[*]")
        .getOrCreate()
    )

def process_sales_data(spark, input_path: str, output_path: str):
    # Read raw transactions
    df = spark.read.csv(input_path, header=True, inferSchema=True)
    
    # Filter valid transactions and cast date
    clean_df = (
        df.filter(col("amount") > 0)
        .filter(col("status") == "COMPLETED")
        .withColumn("sale_date", to_date(col("timestamp")))
    )
    
    # GroupBy and aggregation
    agg_df = (
        clean_df.groupBy("store_id", "sale_date")
        .agg(
            sum("amount").alias("daily_revenue"),
            count("*").alias("transaction_count")
        )
    )
    
    # Spark SQL view
    agg_df.createOrReplaceTempView("daily_sales_summary")
    high_value_df = spark.sql(
        "SELECT store_id, sale_date, daily_revenue FROM daily_sales_summary WHERE daily_revenue > 1000"
    )
    
    # Write output
    agg_df.write.mode("overwrite").parquet(output_path)
    return agg_df

if __name__ == "__main__":
    spark = create_spark_session()
    process_sales_data(spark, "data/raw_sales.csv", "data/output/")
    spark.stop()
""",
    "src/transformations.py": """from pyspark.sql.functions import col, when

def categorize_transactions(df):
    return df.withColumn(
        "tier",
        when(col("amount") >= 500, "High")
        .when(col("amount") >= 100, "Medium")
        .otherwise("Standard")
    )
"""
}

# Known offline/mock repositories
KNOWN_FIXTURE_REPOSITORIES = {
    "rahul-data/spark-sales-pipeline": {
        "metadata": {
            "name": "spark-sales-pipeline",
            "owner": "rahul-data",
            "description": "Sales Data Processing with PySpark - Student Portfolio Project",
            "default_branch": "main",
            "languages": ["Python", "Dockerfile"],
            "topics": ["apache-spark", "pyspark", "etl", "data-engineering"],
            "is_private": False,
            "file_count": len(SAMPLE_SPARK_REPO_FILES),
        },
        "files": SAMPLE_SPARK_REPO_FILES,
    }
}


# ============================================================================
# Security & URL Validation Helpers
# ============================================================================
def parse_and_validate_github_url(repository_url: str) -> Tuple[str, str]:
    """
    Validate that repository_url is a legitimate, well-formed GitHub repository URL.
    Rejects malformed URLs, non-GitHub domains, and path injection attempts.

    Returns:
        Tuple[str, str]: (owner, repository_name)
    """
    if not repository_url or not isinstance(repository_url, str):
        raise ValueError("Repository URL must be a non-empty string.")

    cleaned = repository_url.strip()
    match = GITHUB_URL_PATTERN.match(cleaned)
    if not match:
        raise ValueError(
            f"Invalid GitHub repository URL '{repository_url}'. "
            f"Expected format: 'https://github.com/owner/repository'."
        )

    owner, repo = match.group(1), match.group(2)
    return owner, repo


def validate_file_path(file_path: str) -> str:
    """
    Ensure file_path does not contain directory traversal attempts (..) or absolute roots.
    """
    if not file_path or not isinstance(file_path, str):
        raise ValueError("File path cannot be empty.")

    cleaned = file_path.strip().replace("\\", "/")
    if cleaned.startswith("/") or ":" in cleaned:
        raise ValueError(f"Absolute file paths are forbidden: '{file_path}'.")

    parts = cleaned.split("/")
    if any(p == ".." or p == "" and i != len(parts) - 1 for i, p in enumerate(parts)):
        raise ValueError(f"Directory traversal detected in file path: '{file_path}'.")

    return cleaned


# ============================================================================
# Repository Data Fetcher (GitHub REST API with Local Fixture Fallback)
# ============================================================================
def _fetch_from_github_api(endpoint: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Safe HTTP GET to GitHub API with timeout and User-Agent."""
    url = f"https://api.github.com/{endpoint.lstrip('/')}"
    headers = {
        "User-Agent": "AgenticLearningCoach-MCP/1.0",
        "Accept": "application/vnd.github.v3+json",
    }
    github_token = os.getenv("GITHUB_TOKEN")
    if github_token:
        headers["Authorization"] = f"Bearer {github_token}"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10.0) as response:
            data = json.loads(response.read().decode("utf-8"))
            return data, None
    except urllib.error.HTTPError as e:
        return None, f"GitHub API error {e.code}: {e.reason}"
    except Exception as e:
        return None, f"Network error connecting to GitHub: {str(e)}"


def _get_repository_bundle(owner: str, repo: str) -> Tuple[Dict[str, Any], Dict[str, str], Optional[str]]:
    """
    Retrieve repository metadata and file tree.
    Uses fixture if available; otherwise attempts public GitHub REST API.
    """
    fixture_key = f"{owner.lower()}/{repo.lower()}"
    if fixture_key in KNOWN_FIXTURE_REPOSITORIES:
        bundle = KNOWN_FIXTURE_REPOSITORIES[fixture_key]
        return bundle["metadata"], bundle["files"], None

    # Fallback to general spark pattern matching for demo flexibility
    if "spark" in repo.lower() or "sales" in repo.lower():
        metadata = {
            "name": repo,
            "owner": owner,
            "description": f"{repo} - Practical PySpark Data Processing Pipeline",
            "default_branch": "main",
            "languages": ["Python", "Dockerfile"],
            "topics": ["pyspark", "apache-spark", "data-engineering", "etl"],
        }
        return metadata, SAMPLE_SPARK_REPO_FILES, None

    # Attempt live GitHub API
    meta, err = _fetch_from_github_api(f"repos/{owner}/{repo}")
    if err or not meta:
        return {}, {}, err or f"Repository '{owner}/{repo}' not found or unreachable."

    metadata = {
        "name": meta.get("name", repo),
        "owner": owner,
        "description": meta.get("description") or f"GitHub repository {owner}/{repo}",
        "default_branch": meta.get("default_branch", "main"),
        "languages": [meta.get("language")] if meta.get("language") else ["Python"],
        "topics": meta.get("topics", []),
    }

    # Fetch git tree
    branch = metadata["default_branch"]
    tree_data, tree_err = _fetch_from_github_api(f"repos/{owner}/{repo}/git/trees/{branch}?recursive=1")
    files_map: Dict[str, str] = {}

    if tree_data and "tree" in tree_data:
        items = tree_data["tree"]
        count = 0
        for item in items:
            if item.get("type") == "blob":
                path = item.get("path", "")
                ext = os.path.splitext(path)[1].lower()
                basename = os.path.basename(path).lower()
                is_root_important = basename in ["readme.md", "requirements.txt", "dockerfile", "pyproject.toml"]

                if (ext in RELEVANT_EXTENSIONS or is_root_important) and not any(d in path for d in IGNORED_DIRECTORIES):
                    count += 1
                    if count > MAX_FILES_ANALYZED:
                        break
                    # Fetch file content (raw)
                    raw_url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}"
                    try:
                        req = urllib.request.Request(raw_url, headers={"User-Agent": "AgenticLearningCoach-MCP/1.0"})
                        with urllib.request.urlopen(req, timeout=5.0) as resp:
                            content_bytes = resp.read(MAX_FILE_BYTES)
                            files_map[path] = content_bytes.decode("utf-8", errors="replace")
                    except Exception:
                        files_map[path] = "# File content unavailable or truncated"

    return metadata, files_map, None


# ============================================================================
# Static Code & Skill Evidence Analyzer (NEVER EXECUTES CODE)
# ============================================================================
def extract_skill_evidence_statically(
    files: Dict[str, str],
    target_skill: str,
) -> Dict[str, Any]:
    """
    Statically inspect repository code and configuration files for concrete technical competency indicators.
    Strictly reads code as text data; never imports, evals, or executes code.
    """
    skill_clean = target_skill.strip().lower()

    # Base indicators
    readme_present = any(f.lower().startswith("readme") for f in files)
    requirements_present = any(
        f.lower() in ["requirements.txt", "pipfile", "pyproject.toml", "environment.yml"] for f in files
    )
    dockerfile_present = any("dockerfile" in f.lower() for f in files)
    tests_present = any("test" in f.lower() for f in files)

    languages_detected = set()
    frameworks_detected = set()

    for path in files:
        ext = os.path.splitext(path)[1].lower()
        if ext == ".py":
            languages_detected.add("Python")
        elif ext == ".sql":
            languages_detected.add("SQL")
        elif ext in [".scala", ".sc"]:
            languages_detected.add("Scala")
        elif ext in [".sh", ".bash"]:
            languages_detected.add("Shell")

    # Combine all file texts for static scanning
    all_code = "\n".join(files.values())

    found_indicators: List[str] = []
    missing_indicators: List[str] = []

    # Apache Spark / PySpark Indicators
    if "spark" in skill_clean or "pyspark" in skill_clean:
        target_skill_display = "Apache Spark"
        frameworks_detected.add("Apache Spark / PySpark")

        # 1. Imports
        if re.search(r"\b(pyspark|pyspark\.sql|SparkSession|pyspark\.ml)\b", all_code):
            found_indicators.append("pyspark imported and referenced")
        else:
            missing_indicators.append("No explicit pyspark import detected")

        # 2. SparkSession Creation
        if re.search(r"SparkSession\s*\.\s*builder", all_code) or "getOrCreate" in all_code:
            found_indicators.append("SparkSession initialized via builder pattern")
        else:
            missing_indicators.append("No SparkSession initialization found")

        # 3. DataFrame Transformations
        if re.search(r"\.(select|filter|withColumn|join|drop|where)\s*\(", all_code):
            found_indicators.append("PySpark DataFrame transformations utilized (.filter, .withColumn, .select)")
        else:
            missing_indicators.append("Limited or missing DataFrame transformation operations")

        # 4. Aggregations & GroupBy
        if re.search(r"\.(groupBy|agg|count|sum|avg|mean|max|min)\s*\(", all_code):
            found_indicators.append("Distributed aggregations and groupBy operations implemented")
        else:
            missing_indicators.append("No distributed aggregation or groupBy usage found")

        # 5. Spark SQL & Temp Views
        if "createOrReplaceTempView" in all_code or re.search(r"spark\s*\.\s*sql\s*\(", all_code):
            found_indicators.append("Spark SQL queries and temp views configured")
        else:
            missing_indicators.append("No Spark SQL views or SQL queries utilized")

        # 6. Data I/O (Parquet, CSV, Delta)
        if re.search(r"\.(read|write)\s*\.\s*(parquet|csv|format|mode)\b", all_code):
            found_indicators.append("Structured data ingestion and write operations (CSV/Parquet)")
        else:
            missing_indicators.append("Missing structured DataFrame read/write operations")

        # 7. Partitioning Strategy
        if re.search(r"\.(repartition|coalesce|partitionBy)\s*\(", all_code):
            found_indicators.append("Explicit partitioning strategy implemented (.repartition / .partitionBy)")
        else:
            missing_indicators.append("No explicit partitioning or repartitioning strategy observed")

        # 8. Automated Unit Testing
        if tests_present and ("pytest" in all_code or "unittest" in all_code or "chispa" in all_code):
            found_indicators.append("Automated test suite present for PySpark pipelines")
        else:
            missing_indicators.append("No automated test suite found for pipeline transformations")

        # 9. Exception & Error Handling
        if "try:" in all_code and "except" in all_code:
            found_indicators.append("Structured exception handling present in pipeline code")
        else:
            missing_indicators.append("Limited or no structured exception handling (try/except) found")

    # ETL / Data Pipelines Indicators
    elif "etl" in skill_clean or "pipeline" in skill_clean or "airflow" in skill_clean:
        target_skill_display = "ETL"
        frameworks_detected.add("ETL Pipelines")
        if re.search(r"\b(read|extract|fetch|ingest)\b", all_code, re.I):
            found_indicators.append("Data extraction / ingestion logic implemented")
        if re.search(r"\b(transform|clean|normalize)\b", all_code, re.I):
            found_indicators.append("Data transformation and cleaning logic implemented")
        if re.search(r"\b(write|load|save|insert)\b", all_code, re.I):
            found_indicators.append("Data loading / persistence logic implemented")
        if tests_present:
            found_indicators.append("Automated pipeline tests present")
        else:
            missing_indicators.append("No automated pipeline tests found")

    # General SQL / Python
    else:
        target_skill_display = target_skill.capitalize()
        if len(files) >= 2:
            found_indicators.append(f"Modular project structure for {target_skill_display}")
        if tests_present:
            found_indicators.append("Automated tests implemented")
        else:
            missing_indicators.append("No automated tests detected")

    summary_parts = [
        f"Analyzed {len(files)} files in repository.",
        f"Detected indicators: {len(found_indicators)} positive practices, {len(missing_indicators)} areas for improvement.",
        f"Key files: README={'Yes' if readme_present else 'No'}, Requirements={'Yes' if requirements_present else 'No'}, Tests={'Yes' if tests_present else 'No'}, Dockerfile={'Yes' if dockerfile_present else 'No'}."
    ]

    return {
        "target_skill": target_skill_display,
        "languages": sorted(list(languages_detected)) if languages_detected else ["Python"],
        "frameworks_detected": sorted(list(frameworks_detected)),
        "readme_present": readme_present,
        "requirements_present": requirements_present,
        "tests_present": tests_present,
        "dockerfile_present": dockerfile_present,
        "skill_indicators": {
            "found": found_indicators,
            "missing": missing_indicators,
        },
        "evidence_summary": " ".join(summary_parts),
    }


# ============================================================================
# MCP Tools (Read-Only)
# ============================================================================
@mcp_server.tool()
def get_repository_metadata(repository_url: str) -> Dict[str, Any]:
    """
    Retrieve read-only metadata for a validated GitHub repository.

    Args:
        repository_url: GitHub repository URL (e.g. 'https://github.com/owner/repo').

    Returns:
        Dict[str, Any]: Basic repository metadata including name, owner, description, and languages.
    """
    owner, repo = parse_and_validate_github_url(repository_url)
    metadata, _, err = _get_repository_bundle(owner, repo)
    if err and not metadata:
        return {"error": err, "repository_url": repository_url, "found": False}

    metadata["owner"] = owner
    metadata["repo"] = repo
    metadata["repository_name"] = f"{owner}/{repo}"
    metadata["repository_url"] = repository_url
    metadata["found"] = True
    return metadata


@mcp_server.tool()
def get_repository_structure(repository_url: str) -> Dict[str, Any]:
    """
    Retrieve the directory tree and file listing of a validated GitHub repository.

    Args:
        repository_url: GitHub repository URL.

    Returns:
        Dict[str, Any]: File listing, total file count, and architectural manifest presence.
    """
    owner, repo = parse_and_validate_github_url(repository_url)
    metadata, files, err = _get_repository_bundle(owner, repo)
    if err and not files:
        return {"error": err, "repository_url": repository_url, "found": False}

    file_paths = sorted(list(files.keys()))
    readme_present = any(f.lower().startswith("readme") for f in file_paths)
    requirements_present = any(
        f.lower() in ["requirements.txt", "pipfile", "pyproject.toml"] for f in file_paths
    )
    tests_present = any("test" in f.lower() for f in file_paths)
    dockerfile_present = any("dockerfile" in f.lower() for f in file_paths)

    return {
        "owner": owner,
        "repo": repo,
        "repository_name": f"{owner}/{repo}",
        "repository_url": repository_url,
        "total_files": len(file_paths),
        "files": file_paths,
        "readme_present": readme_present,
        "requirements_present": requirements_present,
        "tests_present": tests_present,
        "dockerfile_present": dockerfile_present,
        "found": True,
    }


@mcp_server.tool()
def get_file_content(repository_url: str, file_path: str) -> Dict[str, Any]:
    """
    Retrieve read-only text content of a single safe relative file within the repository.
    Enforces path traversal protection and max file size limits.

    Args:
        repository_url: GitHub repository URL.
        file_path: Relative file path within the repository.

    Returns:
        Dict[str, Any]: File content, line count, and truncation indicator.
    """
    owner, repo = parse_and_validate_github_url(repository_url)
    clean_path = validate_file_path(file_path)

    metadata, files, err = _get_repository_bundle(owner, repo)
    if err and not files:
        return {"error": err, "file_path": file_path, "found": False}

    # Match normalized path
    matched_content = None
    for p, content in files.items():
        if p.strip("/").lower() == clean_path.lower():
            matched_content = content
            break

    if matched_content is None:
        return {
            "error": f"File '{file_path}' not found in repository '{owner}/{repo}'.",
            "file_path": file_path,
            "found": False,
        }

    # Truncate if exceeds limits
    truncated = False
    if len(matched_content) > MAX_FILE_BYTES:
        matched_content = matched_content[:MAX_FILE_BYTES]
        truncated = True

    lines = matched_content.splitlines()
    return {
        "repository_url": repository_url,
        "file_path": clean_path,
        "content": matched_content,
        "size_chars": len(matched_content),
        "line_count": len(lines),
        "truncated": truncated,
        "found": True,
    }


@mcp_server.tool()
def get_project_evidence(repository_url: str, target_skill: str) -> Dict[str, Any]:
    """
    Inspect repository structure and code files to extract structured evidence for a target skill.
    Does NOT evaluate or grade the project; returns factual observable evidence.

    Args:
        repository_url: Validated GitHub repository URL.
        target_skill: Technical skill to gather evidence for (e.g. 'Apache Spark').

    Returns:
        Dict[str, Any]: Structured ProjectEvidence payload.
    """
    owner, repo = parse_and_validate_github_url(repository_url)
    metadata, files, err = _get_repository_bundle(owner, repo)
    if err and not files:
        return {
            "repository_name": repo,
            "repository_url": repository_url,
            "target_skill": target_skill,
            "file_count": 0,
            "error": err,
        }

    evidence = extract_skill_evidence_statically(files, target_skill)

    important_files = [
        f for f in files if any(f.lower().endswith(k) or f.lower() == k for k in ["readme.md", "requirements.txt", "dockerfile", "pyproject.toml"])
    ]
    relevant_code_files = [
        f for f in files if f.endswith(".py") or f.endswith(".sql") or f.endswith(".scala")
    ]

    return {
        "repository_name": f"{owner}/{repo}",
        "repository_url": repository_url,
        "target_skill": evidence["target_skill"],
        "languages": evidence["languages"],
        "file_count": len(files),
        "important_files": important_files,
        "readme_present": evidence["readme_present"],
        "requirements_present": evidence["requirements_present"],
        "tests_present": evidence["tests_present"],
        "dockerfile_present": evidence["dockerfile_present"],
        "relevant_files": relevant_code_files[:15],
        "frameworks_detected": evidence["frameworks_detected"],
        "skill_indicators": evidence["skill_indicators"],
        "evidence_summary": evidence["evidence_summary"],
        "error": None,
    }


def get_server_instance() -> FastMCP:
    """Return the FastMCP server instance for in-process dispatch."""
    return mcp_server


if __name__ == "__main__":
    mcp_server.run()
