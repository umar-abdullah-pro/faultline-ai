import { render, screen, waitFor } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { Dashboard } from './Dashboard.jsx'
import * as api from '../services/api.js'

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

vi.mock('../services/api.js', () => ({
  fetchHealth: vi.fn(),
  fetchProjects: vi.fn(),
  uploadProject: vi.fn(),
  deleteProject: vi.fn(),
  startAnalysis: vi.fn(),
  fetchProjectAnalyses: vi.fn(),
  fetchAnalysis: vi.fn(),
  fetchAnalysisGraph: vi.fn(),
  fetchProjectFileContent: vi.fn(),
  createIncident: vi.fn(),
  fetchProjectIncidents: vi.fn(),
  fetchIncident: vi.fn(),
  investigateIncident: vi.fn(),
  fetchIncidentFindings: vi.fn(),
}))

describe('Dashboard', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('loads health, project, completed analysis, graph, and findings', async () => {
    api.fetchHealth.mockResolvedValue({
      status: 'healthy',
      service: 'faultline-api',
      database: 'connected',
    })
    api.fetchProjects.mockResolvedValue({
      items: [{ id: 'p1', name: 'payment-demo', language: 'javascript' }],
    })
    api.fetchProjectAnalyses.mockResolvedValue({
      items: [{ id: 'a1', project_id: 'p1', status: 'completed' }],
    })
    api.fetchAnalysis.mockResolvedValue({
      id: 'a1',
      project_id: 'p1',
      status: 'completed',
      statistics: {
        files_discovered: 3,
        files_parsed: 3,
        symbols_extracted: 3,
        dependencies_found: 2,
      },
      diagnostics: { failed_files: [], unresolved_imports: [] },
    })
    api.fetchAnalysisGraph.mockResolvedValue({
      nodes: [{ id: 'f1', label: 'src/payment.js', type: 'file' }],
      edges: [],
      metadata: { graph_type: 'module_dependency', is_approximate: false },
    })
    api.fetchProjectIncidents.mockResolvedValue({
      items: [
        {
          id: 'i1',
          project_id: 'p1',
          analysis_id: 'a1',
          title: 'Checkout crash',
          status: 'completed',
        },
      ],
    })
    api.fetchIncident.mockResolvedValue({
      id: 'i1',
      project_id: 'p1',
      analysis_id: 'a1',
      title: 'Checkout crash',
      stack_trace: 'TypeError: boom',
      status: 'completed',
    })
    api.fetchIncidentFindings.mockResolvedValue({
      incident_id: 'i1',
      status: 'completed',
      findings: [
        {
          id: 'find1',
          file_id: 'f1',
          rank: 1,
          category: 'possible_null_reference',
          explanation: 'Missing guard on order.payment.',
          confidence: 0.9,
          suggested_fix: 'Check order?.payment.',
          evidence: {
            references: [
              { file_path: 'src/payment.js', start_line: 3, end_line: 7 },
            ],
            supporting_facts: ['Stack frame matched src/payment.js:5'],
            limitations: ['Runtime state unobserved'],
          },
        },
      ],
    })

    render(<Dashboard />)

    await waitFor(() => {
      expect(screen.getByText(/faultline-api: healthy/i)).toBeInTheDocument()
      expect(screen.getByText('possible_null_reference')).toBeInTheDocument()
      expect(screen.getByTestId('react-flow-mock')).toHaveTextContent('nodes:1')
    })
  })

  it('displays API error state when backend health fails', async () => {
    api.fetchHealth.mockRejectedValue(new Error('Connection refused'))
    api.fetchProjects.mockResolvedValue({ items: [] })

    render(<Dashboard />)

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent('Connection refused')
    })
  })
})
