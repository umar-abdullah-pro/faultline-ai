import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import { HealthStatus } from './HealthStatus.jsx'

describe('HealthStatus', () => {
  it('renders loading indicator while checking backend', () => {
    render(
      <HealthStatus loading={true} health={null} error={null} onRetry={() => {}} />
    )
    expect(screen.getByRole('status')).toHaveTextContent('Checking backend...')
  })

  it('renders healthy status when connected', () => {
    render(
      <HealthStatus
        loading={false}
        health={{ status: 'healthy', service: 'faultline-api', database: 'connected' }}
        error={null}
        onRetry={() => {}}
      />
    )
    expect(screen.getByText(/faultline-api: healthy/i)).toBeInTheDocument()
    expect(screen.getByText(/DB connected/i)).toBeInTheDocument()
  })

  it('renders error alert and triggers retry callback', () => {
    const onRetry = vi.fn()
    render(
      <HealthStatus
        loading={false}
        health={null}
        error="Database connection check failed."
        onRetry={onRetry}
      />
    )
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Database connection check failed.'
    )
    fireEvent.click(screen.getByRole('button', { name: 'Retry' }))
    expect(onRetry).toHaveBeenCalledTimes(1)
  })
})
