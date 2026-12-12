# Faultline AI — Database Design

**Database:** PostgreSQL  
**ORM:** SQLAlchemy  
**Version:** 1.0

## 1. Overview

The database stores project metadata, static analysis results, incident information, and AI investigation findings.

Source-code contents are stored on local disk rather than directly in PostgreSQL.

## 2. Entity Relationship Diagram

```mermaid
erDiagram
    PROJECTS ||--o{ SOURCE_FILES : contains
    PROJECTS ||--o{ ANALYSES : has
    PROJECTS ||--o{ INCIDENTS : receives
    ANALYSES ||--o{ SYMBOLS : produces
    SOURCE_FILES ||--o{ SYMBOLS : defines
    ANALYSES ||--o{ DEPENDENCIES : produces
    SOURCE_FILES ||--o{ DEPENDENCIES : source
    SOURCE_FILES ||--o{ DEPENDENCIES : target
    ANALYSES ||--o{ INCIDENTS : analyzed_with
    INCIDENTS ||--o{ FINDINGS : produces
    SOURCE_FILES ||--o{ FINDINGS : primary_reference
```

## 3. Tables

### projects

Stores uploaded repositories.

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| name | VARCHAR(255) | Not null |
| root_path | TEXT | Not null |
| language | VARCHAR(50) | Not null |
| created_at | TIMESTAMPTZ | Not null |

`language` may contain `javascript`, `typescript`, or `mixed`.

### source_files

Stores metadata about discovered source files.

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| project_id | UUID | FK projects.id |
| file_path | TEXT | Not null |
| content_hash | VARCHAR(64) | Not null |
| line_count | INTEGER | Not null |
| created_at | TIMESTAMPTZ | Not null |

Unique constraint: `(project_id, file_path)`.

`file_path` is relative to the project's controlled storage root.

### analyses

Stores repository analysis jobs.

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| project_id | UUID | FK projects.id |
| status | VARCHAR(30) | Not null |
| started_at | TIMESTAMPTZ | Nullable |
| completed_at | TIMESTAMPTZ | Nullable |
| error_message | TEXT | Nullable |
| diagnostics | JSONB | Nullable |

Allowed statuses:
- pending
- running
- completed
- failed

`diagnostics` stores optional analysis metadata such as `failed_files` and `unresolved_imports`.

### symbols

Stores extracted source symbols.

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| analysis_id | UUID | FK analyses.id |
| file_id | UUID | FK source_files.id |
| name | VARCHAR(500) | Not null |
| symbol_type | VARCHAR(50) | Not null |
| start_line | INTEGER | Not null |
| end_line | INTEGER | Not null |

Supported symbol types include:
- function
- method
- class
- arrow_function

### dependencies

Stores graph relationships.

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| analysis_id | UUID | FK analyses.id |
| source_file_id | UUID | FK source_files.id |
| target_file_id | UUID | FK source_files.id |
| source_symbol_id | UUID | Nullable FK symbols.id |
| target_symbol_id | UUID | Nullable FK symbols.id |
| relationship | VARCHAR(50) | Not null |

Unique constraints:

- File-level (`source_symbol_id IS NULL AND target_symbol_id IS NULL`): `(analysis_id, source_file_id, target_file_id, relationship)`
- Symbol-level (`source_symbol_id IS NOT NULL AND target_symbol_id IS NOT NULL`): `(analysis_id, source_symbol_id, target_symbol_id, relationship)`

Initial relationship types:
- imports
- calls (only when supported by the extractor)

Unresolved imports should be represented in analysis diagnostics or graph output rather than inventing a target source file.

### incidents

Stores submitted errors and investigations.

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| project_id | UUID | FK projects.id |
| analysis_id | UUID | Nullable FK analyses.id |
| title | VARCHAR(255) | Not null |
| stack_trace | TEXT | Not null |
| status | VARCHAR(30) | Not null |
| created_at | TIMESTAMPTZ | Not null |

Allowed statuses:
- submitted
- investigating
- completed
- failed

### findings

Stores AI-generated investigation results.

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| incident_id | UUID | FK incidents.id |
| file_id | UUID | Nullable FK source_files.id |
| rank | INTEGER | Not null |
| category | VARCHAR(100) | Not null |
| explanation | TEXT | Not null |
| suggested_fix | TEXT | Nullable |
| confidence | FLOAT | Nullable |
| evidence | JSONB | Not null |
| created_at | TIMESTAMPTZ | Not null |

`file_id` is the primary referenced file, if one exists.

The `evidence` JSONB field can contain multiple source references.

Example:

```json
{
  "references": [
    {
      "file_path": "src/payment.js",
      "start_line": 40,
      "end_line": 55,
      "reason": "Contains the failing function"
    }
  ],
  "supporting_facts": [
    "Stack frame matched this file"
  ],
  "limitations": [
    "Runtime call path was not verified"
  ]
}
```

## 4. Indexes

Create indexes on:
- `source_files.project_id`
- `symbols.analysis_id`
- `dependencies.analysis_id`
- `incidents.project_id`
- `findings.incident_id`

## 5. Data Integrity

- Use UUID primary keys.
- Use foreign keys for relational integrity.
- Add timestamps in UTC.
- Apply unique constraints to prevent duplicate file and dependency records.
- Use transactions for persistence of related analysis data.
- Define cascade deletion deliberately when deleting a project.

Recommended behavior: deleting a project deletes its related database records and its controlled local storage directory.

## 6. Migration Strategy

Use Alembic for database migrations.

Initial migration creates all seven tables and indexes.

Do not rely on automatic table creation in production-style application startup.

For local MVP development, migrations should be run explicitly.