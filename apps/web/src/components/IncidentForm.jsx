import { useState } from 'react'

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
    <form
      onSubmit={handleSubmit}
      className="rounded-xl border border-slate-800 bg-slate-900/50 p-5 space-y-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-white">Submit Incident</h3>
          <p className="text-xs text-slate-400">
            Paste a Node.js error and stack trace to retrieve code evidence and
            AI root-cause hypotheses.
          </p>
        </div>
        {!hasCompletedAnalysis && (
          <span className="rounded-md border border-amber-500/40 bg-amber-500/10 px-2.5 py-1 text-[11px] text-amber-200">
            Run repository analysis first to enable AI investigation
          </span>
        )}
      </div>

      <div className="space-y-1.5">
        <label
          htmlFor="incident-title"
          className="block text-xs font-medium text-slate-300"
        >
          Incident Title
        </label>
        <input
          id="incident-title"
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Payment processing failure"
          disabled={submitting}
          className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
        />
      </div>

      <div className="space-y-1.5">
        <label
          htmlFor="incident-trace"
          className="block text-xs font-medium text-slate-300"
        >
          Stack Trace / Error Log
        </label>
        <textarea
          id="incident-trace"
          rows={5}
          value={stackTrace}
          onChange={(e) => setStackTrace(e.target.value)}
          placeholder={
            "TypeError: Cannot read properties of undefined (reading 'amount')\n    at charge (/app/src/payment.js:12:18)"
          }
          disabled={submitting}
          className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-xs text-slate-100 placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
        />
      </div>

      {validationError && (
        <p
          role="alert"
          className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300"
        >
          {validationError}
        </p>
      )}

      <button
        type="submit"
        disabled={submitting}
        className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-medium text-white hover:bg-indigo-500 disabled:opacity-50 transition cursor-pointer"
      >
        {submitting
          ? 'Submitting...'
          : hasCompletedAnalysis
            ? 'Submit & Investigate'
            : 'Submit Incident'}
      </button>
    </form>
  )
}
