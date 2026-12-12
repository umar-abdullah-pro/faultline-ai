import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import { InvestigationPanel } from './InvestigationPanel.jsx'

describe('InvestigationPanel', () => {
  it('renders ranked findings, source references, and source snippet inspector', () => {
    const onInspectReference = vi.fn()
    const incident = {
      id: 'inc-1',
      project_id: 'proj-1',
      title: 'Null payment crash',
      stack_trace: 'TypeError: Cannot read properties of undefined',
      status: 'completed',
    }
    const findingsData = {
      incident_id: 'inc-1',
      status: 'completed',
      findings: [
        {
          id: 'find-1',
          file_id: 'file-1',
          rank: 1,
          category: 'possible_null_reference',
          explanation: 'Payment object is dereferenced without validation.',
          confidence: 0.82,
          suggested_fix: 'Check if (!payment) before reading payment.amount.',
          evidence: {
            references: [
              {
                file_path: 'src/payment.js',
                start_line: 10,
                end_line: 14,
                reason: 'Failing function',
              },
            ],
            supporting_facts: ['Stack frame matched src/payment.js:12'],
            limitations: ['Runtime argument was not observed'],
          },
        },
      ],
    }

    render(
      <InvestigationPanel
        incidents={[incident]}
        selectedIncident={incident}
        onSelectIncident={() => {}}
        findingsData={findingsData}
        loading={false}
        error={null}
        canInvestigate={true}
        onStartInvestigation={() => {}}
        onInspectReference={onInspectReference}
        snippet={{
          file_id: 'file-1',
          file_path: 'src/payment.js',
          start_line: 10,
          end_line: 12,
          content: 'export function pay(p) {\n  return p.amount;\n}',
        }}
        snippetLoading={false}
        snippetError={null}
        onCloseSnippet={() => {}}
      />
    )

    expect(screen.getByText('#1')).toBeInTheDocument()
    expect(screen.getByText('possible_null_reference')).toBeInTheDocument()
    expect(screen.getByText('Indicator: 82%')).toBeInTheDocument()
    expect(
      screen.getByText('Payment object is dereferenced without validation.')
    ).toBeInTheDocument()
    expect(
      screen.getByText('Stack frame matched src/payment.js:12')
    ).toBeInTheDocument()
    expect(
      screen.getByText('Runtime argument was not observed')
    ).toBeInTheDocument()
    expect(
      screen.getByLabelText('Source Code Evidence Inspector')
    ).toHaveTextContent('return p.amount;')

    fireEvent.click(
      screen.getByRole('button', { name: /src\/payment\.js:10–14/i })
    )
    expect(onInspectReference).toHaveBeenCalledWith(
      findingsData.findings[0].evidence.references[0],
      'file-1'
    )
  })

  it('renders investigating and failed states cleanly', () => {
    const incident = {
      id: 'inc-2',
      project_id: 'proj-1',
      title: 'Timeout crash',
      stack_trace: 'Error: timeout',
      status: 'investigating',
    }

    const { rerender } = render(
      <InvestigationPanel
        incidents={[incident]}
        selectedIncident={incident}
        onSelectIncident={() => {}}
        findingsData={{ incident_id: 'inc-2', status: 'investigating', findings: [] }}
        loading={false}
        error={null}
        canInvestigate={true}
        onStartInvestigation={() => {}}
        onInspectReference={() => {}}
        snippet={null}
        snippetLoading={false}
        snippetError={null}
        onCloseSnippet={() => {}}
      />
    )
    expect(screen.getByRole('status')).toHaveTextContent(
      /Gathering code evidence/i
    )

    rerender(
      <InvestigationPanel
        incidents={[{ ...incident, status: 'failed' }]}
        selectedIncident={{ ...incident, status: 'failed' }}
        onSelectIncident={() => {}}
        findingsData={{ incident_id: 'inc-2', status: 'failed', findings: [] }}
        loading={false}
        error={null}
        canInvestigate={true}
        onStartInvestigation={() => {}}
        onInspectReference={() => {}}
        snippet={null}
        snippetLoading={false}
        snippetError={null}
        onCloseSnippet={() => {}}
      />
    )
    expect(screen.getByRole('alert')).toHaveTextContent(/Investigation failed/i)
  })
})
