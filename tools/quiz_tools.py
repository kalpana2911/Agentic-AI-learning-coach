"""Quiz generation and answer evaluation tools."""
import os
import uuid
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from models.schemas import Quiz, QuizQuestion, AnswerEvaluation
from utils.helpers import get_resource_for_skill


VALID_DIFFICULTIES = {"Easy", "Medium", "Hard"}

# Curated topic-specific questions with exactly 4 options
CURATED_QUIZ_BANK: Dict[str, List[Dict[str, Any]]] = {
    "ETL": [
        {
            "question": "What is the primary function of the 'Extract' phase in an ETL pipeline?",
            "options": [
                "Retrieving raw data from heterogeneous source systems",
                "Deleting redundant tables from the destination database",
                "Compressing analytical storage log files",
                "Training predictive machine learning models"
            ],
            "correct_answer": "Retrieving raw data from heterogeneous source systems",
            "explanation": "Extraction captures raw data from transactional databases, APIs, or log files before processing.",
            "difficulty": "Easy",
        },
        {
            "question": "In an ETL architecture, where does data transformation typically occur?",
            "options": [
                "In a dedicated processing engine or staging area before loading",
                "Exclusively inside the end-user client web browser",
                "Inside the production source database without copying",
                "After permanently deleting the staging volume"
            ],
            "correct_answer": "In a dedicated processing engine or staging area before loading",
            "explanation": "Traditional ETL processes and cleans data in a staging layer before loading into the warehouse.",
            "difficulty": "Easy",
        },
        {
            "question": "What is the core difference between ETL and ELT architectures?",
            "options": [
                "ELT loads raw data into the warehouse first and transforms it using warehouse compute",
                "ELT completely skips the data transformation phase",
                "ETL is only compatible with unstructured video files",
                "ELT cannot be automated with pipeline orchestrators"
            ],
            "correct_answer": "ELT loads raw data into the warehouse first and transforms it using warehouse compute",
            "explanation": "ELT leverages modern cloud data warehouse compute (e.g. Snowflake/BigQuery) to transform data post-loading.",
            "difficulty": "Medium",
        },
        {
            "question": "What is an 'Incremental Load' strategy in data engineering pipelines?",
            "options": [
                "Processing only new or modified records since the previous pipeline execution",
                "Dropping and reloading all database tables from scratch on every run",
                "Manually inserting records one by one through a GUI",
                "Exporting data to flat files without database storage"
            ],
            "correct_answer": "Processing only new or modified records since the previous pipeline execution",
            "explanation": "Incremental loading uses CDC (Change Data Capture) or timestamps to process only delta records.",
            "difficulty": "Medium",
        },
        {
            "question": "Which mechanism is essential for ensuring idempotent execution in ETL pipelines?",
            "options": [
                "Using atomic upserts, staging partitions, and deterministic task retries",
                "Executing pipeline steps in random order on each retry",
                "Suppressing all database error logs and timeouts",
                "Increasing the CPU frequency during pipeline failures"
            ],
            "correct_answer": "Using atomic upserts, staging partitions, and deterministic task retries",
            "explanation": "Idempotent pipelines produce identical, correct results even when tasks are retried after failures.",
            "difficulty": "Hard",
        }
    ],
    "Python": [
        {
            "question": "Which of the following is an immutable data type in Python?",
            "options": ["tuple", "list", "dict", "set"],
            "correct_answer": "tuple",
            "explanation": "Tuples cannot be modified after creation, making them immutable sequences.",
            "difficulty": "Easy",
        },
        {
            "question": "What is the key benefit of using a Python generator over a list comprehension?",
            "options": [
                "Generators evaluate items lazily, consuming significantly less memory for large streams",
                "Generators execute in parallel across all CPU cores automatically",
                "Generators allow backward indexing with negative numbers",
                "Generators permanently store all elements on disk"
            ],
            "correct_answer": "Generators evaluate items lazily, consuming significantly less memory for large streams",
            "explanation": "Generators yield items on demand without storing the entire sequence in memory.",
            "difficulty": "Medium",
        },
        {
            "question": "How does the Python 'with' statement manage external resources like files and network connections?",
            "options": [
                "By utilizing context managers with __enter__ and __exit__ methods to ensure proper cleanup",
                "By running code inside an isolated operating system sandbox",
                "By automatically converting synchronous code into asynchronous tasks",
                "By disabling Python garbage collection during block execution"
            ],
            "correct_answer": "By utilizing context managers with __enter__ and __exit__ methods to ensure proper cleanup",
            "explanation": "Context managers guarantee resource cleanup even if exceptions are raised.",
            "difficulty": "Medium",
        },
        {
            "question": "What is the purpose of the Global Interpreter Lock (GIL) in CPython?",
            "options": [
                "To synchronize thread execution so only one thread executes Python bytecode at a time",
                "To encrypt compiled .pyc files for intellectual property protection",
                "To restrict unauthorized memory access between separate processes",
                "To compile Python functions directly into hardware machine instructions"
            ],
            "correct_answer": "To synchronize thread execution so only one thread executes Python bytecode at a time",
            "explanation": "The GIL simplifies CPython memory management by ensuring thread safety for object allocation.",
            "difficulty": "Hard",
        }
    ],
    "SQL": [
        {
            "question": "What is the primary difference between WHERE and HAVING clauses in SQL?",
            "options": [
                "WHERE filters rows prior to aggregation; HAVING filters aggregated groups",
                "HAVING can only be used with text data types",
                "WHERE can only be used in subqueries",
                "There is no difference between WHERE and HAVING"
            ],
            "correct_answer": "WHERE filters rows prior to aggregation; HAVING filters aggregated groups",
            "explanation": "WHERE filters individual rows before GROUP BY, while HAVING filters the resulting aggregate groups.",
            "difficulty": "Easy",
        },
        {
            "question": "Which SQL window function assigns ranks without skipping numbers when values are tied?",
            "options": ["DENSE_RANK()", "RANK()", "ROW_NUMBER()", "NTILE()"],
            "correct_answer": "DENSE_RANK()",
            "explanation": "DENSE_RANK() maintains sequential rank ordering without gaps during value ties.",
            "difficulty": "Medium",
        },
        {
            "question": "What type of index organizes physical data rows in a table according to index key values?",
            "options": ["Clustered Index", "Non-Clustered Index", "Bitmap Index", "Full-Text Index"],
            "correct_answer": "Clustered Index",
            "explanation": "A clustered index defines the physical order of data pages on disk.",
            "difficulty": "Hard",
        }
    ],
    "Apache Spark": [
        {
            "question": "What is the fundamental difference between a Spark Transformation and an Action?",
            "options": [
                "Transformations evaluate lazily to build execution DAGs; Actions trigger execution and return results",
                "Actions create new DataFrames; Transformations persist data to disk",
                "Transformations execute immediately; Actions evaluate lazily",
                "Transformations can only be written in Scala"
            ],
            "correct_answer": "Transformations evaluate lazily to build execution DAGs; Actions trigger execution and return results",
            "explanation": "Transformations are lazy DAG operations; Actions force Spark to execute the computation graph.",
            "difficulty": "Easy",
        },
        {
            "question": "Which Spark operation causes a full cluster shuffle across worker nodes?",
            "options": [
                "groupByKey() / reduceByKey()",
                "filter()",
                "map()",
                "select()"
            ],
            "correct_answer": "groupByKey() / reduceByKey()",
            "explanation": "Wide transformations like groupByKey require partitioning data across the cluster (shuffling).",
            "difficulty": "Medium",
        },
        {
            "question": "What is the primary benefit of Spark Catalyst Optimizer and Tungsten Engine?",
            "options": [
                "Generating optimized logical and physical query plans with binary in-memory byte code execution",
                "Providing a graphical user interface for non-technical analysts",
                "Encrypting stored Parquet partitions on AWS S3",
                "Automatically fixing Python syntax errors during runtime"
            ],
            "correct_answer": "Generating optimized logical and physical query plans with binary in-memory byte code execution",
            "explanation": "Catalyst optimizes query execution plans and Tungsten leverages off-heap memory and code generation.",
            "difficulty": "Hard",
        }
    ],
    "Data Modeling": [
        {
            "question": "What characterizes a Star Schema in dimensional data modeling?",
            "options": [
                "A central Fact Table directly joined to denormalized Dimension Tables",
                "A fully normalized 3NF relational database without surrogate keys",
                "A single flat table containing all transaction attributes without joins",
                "A hierarchical graph structure without foreign key constraints"
            ],
            "correct_answer": "A central Fact Table directly joined to denormalized Dimension Tables",
            "explanation": "Star schemas feature a central fact table surrounded by single-layer dimension tables for fast analytical querying.",
            "difficulty": "Easy",
        },
        {
            "question": "How does a Slowly Changing Dimension Type 2 (SCD Type 2) preserve historical changes?",
            "options": [
                "By inserting a new record with effective start/end dates and an active flag",
                "By overwriting the existing row with new values without keeping history",
                "By creating an entirely new database schema on each modification",
                "By converting numerical metrics into categorical strings"
            ],
            "correct_answer": "By inserting a new record with effective start/end dates and an active flag",
            "explanation": "SCD Type 2 maintains a full historical audit trail by creating new records with valid date ranges.",
            "difficulty": "Medium",
        },
        {
            "question": "What is the difference between a Conformed Dimension and a Junk Dimension?",
            "options": [
                "A conformed dimension is shared consistently across multiple fact tables; a junk dimension combines low-cardinality flags",
                "A junk dimension contains sensitive financial figures; a conformed dimension contains raw log files",
                "A conformed dimension is temporary; a junk dimension is immutable",
                "There is no difference in Kimball methodology"
            ],
            "correct_answer": "A conformed dimension is shared consistently across multiple fact tables; a junk dimension combines low-cardinality flags",
            "explanation": "Conformed dimensions ensure consistent reporting across enterprise marts; junk dimensions group miscellaneous indicators.",
            "difficulty": "Hard",
        }
    ],
    "Data Warehousing": [
        {
            "question": "Why is Columnar Storage (e.g., Parquet, ORC) preferred for analytical Data Warehouses over Row-based storage?",
            "options": [
                "It enables high compression ratios and skips reading irrelevant columns during aggregate queries",
                "It is faster for single-row OLTP transactional inserts",
                "It eliminates the need for primary and foreign keys entirely",
                "It requires less CPU cache memory for write-heavy web applications"
            ],
            "correct_answer": "It enables high compression ratios and skips reading irrelevant columns during aggregate queries",
            "explanation": "Columnar storage reads only the columns referenced in SELECT queries, drastically reducing I/O and boosting aggregation speed.",
            "difficulty": "Easy",
        },
        {
            "question": "What is the purpose of Data Partitioning and Clustering in modern cloud data warehouses like Snowflake or BigQuery?",
            "options": [
                "To prune unneeded data blocks and micro-partitions during query scans, lowering costs and latency",
                "To automatically convert relational tables into unstructured text documents",
                "To replicate data across 50 international regions synchronously",
                "To compress database log files into zip archives"
            ],
            "correct_answer": "To prune unneeded data blocks and micro-partitions during query scans, lowering costs and latency",
            "explanation": "Partitioning and clustering enable partition pruning, allowing the query engine to scan only relevant data blocks.",
            "difficulty": "Medium",
        }
    ],
    "Apache Airflow": [
        {
            "question": "What is a DAG in Apache Airflow?",
            "options": [
                "A Directed Acyclic Graph defining task execution order, dependencies, and schedules",
                "A database table storing application user credentials",
                "A real-time message queue for distributed stream processing",
                "An open-source columnar file format for analytical queries"
            ],
            "correct_answer": "A Directed Acyclic Graph defining task execution order, dependencies, and schedules",
            "explanation": "DAGs represent the directional, loop-free workflow of tasks in Apache Airflow.",
            "difficulty": "Easy",
        },
        {
            "question": "What is the function of XCom in Airflow?",
            "options": [
                "To pass small amounts of cross-task state and metadata between tasks",
                "To transfer terabytes of raw video files between worker nodes",
                "To compile Python scripts into C extensions",
                "To authenticate users via Single Sign-On (SSO)"
            ],
            "correct_answer": "To pass small amounts of cross-task state and metadata between tasks",
            "explanation": "XCom (Cross-Communication) is designed for exchanging lightweight messages or parameters between Airflow tasks.",
            "difficulty": "Medium",
        }
    ],
    "Docker": [
        {
            "question": "What is the fundamental difference between a Docker Image and a Docker Container?",
            "options": [
                "An image is an immutable build template; a container is an active running instance of that image",
                "A container is stored in Docker Hub; an image only exists in RAM",
                "An image contains the kernel; a container contains only application code",
                "There is no architectural difference between them"
            ],
            "correct_answer": "An image is an immutable build template; a container is an active running instance of that image",
            "explanation": "A Docker Image is a read-only blueprint, whereas a Docker Container is the runnable runtime instance with a writable layer.",
            "difficulty": "Easy",
        },
        {
            "question": "Why are Multi-Stage Builds used in Dockerfiles for production deployments?",
            "options": [
                "To minimize the final image size by discarding build tools and intermediate compilation artifacts",
                "To run multiple containers on different operating system kernels simultaneously",
                "To speed up container shutdown time on Kubernetes nodes",
                "To automatically configure domain name DNS records"
            ],
            "correct_answer": "To minimize the final image size by discarding build tools and intermediate compilation artifacts",
            "explanation": "Multi-stage builds allow copying only compiled artifacts into a lightweight runtime image, reducing attack surface and footprint.",
            "difficulty": "Medium",
        }
    ],
    "Git": [
        {
            "question": "What is the difference between 'git merge' and 'git rebase'?",
            "options": [
                "Merge creates a join commit preserving branch history; rebase replays commits linearly on top of the base branch",
                "Rebase deletes the commit history permanently without backup",
                "Merge can only be used on the main branch",
                "Rebase automatically pushes code to the remote repository"
            ],
            "correct_answer": "Merge creates a join commit preserving branch history; rebase replays commits linearly on top of the base branch",
            "explanation": "Git merge retains non-linear branch geometry; git rebase produces a clean, linear commit history.",
            "difficulty": "Easy",
        },
        {
            "question": "What does a 'detached HEAD' state mean in Git?",
            "options": [
                "HEAD points directly to a specific commit rather than a local named branch reference",
                "The repository has lost connection to the remote origin server",
                "A merge conflict has corrupted the working tree files",
                "Git garbage collection has deleted recent uncommitted changes"
            ],
            "correct_answer": "HEAD points directly to a specific commit rather than a local named branch reference",
            "explanation": "Detached HEAD occurs when checking out an explicit commit hash or tag, so new commits will not belong to a named branch.",
            "difficulty": "Medium",
        }
    ],
    "Cloud Fundamentals": [
        {
            "question": "What is the Principle of Least Privilege in cloud IAM security?",
            "options": [
                "Granting users and service accounts only the minimum permissions required to perform their specific tasks",
                "Restricting cloud resources to a single geographical availability zone",
                "Disabling all API authentication tokens after 5 minutes",
                "Allocating the smallest available virtual machine instance to save money"
            ],
            "correct_answer": "Granting users and service accounts only the minimum permissions required to perform their specific tasks",
            "explanation": "Least privilege ensures identities have only the exact permissions needed, minimizing security exposure.",
            "difficulty": "Easy",
        },
        {
            "question": "What distinguishes Object Storage (e.g., S3, GCS) from Block Storage (e.g., EBS, Persistent Disk)?",
            "options": [
                "Object storage stores unstructured files with HTTP REST access and metadata; block storage exposes raw block volumes for OS file systems",
                "Object storage is limited to 10 MB total capacity",
                "Block storage is accessible over public internet URLs without authentication",
                "Object storage requires physical hardware RAID controllers"
            ],
            "correct_answer": "Object storage stores unstructured files with HTTP REST access and metadata; block storage exposes raw block volumes for OS file systems",
            "explanation": "Object storage is highly scalable flat storage accessed via HTTP APIs; block storage acts as virtual hard drives attached to compute instances.",
            "difficulty": "Medium",
        }
    ],
    "Excel": [
        {
            "question": "Why is the INDEX/MATCH formula combination often preferred over legacy VLOOKUP in Excel?",
            "options": [
                "It can look up values to the left of the lookup column and is less prone to column insertion breakage",
                "It can only be used with text data types",
                "It automatically connects to SQL databases without drivers",
                "It converts 2D spreadsheets into 3D visualizations"
            ],
            "correct_answer": "It can look up values to the left of the lookup column and is less prone to column insertion breakage",
            "explanation": "INDEX/MATCH dynamically separates row and column coordinate lookup without hardcoding static column indices.",
            "difficulty": "Easy",
        },
        {
            "question": "What is the primary function of Power Query in modern Excel?",
            "options": [
                "Extracting, transforming, cleaning, and loading data from external sources into data models",
                "Designing graphic presentations and animations",
                "Writing low-level VBA macros for desktop automation",
                "Simulating quantum computing algorithms"
            ],
            "correct_answer": "Extracting, transforming, cleaning, and loading data from external sources into data models",
            "explanation": "Power Query is Excel's visual ETL engine for connecting, transforming, and merging datasets.",
            "difficulty": "Medium",
        }
    ],
    "Data Visualization": [
        {
            "question": "Which chart type is most appropriate for visualizing the distribution and outliers of a continuous numerical variable?",
            "options": ["Box Plot (Box and Whisker)", "Pie Chart", "Stacked 100% Bar Chart", "Donut Chart"],
            "correct_answer": "Box Plot (Box and Whisker)",
            "explanation": "Box plots clearly display quartiles, median, spread, and statistical outliers across continuous distributions.",
            "difficulty": "Easy",
        },
        {
            "question": "When visualizing proportions that change over continuous time across multiple categories, which visualization is best?",
            "options": ["Stacked Area Chart", "Radar Chart", "Scatter Plot Matrix", "Treemap"],
            "correct_answer": "Stacked Area Chart",
            "explanation": "Stacked area charts depict how component proportions and cumulative totals evolve over a temporal axis.",
            "difficulty": "Medium",
        }
    ],
    "Exploratory Data Analysis": [
        {
            "question": "How is the Interquartile Range (IQR) calculated for outlier detection?",
            "options": [
                "Q3 (75th percentile) minus Q1 (25th percentile)",
                "Maximum value divided by Minimum value",
                "Mean plus or minus two standard deviations",
                "Median multiplied by the total row count"
            ],
            "correct_answer": "Q3 (75th percentile) minus Q1 (25th percentile)",
            "explanation": "IQR = Q3 - Q1; values beyond 1.5 * IQR above Q3 or below Q1 are typically classified as outliers.",
            "difficulty": "Easy",
        },
        {
            "question": "What is the impact of strong multicollinearity among independent features in regression analysis?",
            "options": [
                "It inflates coefficient variance, making feature importance estimates unstable and erratic",
                "It causes the model training loss to become strictly zero",
                "It prevents the dataset from being split into training and test sets",
                "It automatically removes all categorical features from the DataFrame"
            ],
            "correct_answer": "It inflates coefficient variance, making feature importance estimates unstable and erratic",
            "explanation": "Multicollinearity inflates standard errors of regression coefficients, making interpretation unreliable.",
            "difficulty": "Medium",
        }
    ],
    "Statistics": [
        {
            "question": "What is a Type I error in statistical hypothesis testing?",
            "options": [
                "Rejecting the null hypothesis when it is actually true (False Positive)",
                "Failing to reject the null hypothesis when it is false (False Negative)",
                "Selecting an insufficient sample size for statistical power",
                "Calculating an incorrect p-value due to missing values"
            ],
            "correct_answer": "Rejecting the null hypothesis when it is actually true (False Positive)",
            "explanation": "A Type I error is a false positive: asserting an effect exists when the null hypothesis is true.",
            "difficulty": "Easy",
        },
        {
            "question": "According to the Central Limit Theorem, what happens to the distribution of sample means as sample size increases?",
            "options": [
                "It approximates a normal distribution regardless of the underlying population distribution shape",
                "It becomes identical to a uniform distribution between 0 and 1",
                "The sample variance approaches infinity",
                "The mean becomes equal to zero for all datasets"
            ],
            "correct_answer": "It approximates a normal distribution regardless of the underlying population distribution shape",
            "explanation": "The CLT states that sample means approach a normal distribution as n becomes large, enabling parametric inference.",
            "difficulty": "Medium",
        }
    ],
    "Power BI / Tableau": [
        {
            "question": "In Power BI DAX, what is the core difference between a Calculated Column and a Measure?",
            "options": [
                "Calculated columns are evaluated row-by-row during refresh and stored in RAM; measures are evaluated dynamically on filter context",
                "Measures can only output text; calculated columns can only output numbers",
                "Calculated columns are only supported in DirectQuery mode",
                "There is no difference in storage or performance"
            ],
            "correct_answer": "Calculated columns are evaluated row-by-row during refresh and stored in RAM; measures are evaluated dynamically on filter context",
            "explanation": "Measures recalculate on the fly based on current visual filter context, saving memory and boosting performance.",
            "difficulty": "Medium",
        }
    ],
    "Business Metrics": [
        {
            "question": "How is Customer Acquisition Cost (CAC) calculated?",
            "options": [
                "Total sales and marketing expenses divided by the number of new customers acquired in that period",
                "Gross revenue divided by total active website visitors",
                "Monthly recurring revenue multiplied by average churn rate",
                "Net profit divided by total full-time employees"
            ],
            "correct_answer": "Total sales and marketing expenses divided by the number of new customers acquired in that period",
            "explanation": "CAC measures the total sales and marketing spend invested to acquire a single paying customer.",
            "difficulty": "Easy",
        }
    ],
    "A/B Testing": [
        {
            "question": "What is 'Statistical Power' in the context of an A/B test?",
            "options": [
                "The probability of correctly detecting a true treatment effect when one genuinely exists (1 - beta)",
                "The speed at which test variant metrics load in the browser",
                "The total number of concurrent experiments running on the site",
                "The margin of error of the target revenue KPI"
            ],
            "correct_answer": "The probability of correctly detecting a true treatment effect when one genuinely exists (1 - beta)",
            "explanation": "Statistical power (typically 80%) is the probability of avoiding a Type II error (false negative).",
            "difficulty": "Medium",
        }
    ],
    "Linear Algebra & Statistics": [
        {
            "question": "What do the Eigenvalues and Eigenvectors of a covariance matrix represent in Principal Component Analysis (PCA)?",
            "options": [
                "Eigenvectors define the principal axes of maximum variance; Eigenvalues quantify the variance explained along those axes",
                "Eigenvectors represent model training weights; Eigenvalues represent learning rate decay",
                "Eigenvectors represent loss function gradients; Eigenvalues represent batch size",
                "Eigenvalues represent matrix rank; Eigenvectors represent dataset row count"
            ],
            "correct_answer": "Eigenvectors define the principal axes of maximum variance; Eigenvalues quantify the variance explained along those axes",
            "explanation": "In PCA, eigenvectors give the directions of highest spread, and eigenvalues give the magnitude of variance.",
            "difficulty": "Medium",
        }
    ],
    "Machine Learning Algorithms": [
        {
            "question": "What is the primary difference between L1 (Lasso) and L2 (Ridge) Regularization?",
            "options": [
                "L1 penalizes absolute weights and can drive coefficients to exact zero (feature selection); L2 penalizes squared weights and shrinks them smoothly",
                "L1 is only used for unsupervised clustering; L2 is used for neural networks",
                "L2 regularization causes severe overfitting on small datasets",
                "L1 regularization requires calculating matrix inversions"
            ],
            "correct_answer": "L1 penalizes absolute weights and can drive coefficients to exact zero (feature selection); L2 penalizes squared weights and shrinks them smoothly",
            "explanation": "Lasso (L1) yields sparse weight vectors, effectively acting as an automatic feature selection mechanism.",
            "difficulty": "Easy",
        },
        {
            "question": "Why are Gradient Boosted Decision Trees (e.g., XGBoost, LightGBM) typically superior to individual decision trees?",
            "options": [
                "They iteratively train shallow trees to predict the residual errors of the previous ensemble stage",
                "They randomly shuffle labels to improve generalization",
                "They use linear regression equations at every leaf node",
                "They eliminate the need for validation datasets"
            ],
            "correct_answer": "They iteratively train shallow trees to predict the residual errors of the previous ensemble stage",
            "explanation": "Boosting combines weak learners sequentially, with each new tree minimizing the pseudo-residuals of the prior loss.",
            "difficulty": "Medium",
        }
    ],
    "Deep Learning": [
        {
            "question": "Why is the ReLU (Rectified Linear Unit) activation function widely preferred over Sigmoid in deep hidden layers?",
            "options": [
                "It mitigates the vanishing gradient problem for positive inputs and computes extremely quickly",
                "It squashes output values strictly between 0 and 1",
                "It is mathematically non-differentiable everywhere",
                "It prevents memory fragmentation on GPUs"
            ],
            "correct_answer": "It mitigates the vanishing gradient problem for positive inputs and computes extremely quickly",
            "explanation": "ReLU has a constant derivative of 1 for positive activations, allowing gradients to propagate through deep networks without vanishing.",
            "difficulty": "Easy",
        },
        {
            "question": "What is the function of Dropout during deep neural network training?",
            "options": [
                "Randomly deactivating a fraction of neurons during forward/backward passes to prevent co-adaptation and overfitting",
                "Dropping unneeded training samples to accelerate batch throughput",
                "Deleting weight checkpoint files from hard drive storage",
                "Decreasing the learning rate exponentially when loss plateaus"
            ],
            "correct_answer": "Randomly deactivating a fraction of neurons during forward/backward passes to prevent co-adaptation and overfitting",
            "explanation": "Dropout breaks complex co-adaptations between neurons, acting as an effective ensemble regularization technique.",
            "difficulty": "Medium",
        }
    ],
    "FastAPI": [
        {
            "question": "How does FastAPI achieve automated request validation and documentation generation?",
            "options": [
                "By leveraging Python type hints and Pydantic models with OpenAPI/Swagger standards",
                "By compiling Python functions into binary C shared libraries",
                "By parsing raw XML request packets with regular expressions",
                "By requiring developers to write separate YAML schema files for every endpoint"
            ],
            "correct_answer": "By leveraging Python type hints and Pydantic models with OpenAPI/Swagger standards",
            "explanation": "FastAPI uses Pydantic schemas and standard Python type hints to automate JSON serialization, validation, and OpenAPI documentation.",
            "difficulty": "Easy",
        },
        {
            "question": "How does FastAPI's dependency injection system (`Depends()`) enhance modularity?",
            "options": [
                "It provides a declarative mechanism to inject shared database sessions, authentication checks, and logic into endpoints",
                "It automatically deploys containers to cloud clusters",
                "It prevents endpoints from executing asynchronously",
                "It creates multi-threaded background worker processes"
            ],
            "correct_answer": "It provides a declarative mechanism to inject shared database sessions, authentication checks, and logic into endpoints",
            "explanation": "FastAPI's Depends system enables clean code re-use for security verification, database connections, and business logic.",
            "difficulty": "Medium",
        }
    ],
    "Model Deployment": [
        {
            "question": "What is a Canary Deployment strategy in machine learning model serving?",
            "options": [
                "Routing a small fraction of live traffic to the new model candidate to evaluate performance before full rollout",
                "Shutting down all production servers before copying new model weights",
                "Serving predictions exclusively from static cached files",
                "Training models directly on production user devices"
            ],
            "correct_answer": "Routing a small fraction of live traffic to the new model candidate to evaluate performance before full rollout",
            "explanation": "Canary deployments roll out new model versions to a tiny subset of traffic to verify latency, accuracy, and safety safely.",
            "difficulty": "Medium",
        }
    ],
    "MLOps": [
        {
            "question": "What is the difference between Data Drift and Concept Drift in production ML systems?",
            "options": [
                "Data drift is a change in the input feature distribution P(X); Concept drift is a change in the relationship P(Y|X)",
                "Concept drift occurs only in computer vision; Data drift occurs only in NLP",
                "Data drift refers to disk hardware failures; Concept drift refers to software bugs",
                "There is no difference in MLOps monitoring"
            ],
            "correct_answer": "Data drift is a change in the input feature distribution P(X); Concept drift is a change in the relationship P(Y|X)",
            "explanation": "Data drift alters feature distributions over time; Concept drift changes the true underlying statistical mapping to targets.",
            "difficulty": "Medium",
        }
    ],
    "Cloud AI Platforms": [
        {
            "question": "What is the primary benefit of using a Managed Feature Store (e.g., Vertex AI Feature Store, SageMaker Feature Store)?",
            "options": [
                "Preventing training-serving skew by serving consistent features for offline training and low-latency online inference",
                "Automatically converting tabular datasets into audio files",
                "Encrypting customer credit card data in compliance with PCI-DSS",
                "Compressing Docker images to under 50 MB"
            ],
            "correct_answer": "Preventing training-serving skew by serving consistent features for offline training and low-latency online inference",
            "explanation": "Feature stores provide a unified repository for discovering, computing, and serving features consistently offline and online.",
            "difficulty": "Medium",
        }
    ],
    "Data Structures & Algorithms": [
        {
            "question": "What is the average time complexity for lookups, insertions, and deletions in a well-balanced Hash Map?",
            "options": ["O(1) Constant Time", "O(N) Linear Time", "O(log N) Logarithmic Time", "O(N^2) Quadratic Time"],
            "correct_answer": "O(1) Constant Time",
            "explanation": "Hash maps achieve average O(1) time complexity by hashing keys directly to array bucket indices.",
            "difficulty": "Easy",
        },
        {
            "question": "Which algorithmic paradigm breaks a problem into overlapping subproblems and stores results in a memoization table?",
            "options": ["Dynamic Programming", "Greedy Algorithm", "Backtracking", "Divide and Conquer"],
            "correct_answer": "Dynamic Programming",
            "explanation": "Dynamic programming solves problems with optimal substructure and overlapping subproblems via memoization or tabulation.",
            "difficulty": "Medium",
        }
    ],
    "Database Design": [
        {
            "question": "What does the 'A' in ACID transaction guarantees represent in database systems?",
            "options": [
                "Atomicity: All operations in a transaction succeed completely, or all are rolled back",
                "Availability: The database is accessible 100% of the time across all partitions",
                "Asynchrony: Queries execute without waiting for lock releases",
                "Authorization: User permissions are checked before query execution"
            ],
            "correct_answer": "Atomicity: All operations in a transaction succeed completely, or all are rolled back",
            "explanation": "Atomicity guarantees that multi-step transactions execute as an indivisible all-or-nothing unit.",
            "difficulty": "Easy",
        },
        {
            "question": "Why are B-Tree indexes standard for relational database primary and secondary keys?",
            "options": [
                "They maintain sorted balance, supporting fast logarithmic lookups, range queries, and sequential traversals",
                "They compress data using lossy MP3 encoding",
                "They eliminate table locks during concurrent schema alterations",
                "They store all data in the client browser's local storage"
            ],
            "correct_answer": "They maintain sorted balance, supporting fast logarithmic lookups, range queries, and sequential traversals",
            "explanation": "B-Trees keep keys sorted with bounded depth, enabling efficient O(log N) point and range searches on disk pages.",
            "difficulty": "Medium",
        }
    ],
    "REST APIs": [
        {
            "question": "Which HTTP method is considered idempotent according to REST architectural constraints?",
            "options": ["PUT", "POST", "CONNECT", "PATCH"],
            "correct_answer": "PUT",
            "explanation": "PUT is idempotent: sending the exact same PUT request multiple times produces the identical server state.",
            "difficulty": "Easy",
        },
        {
            "question": "Which HTTP response status code should be returned when a resource is successfully created via a POST request?",
            "options": ["201 Created", "200 OK", "204 No Content", "202 Accepted"],
            "correct_answer": "201 Created",
            "explanation": "HTTP 201 Created indicates the request succeeded and a new resource has been provisioned.",
            "difficulty": "Easy",
        }
    ],
    "Authentication & Security": [
        {
            "question": "What are the three dot-separated components of a JSON Web Token (JWT)?",
            "options": [
                "Header, Payload, Signature",
                "Username, Password, Hash",
                "Public Key, Private Key, Certificate",
                "Issuer, Audience, Timestamp"
            ],
            "correct_answer": "Header, Payload, Signature",
            "explanation": "A JWT consists of a Base64URL-encoded Header (algorithm/type), Payload (claims), and cryptographic Signature.",
            "difficulty": "Easy",
        },
        {
            "question": "Why should passwords never be stored using simple MD5 or SHA-256 hashes without salt and key-stretching?",
            "options": [
                "They are vulnerable to precomputed Rainbow Table lookups and high-speed GPU brute-force attacks",
                "They require too much disk storage space",
                "They can only hash alphanumeric characters",
                "They expire automatically after 30 days"
            ],
            "correct_answer": "They are vulnerable to precomputed Rainbow Table lookups and high-speed GPU brute-force attacks",
            "explanation": "Secure password storage requires salted, adaptive key-stretching algorithms like bcrypt, Argon2, or PBKDF2.",
            "difficulty": "Medium",
        }
    ],
    "Redis / Caching": [
        {
            "question": "What is the Cache-Aside (Lazy Loading) pattern in backend application architecture?",
            "options": [
                "The application checks the cache first; on a cache miss, it reads from the DB and writes the result to cache",
                "The database automatically pushes all updates to the cache asynchronously",
                "All write requests go exclusively to the cache without ever touching persistent disk",
                "The cache evicts all items every 60 seconds"
            ],
            "correct_answer": "The application checks the cache first; on a cache miss, it reads from the DB and writes the result to cache",
            "explanation": "Cache-Aside queries cache first, falls back to database on miss, and populates the cache for subsequent reads.",
            "difficulty": "Easy",
        }
    ],
    "CI/CD": [
        {
            "question": "What is the primary objective of Continuous Integration (CI)?",
            "options": [
                "Automatically building, integrating, and running test suites on every code commit to detect errors early",
                "Deploying code directly to production servers without code review",
                "Replacing Git branching with a single shared text file",
                "Monitoring production server CPU temperature"
            ],
            "correct_answer": "Automatically building, integrating, and running test suites on every code commit to detect errors early",
            "explanation": "CI automates code validation, linting, and automated testing on every merge request to prevent integration debt.",
            "difficulty": "Easy",
        }
    ],
    "Prompt Engineering": [
        {
            "question": "What is Few-Shot Prompting in LLM application design?",
            "options": [
                "Providing a small number of concrete input-output demonstration examples inside the prompt before the target query",
                "Running the LLM inference step 3 times with different temperature settings",
                "Restricting the model response to exactly 10 tokens",
                "Fine-tuning model weights on a cluster of GPUs"
            ],
            "correct_answer": "Providing a small number of concrete input-output demonstration examples inside the prompt before the target query",
            "explanation": "Few-shot prompting primes the model's in-context learning by illustrating desired response patterns and formats.",
            "difficulty": "Easy",
        },
        {
            "question": "What is Chain-of-Thought (CoT) prompting and why is it effective?",
            "options": [
                "Instructing the model to break down complex reasoning into step-by-step intermediate thoughts before answering",
                "Chaining multiple separate LLM API calls in a bash script",
                "Concatenating all previous user chat messages into a single prompt",
                "Translating prompts into Python code prior to execution"
            ],
            "correct_answer": "Instructing the model to break down complex reasoning into step-by-step intermediate thoughts before answering",
            "explanation": "CoT allows LLMs to allocate compute across intermediate reasoning steps, drastically improving multi-step problem solving.",
            "difficulty": "Medium",
        }
    ],
    "Large Language Models": [
        {
            "question": "What is the core architectural innovation of the Transformer model (Vaswani et al.)?",
            "options": [
                "The Self-Attention mechanism allowing parallel processing of token relationships across sequence contexts",
                "Replacing GPU computation with recurrent hidden state loops",
                "Compressing floating-point tensors into 1-bit integers",
                "Eliminating the need for training dataset tokens"
            ],
            "correct_answer": "The Self-Attention mechanism allowing parallel processing of token relationships across sequence contexts",
            "explanation": "Self-attention models dependencies between all token pairs in parallel, overcoming sequential bottlenecks of RNNs.",
            "difficulty": "Easy",
        },
        {
            "question": "How does LoRA (Low-Rank Adaptation) enable efficient fine-tuning of large language models?",
            "options": [
                "By freezing pretrained weights and injecting trainable low-rank decomposition rank matrices into attention layers",
                "By deleting 90% of model layers during training",
                "By quantizing all activations to Boolean true/false values",
                "By training only the tokenizer dictionary"
            ],
            "correct_answer": "By freezing pretrained weights and injecting trainable low-rank decomposition rank matrices into attention layers",
            "explanation": "LoRA drastically reduces trainable parameters by decomposing weight updates into rank matrices (A and B).",
            "difficulty": "Medium",
        }
    ],
    "RAG Systems": [
        {
            "question": "What is the primary objective of Retrieval-Augmented Generation (RAG)?",
            "options": [
                "Dynamically fetching relevant external domain documents to ground LLM generation with accurate, up-to-date context",
                "Retraining model weights from scratch on every user query",
                "Compressing vector database indexes to save disk space",
                "Translating English prompts into binary machine code"
            ],
            "correct_answer": "Dynamically fetching relevant external domain documents to ground LLM generation with accurate, up-to-date context",
            "explanation": "RAG enhances LLM responses by retrieving relevant knowledge from external vector databases, reducing hallucination.",
            "difficulty": "Easy",
        },
        {
            "question": "What is the role of a Re-ranker (Cross-Encoder) in advanced RAG architectures?",
            "options": [
                "Scoring query-passage semantic relevance jointly across top-k retrieved chunks to reorder them for optimal context quality",
                "Converting text passages into MP3 audio files",
                "Deleting duplicate rows in relational databases",
                "Encrypting HTTP communication between microservices"
            ],
            "correct_answer": "Scoring query-passage semantic relevance jointly across top-k retrieved chunks to reorder them for optimal context quality",
            "explanation": "Cross-encoders evaluate deep cross-attention between query and candidate passages, significantly improving precision over bi-encoders.",
            "difficulty": "Medium",
        }
    ],
    "Vector Databases": [
        {
            "question": "Which vector similarity metric computes the cosine of the angle between two embedding vectors regardless of magnitude?",
            "options": ["Cosine Similarity", "Euclidean Distance (L2)", "Manhattan Distance (L1)", "Hamming Distance"],
            "correct_answer": "Cosine Similarity",
            "explanation": "Cosine similarity measures directional orientation alignment between embedding vectors, normalized for length.",
            "difficulty": "Easy",
        },
        {
            "question": "What is HNSW (Hierarchical Navigable Small World) in vector search engines?",
            "options": [
                "A graph-based Approximate Nearest Neighbor (ANN) index providing sub-linear vector search with high recall",
                "A relational database foreign key index",
                "A distributed map-reduce sorting algorithm",
                "A lossless video compression codec"
            ],
            "correct_answer": "A graph-based Approximate Nearest Neighbor (ANN) index providing sub-linear vector search with high recall",
            "explanation": "HNSW constructs a multi-layer proximity graph for ultra-fast, high-accuracy approximate nearest neighbor lookups.",
            "difficulty": "Medium",
        }
    ],
    "LangChain / LangGraph": [
        {
            "question": "What is the key difference between LangChain and LangGraph for agent orchestration?",
            "options": [
                "LangGraph provides cyclic state machines with persistence, human-in-the-loop branching, and multi-agent coordination; LangChain is linear",
                "LangGraph only works with JavaScript; LangChain only works in C++",
                "LangGraph is an embedding model; LangChain is a vector database",
                "There is no difference between them"
            ],
            "correct_answer": "LangGraph provides cyclic state machines with persistence, human-in-the-loop branching, and multi-agent coordination; LangChain is linear",
            "explanation": "LangGraph introduces cyclic state graphs, checkpointed persistence, and human intervention points for robust agent loops.",
            "difficulty": "Easy",
        }
    ],
    "Evaluation & Benchmarking": [
        {
            "question": "In the RAG Triad evaluation framework (TruLens/Ragas), what are the three core metrics evaluated?",
            "options": [
                "Context Relevance, Groundedness (Faithfulness), and Answer Relevance",
                "Precision, Recall, and F1 Score",
                "Latency, Throughput, and CPU Usage",
                "Token Count, Batch Size, and Temperature"
            ],
            "correct_answer": "Context Relevance, Groundedness (Faithfulness), and Answer Relevance",
            "explanation": "The RAG Triad verifies that retrieved context is relevant, the answer is strictly grounded in that context, and the answer directly addresses the query.",
            "difficulty": "Medium",
        }
    ],
    "API Integration": [
        {
            "question": "Why is Exponential Backoff with Jitter recommended when retrying failed external API requests?",
            "options": [
                "It progressively increases wait intervals with randomized fuzzing to prevent Thundering Herd retries and rate limit exhaustion",
                "It immediately shuts down the client application on the first timeout",
                "It automatically changes the HTTP method from POST to GET",
                "It compresses outgoing JSON payloads into GZIP format"
            ],
            "correct_answer": "It progressively increases wait intervals with randomized fuzzing to prevent Thundering Herd retries and rate limit exhaustion",
            "explanation": "Exponential backoff with jitter spreads retry traffic over time, preventing synchronized retry spikes from overwhelming downstream services.",
            "difficulty": "Medium",
        }
    ]
}


