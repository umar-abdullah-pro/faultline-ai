import { useState } from 'react'
import { AlertCircle, Loader2, Play, Terminal } from 'lucide-react'
import { Alert } from './ui/alert.jsx'
import { Badge } from './ui/badge.jsx'
import { Button } from './ui/button.jsx'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card.jsx'
import { Input, Textarea } from './ui/input.jsx'

/**
 * Form to submit an incident title and Node.js stack trace for investigation.
 * @param {{
 *   onSubmitIncident: (title: string, stackTrace: string, autoInvestigate: boolean) => Promise<void>,
 *   hasCompletedAnalysis: boolean,
 *   submitting: boolean
 * }} props
 */
export function IncidentForm({
  onSubmitIncident,
  hasCompletedAnalysis,
  submitting,
}) {
  const [title, setTitle] = useState('')
  const [stackTrace, setStackTrace] = useState('')
  const [validationError, setValidationError] = useState(null)

  async function handleSubmit(event) {
    event.preventDefault()
    setValidationError(null)

    const trimmedTitle = title.trim()
    const trimmedTrace = stackTrace.trim()
    if (!trimmedTitle) {
      setValidationError('Please enter an incident title.')
      return
    }
    if (!trimmedTrace) {
      setValidationError('Please paste an error message or stack trace.')
      return
    }

    try {
      await onSubmitIncident(trimmedTitle, trimmedTrace, hasCompletedAnalysis)
      setTitle('')
      setStackTrace('')
    } catch (err) {
      setValidationError(err.message || 'Failed to submit incident.')
    }
  }

  return (
    <Card>
      <CardHeader className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 space-y-0">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <Terminal className="h-4 w-4 text-zinc-400" />
            <CardTitle>Submit Incident</CardTitle>
          </div>
          <CardDescription>
            Paste a Node.js error and stack trace to retrieve code evidence and
            AI root-cause hypotheses.
          </CardDescription>
        </div>
        {!hasCompletedAnalysis && (
          <Badge variant="warning">
            Run repository analysis first to enable AI investigation
          </Badge>
        )}
      </CardHeader>

      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <label
              htmlFor="incident-title"
              className="block text-xs font-medium text-zinc-300"
            >
              Incident Title
            </label>
            <Input
              id="incident-title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Payment processing failure"
              disabled={submitting}
            />
          </div>

          <div className="space-y-1.5">
            <label
              htmlFor="incident-trace"
              className="block text-xs font-medium text-zinc-300"
            >
              Stack Trace / Error Log
            </label>
            <Textarea
              id="incident-trace"
              rows={5}
              value={stackTrace}
              onChange={(e) => setStackTrace(e.target.value)}
              placeholder={
                "TypeError: Cannot read properties of undefined (reading 'amount')\n    at charge (/app/src/payment.js:12:18)"
              }
              disabled={submitting}
            />
          </div>

          {validationError && (
            <Alert role="alert" variant="destructive">
              <AlertCircle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
              <span>{validationError}</span>
            </Alert>
          )}

          <div className="flex justify-end">
            <Button type="submit" disabled={submitting}>
              {submitting ? (
                <>
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  Submitting...
                </>
              ) : (
                <>
                  <Play className="h-3.5 w-3.5" />
                  {hasCompletedAnalysis
                    ? 'Submit & Investigate'
                    : 'Submit Incident'}
                </>
              )}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
