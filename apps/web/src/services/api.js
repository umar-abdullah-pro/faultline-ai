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
