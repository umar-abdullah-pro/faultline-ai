import { useMemo } from 'react'
import { ReactFlow, Background, Controls } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { AlertTriangle, GitBranch, Loader2, Network } from 'lucide-react'
import { mapGraphToReactFlow } from '../utils/graphMapper.js'
import { Alert } from './ui/alert.jsx'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card.jsx'
import { Tabs, TabsList, TabsTrigger } from './ui/tabs.jsx'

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
    <Card>
      <CardHeader className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 space-y-0">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <GitBranch className="h-4 w-4 text-sky-400" />
            <CardTitle>Dependency Graph</CardTitle>
          </div>
          <CardDescription>
            Static module import and call relationships extracted via Tree-sitter
          </CardDescription>
        </div>

        <Tabs value={graphType} onValueChange={onGraphTypeChange}>
          <TabsList>
            <TabsTrigger value="module_dependency">Module Imports</TabsTrigger>
            <TabsTrigger value="function_call">
              Call Graph (Approximate)
            </TabsTrigger>
          </TabsList>
        </Tabs>
      </CardHeader>

      <CardContent className="space-y-4">
        {isApproximate && (
          <Alert role="note" variant="warning">
            <AlertTriangle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
            <div>
              <strong>Approximate graph:</strong> Static function-call
              relationships in JS/TS cannot guarantee runtime execution paths
              due to dynamic dispatch, callbacks, and aliases.
            </div>
          </Alert>
        )}

        {loading && (
          <div
            role="status"
            className="h-80 rounded-lg border border-zinc-800 bg-zinc-950/70 flex items-center justify-center gap-2 text-xs text-zinc-400"
          >
            <Loader2 className="h-4 w-4 animate-spin" />
            Loading dependency graph...
          </div>
        )}

        {!loading && error && (
          <Alert role="alert" variant="destructive">
            Failed to load dependency graph: {error}
          </Alert>
        )}

        {!loading && !error && nodes.length === 0 && (
          <div className="h-64 rounded-lg border border-dashed border-zinc-800 bg-zinc-950/50 flex flex-col items-center justify-center gap-2 text-xs text-zinc-500">
            <Network className="h-5 w-5 text-zinc-600" />
            <span>No graph nodes found for this analysis.</span>
          </div>
        )}

        {!loading && !error && nodes.length > 0 && (
          <div className="h-96 w-full rounded-lg border border-zinc-800 bg-zinc-950 overflow-hidden">
            <ReactFlow
              nodes={nodes}
              edges={edges}
              fitView
              nodesConnectable={false}
              proOptions={{ hideAttribution: true }}
            >
              <Background color="#27272a" gap={20} />
              <Controls />
            </ReactFlow>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
