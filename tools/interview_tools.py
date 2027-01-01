"""
Interactive AI Mock Interviewer Tools.

Provides role-tailored technical & behavioral interview question generation,
conversational turn-by-turn question advancement, human-like interviewer acknowledgments,
comprehensive holistic rubric evaluations, model answers, and performance reporting.
"""
import uuid
import datetime
import json
import re
from typing import List, Dict, Any, Optional, Tuple

from models.schemas import (
    MockInterviewQuestion,
    MockInterviewTurn,
    QuestionFeedback,
    MockInterviewFeedback,
    MockInterviewSession,
    UserProfile,
    SkillValidation,
)
from tools.skill_tools import get_role_requirements, canonicalize_skill


# ============================================================================
# 1. Curated Question Bank (Zero-LLM Offline Fallback for All 5 Roles - 10 Questions Each)
# ============================================================================
CURATED_INTERVIEW_BANKS: Dict[str, List[Dict[str, Any]]] = {
    "Data Engineer": [
        {
            "question_id": "DE_INT_01",
            "topic": "ETL & Data Pipelines",
            "question_type": "Technical Architecture",
            "difficulty": "Mid-Level",
            "question_text": "Imagine your daily batch ETL pipeline running in Apache Airflow is taking 5 hours instead of the SLA limit of 1 hour due to a sudden 10x surge in transaction volume. How would you systematically diagnose the bottleneck, and what architectural optimizations would you implement?",
            "context": "Enterprise high-throughput payment transaction pipeline.",
            "ideal_key_points": [
                "Profile execution stages (Extract, Transform, Load) and identify CPU/memory/IO bottlenecks",
                "Partition pruning, broadcast joins, and caching in distributed processing (PySpark/Spark)",
                "Transition from full table scans to incremental Change Data Capture (CDC)",
                "Optimize destination warehouse bulk copy operations and index maintenance"
            ]
        },
        {
            "question_id": "DE_INT_02",
            "topic": "SQL & Data Warehousing",
            "question_type": "Technical Concept",
            "difficulty": "Mid-Level",
            "question_text": "Can you explain the difference between a Star Schema and a Snowflake Schema in data warehousing? In what production analytics scenarios would you deliberately choose one over the other?",
            "context": "Cloud data warehouse modeling for BI dashboards.",
            "ideal_key_points": [
                "Star Schema has de-normalized dimension tables directly connected to fact table (faster queries, simpler joins)",
                "Snowflake Schema normalizes dimensions into sub-dimensions (less storage redundancy, more complex joins)",
                "Star Schema is preferred for user-facing OLAP analytics and BI tools (Tableau/PowerBI)",
                "Snowflake Schema is useful when dimension attributes are hierarchical and storage optimization is paramount"
            ]
        },
        {
            "question_id": "DE_INT_03",
            "topic": "PySpark & Distributed Computing",
            "question_type": "System Design",
            "difficulty": "Senior",
            "question_text": "What is data skew in Apache Spark, how does it cause the 'straggler task' phenomenon on worker nodes, and how do you resolve it in production?",
            "context": "100M+ row dataset aggregated across non-uniformly distributed keys.",
            "ideal_key_points": [
                "Data skew occurs when partition keys have disproportionate record counts, overloading a single executor",
                "Diagnostic indicators: Spark UI showing 99% tasks complete while one task runs indefinitely",
                "Remediation techniques: Salting join keys with random integer suffixes",
                "Using Adaptive Query Execution (AQE) with skew join optimization enabled",
                "Broadcasting smaller dimension tables when join size allows"
            ]
        },
        {
            "question_id": "DE_INT_04",
            "topic": "Data Quality & Behavioral",
            "question_type": "Behavioral/STAR",
            "difficulty": "Mid-Level",
            "question_text": "Tell me about a time when corrupted or incomplete data made its way into a downstream reporting dashboard or production table. How did you handle the situation with stakeholders and what safeguards did you put in place to ensure it never happened again?",
            "context": "Incident management and automated data quality validation.",
            "ideal_key_points": [
                "Situation & Task: Specific context of data corruption incident and business impact",
                "Action: Immediate stakeholder communication, root cause analysis, and pipeline pause/rollback",
                "Result: Quantified recovery time and prevention of revenue/decision error",
                "Implementation of Great Expectations / Soda / dbt test assertions and automated alerting DAGs"
            ]
        },
        {
            "question_id": "DE_INT_05",
            "topic": "Streaming Architectures",
            "question_type": "System Design",
            "difficulty": "Senior",
            "question_text": "How do you achieve exactly-once processing semantics in an end-to-end streaming data pipeline using Apache Kafka, Apache Flink / Spark Structured Streaming, and a sink data store?",
            "context": "Financial transaction ledger requiring zero duplicate records or dropped events.",
            "ideal_key_points": [
                "Kafka transactional producer with idempotent writes (`enable.idempotence=true`)",
                "Two-phase commit protocol between stream engine and downstream storage",
                "Deterministic checkpointing and state store snapshots in Flink / Spark",
                "Idempotent database upserts or deduplication watermarks at sink"
            ]
        },
        {
            "question_id": "DE_INT_06",
            "topic": "Lakehouse & Table Formats",
            "question_type": "Technical Concept",
            "difficulty": "Mid-Level",
            "question_text": "How do open table formats like Delta Lake or Apache Iceberg provide ACID transactions and Time Travel over object storage like S3 or GCS?",
            "context": "Enterprise Lakehouse architecture replacing legacy Hive tables.",
            "ideal_key_points": [
                "Transaction log / manifest list acting as the single source of truth for atomic commits",
                "Optimistic Concurrency Control (OCC) detecting conflicting write transactions",
                "Copy-on-Write (CoW) vs Merge-on-Read (MoR) for low-latency inserts vs updates",
                "Compaction / VACUUM routines for managing small file proliferation and metadata pruning"
            ]
        },
        {
            "question_id": "DE_INT_07",
            "topic": "Change Data Capture (CDC)",
            "question_type": "Technical Architecture",
            "difficulty": "Senior",
            "question_text": "When capturing changes from production MySQL/Postgres databases using Debezium and Kafka, how do you handle upstream schema alterations (such as column renames, drops, and additions) without breaking downstream consumers?",
            "context": "Zero-downtime database replication to analytics warehouse.",
            "ideal_key_points": [
                "Schema Registry (Avro/Protobuf) enforcing backward and forward compatibility rules",
                "Debezium schema history topic tracking DDL statements in sequence",
                "Defensive downstream parsing with default values and schema evolution tolerance",
                "Contract testing and phased deployment pipelines for database migrations"
            ]
        },
        {
            "question_id": "DE_INT_08",
            "topic": "Data Modeling & Partitioning",
            "question_type": "Technical Architecture",
            "difficulty": "Mid-Level",
            "question_text": "How do you determine the optimal partitioning and clustering strategy in cloud data warehouses like BigQuery or Snowflake for a multi-terabyte fact table queried by both date ranges and customer IDs?",
            "context": "Query cost and latency optimization for enterprise customer analytics.",
            "ideal_key_points": [
                "Partitioning by event date/timestamp to restrict partition scanning for temporal queries",
                "Clustering / micro-partition sort keys on customer ID to minimize data block pruning",
                "Avoiding over-partitioning which leads to high metadata overhead and small files",
                "Monitoring query profile execution plans to verify partition elimination"
            ]
        },
        {
            "question_id": "DE_INT_09",
            "topic": "Disaster Recovery & Backfills",
            "question_type": "System Design",
            "difficulty": "Senior",
            "question_text": "How do you design an automated, idempotent backfill strategy in Apache Airflow to re-process 6 months of historical data after a business logic bug fix without overwhelming production database sources?",
            "context": "Massive historical replay for compliance metrics.",
            "ideal_key_points": [
                "Idempotent task design using partition overwrites (`INSERT OVERWRITE`) rather than appends",
                "Airflow concurrency caps, pool limits, and rate-limiting throttles on source systems",
                "Dynamic DAG generation or backfill execution commands running in isolated worker queues",
                "Data reconciliation scripts validating row counts and checksums post-backfill"
            ]
        },
        {
            "question_id": "DE_INT_10",
            "topic": "Cross-Functional Collaboration",
            "question_type": "Behavioral/STAR",
            "difficulty": "Mid-Level",
            "question_text": "Tell me about a situation where software engineers pushed an unannounced schema change to production that broke your data ingestion pipeline. How did you resolve the immediate breakage and establish long-term data contracts?",
            "context": "Engineering alignment and data contracts implementation.",
            "ideal_key_points": [
                "Situation & Task: Rapid triage of broken ingestion pipeline and stakeholder notification",
                "Action: Hotfixing parser logic followed by establishing formal Data Contracts (OpenLineage/Protobuf)",
                "Result: Zero breaking schema incidents in subsequent quarters and improved team trust",
                "Implementation of CI pre-merge pipeline validation for schema changes"
            ]
        },
    ],
    "Data Analyst": [
        {
            "question_id": "DA_INT_01",
            "topic": "SQL & Analytics",
            "question_type": "Technical Concept",
            "difficulty": "Mid-Level",
            "question_text": "How do SQL Window Functions like `ROW_NUMBER()`, `RANK()`, and `DENSE_RANK()` differ, and can you walk me through a real-world business analytics query where you would use `LEAD()` or `LAG()`?",
            "context": "Cohort retention and month-over-month revenue growth analysis.",
            "ideal_key_points": [
                "ROW_NUMBER assigns unique sequential integers without ties",
                "RANK leaves gaps after tied values; DENSE_RANK assigns sequential ranks without gaps",
                "LAG/LEAD access previous or subsequent row values within a partition",
                "Application: Calculating Month-over-Month (MoM) revenue growth or session churn without self-joins"
            ]
        },
        {
            "question_id": "DA_INT_02",
            "topic": "Business Metrics & KPIs",
            "question_type": "Scenario",
            "difficulty": "Mid-Level",
            "question_text": "If executive leadership notices that User Registrations surged by 40% last month but Monthly Recurring Revenue (MRR) remained completely flat, how would you structure your exploratory data analysis to uncover the root cause?",
            "context": "Product analytics and revenue funnel investigation.",
            "ideal_key_points": [
                "Segment user registrations by marketing acquisition channel, geography, and referral campaigns",
                "Analyze conversion funnel stages (Sign-up -> Activation -> Trial -> Paid Subscription)",
                "Check for free-tier exploitation, bot traffic, or checkout payment gateway friction",
                "Synthesize findings into actionable executive takeaways with clear visualization"
            ]
        },
        {
            "question_id": "DA_INT_03",
            "topic": "Data Storytelling & Stakeholder",
            "question_type": "Behavioral/STAR",
            "difficulty": "Mid-Level",
            "question_text": "Describe a scenario where a non-technical business stakeholder requested a specific metric, but your analysis showed the data contradicted their existing hypothesis. How did you communicate the insights constructively?",
            "context": "Stakeholder management and data-driven decision influencing.",
            "ideal_key_points": [
                "Clear STAR narrative with empathetic, consultative approach",
                "Using visual charts and clear non-technical analogies rather than complex statistical jargon",
                "Focusing on business outcomes and collaborative next steps rather than proving them wrong"
            ]
        },
        {
            "question_id": "DA_INT_04",
            "topic": "A/B Testing & Statistics",
            "question_type": "Technical Concept",
            "difficulty": "Mid-Level",
            "question_text": "How do you calculate the required sample size and duration for an A/B test before launch, and why is 'peeking' at p-values daily harmful to statistical validity?",
            "context": "E-commerce checkout conversion rate experimentation.",
            "ideal_key_points": [
                "Determining statistical power (80%), significance level alpha (0.05), baseline conversion, and Minimum Detectable Effect (MDE)",
                "Peeking inflation: Repeated significance testing drastically inflates Type I false positive rate",
                "Using fixed-horizon sample sizing or Sequential Testing (SPRT) frameworks if early stopping is required",
                "Checking for Sample Ratio Mismatch (SRM) to ensure clean randomization"
            ]
        },
        {
            "question_id": "DA_INT_05",
            "topic": "Cohort & Retention Analysis",
            "question_type": "Technical Architecture",
            "difficulty": "Mid-Level",
            "question_text": "How do you construct a triangular user retention cohort heatmap in SQL, and what key trends do you look for to distinguish healthy product adoption from churn?",
            "context": "SaaS monthly subscription cohort tracking.",
            "ideal_key_points": [
                "Defining cohort group by user first-activity/sign-up month",
                "Calculating subsequent activity periods (Month 0, Month 1, Month 2...) via date difference",
                "Looking for retention curves that flatten into a horizontal asymptote (product-market fit)",
                "Calculating Customer Lifetime Value (LTV) and Payback Period based on cohort curves"
            ]
        },
        {
            "question_id": "DA_INT_06",
            "topic": "Dashboard Design & UX",
            "question_type": "System Design",
            "difficulty": "Mid-Level",
            "question_text": "When building an executive-facing BI dashboard in PowerBI or Tableau, what principles do you follow to prevent information overload while still allowing power users to drill down into root causes?",
            "context": "C-suite executive KPI dashboard.",
            "ideal_key_points": [
                "F-pattern / inverted pyramid layout: High-level KPI cards at top, trend charts in middle, granular drill-downs below",
                "Consistent color coding (e.g. green/red for positive/negative variance against targets)",
                "Interactive cross-filtering and tooltips rather than cluttering the default view with dense data tables",
                "Fast query response times (<2s) using aggregated summary models and cached extracts"
            ]
        },
        {
            "question_id": "DA_INT_07",
            "topic": "Data Cleaning & Outlier Detection",
            "question_type": "Technical Concept",
            "difficulty": "Mid-Level",
            "question_text": "How do you identify and handle extreme outliers or data entry anomalies in financial transaction records without distorting overall average metrics?",
            "context": "Fraud detection and annual budget forecasting.",
            "ideal_key_points": [
                "Statistical methods: Interquartile Range (IQR 1.5x rule), Z-score (>3 standard deviations), or Isolation Forests",
                "Distinguishing true anomalies (large corporate purchases) from sensor/system errors",
                "Using robust central tendency metrics (median, trimmed mean, percentiles) alongside raw mean",
                "Documenting data imputation and exclusion decisions transparently in analysis logs"
            ]
        },
        {
            "question_id": "DA_INT_08",
            "topic": "SQL Query Optimization",
            "question_type": "Technical Architecture",
            "difficulty": "Senior",
            "question_text": "Your analytics query joining a 50-million-row user activity table with demographic data is timing out. What steps do you take in SQL to optimize execution time?",
            "context": "Daily automated KPI refresh on relational data warehouse.",
            "ideal_key_points": [
                "Inspect EXPLAIN query execution plan to find full table scans and nested loop joins",
                "Filter partitions and dates as early as possible before applying JOINs",
                "Replace correlated subqueries with Common Table Expressions (CTEs) or window functions",
                "Pre-aggregate granular event records in staging tables before joining with dimension tables"
            ]
        },
        {
            "question_id": "DA_INT_09",
            "topic": "Predictive Modeling Basics",
            "question_type": "Technical Concept",
            "difficulty": "Mid-Level",
            "question_text": "How would you build a simple customer lead scoring model using Logistic Regression in Python, and how would you evaluate its performance using Precision, Recall, and AUC-ROC?",
            "context": "Marketing qualified lead prioritization for sales teams.",
            "ideal_key_points": [
                "Feature engineering: Session count, page views, content downloads, and company size",
                "Train/test split and proper feature scaling to prevent data leakage",
                "Precision (minimizing wasted sales outreach) vs Recall (capturing all hot leads)",
                "Selecting optimal probability classification thresholds based on sales capacity"
            ]
        },
        {
            "question_id": "DA_INT_10",
            "topic": "Stakeholder Prioritization",
            "question_type": "Behavioral/STAR",
            "difficulty": "Mid-Level",
            "question_text": "Tell me about a time when you received three urgent, competing ad-hoc data requests from different department heads simultaneously. How did you prioritize your deliverables and manage expectations?",
            "context": "Cross-departmental analytics queue management.",
            "ideal_key_points": [
                "Situation & Task: Multiple simultaneous urgent requests with conflicting deadlines",
                "Action: Evaluating business impact / revenue tied to each request, proposing phased deliverables, transparent ticketing",
                "Result: Delivering high-impact analysis on time without quality compromise",
                "Setting up self-service dashboards to eliminate repetitive ad-hoc inquiries"
            ]
        },
    ],
    "ML Engineer": [
        {
            "question_id": "MLE_INT_01",
            "topic": "Model Deployment & Serving",
            "question_type": "Technical Architecture",
            "difficulty": "Mid-Level",
            "question_text": "You need to deploy a trained PyTorch computer vision model into production to serve real-time API requests with a sub-50ms p95 latency requirement. How would you design the serving architecture and what optimizations would you apply?",
            "context": "Low-latency microservice architecture on containerized infrastructure.",
            "ideal_key_points": [
                "Model quantization (INT8/FP16) and ONNX Runtime / TensorRT compilation",
                "Asynchronous microservice with FastAPI / Triton Inference Server / TorchServe",
                "Horizontal Pod Autoscaling (HPA) in Kubernetes with GPU/CPU utilization metrics",
                "Dynamic batching and response caching with Redis for repetitive requests"
            ]
        },
        {
            "question_id": "MLE_INT_02",
            "topic": "MLOps & Data Drift",
            "question_type": "System Design",
            "difficulty": "Senior",
            "question_text": "How do you detect Concept Drift vs. Data Drift in production machine learning models, and how would you build an automated retraining and canary rollout pipeline?",
            "context": "Production fraud detection or recommendation system.",
            "ideal_key_points": [
                "Data Drift: Statistical distribution shift in input features (KS-test, PSI / Population Stability Index)",
                "Concept Drift: Statistical relationship shift between features and target labels ($P(Y|X)$)",
                "Telemetry tracking with Prometheus, EvidentlyAI, or MLflow metrics",
                "Automated retraining triggers with shadow deployment / canary traffic split and rollback safeguards"
            ]
        },
        {
            "question_id": "MLE_INT_03",
            "topic": "Feature Engineering & Generalization",
            "question_type": "Technical Concept",
            "difficulty": "Mid-Level",
            "question_text": "What is Data Leakage in machine learning, how does it silently produce overly optimistic cross-validation scores, and what engineering practices guarantee zero leakage?",
            "context": "Time-series forecasting and tabular credit risk modeling.",
            "ideal_key_points": [
                "Data leakage occurs when future/test information is inadvertently exposed during training or scaling",
                "Examples: Scaling/imputing before train/test split, temporal leakage in time-series",
                "Remediation: Scikit-learn Pipelines, strict TimeSeriesSplit, and clean feature store boundaries"
            ]
        },
        {
            "question_id": "MLE_INT_04",
            "topic": "Distributed Model Training",
            "question_type": "System Design",
            "difficulty": "Senior",
            "question_text": "How do Data Parallelism (DDP) and Model Parallelism (FSDP / Megatron-LM) differ when scaling deep learning models across multiple GPUs, and how do you handle communication overhead?",
            "context": "Multi-GPU training of large vision and transformer models.",
            "ideal_key_points": [
                "DistributedDataParallel (DDP) copies model across GPUs and synchronizes gradients via AllReduce",
                "Fully Sharded Data Parallel (FSDP) shards model weights, gradients, and optimizer states across ranks (Zero Redundancy)",
                "Tensor / Pipeline parallelism splits individual layers or sequential stages across GPUs",
                "High-speed interconnects (NVLink/NCCL) and mixed precision (BF16/FP16) to reduce communication bandwidth"
            ]
        },
        {
            "question_id": "MLE_INT_05",
            "topic": "Class Imbalance & Metrics",
            "question_type": "Technical Concept",
            "difficulty": "Mid-Level",
            "question_text": "When building a credit card fraud detection model with a 0.01% positive fraud rate, why is Accuracy completely useless, and how do you choose between PR-AUC, F1-Score, and Focal Loss?",
            "context": "High-stakes fraud classification with extreme class asymmetry.",
            "ideal_key_points": [
                "Accuracy paradox: Predicting all negatives yields 99.99% accuracy but catches zero fraud",
                "Precision-Recall AUC focuses specifically on minority positive class performance",
                "Focal Loss dynamically down-weights easy negative examples during gradient updates",
                "Cost-sensitive matrix mapping financial loss per false negative vs customer friction per false positive"
            ]
        },
        {
            "question_id": "MLE_INT_06",
            "topic": "Feature Stores & Real-Time ML",
            "question_type": "Technical Architecture",
            "difficulty": "Senior",
            "question_text": "Why do enterprise ML architectures deploy Feature Stores like Feast or Hopsworks, and how do they resolve the online/offline training-serving skew?",
            "context": "Real-time personalization engine requiring sub-10ms feature retrieval.",
            "ideal_key_points": [
                "Dual storage layer: Low-latency Key-Value store (Redis/DynamoDB) for online inference + Columnar warehouse for offline training",
                "Point-in-time correct joins preventing future data leakage during training set generation",
                "Single feature definition preventing discrepancies between training Python code and production C++/Java inference",
                "Feature versioning, monitoring, and automated feature backfilling pipelines"
            ]
        },
        {
            "question_id": "MLE_INT_07",
            "topic": "Model Optimization & Quantization",
            "question_type": "Technical Concept",
            "difficulty": "Mid-Level",
            "question_text": "How do Post-Training Quantization (PTQ) and Quantization-Aware Training (QAT) reduce model memory footprint from FP32 to INT8, and how do you measure accuracy loss?",
            "context": "Edge device deployment and cloud GPU inference cost reduction.",
            "ideal_key_points": [
                "Mapping 32-bit floating point range to 8-bit integers via scale factor and zero-point calibration",
                "QAT models rounding errors during backprop using fake-quantization operators for higher accuracy retention",
                "Latency gains from INT8 tensor cores and reduced memory bandwidth bottlenecks",
                "Benchmarking against golden test sets measuring degradation in mAP / Top-1 Accuracy"
            ]
        },
        {
            "question_id": "MLE_INT_08",
            "topic": "CI/CD & Model Registry",
            "question_type": "System Design",
            "difficulty": "Mid-Level",
            "question_text": "How do you construct a production CI/CD pipeline for machine learning that automatically tests, benchmarks, registers, and stages candidate models?",
            "context": "Automated ML release lifecycle with MLflow and GitHub Actions.",
            "ideal_key_points": [
                "Continuous Integration: Unit tests for data preprocessing, code linting, and synthetic data regression tests",
                "Continuous Training: Automated model training on trigger with artifact versioning",
                "Model Registry: Tracking model signatures, lineage, hyperparameters, and evaluation metrics",
                "Gatekeeper checks: Automated comparison against currently deployed champion model before staging promotion"
            ]
        },
        {
            "question_id": "MLE_INT_09",
            "topic": "Recommender Systems & Cold Start",
            "question_type": "Technical Architecture",
            "difficulty": "Senior",
            "question_text": "How do you design a Two-Tower vector embedding architecture for candidate retrieval in a recommendation engine, and how do you handle the cold-start problem for new items?",
            "context": "Large-scale e-commerce item recommendation over 10M+ catalogue.",
            "ideal_key_points": [
                "User Tower and Item Tower generating dense vector embeddings in shared semantic space",
                "Approximate Nearest Neighbor (ANN) search (FAISS/Milvus/ScaNN) for sub-10ms retrieval of top 100 candidates",
                "Cold-start item mitigation: Content-based feature encoders (text, image, category embeddings)",
                "Exploration vs Exploitation: Multi-Armed Bandits (Thompson Sampling or UCB) for new item discovery"
            ]
        },
        {
            "question_id": "MLE_INT_10",
            "topic": "Production Model Outage",
            "question_type": "Behavioral/STAR",
            "difficulty": "Mid-Level",
            "question_text": "Describe a scenario where a newly deployed production model started making erratic predictions or showed a sudden 30% drop in key business metrics. How did you triage, rollback, and prevent recurrence?",
            "context": "Incident management for mission-critical ML deployment.",
            "ideal_key_points": [
                "Situation & Task: Sudden degradation in production model outputs and business alert trigger",
                "Action: Immediate fallback to heuristic rule-based champion model / previous checkpoint, logging bad payloads",
                "Root cause analysis: Identifying upstream API data format drift / missing feature values",
                "Result: Restored service within SLA and introduced payload validation guardrails"
            ]
        },
    ],
    "Backend Developer": [
        {
            "question_id": "BE_INT_01",
            "topic": "REST APIs & Microservices",
            "question_type": "Technical Architecture",
            "difficulty": "Mid-Level",
            "question_text": "How do you ensure idempotency in RESTful APIs, especially for critical payment processing or order creation endpoints where network timeouts cause client retries?",
            "context": "Financial transaction processing under intermittent network packet drops.",
            "ideal_key_points": [
                "Unique client-generated Idempotency-Key header stored in atomic cache (Redis / DB lock)",
                "Checking state before execution and returning cached identical responses for duplicate keys",
                "Transactional database boundaries (ACID) preventing duplicate account balance deductions",
                "Proper HTTP status codes (200 OK vs 201 Created vs 409 Conflict)"
            ]
        },
        {
            "question_id": "BE_INT_02",
            "topic": "Databases & Concurrency",
            "question_type": "System Design",
            "difficulty": "Mid-Level",
            "question_text": "Explain the difference between Optimistic Concurrency Control and Pessimistic Locking in relational databases. When would you choose one over the other in a high-concurrency ticket booking application?",
            "context": "High-concurrency inventory reservation with thousands of simultaneous checkout attempts.",
            "ideal_key_points": [
                "Optimistic Locking uses version numbers/timestamps (`WHERE version = N`); ideal for low-contention reads",
                "Pessimistic Locking uses explicit row locks (`SELECT ... FOR UPDATE`); prevents concurrent modifications",
                "Ticket booking with high race conditions benefits from distributed Redis locks or row-level pessimistic locks",
                "Handling deadlock detection, lock timeouts, and graceful client retries"
            ]
        },
        {
            "question_id": "BE_INT_03",
            "topic": "System Reliability & Outages",
            "question_type": "Behavioral/STAR",
            "difficulty": "Mid-Level",
            "question_text": "Tell me about a high-severity production outage or performance degradation you responded to. How did you isolate the root cause under pressure, mitigate the impact, and conduct the post-mortem?",
            "context": "Production site reliability and incident response.",
            "ideal_key_points": [
                "STAR format detailing triage, telemetry analysis (logs/metrics/traces), and mitigation",
                "Clear communication with engineering leads and customer support",
                "Blameless post-mortem identifying systemic fixes, automated tests, and circuit breakers"
            ]
        },
        {
            "question_id": "BE_INT_04",
            "topic": "Distributed Caching & Redis",
            "question_type": "Technical Architecture",
            "difficulty": "Mid-Level",
            "question_text": "How do Cache-Aside, Write-Through, and Write-Behind caching patterns differ, and how do you protect against Cache Stampede (Thundering Herd) when a popular key expires?",
            "context": "High-traffic web API caching layer.",
            "ideal_key_points": [
                "Cache-Aside: Application queries cache; on miss, reads DB and populates cache",
                "Write-Through: Application writes to cache, which synchronously updates DB",
                "Write-Behind: Asynchronous DB persistence for high write throughput",
                "Thundering Herd mitigation: Distributed mutex locks (Singleflight), probabilistic early expiration (XFetch), or background cache warmers"
            ]
        },
        {
            "question_id": "BE_INT_05",
            "topic": "Asynchronous Message Queues",
            "question_type": "System Design",
            "difficulty": "Mid-Level",
            "question_text": "How do you architect reliable background task workers using RabbitMQ or Kafka, including handling consumer crashes, Dead Letter Queues (DLQ), and exponential backoff retries?",
            "context": "Asynchronous email delivery and document conversion microservices.",
            "ideal_key_points": [
                "Explicit consumer acknowledgments (`ack`/`nack`) ensuring unacknowledged messages re-enter queue on worker crash",
                "Dead Letter Exchange/Queue (DLQ) routing poison-pill messages after maximum retry attempts",
                "Exponential backoff with jitter to prevent downstream service flooding during recovery",
                "Idempotent consumer processing to handle at-least-once message delivery"
            ]
        },
        {
            "question_id": "BE_INT_06",
            "topic": "Authentication & Security",
            "question_type": "Technical Concept",
            "difficulty": "Mid-Level",
            "question_text": "How do JSON Web Tokens (JWT) and Session-based Authentication differ in terms of scalability, revocation, and security vulnerabilities (XSS vs CSRF)?",
            "context": "Stateless microservice user authentication architecture.",
            "ideal_key_points": [
                "JWTs are stateless and self-contained; verified via public/private cryptographic signature without database lookup",
                "Session auth requires server-side storage (Redis/DB) enabling immediate revocation",
                "JWT Revocation strategies: Short expiry with refresh token rotation or Redis token blacklists",
                "Storage: HttpOnly SameSite cookies mitigating XSS, along with CSRF tokens"
            ]
        },
        {
            "question_id": "BE_INT_07",
            "topic": "Database Sharding & Scaling",
            "question_type": "System Design",
            "difficulty": "Senior",
            "question_text": "When a single Postgres instance reaches hardware limits, how do you design horizontal database sharding? What are the tradeoffs in choosing a shard key, and how do you execute cross-shard queries?",
            "context": "Scaling user transaction data from 100GB to 50TB.",
            "ideal_key_points": [
                "Shard key selection (e.g., Tenant ID or User ID) to distribute write load evenly without hotspots",
                "Consistent hashing algorithms to minimize data rebalancing when adding new shards",
                "Tradeoffs: Cross-shard joins are slow and complex, requiring two-phase commits (2PC) or scatter-gather queries",
                "Alternative approaches: Read replicas, connection pooling (PgBouncer), and vertical partitioning before full sharding"
            ]
        },
        {
            "question_id": "BE_INT_08",
            "topic": "API Rate Limiting",
            "question_type": "Technical Architecture",
            "difficulty": "Mid-Level",
            "question_text": "How do the Token Bucket, Leaky Bucket, and Sliding Window Log algorithms differ for API rate limiting, and how do you implement distributed rate limiting with Redis?",
            "context": "Public developer API gateway protecting against DoS and abusive crawlers.",
            "ideal_key_points": [
                "Token Bucket allows controlled traffic bursts up to capacity; Leaky Bucket smoothens output rate to constant pace",
                "Sliding Window Counter using Redis sorted sets (ZSET) or atomic Lua scripts to prevent boundary race conditions",
                "Returning standard HTTP headers (`X-RateLimit-Limit`, `X-RateLimit-Remaining`, `Retry-After`) with 429 Too Many Requests",
                "Tiered rate limits based on API key tier and IP address fallbacks"
            ]
        },
        {
            "question_id": "BE_INT_09",
            "topic": "Microservices Decomposition",
            "question_type": "System Design",
            "difficulty": "Senior",
            "question_text": "How do you migrate a critical domain from a legacy monolithic application to an independent microservice using the Strangler Fig pattern without downtime?",
            "context": "Decomposing legacy monolith into independent services.",
            "ideal_key_points": [
                "Identify bounded context (Domain-Driven Design) with clear database separation",
                "Deploy API Gateway / reverse proxy intercepting traffic and routing incrementally to new service",
                "Dual-write / CDC data synchronization between legacy and new databases",
                "Feature flags for traffic splitting, gradual canary cutover, and instant rollback capability"
            ]
        },
        {
            "question_id": "BE_INT_10",
            "topic": "Technical Debt vs Deadlines",
            "question_type": "Behavioral/STAR",
            "difficulty": "Mid-Level",
            "question_text": "Describe a situation where product leadership wanted to push new features rapidly, but accumulating technical debt was causing performance regressions. How did you advocate for refactoring and balance both priorities?",
            "context": "Engineering roadmap management and stakeholder negotiation.",
            "ideal_key_points": [
                "Situation & Task: Increasing regression bugs and declining developer velocity due to legacy code",
                "Action: Quantifying debt impact in terms of customer downtime and latency SLAs, proposing dedicated 20% refactoring sprints",
                "Result: Successful refactoring of critical modules leading to 40% faster feature turnaround in subsequent quarters",
                "Establishing shared engineering health metrics tracked in sprint planning"
            ]
        },
    ],
    "AI Engineer": [
        {
            "question_id": "AIE_INT_01",
            "topic": "RAG Systems & Vector DBs",
            "question_type": "Technical Architecture",
            "difficulty": "Senior",
            "question_text": "When designing an enterprise Retrieval-Augmented Generation (RAG) system over millions of complex PDF documents, how do you optimize chunking strategies, embedding retrieval, and re-ranking to minimize LLM hallucinations?",
            "context": "Enterprise knowledge base search with tables, diagrams, and domain-specific terminology.",
            "ideal_key_points": [
                "Semantic/hierarchical chunking with metadata enrichment (parent-child chunking)",
                "Hybrid search combining dense vector embeddings (cosine/dot-product) with sparse BM25 keyword search",
                "Cross-encoder re-ranking (e.g. Cohere Re-ranker or BGE-Reranker) on top-K results",
                "Context compression, prompt guardrails, and citation verification to eliminate hallucinations"
            ]
        },
        {
            "question_id": "AIE_INT_02",
            "topic": "Agentic AI & Tool Calling",
            "question_type": "System Design",
            "difficulty": "Mid-Level",
            "question_text": "How do LangGraph or cyclic state graphs solve the limitations of standard linear LangChain chains when building autonomous multi-step agents that require loop termination, human-in-the-loop validation, and state recovery?",
            "context": "Autonomous coding or data analysis agent with multi-turn feedback loops.",
            "ideal_key_points": [
                "Linear chains cannot loop, adaptively branch, or re-evaluate state without hacky wrappers",
                "LangGraph models agent workflows as state machines with cyclic nodes and conditional routing edges",
                "Persistence/Checkpointers enable pause-and-resume for human-in-the-loop assessments",
                "Defensive loop ceilings and repetition guards prevent infinite execution and runaway LLM costs"
            ]
        },
        {
            "question_id": "AIE_INT_03",
            "topic": "LLM Evaluation & Guardrails",
            "question_type": "Technical Concept",
            "difficulty": "Mid-Level",
            "question_text": "How do you systematically evaluate and benchmark LLM application quality in production beyond simple eye-balling? What metrics and tools do you use for faithfulness, answer relevance, and prompt injection defense?",
            "context": "Production deployment of customer-facing AI agent.",
            "ideal_key_points": [
                "Evaluation frameworks (Ragas, TruLens, DeepEval) measuring Faithfulness, Answer Relevance, Context Recall",
                "Deterministic unit tests with golden benchmark datasets and rubric-graded evaluation",
                "Security guardrails (NeMo Guardrails, Llama Guard) for prompt injection and PII leakage",
                "Continuous monitoring of cost, latency (TTFT / Time to First Token), and token throughput"
            ]
        },
        {
            "question_id": "AIE_INT_04",
            "topic": "Fine-Tuning vs RAG vs Prompting",
            "question_type": "System Design",
            "difficulty": "Mid-Level",
            "question_text": "What is your decision framework for determining whether a business problem should be solved via Prompt Engineering, In-Context RAG, Parameter-Efficient Fine-Tuning (LoRA / QLoRA), or Full Model Fine-Tuning?",
            "context": "Strategic AI architecture decision for specialized domain enterprise adoption.",
            "ideal_key_points": [
                "Prompting: Fastest iteration, best for general reasoning and structured output formatting",
                "RAG: Ideal when knowledge changes frequently or requires strict factual grounding and citations",
                "PEFT / LoRA: Best when adapting style, tone, specialized syntax (SQL/code), or reducing latency/prompt size",
                "Full Fine-Tuning: Justified only when introducing entirely new languages or foundational pre-training capabilities"
            ]
        },
        {
            "question_id": "AIE_INT_05",
            "topic": "Context Window & Token Economics",
            "question_type": "Technical Architecture",
            "difficulty": "Senior",
            "question_text": "In a multi-turn conversational AI application with long user sessions, how do you architect context management to prevent exceeding token limits, degrading response quality ('Lost in the Middle'), and incurring high API costs?",
            "context": "Enterprise customer support agent maintaining multi-hour sessions.",
            "ideal_key_points": [
                "Sliding message window buffer with recursive summarization of older conversational turns",
                "Episodic memory vector storage retrieving relevant past context on-demand",
                "Context compression and prompt pruning eliminating redundant boilerplate",
                "Prompt caching (e.g. Anthropic/OpenAI prompt caching) to reduce latency and token costs by 50-90%"
            ]
        },
        {
            "question_id": "AIE_INT_06",
            "topic": "Structured Outputs & Function Calling",
            "question_type": "Technical Concept",
            "difficulty": "Mid-Level",
            "question_text": "How do you guarantee 100% deterministic JSON schemas from non-deterministic LLMs when extracting complex entities or orchestrating backend API tool calls?",
            "context": "Autonomous order fulfillment agent invoking backend REST endpoints.",
            "ideal_key_points": [
                "Pydantic schema validation with Instructor / OpenAI Structured Outputs (Constrained Grammar decoding)",
                "Grammar-based logit masking ensuring token sampling strictly adheres to JSON grammar",
                "Defensive retry loops with automatic error feedback prompts on schema parse failures",
                "Comprehensive unit tests with malformed inputs to verify exception handling"
            ]
        },
        {
            "question_id": "AIE_INT_07",
            "topic": "Multi-Agent Architectures",
            "question_type": "System Design",
            "difficulty": "Senior",
            "question_text": "How do you design a Hierarchical Multi-Agent System (Supervisor-Worker pattern) where specialized agents handle data extraction, coding, critique, and synthesis collaboratively?",
            "context": "Autonomous financial report generation and equity research system.",
            "ideal_key_points": [
                "Supervisor agent planning sub-tasks and routing intermediate state to specialized worker agents",
                "Shared blackboard state graph with typed message channels preventing circular loops",
                "Critic / Validator agent performing automated rubric checks before final deliverable approval",
                "Defensive termination conditions and execution timeouts across all sub-agents"
            ]
        },
        {
            "question_id": "AIE_INT_08",
            "topic": "Vector DB Scaling & Indexing",
            "question_type": "Technical Architecture",
            "difficulty": "Senior",
            "question_text": "How do HNSW (Hierarchical Navigable Small World) and IVF-PQ (Inverted File Product Quantization) indexes differ in vector databases like Pinecone, Qdrant, and Milvus, and what are the latency vs recall tradeoffs?",
            "context": "100-million vector embedding search index.",
            "ideal_key_points": [
                "HNSW builds multi-layer proximity graphs; provides superior recall and sub-5ms query latency at the expense of high RAM usage",
                "IVF-PQ clusters vectors and compresses high-dimensional floats into compact byte codes; extremely memory-efficient",
                "Hybrid metadata filtering: Pre-filtering vs Post-filtering performance implications",
                "Managing live index updates without stalling active search queries"
            ]
        },
        {
            "question_id": "AIE_INT_09",
            "topic": "AI Safety & Guardrails",
            "question_type": "Technical Concept",
            "difficulty": "Mid-Level",
            "question_text": "How do you implement real-time safety guardrails to intercept Prompt Injections, Jailbreaks, PII data exfiltration, and toxic responses in an enterprise customer-facing LLM application?",
            "context": "Healthcare or Banking public chatbot deployment.",
            "ideal_key_points": [
                "Input sanitization: Regex filters and dedicated classifier models (Llama Guard / NeMo Guardrails)",
                "PII masking / tokenization (Microsoft Presidio) before payload is dispatched to external LLM APIs",
                "Canary tokens and prompt delimiters to identify prompt leakage",
                "Output validation intercepting unsafe hallucinated claims or toxic advice before user display"
            ]
        },
        {
            "question_id": "AIE_INT_10",
            "topic": "Runaway AI Loop Incident",
            "question_type": "Behavioral/STAR",
            "difficulty": "Mid-Level",
            "question_text": "Describe a production incident where an autonomous LLM agent entered an unexpected recursive loop or incurred runaway API costs. How did you halt the incident, diagnose the logic flaw, and implement defensive circuit breakers?",
            "context": "Autonomous agent incident management and cost control.",
            "ideal_key_points": [
                "Situation & Task: Sudden API cost spike and latency alert caused by agent tool call recursion",
                "Action: Triggering emergency kill-switch / token budget circuit breaker and inspecting execution traces (LangSmith)",
                "Fix: Implementing strict max-recursion depth counters, state diff checks, and defensive stopping criteria",
                "Result: 100% elimination of runaway loops and automated daily budget alerts"
            ]
        },
    ]
}


