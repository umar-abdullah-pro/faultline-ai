const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'

/**
 * @typedef {Object} HealthResponse
 * @property {string} status
 * @property {string} service
 * @property {string} database
 */

/**
 * @typedef {Object} ProjectItem
 * @property {string} id
 * @property {string} name
 * @property {string} language
 * @property {string} [created_at]
 * @property {string} [status]
 */

/**
 * @typedef {Object} AnalysisDetail
 * @property {string} id
 * @property {string} project_id
 * @property {string} status
 * @property {{ files_discovered: number, files_parsed: number, symbols_extracted: number, dependencies_found: number } | null} [statistics]
 * @property {{ failed_files: Array<{file_path: string, reason: string}>, unresolved_imports: Array<{source_file: string, specifier: string, line: string}> } | null} [diagnostics]
 * @property {string | null} [error_message]
 */

/**
 * @typedef {Object} GraphResponse
 * @property {Array<{ id: string, label: string, type: string }>} nodes
 * @property {Array<{ id: string, source: string, target: string, type: string }>} edges
 * @property {{ graph_type: string, is_approximate: boolean }} metadata
 */

/**
 * @typedef {Object} IncidentItem
 * @property {string} id
 * @property {string} project_id
 * @property {string | null} [analysis_id]
 * @property {string} title
 * @property {string} [stack_trace]
 * @property {string} status
 * @property {string} [created_at]
 */

/**
 * @typedef {Object} EvidenceReference
 * @property {string} file_path
 * @property {number} start_line
 * @property {number} end_line
 * @property {string | null} [reason]
 */

/**
 * @typedef {Object} FindingItem
 * @property {string} id
 * @property {string | null} [file_id]
 * @property {number} rank
 * @property {string} category
 * @property {string} explanation
 * @property {number | null} [confidence]
 * @property {{ references: EvidenceReference[], supporting_facts: string[], limitations: string[] }} evidence
 * @property {string | null} [suggested_fix]
 */

/**
 * @typedef {Object} FileContentResponse
 * @property {string} file_id
 * @property {string} file_path
 * @property {number} start_line
 * @property {number} end_line
 * @property {string} content
 */

/**
 * Parse API error response following API_SPEC.md format.
 * @param {Response} response
 * @returns {Promise<Error>}
 */
async function buildApiError(response) {
  let message = `Backend responded with status ${response.status}`
  try {
    const errorData = await response.json()
    if (errorData?.detail?.message) {
      message = errorData.detail.message
    } else if (typeof errorData?.detail === 'string') {
      message = errorData.detail
    }
  } catch {
    // Ignore non-JSON error bodies
  }
  return new Error(message)
}

/**
 * Fetch JSON from the backend API.
 * @param {string} path
 * @param {RequestInit} [options]
 */
async function requestJson(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, options)
  if (!response.ok) {
    throw await buildApiError(response)
  }
  if (response.status === 204) {
    return null
  }
  return response.json()
}

/**
 * Fetch backend API and database health status.
 * @param {AbortSignal} [signal]
 * @returns {Promise<HealthResponse>}
 */
export function fetchHealth(signal) {
  return requestJson('/health', { signal })
}

/**
 * List uploaded projects.
 * @param {AbortSignal} [signal]
 * @returns {Promise<{ items: ProjectItem[] }>}
 */
export function fetchProjects(signal) {
  return requestJson('/projects', { signal })
}

/**
 * Upload a repository ZIP archive as a new project.
 * @param {string} name
 * @param {File} file
 * @returns {Promise<ProjectItem>}
 */
export function uploadProject(name, file) {
  const formData = new FormData()
  formData.append('name', name)
  formData.append('file', file)
  return requestJson('/projects', {
    method: 'POST',
    body: formData,
  })
}

/**
 * Delete a project and its stored files.
 * @param {string} projectId
 * @returns {Promise<null>}
 */
export function deleteProject(projectId) {
  return requestJson(`/projects/${projectId}`, { method: 'DELETE' })
}

