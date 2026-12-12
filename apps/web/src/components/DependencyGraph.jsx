import { useMemo } from 'react'
import { ReactFlow, Background, Controls } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { mapGraphToReactFlow } from '../utils/graphMapper.js'

/**
 * Interactive dependency graph viewer powered by React Flow.
 * @param {{
 *   graphData: import('../services/api').GraphResponse | null,
 *   graphType: 'module_dependency' | 'function_call',
 *   onGraphTypeChange: (nextType: 'module_dependency' | 'function_call') => void,
 *   loading: boolean,
 *   error: string | null
 * }} props
 */
export function DependencyGraph({
  graphData,
  graphType,
  onGraphTypeChange,
  loading,
  error,
}) {
  const { nodes, edges } = useMemo(() => {
    if (!graphData) return { nodes: [], edges: [] }
    return mapGraphToReactFlow(graphData.nodes, graphData.edges)
  }, [graphData])

  const isApproximate = Boolean(graphData?.metadata?.is_approximate)

  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900/50 p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-white">
            Dependency Graph
          </h3>
          <p className="text-xs text-slate-400">
            Static relationships extracted from source files
          </p>
        </div>

        <div className="inline-flex rounded-lg border border-slate-700 bg-slate-900 p-0.5 text-xs">
          <button
            type="button"
            onClick={() => onGraphTypeChange('module_dependency')}
            className={`px-3 py-1.5 rounded-md transition cursor-pointer ${
              graphType === 'module_dependency'
                ? 'bg-indigo-600 text-white font-medium'
                : 'text-slate-300 hover:text-white'
            }`}
          >
            Module Imports
          </button>
          <button
            type="button"
            onClick={() => onGraphTypeChange('function_call')}
            className={`px-3 py-1.5 rounded-md transition cursor-pointer ${
              graphType === 'function_call'
                ? 'bg-amber-600 text-white font-medium'
                : 'text-slate-300 hover:text-white'
            }`}
          >
            Call Graph (Approximate)
          </button>
        </div>
      </div>

      {isApproximate && (
        <div
          role="note"
          className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs text-amber-200"
        >
          <strong>Approximate graph:</strong> Static function-call relationships
          in JS/TS cannot guarantee runtime execution paths due to dynamic
          dispatch, callbacks, and aliases.
        </div>
      )}

      {loading && (
        <div
          role="status"
          className="h-80 rounded-lg border border-slate-800 bg-slate-950/60 flex items-center justify-center text-sm text-slate-400"
        >
          Loading dependency graph...
        </div>
      )}

      {!loading && error && (
        <div
          role="alert"
          className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300"
        >
          Failed to load dependency graph: {error}
        </div>
      )}

      {!loading && !error && nodes.length === 0 && (
        <div className="h-64 rounded-lg border border-dashed border-slate-800 bg-slate-950/40 flex items-center justify-center text-sm text-slate-400">
          No graph nodes found for this analysis.
        </div>
      )}

      {!loading && !error && nodes.length > 0 && (
        <div className="h-96 w-full rounded-lg border border-slate-800 bg-slate-950 overflow-hidden">
          <ReactFlow
            nodes={nodes}
            edges={edges}
            fitView
            nodesConnectable={false}
            proOptions={{ hideAttribution: true }}
          >
            <Background color="#1e293b" gap={20} />
            <Controls />
          </ReactFlow>
        </div>
      )}
    </section>
  )
}
