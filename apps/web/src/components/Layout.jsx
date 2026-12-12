/**
 * Top-level application layout shell.
 * @param {{ children: import('react').ReactNode, headerRight?: import('react').ReactNode }} props
 */
export function Layout({ children, headerRight }) {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      <header className="border-b border-slate-800 bg-slate-900/70 backdrop-blur">
        <div className="mx-auto max-w-6xl px-6 py-4 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="h-8 w-8 rounded-lg bg-indigo-500/20 border border-indigo-400/40 flex items-center justify-center text-indigo-300 font-bold text-sm">
              FL
            </div>
            <div>
              <h1 className="text-lg font-semibold tracking-tight text-white">
                Faultline AI
              </h1>
              <p className="text-xs text-slate-400">
                JS/TS Incident Investigation Assistant
              </p>
            </div>
          </div>
          {headerRight}
        </div>
      </header>

      <main className="flex-1 mx-auto w-full max-w-6xl px-6 py-8">
        {children}
      </main>
    </div>
  )
}
