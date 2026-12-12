# Faultline AI — System Architecture

**Version:** 1.0

## 1. Architecture Overview

Faultline AI uses a frontend/backend architecture.

- React + JavaScript provides the user interface.
- FastAPI exposes REST endpoints and coordinates analysis.
- Tree-sitter extracts source-code structures.
- NetworkX constructs dependency graphs.
- PostgreSQL stores project metadata, analysis results, incidents, and findings.
- An LLM provider generates investigation hypotheses.

## 2. High-Level Architecture

```mermaid
flowchart TD
    U[Developer] --> FE[React Frontend]
    FE --> API[FastAPI Backend]

    API --> DB[(PostgreSQL)]
    API --> ING[Repository Ingestion]
    ING --> PARSE[Tree-sitter Parser]
    PARSE --> EXT[Symbol and Import Extraction]
    EXT --> GRAPH[NetworkX Graph Builder]

    API --> ST[Stack Trace Parser]
    ST --> RET[Evidence Retrieval]
    GRAPH --> RET
    RET --> AI[AI Investigation Service]
    AI --> LLM[LLM Provider]
    AI --> DB

    DB --> API
    API --> FE
```

## 3. Repository Analysis Pipeline

```mermaid
flowchart TD
    A[Upload ZIP] --> B[Validate Archive]
    B --> C[Extract Allowed Files]
    C --> D[Identify JS and TS Files]
    D --> E[Parse with Tree-sitter]
    E --> F[Extract Symbols and Imports]
    F --> G[Build Dependency Graph]
    G --> H[Persist Analysis Results]
    H --> I[Analysis Complete]
```

## 4. Incident Investigation Pipeline

```mermaid
flowchart TD
    A[Submit Stack Trace] --> B[Parse Stack Frames]
    B --> C[Match Repository Files]
    C --> D[Retrieve Relevant Code]
    D --> E[Retrieve Graph Context]
    E --> F[Build Structured AI Context]
    F --> G[LLM Investigation]
    G --> H[Validate Structured Output]
    H --> I[Persist Findings]
    I --> J[Display Results]
```

## 5. Backend Components

### API Layer
Responsible for:
- HTTP requests.
- Request validation.
- Response formatting.
- Error handling.
- Background task initiation.

### Project Service
Responsible for:
- Project creation.
- ZIP validation.
- Safe extraction.
- File discovery.
- File metadata persistence.

### Parser Service
Responsible for:
- Tree-sitter parsing.
- Function extraction.
- Class extraction.
- Import extraction.
- Call-expression extraction.

### Graph Service
Responsible for:
- Building module dependency graphs.
- Resolving relative imports.
- Creating graph nodes and edges.
- Producing graph API responses.

### Incident Service
Responsible for:
- Incident creation.
- Stack trace normalization.
- Stack frame extraction.

### Evidence Retrieval Service
Responsible for:
- Matching stack frames to source files.
- Retrieving code snippets.
- Selecting relevant symbols.
- Retrieving related dependencies.
- Preparing structured evidence.

### AI Investigation Service
Responsible for:
- Building prompts.
- Calling the configured LLM provider.
- Validating structured responses.
- Storing findings.

## 6. Frontend Components

Suggested pages:
- Dashboard.
- Repository Details.
- Investigation Details.
- Settings.

Suggested component groups:
- Layout.
- Dashboard.
- Repository.
- Dependency Graph.
- Incident.
- Findings.

React Flow will render the graph.

Frontend modules use `.jsx` for React components and `.js` for utilities and API services (no TypeScript or `.ts`/`.tsx` files), with JSDoc comments where useful.

## 7. Graph Design

### Module Dependency Graph

A directed graph:

- Node: Source file.
- Edge: Import relationship.
- Direction: Importing file to imported file.

This is the primary graph and should be treated as the more reliable static relationship.

### Function Call Graph

A secondary approximation:

- Node: Function or method.
- Edge: Statically identified call expression.

JavaScript and TypeScript support dynamic dispatch, aliases, callbacks, reflection, and runtime imports. Consequently, a static call graph cannot guarantee actual runtime execution paths.

The UI must label this graph as approximate.

## 8. Storage Design

PostgreSQL stores:
- Projects.
- Source file metadata.
- Analysis records.
- Symbols.
- Dependencies.
- Incidents.
- Findings.

Extracted source files remain on local disk.

The database stores file paths relative to a controlled project storage root, not arbitrary user-supplied absolute paths.

## 9. Background Processing

Long-running tasks use FastAPI BackgroundTasks for the MVP.

The API returns a job identifier and status immediately.

The frontend polls the relevant status endpoint.

Analysis states:
- pending
- running
- completed
- failed

BackgroundTasks are appropriate for this single-process local demo. A future multi-worker deployment may require a durable task queue.

## 10. AI Provider Abstraction

Create a provider interface that supports:
- Gemini.
- OpenAI.

The investigation service must not depend directly on a vendor-specific SDK.

Provider selection comes from environment configuration.

AI responses must use a structured schema and undergo validation before persistence.

## 11. Security Architecture

- Never execute uploaded source code.
- Validate ZIP paths before extraction.
- Reject absolute paths and path traversal.
- Enforce compressed and extracted size limits.
- Limit the number of archive entries.
- Exclude `.env`, credentials, `node_modules`, `.git`, build outputs, and generated directories.
- Do not send entire repositories to the LLM.
- Send only selected evidence snippets.
- Keep API keys outside source control.

## 12. MVP Limitations

- Static analysis is incomplete.
- Import resolution may fail for complex aliases and package configurations.
- Function call relationships are approximate.
- AI hypotheses may be incorrect.
- Confidence scores are not calibrated probabilities.
- No source code is executed or tested automatically.