def validate_quiz_quality(
    quiz: Quiz,
    expected_topic: Optional[str] = None,
    expected_count: Optional[int] = None,
) -> None:
    """
    Validate quality criteria for a generated Quiz:
    - Every question must have exactly 4 options
    - Correct answer must match one of the options
    - Options must be distinct
    - No duplicate questions
    - Questions must not be empty

    Raises:
        ValueError: If any validation rule is violated.
    """
    if not isinstance(quiz, Quiz):
        raise ValueError("Provided object is not a valid Quiz instance.")

    if not quiz.questions or len(quiz.questions) == 0:
        raise ValueError("Quiz must contain at least one question.")

    if expected_count is not None and len(quiz.questions) != expected_count:
        raise ValueError(
            f"Quiz question count mismatch: expected {expected_count}, got {len(quiz.questions)}."
        )

    seen_questions = set()

    for idx, q in enumerate(quiz.questions):
        # 1. Question text
        q_text = q.question.strip()
        if not q_text:
            raise ValueError(f"Question #{idx + 1} has empty prompt text.")

        q_lower = q_text.lower()
        if q_lower in seen_questions:
            raise ValueError(f"Duplicate question detected in quiz: '{q_text}'")
        seen_questions.add(q_lower)

        # 2. Options validation (exactly 4 options)
        if len(q.options) != 4:
            raise ValueError(
                f"Question #{idx + 1} ('{q_text[:30]}...') must have exactly 4 options, found {len(q.options)}."
            )

        unique_options = {opt.strip().lower() for opt in q.options}
        if len(unique_options) != 4:
            raise ValueError(
                f"Question #{idx + 1} ('{q_text[:30]}...') contains duplicate options: {q.options}."
            )

        # 3. Correct answer must exist in options
        correct = q.correct_answer.strip()
        options_clean = [opt.strip() for opt in q.options]
        
        # Check direct or case-insensitive match
        match_found = any(correct.lower() == opt.lower() for opt in options_clean)
        if not match_found:
            raise ValueError(
                f"Question #{idx + 1}: correct_answer '{correct}' does not match any of the provided options: {q.options}."
            )

        # 4. Explanation
        if not q.explanation or not q.explanation.strip():
            # Provide default if missing
            q.explanation = f"'{correct}' is the correct answer for {q.topic}."


