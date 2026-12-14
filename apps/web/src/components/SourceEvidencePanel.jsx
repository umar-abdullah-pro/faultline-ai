import { AlertCircle, FileCode2, Loader2, X } from 'lucide-react'
import { Alert } from './ui/alert.jsx'
import { Button } from './ui/button.jsx'

/**
 * Displays bounded source code snippet lines for a selected evidence reference.
 * @param {{
 *   snippet: import('../services/api').FileContentResponse | null,
 *   loading: boolean,
 *   error: string | null,
 *   onClose: () => void
 * }} props
 */
export function SourceEvidencePanel({ snippet, loading, error, onClose }) {
  if (!loading && !error && !snippet) {
    return null
  }

  return (
    <section
      aria-label="Source Code Evidence Inspector"
      className="rounded-lg border border-zinc-700 bg-zinc-950 overflow-hidden"
    >
      <div className="flex items-center justify-between gap-2 border-b border-zinc-800 bg-zinc-900/70 px-4 py-2.5">
        <div className="flex items-center gap-2.5 min-w-0">
          <FileCode2 className="h-4 w-4 shrink-0 text-sky-400" />
          <div className="min-w-0">
            <h4 className="text-xs font-semibold text-zinc-100">
              Source Code Evidence Inspector
            </h4>
            {snippet && (
              <p className="truncate font-mono text-[11px] text-zinc-400">
                {snippet.file_path} · lines {snippet.start_line}–{snippet.end_line}
              </p>
            )}
          </div>
        </div>
        <Button type="button" variant="ghost" size="xs" onClick={onClose}>
          <X className="h-3.5 w-3.5" />
          Close
        </Button>
      </div>

      <div className="p-3">
        {loading && (
          <div
            role="status"
            className="flex items-center gap-2 py-4 px-2 text-xs text-zinc-400"
          >
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            Loading source snippet...
          </div>
        )}

        {!loading && error && (
          <Alert role="alert" variant="destructive">
            <AlertCircle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
            <span>{error}</span>
          </Alert>
        )}

        {!loading && !error && snippet && (
          <div className="overflow-x-auto rounded-md border border-zinc-800/80 bg-zinc-900/40 p-3">
            <pre className="text-xs font-mono leading-relaxed text-zinc-200">
              {snippet.content.split('\n').map((line, index) => {
                const lineNum = snippet.start_line + index
                return (
                  <div
                    key={lineNum}
                    className="flex gap-4 px-1.5 rounded hover:bg-zinc-800/50"
                  >
                    <span className="w-8 shrink-0 select-none text-right text-zinc-500 tabular-nums">
                      {lineNum}
                    </span>
                    <span className="whitespace-pre">{line || ' '}</span>
                  </div>
                )
              })}
            </pre>
          </div>
        )}
      </div>
    </section>
  )
}