# ============================================================================
# 2. Question Generation Engine (LLM-Powered + Curated Fallback)
# ============================================================================
def generate_mock_interview_questions(
    target_role: str,
    focus_topic: str = "Full Role Interview",
    difficulty: str = "Mid-Level",
    num_questions: int = 3,
    candidate_skills: Optional[List[str]] = None,
    use_llm: bool = True,
) -> List[MockInterviewQuestion]:
    """
    Generate a tailored, realistic sequence of technical, system design, and behavioral
    mock interview questions for a candidate.

    Attempts OpenRouter LLM generation first; seamlessly falls back to curated
    industry question banks on any timeout or network error.
    """
    num_questions = max(1, min(10, num_questions))
    norm_role = target_role if target_role in CURATED_INTERVIEW_BANKS else "Data Engineer"


    if use_llm:
        try:
            from utils.llm import get_llm
            from langchain_core.messages import SystemMessage, HumanMessage

            llm = get_llm(temperature=0.3, timeout=20.0)

            skills_str = ", ".join(candidate_skills) if candidate_skills else "Industry Standard Competencies"
            prompt = (
                f"You are an Elite Principal Engineer and Hiring Manager conducting a realistic technical mock interview.\n"
                f"Target Career Role: {norm_role}\n"
                f"Candidate Experience Tier: {difficulty}\n"
                f"Interview Focus: {focus_topic}\n"
                f"Candidate Claimed Skills: {skills_str}\n"
                f"Required Number of Questions: {num_questions}\n\n"
                f"Generate exactly {num_questions} realistic, conversational interview questions that test practical engineering depth, "
                f"architecture trade-offs, and communication. Include 1 behavioral/scenario question and {num_questions - 1} technical/architecture questions.\n\n"
                f"Return strictly a valid JSON array of objects with the following schema, with no markdown code fence wrappers or extra commentary:\n"
                f"[\n"
                f"  {{\n"
                f'    "question_id": "INT_01",\n'
                f'    "topic": "Core Topic",\n'
                f'    "question_type": "Technical Architecture",\n'
                f'    "difficulty": "{difficulty}",\n'
                f'    "question_text": "Conversational, realistic interviewer prompt...",\n'
                f'    "context": "Production background scenario",\n'
                f'    "ideal_key_points": ["Key concept 1", "Key concept 2", "Key concept 3"]\n'
                f"  }}\n"
                f"]"
            )

            response = llm.invoke([
                SystemMessage(content="You are a principal technical interviewer at a top technology company. Return strictly valid JSON array."),
                HumanMessage(content=prompt)
            ])

            raw_text = response.content.strip()
            raw_text = re.sub(r"^```(?:json)?", "", raw_text, flags=re.MULTILINE).strip()
            raw_text = re.sub(r"```$", "", raw_text, flags=re.MULTILINE).strip()

            parsed_list = json.loads(raw_text)
            if isinstance(parsed_list, list) and len(parsed_list) > 0:
                results = []
                for i, item in enumerate(parsed_list[:num_questions]):
                    results.append(MockInterviewQuestion(
                        question_id=item.get("question_id", f"LLM_INT_{i+1}"),
                        topic=item.get("topic", focus_topic),
                        question_type=item.get("question_type", "Technical"),
                        difficulty=item.get("difficulty", difficulty),
                        question_text=item.get("question_text", f"Question {i+1} regarding {focus_topic}"),
                        context=item.get("context", ""),
                        ideal_key_points=item.get("ideal_key_points", [])
                    ))
                if results:
                    return results
        except Exception:
            # Gracefully fallback to curated bank on LLM errors
            pass

    # Fallback to curated question bank
    bank = CURATED_INTERVIEW_BANKS.get(norm_role, CURATED_INTERVIEW_BANKS["Data Engineer"])

    # If specific focus topic requested, prioritize matching topic questions
    if focus_topic and focus_topic != "Full Role Interview":
        filtered = [q for q in bank if focus_topic.lower() in q.get("topic", "").lower()]
        if filtered:
            bank = filtered + [q for q in bank if q not in filtered]

    selected_questions: List[MockInterviewQuestion] = []
    for i in range(min(num_questions, len(bank))):
        q_raw = bank[i % len(bank)]
        selected_questions.append(MockInterviewQuestion(
            question_id=q_raw["question_id"],
            topic=q_raw["topic"],
            question_type=q_raw["question_type"],
            difficulty=q_raw["difficulty"],
            question_text=q_raw["question_text"],
            context=q_raw.get("context", ""),
            ideal_key_points=q_raw.get("ideal_key_points", [])
        ))

    return selected_questions


