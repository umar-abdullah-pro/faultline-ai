/**
 * Displays live backend & database connectivity state.
 * @param {{
 *   loading: boolean,
 *   health: import('../services/api').HealthResponse | null,
 *   error: string | null,
 *   onRetry: () => void
 * }} props
 */
export function HealthStatus({ loading, health, error, onRetry }) {
  if (loading) {
    return (
      <div
        role="status"
        className="inline-flex items-center gap-2 rounded-full border border-slate-700 bg-slate-800/80 px-3 py-1 text-xs text-slate-300"
      >
        <span className="h-2 w-2 rounded-full bg-amber-400 animate-pulse" />
        Checking backend...
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex items-center gap-2">
        <div
          role="alert"
          className="inline-flex items-center gap-2 rounded-full border border-rose-500/40 bg-rose-500/10 px-3 py-1 text-xs text-rose-300"
        >
          <span className="h-2 w-2 rounded-full bg-rose-400" />
          API unavailable: {error}
        </div>
        <button
          type="button"
          onClick={onRetry}
          className="rounded-md border border-slate-700 bg-slate-800 px-2.5 py-1 text-xs text-slate-200 hover:bg-slate-700 transition cursor-pointer"
        >
          Retry
        </button>
      </div>
    )
  }

  return (
    <div className="inline-flex items-center gap-2 rounded-full border border-emerald-500/40 bg-emerald-500/10 px-3 py-1 text-xs text-emerald-300">
      <span className="h-2 w-2 rounded-full bg-emerald-400" />
      <span>
        {health?.service || 'faultline-api'}: {health?.status || 'healthy'} · DB{' '}
        {health?.database || 'connected'}
      </span>
    </div>
  )
}
