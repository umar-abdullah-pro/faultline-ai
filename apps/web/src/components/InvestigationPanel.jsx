import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Code2,
  Cpu,
  FileSearch,
  Loader2,
  RefreshCw,
  Wrench,
} from 'lucide-react'
import { SourceEvidencePanel } from './SourceEvidencePanel.jsx'
import { Alert } from './ui/alert.jsx'
import { Badge } from './ui/badge.jsx'
import { Button } from './ui/button.jsx'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card.jsx'

const STATUS_VARIANTS = {
  submitted: 'secondary',
  investigating: 'warning',
  completed: 'success',
  failed: 'destructive',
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
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <Cpu className="h-4 w-4 text-sky-400" />
          <CardTitle>Investigation Details</CardTitle>
        </div>
        <CardDescription>
          Separates observed code evidence from AI-generated hypotheses and
          suggested fixes.
        </CardDescription>
      </CardHeader>

      <CardContent className="space-y-5">
        {loading && incidents.length === 0 && (
          <div
            role="status"
            className="flex items-center gap-2 text-xs text-zinc-400"
          >
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            Loading incidents...
          </div>
        )}

        {!loading && incidents.length === 0 && (
          <div className="rounded-lg border border-dashed border-zinc-800 p-6 text-center text-xs text-zinc-500">
            No incidents submitted for this project yet.
          </div>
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
                  className={`inline-flex items-center gap-2 rounded-lg border px-3 py-1.5 text-xs transition cursor-pointer ${
                    isSelected
                      ? 'border-zinc-500 bg-zinc-800 text-zinc-50 font-medium'
                      : 'border-zinc-800 bg-zinc-950/70 text-zinc-400 hover:border-zinc-700 hover:text-zinc-200'
                  }`}
                >
                  <span>{inc.title}</span>
                  <span className="text-[11px] opacity-70">({inc.status})</span>
                </button>
              )
            })}
          </div>
        )}

        {error && (
          <Alert role="alert" variant="destructive">
            <AlertCircle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
            <span>{error}</span>
          </Alert>
        )}

        {selectedIncident && (
          <div className="space-y-5 border-t border-zinc-800 pt-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <h4 className="text-sm font-semibold text-zinc-50">
                  {selectedIncident.title}
                </h4>
                <Badge variant={STATUS_VARIANTS[activeStatus] || 'secondary'}>
                  {activeStatus}
                </Badge>
              </div>

              <Button
                type="button"
                variant="secondary"
                size="sm"
                disabled={!canInvestigate || activeStatus === 'investigating'}
                onClick={() => onStartInvestigation(selectedIncident.id)}
              >
                {activeStatus === 'investigating' ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    Investigating...
                  </>
                ) : (
                  <>
                    <RefreshCw className="h-3.5 w-3.5" />
                    {activeStatus === 'completed'
                      ? 'Re-run Investigation'
                      : 'Run AI Investigation'}
                  </>
                )}
              </Button>
            </div>

            {selectedIncident.stack_trace && (
              <pre className="max-h-40 overflow-auto rounded-lg border border-zinc-800 bg-zinc-950 p-3.5 font-mono text-[11px] leading-relaxed text-zinc-300">
                {selectedIncident.stack_trace}
              </pre>
            )}

            {activeStatus === 'investigating' && (
              <Alert role="status" variant="warning">
                <Loader2 className="h-3.5 w-3.5 shrink-0 mt-0.5 animate-spin" />
                <span>
                  Gathering code evidence and generating ranked root-cause
                  hypotheses...
                </span>
              </Alert>
            )}

            {activeStatus === 'failed' && (
              <Alert role="alert" variant="destructive">
                <AlertCircle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                <span>
                  Investigation failed (check AI provider configuration, API key,
                  or try again).
                </span>
              </Alert>
            )}

            {activeStatus === 'completed' && findings.length === 0 && (
              <p className="text-xs text-zinc-400">
                Investigation completed with no findings returned.
              </p>
            )}

            {findings.length > 0 && (
              <div className="space-y-4">
                {findings.map((finding) => (
                  <article
                    key={finding.id}
                    className="rounded-xl border border-zinc-800 bg-zinc-950/80 p-4 sm:p-5 space-y-4"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-800/80 pb-3">
                      <div className="flex items-center gap-2.5">
                        <span className="inline-flex h-6 items-center rounded-md border border-zinc-700 bg-zinc-900 px-2 font-mono text-xs font-semibold text-zinc-100">
                          #{finding.rank}
                        </span>
                        <span className="text-sm font-semibold text-zinc-50">
                          {finding.category}
                        </span>
                      </div>
                      {finding.confidence != null && (
                        <Badge
                          variant="outline"
                          title="Model-estimated indicator, not a calibrated probability"
                          className="tabular-nums text-zinc-300"
                        >
                          Indicator: {Math.round(finding.confidence * 100)}%
                        </Badge>
                      )}
                    </div>

                    <div className="space-y-1.5">
                      <div className="text-[11px] font-semibold uppercase tracking-wider text-zinc-400">
                        Hypothesis
                      </div>
                      <p className="text-sm leading-relaxed text-zinc-200">
                        {finding.explanation}
                      </p>
                    </div>

                    {finding.suggested_fix && (
                      <div className="rounded-lg border border-emerald-500/20 bg-emerald-500/5 p-3.5 space-y-1.5">
                        <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-emerald-300">
                          <Wrench className="h-3.5 w-3.5" />
                          <span>Suggested Fix (Developer Review Required)</span>
                        </div>
                        <p className="text-xs leading-relaxed text-zinc-200">
                          {finding.suggested_fix}
                        </p>
                      </div>
                    )}

                    <div className="grid gap-4 md:grid-cols-2 pt-1">
                      <div className="space-y-2.5">
                        <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-zinc-400">
                          <FileSearch className="h-3.5 w-3.5 text-sky-400" />
                          <span>Observed Evidence & Source References</span>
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
                                className="inline-flex items-center gap-1.5 rounded-md border border-zinc-700 bg-zinc-900 px-2.5 py-1 text-left font-mono text-[11px] text-sky-300 hover:border-sky-500/50 hover:bg-zinc-800 transition cursor-pointer"
                              >
                                <Code2 className="h-3 w-3 shrink-0" />
                                <span>
                                  {ref.file_path}:{ref.start_line}–{ref.end_line}
                                  {ref.reason ? ` · ${ref.reason}` : ''}
                                </span>
                              </button>
                            ))}
                          </div>
                        ) : (
                          <p className="text-xs text-zinc-500">
                            No verified source references attached.
                          </p>
                        )}

                        {finding.evidence?.supporting_facts?.length > 0 && (
                          <ul className="space-y-1 text-xs text-zinc-300">
                            {finding.evidence.supporting_facts.map((fact, idx) => (
                              <li key={idx} className="flex items-start gap-2">
                                <CheckCircle2 className="h-3.5 w-3.5 shrink-0 mt-0.5 text-emerald-400" />
                                <span>{fact}</span>
                              </li>
                            ))}
                          </ul>
                        )}
                      </div>

                      <div className="space-y-2.5">
                        <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-amber-300">
                          <AlertTriangle className="h-3.5 w-3.5" />
                          <span>Limitations & Uncertainty</span>
                        </div>
                        <ul className="space-y-1 text-xs text-zinc-300">
                          {(finding.evidence?.limitations ?? []).map(
                            (lim, idx) => (
                              <li key={idx} className="flex items-start gap-2">
                                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-400/70" />
                                <span>{lim}</span>
                              </li>
                            )
                          )}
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
      </CardContent>
    </Card>
  )
}
