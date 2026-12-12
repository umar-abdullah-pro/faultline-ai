# Faultline AI — 8-Day Implementation Plan

**Deadline:** 8 days  
**Priority:** Working local demonstration  
**Rule:** Build the smallest complete end-to-end product first.

## Development Principles

1. Build vertical slices, not isolated features.
2. Keep the backend API contract stable.
3. Test each major component before moving on.
4. Use sample repositories for repeatable testing.
5. Avoid new infrastructure unless absolutely necessary.
6. Simplify a feature rather than sacrificing the complete workflow.

## Day 1 — Project Foundation

Tasks:
- Create Git repository.
- Set up React + JavaScript + Vite (`.jsx` components and `.js` services/utilities, without TypeScript).
- Set up FastAPI.
- Configure Python virtual environment.
- Start PostgreSQL using Docker Compose.
- Configure SQLAlchemy.
- Create health endpoint.
- Connect frontend to backend.
- Create basic dashboard layout.

Deliverable:
- Frontend and backend run locally.
- PostgreSQL connection works.
- Health endpoint responds successfully.

Acceptance criteria:
- `npm run dev` works.
- FastAPI starts.
- Database connection succeeds.
- Frontend displays backend health.

## Day 2 — Repository Ingestion and Parsing

Tasks:
- Implement ZIP upload.
- Validate archive paths.
- Enforce archive size and entry limits.
- Extract allowed files.
- Discover JavaScript and TypeScript files.
- Integrate Tree-sitter.
- Extract functions, classes, and imports.
- Store file and symbol metadata.

Deliverable:
- Uploaded repository is safely extracted and parsed.

Acceptance criteria:
- Valid ZIP uploads work.
- Unsafe ZIP entries are rejected.
- Source files are discovered.
- Basic symbols are extracted with line numbers.

## Day 3 — Dependency Graph

Tasks:
- Implement import resolution.
- Handle relative imports.
- Create NetworkX directed graph.
- Persist dependency relationships.
- Add graph API endpoint.
- Render graph using React Flow.

Deliverable:
- Repository dependency graph is visible.

Acceptance criteria:
- Nodes represent source files.
- Edges represent resolved imports.
- Unresolved imports do not crash analysis.
- Graph data is retrieved from the API.

## Day 4 — Stack Trace and Evidence Retrieval

Tasks:
- Implement stack trace parser.
- Extract file paths, function names, and line numbers.
- Match stack frames to uploaded files.
- Retrieve relevant code snippets.
- Retrieve related dependency context.
- Create structured evidence objects.

Deliverable:
- Incident input produces source-code evidence.

Acceptance criteria:
- Common Node.js stack traces are parsed.
- Matching file and line information is returned.
- Missing files are handled gracefully.
- Evidence includes source locations.

## Day 5 — AI Investigation

Tasks:
- Create AI provider abstraction.
- Configure one provider for the first working integration.
- Build investigation prompt.
- Send stack trace and selected evidence.
- Validate structured LLM output.
- Persist findings.
- Handle provider errors.

Deliverable:
- An incident produces ranked hypotheses and suggested fixes.

Acceptance criteria:
- At least one finding is returned.
- Findings include supporting evidence.
- Evidence and hypotheses are distinguished.
- Invalid AI output is rejected or safely handled.
- Provider failure does not crash the API.

## Day 6 — Frontend Integration

Tasks:
- Build repository upload UI.
- Display repository analysis status.
- Build incident submission form.
- Build investigation details page.
- Display ranked findings.
- Display source references.
- Integrate dependency graph.
- Add loading and error states.

Deliverable:
- Complete user workflow works through the frontend.

Acceptance criteria:
- A user can upload a repository.
- A user can start analysis.
- A user can submit an incident.
- Findings are displayed.
- Source evidence is visible.

## Day 7 — Testing and Polish

Tasks:
- Test ZIP validation.
- Test parser on different JS/TS examples.
- Test graph construction.
- Test stack trace parsing.
- Test AI response validation.
- Test API integration.
- Improve dashboard usability.
- Improve empty and error states.

Deliverable:
- Stable local MVP.

Acceptance criteria:
- Core workflow passes.
- Invalid input is handled.
- Failed tasks expose useful status.
- No uploaded code is executed.

## Day 8 — Demo and Documentation

Tasks:
- Run complete workflow from a clean start.
- Prepare sample repository.
- Prepare sample stack trace.
- Fix blocking bugs.
- Update README.
- Record demo screenshots if useful.
- Verify Git history.
- Prepare final project explanation.

Deliverable:
- Demonstrable Faultline AI MVP.

Acceptance criteria:
- Local startup instructions work.
- Sample repository can be analyzed.
- Incident investigation completes.
- Findings have source references.
- Project can be explained clearly in a portfolio interview.

## Priority Order If Behind Schedule

1. ZIP upload.
2. Source parsing.
3. Module dependency graph.
4. Stack trace matching.
5. Evidence retrieval.
6. AI investigation.
7. Basic frontend.
8. UI polish.

If time becomes limited, reduce call-graph complexity and graph styling. Do not remove the complete incident-to-evidence-to-investigation workflow.

## Definition of Done

The project is done when a developer can run Faultline AI locally, upload a sample repository, submit a stack trace, and receive AI-generated root-cause hypotheses supported by inspectable source evidence.