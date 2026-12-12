# Faultline AI — Product Requirements Document

**Version:** 1.0  
**Status:** MVP Definition  
**Project duration:** 8 days  
**Development approach:** Local-first

## 1. Product Overview

Faultline AI is an AI-assisted software incident investigation tool that helps developers understand why a JavaScript or TypeScript application is failing.

A developer uploads a repository ZIP and submits an error message, stack trace, or incident log. Faultline AI analyzes the repository, identifies relevant source files and dependencies, retrieves supporting code evidence, and uses an LLM to generate ranked root-cause hypotheses and suggested fixes.

The goal is to reduce the time developers spend manually navigating unfamiliar codebases during debugging.

## 2. Problem Statement

Debugging unfamiliar software repositories is time-consuming.

Developers often need to:
- Trace stack frames back to source code.
- Understand relationships between modules.
- Find the functions involved in an error.
- Identify likely causes across multiple files.
- Determine which code changes might resolve the problem.

Traditional debugging tools provide information, but often leave the investigation and reasoning entirely to the developer.

Faultline AI combines static code analysis, evidence retrieval, dependency visualization, and AI-assisted reasoning.

## 3. Target Users

Primary users:
- Software developers.
- Backend engineers.
- Full-stack developers.
- Developers investigating unfamiliar repositories.

## 4. Core User Journey

1. Open the Faultline AI dashboard.
2. Upload a JavaScript or TypeScript repository ZIP.
3. Enter a project name.
4. Start repository analysis.
5. Wait for parsing and graph generation.
6. Submit an incident title and stack trace.
7. Start an AI investigation.
8. Review ranked root-cause hypotheses.
9. Inspect supporting source-code evidence.
10. Explore relevant module relationships.

## 5. MVP Features

### 5.1 Repository Ingestion
- Upload ZIP files.
- Validate archive contents.
- Extract supported source files.
- Record file metadata and hashes.
- Exclude unnecessary and sensitive directories.

### 5.2 Static Code Analysis
- Parse JavaScript and TypeScript files using Tree-sitter.
- Extract imports and exports.
- Identify functions and classes.
- Extract basic function-call relationships.
- Record symbol names and source line ranges.

### 5.3 Dependency Graph
- Build a module dependency graph using NetworkX.
- Represent source files as nodes.
- Represent import relationships as edges.
- Provide basic function-call relationships where statically identifiable.

### 5.4 Incident Submission
- Accept incident titles.
- Accept stack traces and error logs.
- Parse stack frames.
- Extract file paths, function names, and line numbers.

### 5.5 Evidence Retrieval
- Match stack frames to repository files.
- Retrieve relevant source snippets.
- Identify related modules.
- Retrieve relevant graph relationships.
- Include file paths and line numbers in evidence.

### 5.6 AI Investigation
- Send structured incident and code evidence to an LLM.
- Generate ranked root-cause hypotheses.
- Explain each hypothesis.
- Reference supporting evidence.
- Suggest potential fixes.
- Identify missing evidence and uncertainty.

### 5.7 Dashboard
- Display uploaded projects.
- Display analysis status.
- Display repository statistics.
- Display incident details.
- Display investigation findings.
- Display dependency graph.

## 6. Explicitly Out of Scope

The eight-day MVP will not include:
- Automatic code execution.
- Automatic code modification.
- Pull request generation.
- GitHub integration.
- Real-time production monitoring.
- Multi-user authentication.
- Kubernetes.
- Redis or Kafka.
- Celery.
- Vector databases.
- Custom model training.
- Support for languages beyond JavaScript and TypeScript.
- Cloud deployment.

## 7. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React + JavaScript |
| Build tool | Vite |
| Styling | Tailwind CSS |
| Graph visualization | React Flow |
| Backend | Python + FastAPI |
| Validation | Pydantic |
| ORM | SQLAlchemy |
| Parsing | Tree-sitter |
| Graph analysis | NetworkX |
| Database | PostgreSQL |
| AI | Gemini/OpenAI provider abstraction |
| Local infrastructure | Docker Compose |

## 8. Product Requirements

- The system must accept valid repository ZIP uploads.
- The system must reject unsafe archive paths.
- The system must identify supported source files.
- The system must extract basic module dependencies.
- The system must accept and parse stack traces.
- The system must retrieve relevant code evidence.
- The system must generate AI-assisted findings.
- Each finding must distinguish evidence from hypothesis.
- Findings must reference source locations when available.
- The system must expose analysis and investigation status.
- The system must work locally.

## 9. Non-Functional Requirements

### Security
- Never execute uploaded repository code.
- Reject path traversal attempts.
- Enforce upload and extraction limits.
- Exclude secrets and environment files.
- Keep API credentials in environment variables.

### Reliability
- Persist analysis status.
- Handle parsing failures without crashing the whole project.
- Return meaningful API errors.
- Handle unavailable AI providers gracefully.

### Performance
- Use asynchronous API responses for longer operations.
- Keep analysis work bounded by file and archive limits.
- Retrieve only relevant source snippets for AI requests.

## 10. Success Criteria

The MVP is successful when a developer can:

1. Upload a sample JavaScript/TypeScript repository.
2. Successfully analyze its source files.
3. View a dependency graph.
4. Submit a realistic stack trace.
5. Receive ranked root-cause hypotheses.
6. Inspect supporting source-code evidence.
7. Run the entire workflow locally.

## 11. Important Product Principle

Faultline AI is an investigation assistant, not an autonomous debugging authority.

It must clearly distinguish:
- **Evidence:** Information directly extracted from source code, stack traces, or analysis.
- **Hypothesis:** An AI-generated explanation of a possible root cause.
- **Suggested fix:** A proposed change that requires developer review.

Confidence scores are model-estimated indicators, not calibrated probabilities.