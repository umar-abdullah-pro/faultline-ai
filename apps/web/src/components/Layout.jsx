import { Activity } from 'lucide-react'

/**
 * Top-level application layout shell.
 * @param {{ children: import('react').ReactNode, headerRight?: import('react').ReactNode }} props
 */
export function Layout({ children, headerRight }) {
  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-50 flex flex-col">
      <header className="sticky top-0 z-30 border-b border-zinc-800/80 bg-zinc-950/90 backdrop-blur-md">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 h-14 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="h-8 w-8 rounded-lg border border-zinc-700 bg-zinc-900 flex items-center justify-center text-zinc-100 shadow-xs">
              <Activity className="h-4 w-4 text-sky-400" />
            </div>
            <div className="flex items-baseline gap-2.5">
              <h1 className="text-sm font-semibold tracking-tight text-zinc-50">
                Faultline AI
              </h1>
              <span className="hidden sm:inline-block text-xs text-zinc-500">
                /
              </span>
              <p className="hidden sm:inline-block text-xs text-zinc-400">
                JS/TS Incident Investigator
              </p>
            </div>
          </div>
          {headerRight}
        </div>
      </header>

      <main className="flex-1 mx-auto w-full max-w-7xl px-4 sm:px-6 py-6">
        {children}
      </main>
    </div>
  )
}
