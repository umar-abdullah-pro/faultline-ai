# Faultline AI — Testing Strategy

**Version:** 1.0

## 1. Testing Objectives

Testing must verify that the complete workflow functions reliably:

Repository upload → Parsing → Graph construction → Incident submission → Evidence retrieval → AI investigation → Findings display.

The priority is correctness and security, not exhaustive test coverage.

## 2. Testing Tools

Backend:
- pytest.
- FastAPI TestClient.
- SQLAlchemy test database.
- unittest.mock or pytest monkeypatch.

Frontend:
- Vitest.
- React Testing Library.
- JavaScript test files (`.test.js` / `.test.jsx`, without TypeScript).

Integration:
- Local PostgreSQL.
- Docker Compose.

## 3. Backend Unit Tests

### ZIP Ingestion

Test:
- Valid ZIP extraction.
- Invalid ZIP rejection.
- Path traversal rejection.
- Absolute path rejection.
- Oversized archive rejection.
- Excessive entry count rejection.
- Unsupported file exclusion.
- Secret and environment file exclusion.

Expected result: only permitted files are extracted into the controlled storage directory.

### Source Parser

Test:
- JavaScript function extraction.
- TypeScript function extraction.
- Class extraction.
- Arrow function extraction.
- Import extraction.
- Invalid syntax handling.
- Empty source files.

Expected result: supported symbols and source locations are extracted without crashing on invalid files.

### Dependency Graph

Test:
- Relative import resolution.
- Multiple imports.
- Circular dependencies.
- Unresolved imports.
- Duplicate dependency prevention.

Expected result: graph nodes and edges are consistent with resolved static relationships.

### Stack Trace Parser

Test:
- Common Node.js stack frames.
- Multiple stack frames.
- Windows-style paths.
- Unix-style paths.
- Missing line numbers.
- Native Node.js frames.
- Malformed stack traces.

Expected result: valid frames are extracted and malformed entries are handled safely.

### Evidence Retrieval

Test:
- Matching stack frames to source files.
- Retrieving source snippets.
- Handling missing source files.
- Handling out-of-range line numbers.
- Retrieving related dependencies.

Expected result: every returned reference corresponds to an actual file and valid source range.

### AI Investigation

Test:
- Valid structured response.
- Missing fields.
- Invalid confidence values.
- Unknown file references.
- Provider timeout.
- Provider authentication failure.
- Malformed JSON.
- Empty evidence context.

Expected result: only validated findings are persisted.

## 4. API Integration Tests

Test:
- Health endpoint.
- Project creation.
- Project listing.
- Project retrieval.
- Project deletion.
- Analysis initiation.
- Analysis status retrieval.
- Graph retrieval.
- Incident creation.
- Investigation initiation.
- Findings retrieval.

Verify:
- HTTP status codes.
- Response schemas.
- Database persistence.
- Foreign-key relationships.
- Error responses.

## 5. Frontend Tests

Test:
- Dashboard rendering.
- Project upload form.
- Upload validation feedback.
- Analysis status display.
- Incident submission.
- Findings display.
- Source reference display.
- Graph rendering.
- Loading and error states.

## 6. End-to-End Test

Use a small sample Node.js project.

Suggested sample structure:

```text
payment-demo/
├── src/
│   ├── server.js
│   ├── payment.js
│   └── validator.js
└── package.json
```

Create an intentional bug involving an invalid or missing payment object.

Test procedure:

1. Upload the ZIP.
2. Start repository analysis.
3. Wait for analysis completion.
4. Confirm source files and symbols were discovered.
5. Confirm dependency graph nodes and edges exist.
6. Submit a stack trace pointing to the payment handler.
7. Start investigation.
8. Retrieve findings.
9. Verify findings include source references.
10. Inspect the corresponding source code in the UI.

The test should not execute uploaded code. Use a manually prepared stack trace.

## 7. Security Tests

Verify:
- ZIP path traversal is blocked.
- Absolute paths are blocked.
- Uploaded source is never executed.
- Secrets are excluded.
- File size limits work.
- Extracted size limits work.
- File paths cannot escape the project root.
- LLM credentials never appear in frontend responses.
- Source content is treated as untrusted input.

## 8. Manual Demo Checklist

- [ ] Backend starts.
- [ ] PostgreSQL starts.
- [ ] Frontend starts.
- [ ] Project ZIP uploads.
- [ ] Repository analysis completes.
- [ ] Dependency graph renders.
- [ ] Stack trace is accepted.
- [ ] Investigation completes.
- [ ] Findings are displayed.
- [ ] Source evidence is inspectable.
- [ ] Errors are displayed clearly.

## 9. Testing Commands

Backend:

```bash
cd apps/api
pytest -q
```

Frontend:

```bash
cd apps/web
npm run test
```

If frontend tests are not yet configured, add Vitest and React Testing Library before relying on this command.

## 10. Release Criteria

The MVP can be demonstrated when:
- Core API integration tests pass.
- ZIP security tests pass.
- Parser and graph tests pass.
- One complete end-to-end workflow succeeds.
- AI failures are handled safely.
- The manual demo checklist is complete.