def generate_quiz(
    topic: str,
    difficulty: str = "Medium",
    number_of_questions: int = 5,
    user_level: str = "Beginner",
    previous_performance: Optional[float] = None,
    use_llm: bool = True,
) -> Quiz:
    """
    Generate a validated multiple-choice assessment Quiz for a specific topic.

    Args:
        topic: The technical skill or topic to assess (e.g., 'ETL', 'Python', 'SQL').
        difficulty: 'Easy', 'Medium', or 'Hard'.
        number_of_questions: Number of questions to generate (default: 5).
        user_level: Experience level of the candidate (e.g., 'Fresher', 'Junior', 'Intermediate').
        previous_performance: Optional score out of 10 from previous attempt.
        use_llm: If True, uses OpenRouter LLM with structured output; otherwise uses deterministic bank.

    Returns:
        Quiz: Validated Pydantic Quiz model containing QuizQuestion objects.

    Raises:
        ValueError: If topic is invalid or generation/validation fails.
    """
    if not topic or not topic.strip():
        raise ValueError("Quiz topic cannot be empty.")

    cleaned_topic = topic.strip()
    norm_difficulty = difficulty.capitalize() if difficulty.capitalize() in VALID_DIFFICULTIES else "Medium"
    num_q = max(1, number_of_questions)

    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    is_key_configured = bool(api_key and api_key != "your_openrouter_api_key")

    if use_llm and is_key_configured:
        try:
            from utils.llm import get_llm
            llm = get_llm(temperature=0.3)
            structured_llm = llm.with_structured_output(Quiz)

            performance_context = ""
            if previous_performance is not None:
                if previous_performance <= 5.0:
                    performance_context = (
                        f"Candidate scored {previous_performance:.1f}/10 on previous attempt. "
                        f"Emphasize core foundational concepts and fundamental principles."
                    )
                else:
                    performance_context = (
                        f"Candidate scored {previous_performance:.1f}/10 on previous attempt. "
                        f"Present higher-order scenarios, real-world edge cases, and optimization questions."
                    )

            prompt = (
                f"You are an expert Technical Interviewer and Assessment Creator.\n"
                f"Generate a rigorous multiple-choice assessment Quiz on the topic: '{cleaned_topic}'.\n\n"
                f"QUIZ SPECIFICATIONS:\n"
                f"- Topic: {cleaned_topic}\n"
                f"- Target Difficulty: {norm_difficulty}\n"
                f"- Number of Questions: EXACTLY {num_q}\n"
                f"- Learner Level: {user_level}\n"
                f"- Context: {performance_context}\n\n"
                f"MANDATORY QUALITY RULES FOR EVERY QUESTION:\n"
                f"1. 'question': Clear, self-contained technical question.\n"
                f"2. 'options': EXACTLY 4 distinct, plausible answer choices (List of 4 strings).\n"
                f"3. 'correct_answer': MUST be an EXACT string match to one of the 4 options.\n"
                f"4. 'explanation': Detailed rationale explaining why the correct option is right and others are incorrect.\n"
                f"5. 'difficulty': Set to '{norm_difficulty}'.\n"
                f"6. 'topic': Set to '{cleaned_topic}'.\n"
                f"7. NO duplicate questions or duplicate option choices.\n"
            )

            raw_quiz = structured_llm.invoke(prompt)

            if isinstance(raw_quiz, dict):
                raw_quiz = Quiz(**raw_quiz)

            # Fix minor option casing / exact match alignment if needed
            for q in raw_quiz.questions:
                q.topic = cleaned_topic
                q.difficulty = norm_difficulty
                # Ensure correct_answer matches exact option casing
                for opt in q.options:
                    if q.correct_answer.strip().lower() == opt.strip().lower():
                        q.correct_answer = opt.strip()
                        break

            # Validate quality constraints
            validate_quiz_quality(raw_quiz, expected_topic=cleaned_topic)
            return raw_quiz
        except Exception:
            # Fall back to deterministic question generator
            pass

    # Deterministic fallback builder
    return _build_deterministic_quiz(
        topic=cleaned_topic,
        difficulty=norm_difficulty,
        number_of_questions=num_q,
        user_level=user_level,
        previous_performance=previous_performance,
    )


