import { useState } from 'react'

/**
 * Form for uploading a JavaScript/TypeScript repository ZIP archive.
 * @param {{
 *   onUpload: (name: string, file: File) => Promise<void>,
 *   uploading: boolean
 * }} props
 */
export function ProjectUploadForm({ onUpload, uploading }) {
  const [name, setName] = useState('')
  const [file, setFile] = useState(null)
  const [validationError, setValidationError] = useState(null)

  async function handleSubmit(event) {
    event.preventDefault()
    setValidationError(null)

    const trimmed = name.trim()
    if (!trimmed) {
      setValidationError('Please enter a project name.')
      return
    }
    if (!file) {
      setValidationError('Please select a .zip repository archive.')
      return
    }
    if (!file.name.toLowerCase().endsWith('.zip')) {
      setValidationError('Only .zip files are supported.')
      return
    }

    try {
      await onUpload(trimmed, file)
      setName('')
      setFile(null)
      event.target.reset()
    } catch (err) {
      setValidationError(err.message || 'Upload failed.')
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-xl border border-slate-800 bg-slate-900/50 p-5 space-y-4"
    >
      <h2 className="text-base font-semibold text-white">Upload Repository</h2>

      <div className="space-y-1.5">
        <label
          htmlFor="project-name"
          className="block text-xs font-medium text-slate-300"
        >
          Project Name
        </label>
        <input
          id="project-name"
          type="text"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="payment-demo"
          disabled={uploading}
          className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder-slate-500 focus:border-indigo-500 focus:outline-none"
        />
      </div>

      <div className="space-y-1.5">
        <label
          htmlFor="project-zip"
          className="block text-xs font-medium text-slate-300"
        >
          Repository ZIP Archive
        </label>
        <input
          id="project-zip"
          type="file"
          accept=".zip,application/zip"
          onChange={(e) => setFile(e.target.files?.[0] || null)}
          disabled={uploading}
          className="w-full text-xs text-slate-300 file:mr-3 file:rounded-md file:border file:border-slate-700 file:bg-slate-800 file:px-3 file:py-1.5 file:text-xs file:text-slate-200 hover:file:bg-slate-700"
        />
      </div>

      {validationError && (
        <p
          role="alert"
          className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300"
        >
          {validationError}
        </p>
      )}

      <button
        type="submit"
        disabled={uploading}
        className="w-full rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-50 transition cursor-pointer"
      >
        {uploading ? 'Uploading & Extracting...' : 'Upload Project'}
      </button>
    </form>
  )
}