# ============================================================================
# 3. Conversational Interactivity & Acknowledgment Generator
# ============================================================================
def generate_interviewer_acknowledgment(
    topic: str,
    candidate_answer: str,
    next_question_num: int,
    total_questions: int,
) -> str:
    """
    Generate a natural, supportive human-like interviewer transition remark
    before presenting the next question.
    """
    ans_len = len(candidate_answer.strip()) if candidate_answer else 0

    if ans_len < 30:
        base_remark = f"Thank you for sharing your thoughts on {topic}. "
    elif ans_len < 150:
        base_remark = f"Good foundational explanation on {topic}. "
    else:
        base_remark = f"Excellent, that's a thorough and practical response regarding {topic}. "

    if next_question_num <= total_questions:
        transition = f"Let's move to our next area (Question {next_question_num} of {total_questions})."
    else:
        transition = "That concludes all our interview questions! Let's analyze your overall performance and generate your detailed feedback."

    return base_remark + transition


def create_mock_interview_session(
    target_role: str,
    focus_topic: str = "Full Role Interview",
    difficulty: str = "Mid-Level",
    num_questions: int = 3,
    user_id: Optional[int] = None,
    candidate_skills: Optional[List[str]] = None,
    use_llm: bool = True,
) -> MockInterviewSession:
    """
    Initialize a new MockInterviewSession with generated questions.
    """
    questions = generate_mock_interview_questions(
        target_role=target_role,
        focus_topic=focus_topic,
        difficulty=difficulty,
        num_questions=num_questions,
        candidate_skills=candidate_skills,
        use_llm=use_llm,
    )

    now_iso = datetime.datetime.now().isoformat()
    return MockInterviewSession(
        session_id=str(uuid.uuid4())[:8],
        user_id=user_id,
        target_role=target_role,
        focus_topic=focus_topic,
        difficulty=difficulty,
        interviewer_persona="Senior Technical Hiring Lead",
        questions=questions,
        turns=[],
        current_question_idx=0,
        is_completed=False,
        feedback=None,
        created_at=now_iso,
    )


