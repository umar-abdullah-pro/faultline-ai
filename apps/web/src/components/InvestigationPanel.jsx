import { SourceEvidencePanel } from './SourceEvidencePanel.jsx'

const STATUS_BADGES = {
  submitted: 'border-slate-600 bg-slate-800 text-slate-200',
  investigating: 'border-amber-500/40 bg-amber-500/10 text-amber-200',
  completed: 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300',
  failed: 'border-rose-500/40 bg-rose-500/10 text-rose-300',
}

/**
 * Displays project incidents, investigation controls, ranked findings, and source evidence.
 * @param {{
 *   incidents: import('../services/api').IncidentItem[],
 *   selectedIncident: import('../services/api').IncidentItem | null,
 *   onSelectIncident: (incidentId: string) => void,
 *   findingsData: { incident_id: string, status: string, findings: import('../services/api').FindingItem[] } | null,
 *   loading: boolean,
 *   error: string | null,
 *   canInvestigate: boolean,
 *   onStartInvestigation: (incidentId: string) => void,
 *   onInspectReference: (ref: import('../services/api').EvidenceReference, primaryFileId?: string | null) => void,
 *   snippet: import('../services/api').FileContentResponse | null,
 *   snippetLoading: boolean,
 *   snippetError: string | null,
 *   onCloseSnippet: () => void
 * }} props
 */
