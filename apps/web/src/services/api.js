const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'

/**
 * @typedef {Object} HealthResponse
 * @property {string} status
 * @property {string} service
 * @property {string} database
 */

/**
 * Fetch backend API and database health status.
 * @param {AbortSignal} [signal]
 * @returns {Promise<HealthResponse>}
 */
export async function fetchHealth(signal) {
  const response = await fetch(`${API_BASE_URL}/health`, { signal })

  if (!response.ok) {
    let message = `Backend responded with status ${response.status}`
    try {
      const errorData = await response.json()
      if (errorData?.detail?.message) {
        message = errorData.detail.message
      }
    } catch {
      // Ignore non-JSON error bodies
    }
    throw new Error(message)
  }

  return response.json()
}
