import { MarkerType } from '@xyflow/react'

const NODE_WIDTH = 240
const X_GAP = 290
const Y_GAP = 100

/**
 * Assign deterministic layered (x, y) positions based on dependency depth.
 * Handles cycles safely without infinite loops.
 * @param {Array<{ id: string, label: string, type: string }>} apiNodes
 * @param {Array<{ id: string, source: string, target: string, type: string }>} apiEdges
 * @returns {{ nodes: Array<object>, edges: Array<object> }}
 */
export function mapGraphToReactFlow(apiNodes = [], apiEdges = []) {
  const outgoing = new Map()
  const inDegree = new Map()

  for (const node of apiNodes) {
    outgoing.set(node.id, [])
    inDegree.set(node.id, 0)
  }

  for (const edge of apiEdges) {
    if (outgoing.has(edge.source) && inDegree.has(edge.target)) {
      outgoing.get(edge.source).push(edge.target)
      inDegree.set(edge.target, (inDegree.get(edge.target) || 0) + 1)
    }
  }

  const levelById = new Map()
  const queue = []

  for (const node of apiNodes) {
    if ((inDegree.get(node.id) || 0) === 0) {
      levelById.set(node.id, 0)
      queue.push(node.id)
    }
  }

  // BFS depth propagation capped at apiNodes.length to remain cycle-safe
  const maxDepth = Math.max(apiNodes.length, 1)
  while (queue.length > 0) {
    const current = queue.shift()
    const currentDepth = levelById.get(current) || 0
    for (const nextId of outgoing.get(current) || []) {
      const nextDepth = Math.min(currentDepth + 1, maxDepth)
      if (!levelById.has(nextId)) {
        levelById.set(nextId, nextDepth)
        queue.push(nextId)
      }
    }
  }

  for (const node of apiNodes) {
    if (!levelById.has(node.id)) {
      levelById.set(node.id, 0)
    }
  }

  const columns = new Map()
  for (const node of apiNodes) {
    const col = levelById.get(node.id) || 0
    if (!columns.has(col)) columns.set(col, [])
    columns.get(col).push(node)
  }

  const rfNodes = []
  for (const [col, group] of Array.from(columns.entries()).sort((a, b) => a[0] - b[0])) {
    group.forEach((node, rowIdx) => {
      rfNodes.push({
        id: node.id,
        position: { x: col * X_GAP, y: rowIdx * Y_GAP },
        data: { label: node.label, nodeType: node.type },
        style: {
          width: NODE_WIDTH,
          background: '#18181b',
          color: '#fafafa',
          border: '1px solid #3f3f46',
          borderRadius: '8px',
          padding: '10px 12px',
          fontSize: '12px',
          fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace',
          fontWeight: 500,
          boxShadow: '0 2px 8px rgba(0, 0, 0, 0.35)',
        },
      })
    })
  }

  const rfEdges = apiEdges.map((edge) => ({
    id: edge.id,
    source: edge.source,
    target: edge.target,
    label: edge.type,
    type: 'smoothstep',
    animated: edge.type === 'calls',
    markerEnd: {
      type: MarkerType.ArrowClosed,
      color: edge.type === 'calls' ? '#f59e0b' : '#38bdf8',
    },
    style: {
      stroke: edge.type === 'calls' ? '#f59e0b' : '#38bdf8',
      strokeDasharray: edge.type === 'calls' ? '5 4' : undefined,
      strokeWidth: 1.75,
    },
    labelStyle: {
      fill: '#a1a1aa',
      fontSize: 10,
      fontWeight: 500,
    },
    labelBgStyle: {
      fill: '#09090b',
      fillOpacity: 0.85,
    },
  }))

  return { nodes: rfNodes, edges: rfEdges }
}
