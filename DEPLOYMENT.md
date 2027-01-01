# 🚀 Production Deployment & Infrastructure Guide

This guide details instructions for deploying the **Agentic AI Personalized Learning & Skill-Gap Coach** across local environments, Docker containers, Docker Compose, and cloud platforms.

---

## 1. Local Deployment

### Prerequisites
- Python 3.11+
- Git

### Setup Steps
```bash
# 1. Clone repository
git clone https://github.com/your-username/agentic-learning-coach.git
cd agentic-learning-coach

# 2. Set up virtual environment
python -m venv .venv

# On Windows:
.venv\Scripts\activate
# On macOS/Linux:
source .venv/bin/activate

# 3. Install production dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
```

Edit `.env`:
```env
OPENROUTER_API_KEY=sk-or-v1-your-real-openrouter-key
OPENROUTER_MODEL=openai/gpt-4o-mini
```

### Launch Application
```bash
streamlit run app.py
```
Default application address: `http://localhost:8501`

---

## 2. Environment Variables Reference

| Variable Name | Required | Default Value | Description |
|---|---|---|---|
| `OPENROUTER_API_KEY` | **Yes** | None | OpenRouter API authentication token. |
| `OPENROUTER_MODEL` | No | `openai/gpt-4o-mini` | LLM model identifier for quiz & insight generation. |
| `PYTHONUNBUFFERED` | No | `1` | Ensures real-time container log output without buffer delays. |
| `PORT` | No | `8501` | Application port used by Streamlit. |

---

## 3. Docker Deployment

### Build Image
```bash
docker build -t agentic-learning-coach:latest .
```

### Run Container
```bash
docker run -d \
  --name learning_coach_app \
  -p 8501:8501 \
  -e OPENROUTER_API_KEY="your_openrouter_api_key" \
  -e OPENROUTER_MODEL="openai/gpt-4o-mini" \
  -v "$(pwd)/database:/app/database" \
  --restart unless-stopped \
  agentic-learning-coach:latest
```

### Container Health Check
The Dockerfile includes an automated healthcheck testing `http://localhost:8501/_stcore/health`.
Verify container status:
```bash
docker ps --filter "name=learning_coach_app"
```

---

## 4. Docker Compose Deployment (Recommended)

Docker Compose automates port forwarding, environment variable injection, health checks, and persistent volume mounting.

### Configuration (`docker-compose.yml`)
```yaml
version: '3.8'

services:
  agentic-learning-coach:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: agentic_learning_coach_app
    ports:
      - "8501:8501"
    environment:
      - OPENROUTER_API_KEY=${OPENROUTER_API_KEY}
      - OPENROUTER_MODEL=${OPENROUTER_MODEL:-openai/gpt-4o-mini}
      - PYTHONUNBUFFERED=1
    volumes:
      - ./database:/app/database
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8501/_stcore/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 10s
```

### Commands
```bash
# Start container in detached background mode
docker-compose up -d --build

# View real-time container logs
docker-compose logs -f

# Gracefully stop container
docker-compose down
```

---

## 5. Persistent Storage & SQLite Handling

- **Database Path**: `database/learning_coach.db`
- **Volume Mount**: `./database:/app/database`
- **ACID Safety**: SQLite transactions in `database/database.py` use automatic commit on success and rollback on failure.
- **Backup Command**:
  ```bash
  # Back up SQLite database file while container is running
  sqlite3 database/learning_coach.db ".backup database/learning_coach_backup.db"
  ```

---

## 6. Streamlit Production Configuration

The application includes `.streamlit/config.toml`:
```toml
[server]
headless = true
address = "0.0.0.0"
port = 8501
enableCORS = false
enableXsrfProtection = true
maxUploadSize = 10

[browser]
gatherUsageStats = false

[theme]
base = "light"
primaryColor = "#2563EB"
```

---

## 7. Cloud Deployment Notes

### Deploying to Streamlit Community Cloud
1. Push repository to GitHub.
2. Connect repository on [share.streamlit.io](https://share.streamlit.io).
3. Set Main file path to `app.py`.
4. In Advanced Settings $\to$ Secrets, add:
   ```toml
   OPENROUTER_API_KEY = "sk-or-v1-your-key"
   OPENROUTER_MODEL = "openai/gpt-4o-mini"
   ```

### Deploying to AWS EC2 / DigitalOcean Droplet
1. Launch an Ubuntu 22.04 / 24.04 LTS VM.
2. Install Docker & Docker Compose:
   ```bash
   sudo apt update && sudo apt install -y docker.io docker-compose
   ```
3. Clone repository and run `docker-compose up -d`.
4. Configure NGINX reverse proxy with SSL (Let's Encrypt / Certbot) for HTTPS on port 443.

---

## 8. Security & Secret Hygiene

- 🔒 **Zero Hardcoded Keys**: The repository contains zero API keys. Credentials are only read at runtime from `.env` or system environment variables.
- 🔒 **`.gitignore` & `.dockerignore`**: `.env` and `*.db` files are strictly excluded from source control and Docker image builds.
- 🔒 **Parameterized SQL**: All database queries strictly use parameterized `?` placeholders, eliminating SQL injection risks.
- 🔒 **Masked Health Checks**: The `get_application_health()` utility verifies configuration presence as booleans without exposing raw keys.

---

## 9. Troubleshooting

| Issue | Root Cause | Resolution |
|---|---|---|
| **Missing API Key error on quiz generation** | `OPENROUTER_API_KEY` is not set or using placeholder. | Set a valid key in `.env` or environment variables and restart. |
| **Port 8501 already in use** | Another process is occupying port 8501. | Run `streamlit run app.py --server.port 8502` or terminate the conflicting process. |
| **Database locked error** | Concurrent write contention on SQLite. | Ensure connection is closed via `get_db_connection()` context manager. |
| **Docker container exits immediately** | Missing dependency or incorrect working directory. | Check logs with `docker logs agentic_learning_coach_app`. |

---

## 10. Production Limitations
- **SQLite Single-Instance**: SQLite does not support horizontally distributed multi-node replicas. If scaling across multiple container replicas, replace SQLite with a managed PostgreSQL instance.
- **LLM Rate Limits**: OpenRouter rate limits apply depending on tier. The client includes bounded retries (`max_retries=2`) and a 30s timeout to handle transient spikes safely.