def record_candidate_answer(
    session: MockInterviewSession,
    candidate_answer: str,
    is_voice: bool = False,
) -> Tuple[MockInterviewSession, str]:
    """
    Record candidate's answer for the active question, generate interviewer remark,
    and advance the state machine to the next question.
    """
    if session.is_completed or session.current_question_idx >= len(session.questions):
        return session, "Interview is already complete."

    current_q = session.questions[session.current_question_idx]
    next_idx = session.current_question_idx + 1

    remark = generate_interviewer_acknowledgment(
        topic=current_q.topic,
        candidate_answer=candidate_answer,
        next_question_num=next_idx + 1,
        total_questions=len(session.questions),
    )

    turn = MockInterviewTurn(
        question_index=session.current_question_idx,
        question_id=current_q.question_id,
        question_text=current_q.question_text,
        topic=current_q.topic,
        question_type=current_q.question_type,
        difficulty=current_q.difficulty,
        candidate_answer=candidate_answer.strip(),
        interviewer_remark=remark,
        is_voice_response=is_voice,
        timestamp=datetime.datetime.now().isoformat(),
    )

    session.turns.append(turn)
    session.current_question_idx = next_idx

    if session.current_question_idx >= len(session.questions):
        session.is_completed = True
        session.completed_at = datetime.datetime.now().isoformat()

    return session, remark


