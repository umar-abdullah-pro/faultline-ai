import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import { DependencyGraph } from './DependencyGraph.jsx'

vi.mock('@xyflow/react', () => ({
  MarkerType: { ArrowClosed: 'arrowclosed' },
  ReactFlow: ({ nodes, edges }) => (
    <div data-testid="react-flow-mock">
      nodes:{nodes.length} edges:{edges.length}
    </div>
  ),
  Background: () => null,
  Controls: () => null,
}))

describe('DependencyGraph', () => {
  it('renders loading and error states', () => {
    const { rerender } = render(
      <DependencyGraph
        graphData={null}
        graphType="module_dependency"
        onGraphTypeChange={() => {}}
        loading={true}
        error={null}
      />
    )
    expect(screen.getByRole('status')).toHaveTextContent(
      'Loading dependency graph...'
    )

    rerender(
      <DependencyGraph
        graphData={null}
        graphType="module_dependency"
        onGraphTypeChange={() => {}}
        loading={false}
        error="Network error"
      />
    )
    expect(screen.getByRole('alert')).toHaveTextContent('Network error')
  })

  it('renders module graph and approximate warning for function call graph', () => {
    const onGraphTypeChange = vi.fn()
    const { rerender } = render(
      <DependencyGraph
        graphData={{
          nodes: [{ id: 'f1', label: 'src/server.js', type: 'file' }],
          edges: [],
          metadata: { graph_type: 'module_dependency', is_approximate: false },
        }}
        graphType="module_dependency"
        onGraphTypeChange={onGraphTypeChange}
        loading={false}
        error={null}
      />
    )

    expect(screen.getByTestId('react-flow-mock')).toHaveTextContent(
      'nodes:1 edges:0'
    )
    expect(screen.queryByRole('note')).not.toBeInTheDocument()

    fireEvent.mouseDown(
      screen.getByRole('tab', { name: 'Call Graph (Approximate)' })
    )
    expect(onGraphTypeChange).toHaveBeenCalledWith('function_call')

    rerender(
      <DependencyGraph
        graphData={{
          nodes: [{ id: 's1', label: 'src/server.js:start', type: 'function' }],
          edges: [],
          metadata: { graph_type: 'function_call', is_approximate: true },
        }}
        graphType="function_call"
        onGraphTypeChange={onGraphTypeChange}
        loading={false}
        error={null}
      />
    )
    expect(screen.getByRole('note')).toHaveTextContent(/Approximate graph/i)
  })
})
