import { useState } from 'react'
import { AlertCircle, FileArchive, Loader2, Upload } from 'lucide-react'
import { Alert } from './ui/alert.jsx'
import { Button } from './ui/button.jsx'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card.jsx'
import { Input } from './ui/input.jsx'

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
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <Upload className="h-4 w-4 text-zinc-400" />
          <CardTitle>Upload Repository</CardTitle>
        </div>
        <CardDescription>
          Archive is validated and extracted safely without executing code.
        </CardDescription>
      </CardHeader>

      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <label
              htmlFor="project-name"
              className="block text-xs font-medium text-zinc-300"
            >
              Project Name
            </label>
            <Input
              id="project-name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="payment-demo"
              disabled={uploading}
            />
          </div>

          <div className="space-y-1.5">
            <label
              htmlFor="project-zip"
              className="block text-xs font-medium text-zinc-300"
            >
              Repository ZIP Archive
            </label>
            <label
              htmlFor="project-zip"
              className="flex items-center gap-3 rounded-lg border border-dashed border-zinc-700 bg-zinc-950/70 px-3 py-2.5 text-xs text-zinc-400 hover:border-zinc-500 transition cursor-pointer"
            >
              <FileArchive className="h-4 w-4 shrink-0 text-zinc-400" />
              <span className="truncate flex-1">
                {file ? file.name : 'Choose a .zip archive...'}
              </span>
              <input
                id="project-zip"
                type="file"
                accept=".zip,application/zip"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
                disabled={uploading}
                className="sr-only"
              />
            </label>
          </div>

          {validationError && (
            <Alert role="alert" variant="destructive">
              <AlertCircle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
              <span>{validationError}</span>
            </Alert>
          )}

          <Button type="submit" disabled={uploading} className="w-full">
            {uploading ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                Uploading & Extracting...
              </>
            ) : (
              <>
                <Upload className="h-3.5 w-3.5" />
                Upload Project
              </>
            )}
          </Button>
        </form>
      </CardContent>
    </Card>
  )
}