def _build_deterministic_quiz(
    topic: str,
    difficulty: str,
    number_of_questions: int,
    user_level: str,
    previous_performance: Optional[float] = None,
) -> Quiz:
    from tools.learning_tools import canonicalize_skill
    canonical_topic = canonicalize_skill(topic)
    matched_bank: List[Dict[str, Any]] = []
    if canonical_topic in CURATED_QUIZ_BANK:
        matched_bank = CURATED_QUIZ_BANK[canonical_topic]
    else:
        for key, bank in CURATED_QUIZ_BANK.items():
            if (
                key.lower() == topic.lower()
                or canonicalize_skill(key).lower() == canonical_topic.lower()
                or key.lower() in topic.lower()
                or topic.lower() in key.lower()
            ):
                matched_bank = bank
                break

    questions: List[QuizQuestion] = []

    # Use curated questions first
    for item in matched_bank:
        if len(questions) < number_of_questions:
            questions.append(
                QuizQuestion(
                    question=item["question"],
                    options=item["options"][:4],
                    correct_answer=item["correct_answer"],
                    explanation=item["explanation"],
                    difficulty=item.get("difficulty", difficulty),
                    topic=topic,
                )
            )

    # If more questions needed, generate structured conceptual questions
    counter = len(questions) + 1
    while len(questions) < number_of_questions:
        q_text = f"In production implementations of {topic}, what is consideration #{counter}?"
        opts = [
            f"Ensuring robust error handling, automated retry policies, and structured logging in {topic}",
            f"Hardcoding dynamic pipeline configuration values directly into script files",
            f"Disabling audit trails, access controls, and performance metrics",
            f"Suppressing all system exceptions silently to prevent failure alerts",
        ]
        questions.append(
            QuizQuestion(
                question=q_text,
                options=opts,
                correct_answer=opts[0],
                explanation=f"Robust logging and error handling are standard best practices for {topic}.",
                difficulty=difficulty,
                topic=topic,
            )
        )
        counter += 1

    quiz = Quiz(
        topic=topic,
        difficulty=difficulty,
        questions=questions[:number_of_questions],
    )
    validate_quiz_quality(quiz, expected_topic=topic, expected_count=number_of_questions)
    return quiz


