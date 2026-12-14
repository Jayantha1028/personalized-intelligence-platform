# Personalized Intelligence Platform

Full-stack **Personal Intelligence & Opportunities Platform** with a **FastAPI** backend (`src/server`) and a **Next.js** frontend (`src/client`), supporting live RSS/web news ingestion, feed seeding, and containerized deployment.

## Repository Structure

```text
.
├── src/
│   ├── server/            # FastAPI backend, ingestion pipeline, and pytest suite
│   └── client/            # Next.js frontend application
├── docker/                # Dockerfiles for backend and frontend services
├── docs/                  # Architecture and build documentation
├── scripts/               # Cross-platform runners (run.sh, run.py)
├── docker-compose.yml     # Multi-container production compose setup
└── .env.example           # Environment variable template
```

## Quick Start

### Local Development
```bash
# Run both backend (port 5000) and frontend (port 3000)
./scripts/run.sh

# Or using Python runner
python3 scripts/run.py
```

### Individual Commands
```bash
./scripts/run.sh server    # Start FastAPI backend only
./scripts/run.sh client    # Start Next.js frontend only
./scripts/run.sh test      # Run backend pytest suite
./scripts/run.sh seed      # Seed verified sources and articles
./scripts/run.sh sync      # Trigger live RSS/web ingestion
```

### Docker Compose
```bash
docker compose up --build
```
