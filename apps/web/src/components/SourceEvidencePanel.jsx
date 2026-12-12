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
      className="rounded-xl border border-indigo-500/40 bg-slate-950 p-4 space-y-3"
    >
      <div className="flex items-center justify-between gap-2">
        <div>
          <h4 className="text-xs font-semibold uppercase tracking-wider text-indigo-300">
            Source Evidence Inspector
          </h4>
          {snippet && (
            <p className="text-xs font-mono text-slate-300 mt-0.5">
              {snippet.file_path} (lines {snippet.start_line}–{snippet.end_line})
            </p>
          )}
        </div>
        <button
          type="button"
          onClick={onClose}
          className="rounded border border-slate-700 px-2 py-1 text-xs text-slate-300 hover:bg-slate-800 cursor-pointer"
        >
          Close
        </button>
      </div>

      {loading && (
        <p role="status" className="text-xs text-slate-400">
          Loading source snippet...
        </p>
      )}

      {!loading && error && (
        <p
          role="alert"
          className="rounded border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300"
        >
          {error}
        </p>
      )}

      {!loading && !error && snippet && (
        <div className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-900/70 p-3">
          <pre className="text-xs font-mono leading-relaxed text-slate-200">
            {snippet.content.split('\n').map((line, index) => {
              const lineNum = snippet.start_line + index
              return (
                <div key={lineNum} className="flex gap-3">
                  <span className="w-8 shrink-0 select-none text-right text-slate-500">
                    {lineNum}
                  </span>
                  <span className="whitespace-pre">{line || ' '}</span>
                </div>
              )
            })}
          </pre>
        </div>
      )}
    </section>
  )
}
