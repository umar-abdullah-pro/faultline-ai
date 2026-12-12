# Faultline AI

**AI-assisted software incident investigation for JavaScript and TypeScript repositories.**

Faultline AI helps developers investigate software failures by combining static source-code analysis, dependency graphs, stack trace parsing, evidence retrieval, and LLM-powered root-cause hypotheses.

## Features

- Upload JavaScript/TypeScript repositories.
- Parse source files with Tree-sitter.
- Extract functions, classes, and imports.
- Build module dependency graphs.
- Parse Node.js stack traces.
- Retrieve relevant source-code evidence.
- Generate ranked AI root-cause hypotheses.
- Display findings with source references.
- Explore repository relationships visually.

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React, JavaScript (.jsx/.js), Vite |
| Styling | Tailwind CSS |
| Graph UI | React Flow |
| Backend | Python, FastAPI |
| Validation | Pydantic |
| ORM | SQLAlchemy |
| Parsing | Tree-sitter |
| Graph Analysis | NetworkX |
| Database | PostgreSQL |
| AI | Gemini/OpenAI abstraction |
| Infrastructure | Docker Compose |

## Project Structure

```text
faultline-ai/
├── apps/
│   ├── web/
│   └── api/
├── infrastructure/
│   └── docker-compose.yml
├── sample-projects/
│   └── payment-demo/
├── PRD.md
├── ARCHITECTURE.md
├── DATABASE.md
├── API_SPEC.md
├── IMPLEMENTATION_PLAN.md
├── AGENTS.md
├── TESTING.md
├── README.md
├── .env.example
└── .gitignore
```

## Prerequisites

Install:
- Node.js and npm.
- Python 3.11 or later.
- Docker Desktop or Docker Engine.
- Git.

An API key for the selected AI provider is required for AI investigation.

## Local Setup

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd faultline-ai
```

### 2. Start PostgreSQL

```bash
docker compose -f infrastructure/docker-compose.yml up -d
```

### 3. Configure Backend

```bash
cd apps/api

python -m venv .venv
```

Activate the environment.

Windows:

```powershell
.venv\Scripts\activate
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure environment variables using the root `.env.example` as a reference.

Run database migrations before starting the server:

```bash
alembic upgrade head
```

### 4. Start Backend

```bash
uvicorn app.main:app --reload --port 8000
```

API documentation:

http://localhost:8000/docs

Health check:

http://localhost:8000/api/v1/health

### 5. Start Frontend

Open another terminal:

```bash
cd apps/web
npm install
npm run dev
```

Open the local URL printed by Vite, normally:

http://localhost:5173

## Environment Configuration

Example variables:

```env
DATABASE_URL=postgresql+psycopg://faultline:local_dev_password@localhost:5432/faultline_db

AI_PROVIDER=gemini

GEMINI_API_KEY=
OPENAI_API_KEY=

PROJECT_STORAGE_DIR=./storage/projects

MAX_UPLOAD_SIZE_MB=50
```

Use only the credentials for the selected provider.

Never commit real API keys or `.env` files.

## How It Works

1. Upload a repository ZIP.
2. Faultline AI validates and extracts allowed files.
3. Tree-sitter parses JavaScript and TypeScript source.
4. NetworkX constructs module dependency relationships.
5. Submit a stack trace.
6. The backend matches stack frames to repository files.
7. Relevant code evidence is retrieved.
8. The configured LLM generates ranked hypotheses.
9. Findings and evidence appear in the dashboard.

## Important Limitations

- Static analysis cannot understand every JavaScript or TypeScript runtime behavior.
- Function-call graphs are approximate.
- Unresolved imports may be omitted from the resolved graph.
- AI hypotheses may be incorrect.
- Confidence values are not calibrated probabilities.
- Uploaded code is never executed.

Faultline AI is a developer investigation assistant. Developers must review its findings and suggested fixes.

## Development

See:
- `PRD.md` for product requirements.
- `ARCHITECTURE.md` for system design.
- `DATABASE.md` for data models.
- `API_SPEC.md` for endpoint contracts.
- `IMPLEMENTATION_PLAN.md` for the eight-day roadmap.
- `AGENTS.md` for AI coding agent instructions.
- `TESTING.md` for test requirements.

## Project Status

MVP in development.

The initial target is a complete local demonstration. Cloud deployment is intentionally deferred.

## License

Choose and add an appropriate open-source license before public distribution.