/**
 * Start repository analysis.
 * @param {string} projectId
 * @param {{ include_call_graph?: boolean, include_dependencies?: boolean }} [options]
 * @returns {Promise<{ analysis_id: string, status: string }>}
 */
export function startAnalysis(projectId, options = {}) {
  return requestJson(`/projects/${projectId}/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      include_call_graph: options.include_call_graph ?? true,
      include_dependencies: options.include_dependencies ?? true,
    }),
  })
}

/**
 * List analyses for a project (most recent first).
 * @param {string} projectId
 * @param {AbortSignal} [signal]
 * @returns {Promise<{ items: AnalysisDetail[] }>}
 */
export function fetchProjectAnalyses(projectId, signal) {
  return requestJson(`/projects/${projectId}/analyses`, { signal })
}

/**
 * Fetch detailed analysis status, statistics, and diagnostics.
 * @param {string} analysisId
 * @param {AbortSignal} [signal]
 * @returns {Promise<AnalysisDetail>}
 */
export function fetchAnalysis(analysisId, signal) {
  return requestJson(`/analyses/${analysisId}`, { signal })
}

/**
 * Fetch module dependency or approximate function-call graph.
 * @param {string} analysisId
 * @param {'module_dependency' | 'function_call'} [graphType]
 * @param {AbortSignal} [signal]
 * @returns {Promise<GraphResponse>}
 */
export function fetchAnalysisGraph(
  analysisId,
  graphType = 'module_dependency',
  signal
) {
  const params = new URLSearchParams({ graph_type: graphType })
  return requestJson(`/analyses/${analysisId}/graph?${params.toString()}`, {
    signal,
  })
}

/**
 * Fetch bounded source file lines for an authorized project file.
 * @param {string} projectId
 * @param {string} fileId
 * @param {number} [startLine]
 * @param {number} [endLine]
 * @param {AbortSignal} [signal]
 * @returns {Promise<FileContentResponse>}
 */
export function fetchProjectFileContent(
  projectId,
  fileId,
  startLine,
  endLine,
  signal
) {
  const params = new URLSearchParams()
  if (startLine != null) params.set('start_line', String(startLine))
  if (endLine != null) params.set('end_line', String(endLine))
  const qs = params.toString()
  const suffix = qs ? `?${qs}` : ''
  return requestJson(`/projects/${projectId}/files/${fileId}/content${suffix}`, {
    signal,
  })
}

/**
 * Create a new incident for a project.
 * @param {string} projectId
 * @param {string} title
 * @param {string} stackTrace
 * @returns {Promise<IncidentItem>}
 */
export function createIncident(projectId, title, stackTrace) {
  return requestJson(`/projects/${projectId}/incidents`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, stack_trace: stackTrace }),
  })
}

/**
 * List incidents for a project (most recent first).
 * @param {string} projectId
 * @param {AbortSignal} [signal]
 * @returns {Promise<{ items: IncidentItem[] }>}
 */
export function fetchProjectIncidents(projectId, signal) {
  return requestJson(`/projects/${projectId}/incidents`, { signal })
}

/**
 * Retrieve incident details.
 * @param {string} incidentId
 * @param {AbortSignal} [signal]
 * @returns {Promise<IncidentItem>}
 */
export function fetchIncident(incidentId, signal) {
  return requestJson(`/incidents/${incidentId}`, { signal })
}

/**
 * Start AI investigation for an incident against a completed analysis.
 * @param {string} incidentId
 * @param {string} analysisId
 * @returns {Promise<{ incident_id: string, status: string }>}
 */
export function investigateIncident(incidentId, analysisId) {
  return requestJson(`/incidents/${incidentId}/investigate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ analysis_id: analysisId }),
  })
}

/**
 * Fetch investigation status and ranked findings.
 * @param {string} incidentId
 * @param {AbortSignal} [signal]
 * @returns {Promise<{ incident_id: string, status: string, findings: FindingItem[] }>}
 */
export function fetchIncidentFindings(incidentId, signal) {
  return requestJson(`/incidents/${incidentId}/findings`, { signal })
}