export function InvestigationPanel({
  incidents,
  selectedIncident,
  onSelectIncident,
  findingsData,
  loading,
  error,
  canInvestigate,
  onStartInvestigation,
  onInspectReference,
  snippet,
  snippetLoading,
  snippetError,
  onCloseSnippet,
}) {
  const activeStatus = findingsData?.status || selectedIncident?.status
  const findings = findingsData?.findings ?? []

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900/50 p-5 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-semibold text-white">
            Investigation Details
          </h3>
          <p className="text-xs text-slate-400">
            AI hypotheses and suggested fixes require developer review.
          </p>
        </div>
      </div>

      {loading && incidents.length === 0 && (
        <p role="status" className="text-xs text-slate-400">
          Loading incidents...
        </p>
      )}

      {!loading && incidents.length === 0 && (
        <p className="rounded-lg border border-dashed border-slate-800 p-4 text-xs text-slate-400">
          No incidents submitted for this project yet.
        </p>
      )}

      {incidents.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {incidents.map((inc) => {
            const isSelected = inc.id === selectedIncident?.id
            return (
              <button
                key={inc.id}
                type="button"
                onClick={() => onSelectIncident(inc.id)}
                className={`rounded-lg border px-3 py-1.5 text-xs transition cursor-pointer ${
                  isSelected
                    ? 'border-indigo-500 bg-indigo-500/20 text-white font-medium'
                    : 'border-slate-800 bg-slate-950/60 text-slate-300 hover:border-slate-700'
                }`}
              >
                {inc.title}{' '}
                <span className="ml-1 opacity-75">({inc.status})</span>
              </button>
            )
          })}
        </div>
      )}

      {error && (
        <p
          role="alert"
          className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300"
        >
          {error}
        </p>
      )}

      {selectedIncident && (
        <div className="space-y-4 border-t border-slate-800 pt-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <h4 className="text-sm font-semibold text-white">
                  {selectedIncident.title}
                </h4>
                <span
                  className={`rounded-full border px-2 py-0.5 text-[11px] ${
                    STATUS_BADGES[activeStatus] || STATUS_BADGES.submitted
                  }`}
                >
                  {activeStatus}
                </span>
              </div>
            </div>

            <button
              type="button"
              disabled={!canInvestigate || activeStatus === 'investigating'}
              onClick={() => onStartInvestigation(selectedIncident.id)}
              className="rounded-lg border border-indigo-500/40 bg-indigo-600/20 px-3 py-1.5 text-xs font-medium text-indigo-200 hover:bg-indigo-600/30 disabled:opacity-50 transition cursor-pointer"
            >
              {activeStatus === 'investigating'
                ? 'Investigating...'
                : activeStatus === 'completed'
                  ? 'Re-run Investigation'
                  : 'Run AI Investigation'}
            </button>
          </div>

          {selectedIncident.stack_trace && (
            <pre className="max-h-40 overflow-auto rounded-lg border border-slate-800 bg-slate-950 p-3 font-mono text-[11px] text-slate-300">
              {selectedIncident.stack_trace}
            </pre>
          )}

          {activeStatus === 'investigating' && (
            <div
              role="status"
              className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-200"
            >
              Gathering code evidence and generating ranked root-cause
              hypotheses...
            </div>
          )}

          {activeStatus === 'failed' && (
            <div
              role="alert"
              className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-300"
            >
              Investigation failed (check AI provider configuration, API key, or
              try again).
            </div>
          )}

          {activeStatus === 'completed' && findings.length === 0 && (
            <p className="text-xs text-slate-400">
              Investigation completed with no findings returned.
            </p>
          )}

          {findings.length > 0 && (
            <div className="space-y-4">
              {findings.map((finding) => (
                <article
                  key={finding.id}
                  className="rounded-xl border border-slate-800 bg-slate-950/60 p-4 space-y-3"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="rounded bg-indigo-500/20 px-2 py-0.5 text-xs font-semibold text-indigo-300">
                        #{finding.rank}
                      </span>
                      <span className="text-sm font-semibold text-white">
                        {finding.category}
                      </span>
                    </div>
                    {finding.confidence != null && (
                      <span
                        title="Model-estimated indicator, not a calibrated probability"
                        className="rounded-full border border-slate-700 bg-slate-900 px-2.5 py-0.5 text-[11px] text-slate-300"
                      >
                        Indicator: {Math.round(finding.confidence * 100)}%
                      </span>
                    )}
                  </div>

                  <div>
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                      Hypothesis
                    </div>
                    <p className="mt-1 text-sm text-slate-200">
                      {finding.explanation}
                    </p>
                  </div>

                  {finding.suggested_fix && (
                    <div className="rounded-lg border border-emerald-500/20 bg-emerald-500/5 p-3">
                      <div className="text-[11px] font-semibold uppercase tracking-wider text-emerald-300">
                        Suggested Fix (Developer Review Required)
                      </div>
                      <p className="mt-1 text-xs text-slate-200">
                        {finding.suggested_fix}
                      </p>
                    </div>
                  )}

                  <div className="grid gap-3 md:grid-cols-2">
                    <div className="space-y-2">
                      <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                        Observed Evidence & Source References
                      </div>
                      {finding.evidence?.references?.length > 0 ? (
                        <div className="flex flex-wrap gap-2">
                          {finding.evidence.references.map((ref, idx) => (
                            <button
                              key={`${ref.file_path}-${ref.start_line}-${idx}`}
                              type="button"
                              onClick={() =>
                                onInspectReference(ref, finding.file_id)
                              }
                              className="rounded-md border border-indigo-500/40 bg-indigo-500/10 px-2.5 py-1 text-left font-mono text-[11px] text-indigo-200 hover:bg-indigo-500/20 transition cursor-pointer"
                            >
                              {ref.file_path}:{ref.start_line}–{ref.end_line}
                              {ref.reason ? ` · ${ref.reason}` : ''}
                            </button>
                          ))}
                        </div>
                      ) : (
                        <p className="text-xs text-slate-500">
                          No verified source references attached.
                        </p>
                      )}

                      {finding.evidence?.supporting_facts?.length > 0 && (
                        <ul className="list-disc pl-4 text-xs text-slate-300 space-y-0.5">
                          {finding.evidence.supporting_facts.map((fact, idx) => (
                            <li key={idx}>{fact}</li>
                          ))}
                        </ul>
                      )}
                    </div>

                    <div className="space-y-2">
                      <div className="text-[11px] font-semibold uppercase tracking-wider text-amber-300">
                        Limitations & Uncertainty
                      </div>
                      <ul className="list-disc pl-4 text-xs text-slate-300 space-y-0.5">
                        {(finding.evidence?.limitations ?? []).map((lim, idx) => (
                          <li key={idx}>{lim}</li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </article>
              ))}
            </div>
          )}

          <SourceEvidencePanel
            snippet={snippet}
            loading={snippetLoading}
            error={snippetError}
            onClose={onCloseSnippet}
          />
        </div>
      )}
    </section>
  )
}
