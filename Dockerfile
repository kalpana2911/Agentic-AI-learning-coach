# ==============================================================================
# Dockerfile for Agentic AI Personalized Learning & Skill-Gap Coach
# ==============================================================================

FROM python:3.11-slim

# Set environment variables for Python in container
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PORT=8501

# Set working directory inside container
WORKDIR /app

# Install system dependencies if required (curl for healthcheck)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency definition first for optimal layer caching
COPY requirements.txt /app/requirements.txt

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application source tree
COPY data /app/data
COPY agent /app/agent
COPY tools /app/tools
COPY models /app/models
COPY database /app/database
COPY utils /app/utils
COPY evaluation /app/evaluation
COPY mcp_layer /app/mcp_layer
COPY assets /app/assets
COPY app.py /app/app.py
COPY .streamlit /app/.streamlit

# Create runtime directory for SQLite database persistence
RUN mkdir -p /app/database

# Expose Streamlit application port
EXPOSE 8501

# Healthcheck for container status monitoring
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl --fail http://localhost:8501/_stcore/health || exit 1

# Launch the Streamlit application
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true", "--browser.gatherUsageStats=false"]
