import { AlertCircle, CheckCircle2, Loader2, RefreshCw } from 'lucide-react'
import { Badge } from './ui/badge.jsx'
import { Button } from './ui/button.jsx'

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
      <Badge
        role="status"
        variant="secondary"
        className="px-3 py-1 text-zinc-300"
      >
        <Loader2 className="h-3 w-3 animate-spin text-amber-400" />
        Checking backend...
      </Badge>
    )
  }

  if (error) {
    return (
      <div className="flex items-center gap-2">
        <Badge
          role="alert"
          variant="destructive"
          className="px-3 py-1"
        >
          <AlertCircle className="h-3 w-3" />
          API unavailable: {error}
        </Badge>
        <Button
          type="button"
          variant="outline"
          size="xs"
          onClick={onRetry}
        >
          <RefreshCw className="h-3 w-3" />
          Retry
        </Button>
      </div>
    )
  }

  return (
    <Badge variant="success" className="px-3 py-1">
      <CheckCircle2 className="h-3 w-3 text-emerald-400" />
      <span>
        {health?.service || 'faultline-api'}: {health?.status || 'healthy'} · DB{' '}
        {health?.database || 'connected'}
      </span>
    </Badge>
  )
}
