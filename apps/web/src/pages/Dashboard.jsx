import { useCallback, useEffect, useState } from 'react'
import { Layout } from '../components/Layout.jsx'
import { HealthStatus } from '../components/HealthStatus.jsx'
import { fetchHealth } from '../services/api.js'

export function Dashboard() {
  const [health, setHealth] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const loadHealth = useCallback(async (signal) => {
    setLoading(true)
    setError(null)
    try {
      const data = await fetchHealth(signal)
      setHealth(data)
    } catch (err) {
      if (err.name === 'AbortError') return
      setHealth(null)
      setError(err.message || 'Unable to reach backend API')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    loadHealth(controller.signal)
    return () => controller.abort()
  }, [loadHealth])

  return (
    <Layout
      headerRight={
        <HealthStatus
          loading={loading}
          health={health}
          error={error}
          onRetry={() => loadHealth()}
        />
      }
    >
      <div className="space-y-6">
        <section className="rounded-xl border border-slate-800 bg-slate-900/60 p-6">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <h2 className="text-xl font-semibold text-white">
                Incident Investigation Workspace
              </h2>
              <p className="mt-1 text-sm text-slate-400 max-w-2xl">
                Upload a JavaScript or TypeScript repository ZIP, inspect static
                module dependencies, and investigate stack traces with
                evidence-grounded AI hypotheses.
              </p>
            </div>
            <span className="rounded-md border border-indigo-500/30 bg-indigo-500/10 px-2.5 py-1 text-xs font-medium text-indigo-300">
              Day 1 Foundation
            </span>
          </div>
        </section>

        <div className="grid gap-4 md:grid-cols-3">
          <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-5">
            <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
              Backend API
            </p>
            <p className="mt-2 text-lg font-semibold text-white">
              {loading
                ? 'Checking...'
                : error
                  ? 'Disconnected'
                  : health?.status || 'Healthy'}
            </p>
            <p className="mt-1 text-xs text-slate-400">
              {error ? error : `Service: ${health?.service || 'faultline-api'}`}
            </p>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-5">
            <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
              PostgreSQL Database
            </p>
            <p className="mt-2 text-lg font-semibold text-white">
              {loading
                ? 'Checking...'
                : error
                  ? 'Unavailable'
                  : health?.database || 'Connected'}
            </p>
            <p className="mt-1 text-xs text-slate-400">
              Verified via /api/v1/health
            </p>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-5">
            <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
              Uploaded Projects
            </p>
            <p className="mt-2 text-lg font-semibold text-slate-300">
              Coming Day 2
            </p>
            <p className="mt-1 text-xs text-slate-400">
              ZIP ingestion & Tree-sitter parsing next
            </p>
          </div>
        </div>
      </div>
    </Layout>
  )
}