# ============================================================================
# 4. Holistic Evaluation Engine (LLM + Rubric Fallback)
# ============================================================================
def evaluate_mock_interview(
    session: MockInterviewSession,
    use_llm: bool = True,
) -> MockInterviewFeedback:
    """
    Conduct a comprehensive evaluation across all interview turns.
    Evaluates Technical Depth, Communication Clarity, Problem Solving, and STAR Structure.
    Generates question-by-question model answers and hiring manager readiness verdict.
    """
    if not session.turns:
        # Fallback for empty session
        return MockInterviewFeedback(
            overall_score=0.0,
            technical_score=0.0,
            communication_score=0.0,
            problem_solving_score=0.0,
            structure_score=0.0,
            readiness_verdict="Not Yet Assessed",
            summary="No candidate answers recorded for this session.",
            strengths_summary=[],
            weaknesses_summary=["Session was submitted without answers."],
            recommendations=["Complete all interview turns to receive actionable feedback."],
            question_feedbacks=[],
        )

    if use_llm:
        try:
            from utils.llm import get_llm
            from langchain_core.messages import SystemMessage, HumanMessage

            llm = get_llm(temperature=0.2, timeout=30.0)

            turns_payload = []
            for t in session.turns:
                turns_payload.append({
                    "question_index": t.question_index,
                    "topic": t.topic,
                    "question": t.question_text,
                    "candidate_answer": t.candidate_answer,
                })

            eval_prompt = (
                f"You are a Staff Engineer and Principal Hiring Manager evaluating a technical mock interview.\n"
                f"Target Role: {session.target_role}\n"
                f"Difficulty Tier: {session.difficulty}\n"
                f"Interview Transcript:\n{json.dumps(turns_payload, indent=2)}\n\n"
                f"Evaluate the candidate strictly on a 0.0 to 10.0 scale across 4 core competencies:\n"
                f"1. technical_score: Depth, accuracy, and engineering best practices.\n"
                f"2. communication_score: Clarity, articulation, conciseness.\n"
                f"3. problem_solving_score: Architecture mindset, trade-off analysis, root-cause methodology.\n"
                f"4. structure_score: Logical sequencing, STAR method on behavioral questions.\n\n"
                f"Calculate overall_score as the weighted average: 0.35*tech + 0.25*comm + 0.25*problem_solving + 0.15*structure.\n"
                f"Select readiness_verdict from: 'Strong Hire (9.0+)', 'Hire (7.5-8.9)', 'Borderline / Needs Practice (5.5-7.4)', 'Not Yet Ready (<5.5)'.\n\n"
                f"Provide per-question breakdown including what was strong, what was missing, and an exemplary Staff-Engineer model answer.\n\n"
                f"Return STRICTLY a JSON object matching this schema with no markdown code fences:\n"
                f"{{\n"
                f'  "overall_score": 8.5,\n'
                f'  "technical_score": 8.5,\n'
                f'  "communication_score": 8.0,\n'
                f'  "problem_solving_score": 9.0,\n'
                f'  "structure_score": 8.0,\n'
                f'  "readiness_verdict": "Hire",\n'
                f'  "summary": "Executive candidate debrief...",\n'
                f'  "strengths_summary": ["Strength 1", "Strength 2"],\n'
                f'  "weaknesses_summary": ["Gap 1", "Gap 2"],\n'
                f'  "recommendations": ["Recommendation 1", "Recommendation 2"],\n'
                f'  "question_feedbacks": [\n'
                f'    {{\n'
                f'      "question_index": 0,\n'
                f'      "question_text": "...",\n'
                f'      "topic": "...",\n'
                f'      "candidate_answer": "...",\n'
                f'      "score": 8.5,\n'
                f'      "strengths": ["..."],\n'
                f'      "improvements": ["..."],\n'
                f'      "model_answer": "Staff Engineer exemplary answer..."\n'
                f'    }}\n'
                f'  ]\n'
                f"}}"
            )

            resp = llm.invoke([
                SystemMessage(content="You are a principal hiring manager. Return strictly valid JSON object."),
                HumanMessage(content=eval_prompt)
            ])

            raw = resp.content.strip()
            raw = re.sub(r"^```(?:json)?", "", raw, flags=re.MULTILINE).strip()
            raw = re.sub(r"```$", "", raw, flags=re.MULTILINE).strip()

            parsed = json.loads(raw)
            q_feedbacks = []
            for item in parsed.get("question_feedbacks", []):
                q_feedbacks.append(QuestionFeedback(
                    question_index=int(item.get("question_index", 0)),
                    question_text=item.get("question_text", ""),
                    topic=item.get("topic", "Technical"),
                    candidate_answer=item.get("candidate_answer", ""),
                    score=float(item.get("score", 7.0)),
                    strengths=item.get("strengths", []),
                    improvements=item.get("improvements", []),
                    model_answer=item.get("model_answer", "State core architecture trade-offs, metrics, and production safeguards.")
                ))

            feedback_obj = MockInterviewFeedback(
                overall_score=round(float(parsed.get("overall_score", 7.5)), 1),
                technical_score=round(float(parsed.get("technical_score", 7.5)), 1),
                communication_score=round(float(parsed.get("communication_score", 7.5)), 1),
                problem_solving_score=round(float(parsed.get("problem_solving_score", 7.5)), 1),
                structure_score=round(float(parsed.get("structure_score", 7.5)), 1),
                readiness_verdict=parsed.get("readiness_verdict", "Hire"),
                summary=parsed.get("summary", "Solid performance showing clear technical foundations."),
                strengths_summary=parsed.get("strengths_summary", []),
                weaknesses_summary=parsed.get("weaknesses_summary", []),
                recommendations=parsed.get("recommendations", []),
                question_feedbacks=q_feedbacks,
            )
            session.feedback = feedback_obj
            return feedback_obj
        except Exception:
            # Fallback to deterministic evaluation
            pass

    # Deterministic Rubric-Based Fallback
    q_feedbacks = []
    total_q_score = 0.0

    for turn in session.turns:
        ans = turn.candidate_answer.strip()
        ans_lower = ans.lower()
        word_count = len(ans.split())

        # Match ideal key points from original question if available
        matched_q = next((q for q in session.questions if q.question_id == turn.question_id), None)
        key_points = matched_q.ideal_key_points if matched_q else []

        points_matched = 0
        strengths = []
        improvements = []

        if key_points:
            for kp in key_points:
                kp_words = [w.lower() for w in re.findall(r"\w+", kp) if len(w) > 3]
                if any(w in ans_lower for w in kp_words):
                    points_matched += 1

        # Score heuristics
        if word_count == 0:
            score = 1.0
            improvements.append("No response provided for this question.")
        elif word_count < 25:
            score = 4.5
            strengths.append("Addressed the question directly.")
            improvements.append("Response is very brief; provide architectural depth and concrete metrics.")
        elif word_count < 75:
            score = 6.8 + (1.2 * (points_matched / max(1, len(key_points))))
            strengths.append("Demonstrated solid conceptual understanding.")
            improvements.append("Elaborate on production edge cases, failure recovery, and trade-offs.")
        else:
            score = 8.0 + (1.8 * (points_matched / max(1, len(key_points))))
            strengths.append("Detailed, well-structured engineering explanation.")
            strengths.append("Clear articulation of production strategies.")
            improvements.append("Structure with STAR bullet points for maximum executive impact.")

        score = min(10.0, max(1.0, round(score, 1)))
        total_q_score += score

        # Build model answer
        model_ans = (
            f"A Staff-level answer begins with a clear high-level framework: (1) Diagnosing the operational bottleneck, "
            f"(2) Explaining architectural trade-offs, and (3) Implementing safeguards like automated testing, "
            f"telemetry monitoring, and idempotent rollback policies."
        )
        if key_points:
            model_ans += " Key expected aspects include: " + "; ".join(key_points) + "."

        q_feedbacks.append(QuestionFeedback(
            question_index=turn.question_index,
            question_text=turn.question_text,
            topic=turn.topic,
            candidate_answer=turn.candidate_answer,
            score=score,
            strengths=strengths or ["Clear effort demonstrated."],
            improvements=improvements or ["Deepen coverage of distributed failure scenarios."],
            model_answer=model_ans,
        ))

    num_turns = max(1, len(session.turns))
    avg_score = round(total_q_score / num_turns, 1)

    tech_score = min(10.0, round(avg_score * 0.95, 1))
    comm_score = min(10.0, round(avg_score * 1.02, 1))
    prob_score = min(10.0, round(avg_score * 0.98, 1))
    struct_score = min(10.0, round(avg_score * 0.92, 1))

    if avg_score >= 8.5:
        verdict = "Strong Hire (Excellent Technical Depth)"
    elif avg_score >= 7.0:
        verdict = "Hire (Meets Industry Benchmarks)"
    elif avg_score >= 5.0:
        verdict = "Borderline / Needs Targeted Practice"
    else:
        verdict = "Not Yet Ready (Foundational Skill Gaps)"

    feedback_obj = MockInterviewFeedback(
        overall_score=avg_score,
        technical_score=tech_score,
        communication_score=comm_score,
        problem_solving_score=prob_score,
        structure_score=struct_score,
        readiness_verdict=verdict,
        summary=f"Candidate demonstrated {avg_score}/10 performance across {num_turns} interview questions for {session.target_role}.",
        strengths_summary=[
            "Practical familiarity with foundational workflows and tooling",
            "Clear and responsive communication style",
        ],
        weaknesses_summary=[
            "Deepen coverage of edge cases, distributed bottlenecks, and failure recovery",
            "Quantify technical achievements using explicit metrics (% improvement, latency reductions)",
        ],
        recommendations=[
            f"Review Flashcards and diagnostic quizzes for {session.target_role}",
            "Practice the STAR method (Situation, Task, Action, Result) for scenario questions",
        ],
        question_feedbacks=q_feedbacks,
    )

    session.feedback = feedback_obj
    return feedback_obj