def create_quiz_template(
    topic: str,
    difficulty: str = "Easy",
    number_of_questions: int = 5,
) -> Quiz:
    """Create a structured offline quiz template."""
    return _build_deterministic_quiz(
        topic=topic,
        difficulty=difficulty,
        number_of_questions=number_of_questions,
        user_level="Beginner",
    )


class LLMAnswerFeedback(BaseModel):
    """Pydantic schema for structured LLM answer feedback."""
    feedback: str = Field(..., description="Constructive educational explanation of the answer")
    missing_concepts: List[str] = Field(default_factory=list, description="Specific concepts or terms missed by the learner")


def get_recommended_action(score: float) -> str:
    """
    Map score (0.0 to 10.0) to standardized coaching recommendation.
    Score 0–3: 'Needs Revision'
    Score 4–6: 'Developing'
    Score 7–8: 'Good'
    Score 9–10: 'Strong'
    """
    if score >= 9.0:
        return "Strong"
    elif score >= 7.0:
        return "Good"
    elif score >= 4.0:
        return "Developing"
    else:
        return "Needs Revision"


def _is_answer_correct(question: QuizQuestion, user_answer: str) -> bool:
    """
    Deterministic check to determine if a submitted answer matches the correct answer.
    Supports exact text match, case-insensitivity, and option label/letter selection.
    """
    if not user_answer or not str(user_answer).strip():
        return False

    clean_ans = str(user_answer).strip()
    clean_correct = question.correct_answer.strip()

    # 1. Direct text match (case-insensitive)
    if clean_ans.lower() == clean_correct.lower():
        return True

    # 2. Check option label / letter (A, B, C, D, 1, 2, 3, 4)
    letter_map = {"a": 0, "b": 1, "c": 2, "d": 3, "1": 0, "2": 1, "3": 2, "4": 3}
    stripped_tag = clean_ans.lower().rstrip(".)]:").strip()
    if stripped_tag.startswith("option "):
        stripped_tag = stripped_tag.replace("option ", "").strip()

    if stripped_tag in letter_map:
        idx = letter_map[stripped_tag]
        if 0 <= idx < len(question.options):
            selected_option = question.options[idx].strip()
            if selected_option.lower() == clean_correct.lower():
                return True

    # 3. Handle prefix format like "A. Option text"
    for opt in question.options:
        opt_clean = opt.strip()
        if clean_ans.lower() == opt_clean.lower():
            return opt_clean.lower() == clean_correct.lower()
        if len(clean_ans) > 2 and clean_ans[0].lower() in "abcd" and clean_ans[1] in ".) :-":
            sub_text = clean_ans[2:].strip()
            if sub_text.lower() == clean_correct.lower():
                return True

    return False


