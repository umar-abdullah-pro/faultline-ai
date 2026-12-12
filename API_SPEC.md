# Faultline AI — API Specification

**Base URL:** `http://localhost:8000/api/v1`  
**Format:** JSON unless multipart upload is specified.

## 1. Conventions

- UUIDs identify projects, analyses, incidents, and findings.
- Long-running operations return HTTP 202.
- Status endpoints allow frontend polling.
- Validation errors return HTTP 422.
- Missing resources return HTTP 404.
- Unexpected errors return HTTP 500.

## 2. Health

### GET /health

Response:

```json
{
  "status": "healthy",
  "service": "faultline-api"
}
```

## 3. Projects

### POST /projects

Create a project from a ZIP upload.

Content type: `multipart/form-data`

Fields:
- `name`: project name.
- `file`: ZIP archive.

Response: 201

```json
{
  "id": "uuid",
  "name": "payment-demo",
  "language": "javascript",
  "status": "uploaded"
}
```

The backend validates and extracts the archive safely before accepting the project.

### GET /projects

List projects.

Response: 200

```json
{
  "items": [
    {
      "id": "uuid",
      "name": "payment-demo",
      "language": "javascript",
      "created_at": "2026-12-09T10:00:00Z"
    }
  ]
}
```

### GET /projects/{project_id}

Retrieve project details.

Response: 200

```json
{
  "id": "uuid",
  "name": "payment-demo",
  "language": "javascript",
  "created_at": "2026-12-09T10:00:00Z"
}
```

### GET /projects/{project_id}/files/{file_id}/content

Retrieve bounded source file contents or a line range for a file belonging to the project.

Query parameters (optional):
- `start_line`: 1-based start line.
- `end_line`: 1-based end line.

Response: 200

```json
{
  "file_id": "uuid",
  "file_path": "src/payment.js",
  "start_line": 35,
  "end_line": 55,
  "content": "..."
}
```

### DELETE /projects/{project_id}

Delete project metadata and its controlled local files.

Response: 204.

## 4. Repository Analysis

### POST /projects/{project_id}/analyze

Start repository analysis.

Request:

```json
{
  "include_call_graph": true,
  "include_dependencies": true
}
```

Response: 202

```json
{
  "analysis_id": "uuid",
  "status": "pending"
}
```

### GET /projects/{project_id}/analyses

List analyses for a project (most recent first).

Response: 200

```json
{
  "items": [
    {
      "id": "uuid",
      "project_id": "uuid",
      "status": "completed",
      "started_at": "2026-12-09T10:01:00Z",
      "completed_at": "2026-12-09T10:01:05Z",
      "error_message": null
    }
  ]
}
```

### GET /analyses/{analysis_id}

Retrieve analysis status.

Response: 200

```json
{
  "id": "uuid",
  "project_id": "uuid",
  "status": "completed",
  "statistics": {
    "files_discovered": 42,
    "files_parsed": 39,
    "symbols_extracted": 120,
    "dependencies_found": 56
  },
  "diagnostics": {
    "failed_files": [],
    "unresolved_imports": []
  },
  "error_message": null
}
```

Statistics are returned when available. Failed individual files should be reported through diagnostics rather than silently omitted.

### GET /analyses/{analysis_id}/graph

Retrieve dependency graph.

Query parameters (optional):
- `graph_type`: `module_dependency` (default) or `function_call`.

Response:

```json
{
  "nodes": [
    {
      "id": "file-1",
      "label": "src/server.js",
      "type": "file"
    }
  ],
  "edges": [
    {
      "id": "edge-1",
      "source": "file-1",
      "target": "file-2",
      "type": "imports"
    }
  ],
  "metadata": {
    "graph_type": "module_dependency",
    "is_approximate": false
  }
}
```

If a function-call graph is requested, its metadata must indicate that it is approximate.

## 5. Incidents

### POST /projects/{project_id}/incidents

Create an incident.

Request:

```json
{
  "title": "Payment processing failure",
  "stack_trace": "TypeError: Cannot read properties of undefined..."
}
```

Response: 201

```json
{
  "id": "uuid",
  "project_id": "uuid",
  "title": "Payment processing failure",
  "status": "submitted"
}
```

### GET /projects/{project_id}/incidents

List incidents for a project (most recent first).

Response: 200

```json
{
  "items": [
    {
      "id": "uuid",
      "project_id": "uuid",
      "analysis_id": "uuid",
      "title": "Payment processing failure",
      "status": "completed",
      "created_at": "2026-12-09T10:05:00Z"
    }
  ]
}
```

### GET /incidents/{incident_id}

Retrieve incident information.

Response: 200

```json
{
  "id": "uuid",
  "project_id": "uuid",
  "analysis_id": "uuid",
  "title": "Payment processing failure",
  "stack_trace": "TypeError: Cannot read properties of undefined...",
  "status": "submitted",
  "created_at": "2026-12-09T10:05:00Z"
}
```

## 6. Investigation

### POST /incidents/{incident_id}/investigate

Start investigation.

Request:

```json
{
  "analysis_id": "uuid"
}
```

The analysis must belong to the same project as the incident and must be completed.

Response: 202

```json
{
  "incident_id": "uuid",
  "status": "investigating"
}
```

### GET /incidents/{incident_id}/findings

Retrieve investigation findings.

Response:

```json
{
  "incident_id": "uuid",
  "status": "completed",
  "findings": [
    {
      "id": "uuid",
      "file_id": "uuid",
      "rank": 1,
      "category": "possible_null_reference",
      "explanation": "The payment handler accesses a property without verifying the object exists.",
      "confidence": 0.82,
      "evidence": {
        "references": [
          {
            "file_path": "src/payment.js",
            "start_line": 40,
            "end_line": 48,
            "reason": "Contains the failing function"
          }
        ],
        "supporting_facts": [
          "Stack frame matched the payment handler."
        ],
        "limitations": [
          "The runtime value was not observed."
        ]
      },
      "suggested_fix": "Validate the payment object before accessing its properties."
    }
  ]
}
```

The confidence value is an AI-estimated score, not a calibrated probability.

## 7. Error Response Format

Use a consistent error structure:

```json
{
  "detail": {
    "code": "PROJECT_NOT_FOUND",
    "message": "The requested project does not exist."
  }
}
```

Common error codes:
- PROJECT_NOT_FOUND
- INVALID_ARCHIVE
- ARCHIVE_TOO_LARGE
- ANALYSIS_NOT_FOUND
- ANALYSIS_NOT_COMPLETED
- INCIDENT_NOT_FOUND
- AI_PROVIDER_ERROR
- INVALID_REQUEST

## 8. Asynchronous Processing

Analysis and investigation endpoints return immediately.

The frontend polls:
- `GET /analyses/{id}`
- `GET /incidents/{id}/findings`

Suggested polling interval: 2 seconds, with a reasonable timeout and stop condition.

The backend must persist status transitions so the frontend can recover after refreshing the page.

## 9. API Security

- Validate uploaded files.
- Enforce request size limits.
- Never expose arbitrary filesystem paths.
- Keep AI credentials server-side.
- Do not return raw secrets or environment file contents.
- Restrict source snippet responses to authorized project paths within the local application.