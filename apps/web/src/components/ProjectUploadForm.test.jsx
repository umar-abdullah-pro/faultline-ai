import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import { ProjectUploadForm } from './ProjectUploadForm.jsx'

describe('ProjectUploadForm', () => {
  it('validates empty name and missing or non-zip files', async () => {
    const onUpload = vi.fn()
    render(<ProjectUploadForm onUpload={onUpload} uploading={false} />)

    fireEvent.click(screen.getByRole('button', { name: 'Upload Project' }))
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Please enter a project name.'
    )

    fireEvent.change(screen.getByLabelText('Project Name'), {
      target: { value: 'demo' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Upload Project' }))
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Please select a .zip repository archive.'
    )

    const badFile = new File(['abc'], 'notes.txt', { type: 'text/plain' })
    fireEvent.change(screen.getByLabelText('Repository ZIP Archive'), {
      target: { files: [badFile] },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Upload Project' }))
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Only .zip files are supported.'
    )
    expect(onUpload).not.toHaveBeenCalled()
  })

  it('submits valid project name and zip archive', async () => {
    const onUpload = vi.fn().mockResolvedValue(undefined)
    render(<ProjectUploadForm onUpload={onUpload} uploading={false} />)

    const zipFile = new File(['zipdata'], 'payment-demo.zip', {
      type: 'application/zip',
    })
    fireEvent.change(screen.getByLabelText('Project Name'), {
      target: { value: 'payment-demo' },
    })
    fireEvent.change(screen.getByLabelText('Repository ZIP Archive'), {
      target: { files: [zipFile] },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Upload Project' }))

    await waitFor(() => {
      expect(onUpload).toHaveBeenCalledWith('payment-demo', zipFile)
    })
  })
})