def evaluate_answer(
    question: QuizQuestion,
    user_answer: str,
    use_llm: bool = True,
) -> AnswerEvaluation:
    """
    Evaluate a learner's answer against a QuizQuestion.
    Determines correctness and score deterministically (10.0 for correct, 0.0 for incorrect),
    and optionally generates rich educational feedback using OpenRouter LLM.

    Args:
        question: QuizQuestion being evaluated.
        user_answer: Learner's submitted answer text.
        use_llm: If True and OpenRouter API key configured, generates LLM feedback.

    Returns:
        AnswerEvaluation: Validated model containing score, correctness, feedback,
                         missing concepts, and recommended action.
    """
    if not isinstance(question, QuizQuestion):
        raise ValueError("Provided question must be an instance of QuizQuestion.")

    # 1. Deterministic correctness and scoring
    is_correct = _is_answer_correct(question, user_answer)
    score = 10.0 if is_correct else 0.0
    recommended_action = get_recommended_action(score)
    clean_user_answer = str(user_answer).strip() if user_answer and str(user_answer).strip() else "Unanswered"

    feedback_text = ""
    missing_concepts: List[str] = []

    # 2. Check if OpenRouter LLM can be used for feedback
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    is_key_configured = bool(
        api_key
        and api_key != "your_openrouter_api_key"
        and not api_key.startswith("sk-or-v1-your")
    )

    if use_llm and is_key_configured and clean_user_answer != "Unanswered":
        try:
            from utils.llm import get_llm
            llm = get_llm(temperature=0.2)
            structured_llm = llm.with_structured_output(LLMAnswerFeedback)

            prompt = (
                f"You are an expert Technical Interviewer and Skill-Gap Coach.\n"
                f"Provide concise, educational feedback for a student's answer to a multiple-choice question.\n\n"
                f"QUESTION CONTEXT:\n"
                f"- Topic: {question.topic}\n"
                f"- Difficulty: {question.difficulty}\n"
                f"- Question: {question.question}\n"
                f"- Correct Answer: {question.correct_answer}\n"
                f"- Explanation: {question.explanation}\n"
                f"- Student Submitted Answer: {clean_user_answer}\n"
                f"- Deterministic Result: {'CORRECT (Score 10/10)' if is_correct else 'INCORRECT (Score 0/10)'}\n\n"
                f"INSTRUCTIONS:\n"
                f"1. feedback: Provide concise, encouraging coaching feedback (1-3 sentences).\n"
                f"   - If correct: Validate why it is right and reinforce the key technical concept.\n"
                f"   - If incorrect: Explain why the student's choice is incorrect and clarify why '{question.correct_answer}' is correct.\n"
                f"2. missing_concepts: Return a list of 1-3 specific topic/concept names the student should review if incorrect, or [] if correct.\n"
                f"Do NOT change the score, correctness, or correct answer."
            )

            response = structured_llm.invoke(prompt)
            if isinstance(response, LLMAnswerFeedback):
                feedback_text = response.feedback
                missing_concepts = response.missing_concepts if not is_correct else []
            elif isinstance(response, dict):
                feedback_text = response.get("feedback", "")
                missing_concepts = response.get("missing_concepts", []) if not is_correct else []
        except Exception:
            # Fall back to deterministic feedback on error
            pass

    # 3. Fallback deterministic feedback if LLM was not used or failed
    if not feedback_text:
        if clean_user_answer == "Unanswered":
            feedback_text = f"Unanswered. The correct answer is '{question.correct_answer}'. {question.explanation}"
            missing_concepts = [question.topic]
        elif is_correct:
            feedback_text = f"Correct! {question.explanation}"
            missing_concepts = []
        else:
            feedback_text = (
                f"Incorrect. You answered '{clean_user_answer}', but the correct answer is "
                f"'{question.correct_answer}'. {question.explanation}"
            )
            missing_concepts = [question.topic]

    return AnswerEvaluation(
        question=question.question,
        user_answer=clean_user_answer,
        score=score,
        feedback=feedback_text,
        correct=is_correct,
        missing_concepts=missing_concepts,
        recommended_action=recommended_action,
    )