# ============================================================================
# 5. Export & Report Generator
# ============================================================================
def format_interview_markdown_report(session: MockInterviewSession) -> str:
    """
    Format a complete mock interview debrief report into clean markdown.
    """
    if not session.feedback:
        return f"# Mock Interview Report: {session.target_role}\n\n*Session in progress or unevaluated.*"

    fb = session.feedback
    md = [
        f"# 🎙️ AI Mock Interview Debrief: {session.target_role}",
        f"**Session ID**: `{session.session_id}` • **Date**: `{session.created_at[:10]}` • **Difficulty**: `{session.difficulty}`",
        f"**Interviewer Persona**: {session.interviewer_persona}",
        "",
        "---",
        "",
        "## 📊 Executive Scorecard",
        f"- **Overall Performance**: `{fb.overall_score:.1f} / 10.0`",
        f"- **Technical Accuracy & Depth**: `{fb.technical_score:.1f} / 10.0`",
        f"- **Communication & Articulation**: `{fb.communication_score:.1f} / 10.0`",
        f"- **Problem Solving & Architecture**: `{fb.problem_solving_score:.1f} / 10.0`",
        f"- **Structure & STAR Method**: `{fb.structure_score:.1f} / 10.0`",
        f"- **Hiring Decision Verdict**: **`{fb.readiness_verdict}`**",
        "",
        f"> **Executive Summary**: {fb.summary}",
        "",
        "### 🌟 Standout Strengths",
    ]

    for s in fb.strengths_summary:
        md.append(f"- ✅ **{s}**")

    md.extend(["", "### 🎯 Priority Growth Areas"])
    for w in fb.weaknesses_summary:
        md.append(f"- ⚠️ **{w}**")

    md.extend(["", "### 📚 Recommended Next Steps in Learning Coach"])
    for r in fb.recommendations:
        md.append(f"- 🚀 **{r}**")

    md.extend(["", "---", "", "## 📝 Question-by-Question Detailed Breakdown", ""])

    for qf in fb.question_feedbacks:
        md.extend([
            f"### Question {qf.question_index + 1}: {qf.topic} (`Score: {qf.score:.1f}/10`)",
            f"**Prompt**: *\"{qf.question_text}\"*",
            "",
            f"**Your Answer**:",
            f"> {qf.candidate_answer if qf.candidate_answer else '*No response provided.*'}",
            "",
            "**Interviewer Assessment**:",
        ])
        for s in qf.strengths:
            md.append(f"- **Strength**: {s}")
        for imp in qf.improvements:
            md.append(f"- **Opportunity**: {imp}")

        md.extend([
            "",
            f"**💡 Exemplary Staff Engineer Model Answer**:",
            f"```",
            f"{qf.model_answer}",
            f"```",
            "",
        ])

    return "\n".join(md)


