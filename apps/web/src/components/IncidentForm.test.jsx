import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import { IncidentForm } from './IncidentForm.jsx'

describe('IncidentForm', () => {
  it('validates title and stack trace before calling onSubmitIncident', async () => {
    const onSubmit = vi.fn()
    render(
      <IncidentForm
        onSubmitIncident={onSubmit}
        hasCompletedAnalysis={true}
        submitting={false}
      />
    )

    fireEvent.click(
      screen.getByRole('button', { name: 'Submit & Investigate' })
    )
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Please enter an incident title.'
    )

    fireEvent.change(screen.getByLabelText('Incident Title'), {
      target: { value: 'Payment crash' },
    })
    fireEvent.change(screen.getByLabelText('Stack Trace / Error Log'), {
      target: { value: 'TypeError: boom\n    at pay (src/payment.js:10:2)' },
    })
    fireEvent.click(
      screen.getByRole('button', { name: 'Submit & Investigate' })
    )

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledWith(
        'Payment crash',
        'TypeError: boom\n    at pay (src/payment.js:10:2)',
        true
      )
    })
  })
})
