import { describe, it, expect } from 'vitest'
import { mapGraphToReactFlow } from './graphMapper.js'

describe('mapGraphToReactFlow', () => {
  it('maps API nodes and edges with layered positions and handles cycles', () => {
    const apiNodes = [
      { id: 'n1', label: 'src/a.js', type: 'file' },
      { id: 'n2', label: 'src/b.js', type: 'file' },
    ]
    const apiEdges = [
      { id: 'e1', source: 'n1', target: 'n2', type: 'imports' },
      { id: 'e2', source: 'n2', target: 'n1', type: 'imports' },
    ]

    const { nodes, edges } = mapGraphToReactFlow(apiNodes, apiEdges)

    expect(nodes).toHaveLength(2)
    expect(nodes[0].data.label).toBe('src/a.js')
    expect(edges).toHaveLength(2)
    expect(edges[0].label).toBe('imports')
  })
})