def calculate_quiz_summary(evaluations: List[AnswerEvaluation]) -> Dict[str, Any]:
    """
    Calculate deterministic summary metrics across a list of AnswerEvaluation items.

    Args:
        evaluations: List of AnswerEvaluation models.

    Returns:
        Dict containing total_score, max_score, number_correct, number_incorrect,
        percentage, average_score, and recommended_action.
    """
    if not evaluations:
        return {
            "total_score": 0.0,
            "max_score": 0.0,
            "number_correct": 0,
            "number_incorrect": 0,
            "percentage": 0.0,
            "average_score": 0.0,
            "recommended_action": "Needs Revision",
        }

    total_score = sum(e.score for e in evaluations)
    max_score = len(evaluations) * 10.0
    num_correct = sum(1 for e in evaluations if e.correct)
    num_incorrect = len(evaluations) - num_correct
    percentage = (num_correct / len(evaluations)) * 100.0
    average_score = total_score / len(evaluations)

    return {
        "total_score": round(total_score, 2),
        "max_score": round(max_score, 2),
        "number_correct": num_correct,
        "number_incorrect": num_incorrect,
        "percentage": round(percentage, 2),
        "average_score": round(average_score, 2),
        "recommended_action": get_recommended_action(average_score),
    }


def evaluate_quiz(
    quiz: Quiz,
    user_answers: Any,
    use_llm: bool = False,
) -> List[AnswerEvaluation]:
    """
    Evaluate every question in a Quiz against user-submitted answers.
    Preserves question order and calculates individual AnswerEvaluation models.

    Args:
        quiz: Quiz object containing questions.
        user_answers: User answers as list or dictionary.
        use_llm: If True, uses OpenRouter LLM for personalized feedback.

    Returns:
        List[AnswerEvaluation]: List of evaluated answers preserving question order.
    """
    if not isinstance(quiz, Quiz):
        raise ValueError("Provided quiz must be a valid Quiz instance.")

    evaluations: List[AnswerEvaluation] = []

    for idx, question in enumerate(quiz.questions):
        # Extract user answer for this specific question
        ans = ""
        if isinstance(user_answers, list):
            if idx < len(user_answers):
                ans = str(user_answers[idx]) if user_answers[idx] is not None else ""
        elif isinstance(user_answers, dict):
            # Check multiple potential key representations: 0, "0", 1, "1", question prompt, "q1"
            candidates = [
                idx,
                str(idx),
                idx + 1,
                str(idx + 1),
                question.question,
                f"q{idx + 1}",
                f"Q{idx + 1}",
                f"question_{idx + 1}",
            ]
            for cand in candidates:
                if cand in user_answers:
                    val = user_answers[cand]
                    ans = str(val) if val is not None else ""
                    break

        eval_item = evaluate_answer(
            question=question,
            user_answer=ans,
            use_llm=use_llm,
        )
        evaluations.append(eval_item)

    return evaluations


# Backward compatibility alias
evaluate_quiz_answers = evaluate_quiz