def update_skill_validations_with_interview(
    skill_validations: List[SkillValidation],
    interview_feedback: MockInterviewFeedback,
) -> List[SkillValidation]:
    """
    Updates skill validations with interview evidence from MockInterviewFeedback.
    Maps question feedback topics to skills and sets interview_validated and interview_score.
    """
    if not skill_validations or not interview_feedback:
        return skill_validations

    # Map question feedback topics to scores (0.0 - 10.0 scale)
    topic_scores: Dict[str, float] = {}
    for qf in interview_feedback.question_feedbacks:
        topic_lower = qf.topic.lower()
        score = qf.score if qf.score <= 10.0 else qf.score / 10.0
        topic_scores[topic_lower] = score

    overall_score = (
        interview_feedback.technical_score
        if interview_feedback.technical_score <= 10.0
        else interview_feedback.technical_score / 10.0
    )

    updated: List[SkillValidation] = []
    for val in skill_validations:
        val_copy = val.model_copy() if hasattr(val, "model_copy") else val.copy()
        s_lower = val_copy.skill.lower()

        # Check if topic matches skill name or vice versa
        matched_score: Optional[float] = None
        for t_k, sc in topic_scores.items():
            if s_lower in t_k or t_k in s_lower:
                matched_score = sc
                break

        # Fallback to overall technical interview score if present
        if matched_score is None and overall_score is not None:
            matched_score = overall_score

        if matched_score is not None:
            val_copy.interview_score = round(matched_score, 1)
            val_copy.interview_validated = (matched_score >= 7.0)

        updated.append(val_copy)

    return updated

