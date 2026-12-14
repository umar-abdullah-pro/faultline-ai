import { useCallback, useEffect, useState } from 'react'
import {
  AlertCircle,
  AlertTriangle,
  FolderGit2,
  Loader2,
  Play,
  Trash2,
} from 'lucide-react'
import { Layout } from '../components/Layout.jsx'
import { HealthStatus } from '../components/HealthStatus.jsx'
import { ProjectUploadForm } from '../components/ProjectUploadForm.jsx'
import { DependencyGraph } from '../components/DependencyGraph.jsx'
import { IncidentForm } from '../components/IncidentForm.jsx'
import { InvestigationPanel } from '../components/InvestigationPanel.jsx'
import { Alert } from '../components/ui/alert.jsx'
import { Badge } from '../components/ui/badge.jsx'
import { Button } from '../components/ui/button.jsx'
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card.jsx'
import {
  createIncident,
  deleteProject,
  fetchAnalysis,
  fetchAnalysisGraph,
  fetchHealth,
  fetchIncident,
  fetchIncidentFindings,
  fetchProjectAnalyses,
  fetchProjectFileContent,
  fetchProjectIncidents,
  fetchProjects,
  investigateIncident,
  startAnalysis,
  uploadProject,
} from '../services/api.js'

const POLL_INTERVAL_MS = 2000

export function Dashboard() {
  const [health, setHealth] = useState(null)
  const [healthLoading, setHealthLoading] = useState(true)
  const [healthError, setHealthError] = useState(null)

  const [projects, setProjects] = useState([])
  const [projectsLoading, setProjectsLoading] = useState(true)
  const [projectsError, setProjectsError] = useState(null)
  const [uploading, setUploading] = useState(false)

  const [selectedProjectId, setSelectedProjectId] = useState(null)
  const [analysis, setAnalysis] = useState(null)
  const [analysisError, setAnalysisError] = useState(null)
  const [startingAnalysis, setStartingAnalysis] = useState(false)

  const [graphType, setGraphType] = useState('module_dependency')
  const [graphData, setGraphData] = useState(null)
  const [graphLoading, setGraphLoading] = useState(false)
  const [graphError, setGraphError] = useState(null)
  const [fileIdByPath, setFileIdByPath] = useState({})

  const [incidents, setIncidents] = useState([])
  const [incidentsLoading, setIncidentsLoading] = useState(false)
  const [incidentsError, setIncidentsError] = useState(null)
  const [submittingIncident, setSubmittingIncident] = useState(false)
  const [selectedIncidentId, setSelectedIncidentId] = useState(null)
  const [selectedIncident, setSelectedIncident] = useState(null)
  const [findingsData, setFindingsData] = useState(null)

  const [snippet, setSnippet] = useState(null)
  const [snippetLoading, setSnippetLoading] = useState(false)
  const [snippetError, setSnippetError] = useState(null)

  const loadHealth = useCallback(async (signal) => {
    setHealthLoading(true)
    setHealthError(null)
    try {
      const data = await fetchHealth(signal)
      setHealth(data)
    } catch (err) {
      if (err.name === 'AbortError') return
      setHealth(null)
      setHealthError(err.message || 'Unable to reach backend API')
    } finally {
      setHealthLoading(false)
    }
  }, [])

  const loadProjects = useCallback(async (signal) => {
    setProjectsLoading(true)
    setProjectsError(null)
    try {
      const data = await fetchProjects(signal)
      const items = data?.items ?? []
      setProjects(items)
      setSelectedProjectId((prev) =>
        prev && items.some((p) => p.id === prev) ? prev : items[0]?.id ?? null
      )
    } catch (err) {
      if (err.name === 'AbortError') return
      setProjectsError(err.message || 'Failed to load projects')
    } finally {
      setProjectsLoading(false)
    }
  }, [])

  const loadProjectIncidents = useCallback(async (projectId, signal) => {
    if (!projectId) {
      setIncidents([])
      setSelectedIncidentId(null)
      return
    }
    setIncidentsLoading(true)
    setIncidentsError(null)
    try {
      const res = await fetchProjectIncidents(projectId, signal)
      const items = res?.items ?? []
      setIncidents(items)
      setSelectedIncidentId((prev) =>
        prev && items.some((i) => i.id === prev) ? prev : items[0]?.id ?? null
      )
    } catch (err) {
      if (err.name !== 'AbortError') {
        setIncidentsError(err.message || 'Failed to load incidents')
      }
    } finally {
      setIncidentsLoading(false)
    }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    loadHealth(controller.signal)
    loadProjects(controller.signal)
    return () => controller.abort()
  }, [loadHealth, loadProjects])

  useEffect(() => {
    setAnalysisError(null)
    setGraphData(null)
    setFileIdByPath({})
    setSelectedIncident(null)
    setFindingsData(null)
    setSnippet(null)
    setSnippetError(null)

    if (!selectedProjectId) {
      setAnalysis(null)
      setIncidents([])
      setSelectedIncidentId(null)
      return
    }

    const controller = new AbortController()

    fetchProjectAnalyses(selectedProjectId, controller.signal)
      .then(async (res) => {
        const latest = res?.items?.[0]
        if (!latest) {
          setAnalysis(null)
          return
        }
        const detail = await fetchAnalysis(latest.id, controller.signal)
        setAnalysis(detail)
      })
      .catch((err) => {
        if (err.name !== 'AbortError') {
          setAnalysisError(err.message || 'Failed to load analysis status')
        }
      })

    loadProjectIncidents(selectedProjectId, controller.signal)

    return () => controller.abort()
  }, [selectedProjectId, loadProjectIncidents])

  useEffect(() => {
    if (!analysis || !['pending', 'running'].includes(analysis.status)) {
      return
    }

    const timer = setInterval(async () => {
      try {
        const updated = await fetchAnalysis(analysis.id)
        setAnalysis(updated)
      } catch (err) {
        setAnalysisError(err.message || 'Polling failed')
      }
    }, POLL_INTERVAL_MS)

    return () => clearInterval(timer)
  }, [analysis])

  useEffect(() => {
    if (!analysis || analysis.status !== 'completed') {
      setGraphData(null)
      return
    }

    const controller = new AbortController()
    setGraphLoading(true)
    setGraphError(null)

    fetchAnalysisGraph(analysis.id, graphType, controller.signal)
      .then((data) => {
        setGraphData(data)
        if (data?.metadata?.graph_type === 'module_dependency') {
          const map = {}
          for (const node of data.nodes ?? []) {
            if (node.label && node.id) {
              map[node.label] = node.id
            }
          }
          setFileIdByPath(map)
        }
      })
      .catch((err) => {
        if (err.name !== 'AbortError') {
          setGraphError(err.message || 'Failed to load graph')
        }
      })
      .finally(() => setGraphLoading(false))

    return () => controller.abort()
  }, [analysis?.id, analysis?.status, graphType])

  useEffect(() => {
    setSnippet(null)
    setSnippetError(null)

    if (!selectedIncidentId) {
      setSelectedIncident(null)
      setFindingsData(null)
      return
    }

    const controller = new AbortController()
    setIncidentsError(null)

    Promise.all([
      fetchIncident(selectedIncidentId, controller.signal),
      fetchIncidentFindings(selectedIncidentId, controller.signal),
    ])
      .then(([incDetail, findingsRes]) => {
        setSelectedIncident(incDetail)
        setFindingsData(findingsRes)
      })
      .catch((err) => {
        if (err.name !== 'AbortError') {
          setIncidentsError(err.message || 'Failed to load incident details')
        }
      })

    return () => controller.abort()
  }, [selectedIncidentId])

  useEffect(() => {
    const currentStatus = findingsData?.status || selectedIncident?.status
    if (!selectedIncidentId || currentStatus !== 'investigating') {
      return
    }

    const timer = setInterval(async () => {
      try {
        const res = await fetchIncidentFindings(selectedIncidentId)
        setFindingsData(res)
        if (res.status !== 'investigating') {
          setSelectedIncident((prev) =>
            prev ? { ...prev, status: res.status } : prev
          )
          setIncidents((prev) =>
            prev.map((item) =>
              item.id === selectedIncidentId
                ? { ...item, status: res.status }
                : item
            )
          )
        }
      } catch (err) {
        setIncidentsError(err.message || 'Investigation polling failed')
      }
    }, POLL_INTERVAL_MS)

    return () => clearInterval(timer)
  }, [selectedIncidentId, findingsData?.status, selectedIncident?.status])

  async function handleUpload(name, file) {
    setUploading(true)
    try {
      const created = await uploadProject(name, file)
      await loadProjects()
      setSelectedProjectId(created.id)
    } finally {
      setUploading(false)
    }
  }

  async function handleDeleteProject(projectId) {
    try {
      await deleteProject(projectId)
      await loadProjects()
    } catch (err) {
      setProjectsError(err.message || 'Failed to delete project')
    }
  }

  async function handleAnalyze() {
    if (!selectedProjectId) return
    setStartingAnalysis(true)
    setAnalysisError(null)
    try {
      const started = await startAnalysis(selectedProjectId)
      const detail = await fetchAnalysis(started.analysis_id)
      setAnalysis(detail)
    } catch (err) {
      setAnalysisError(err.message || 'Failed to start analysis')
    } finally {
      setStartingAnalysis(false)
    }
  }

  async function handleSubmitIncident(title, stackTrace, autoInvestigate) {
    if (!selectedProjectId) return
    setSubmittingIncident(true)
    setIncidentsError(null)
    try {
      const created = await createIncident(selectedProjectId, title, stackTrace)
      if (autoInvestigate && analysis?.status === 'completed') {
        await investigateIncident(created.id, analysis.id)
      }
      await loadProjectIncidents(selectedProjectId)
      setSelectedIncidentId(created.id)
    } finally {
      setSubmittingIncident(false)
    }
  }

  async function handleStartInvestigation(incidentId) {
    if (!analysis || analysis.status !== 'completed') return
    setIncidentsError(null)
    try {
      await investigateIncident(incidentId, analysis.id)
      setFindingsData((prev) =>
        prev
          ? { ...prev, status: 'investigating', findings: [] }
          : { incident_id: incidentId, status: 'investigating', findings: [] }
      )
      setSelectedIncident((prev) =>
        prev ? { ...prev, status: 'investigating' } : prev
      )
      setIncidents((prev) =>
        prev.map((item) =>
          item.id === incidentId ? { ...item, status: 'investigating' } : item
        )
      )
    } catch (err) {
      setIncidentsError(err.message || 'Failed to start investigation')
    }
  }

  async function handleInspectReference(ref, primaryFileId) {
    if (!selectedProjectId) return
    const targetFileId = fileIdByPath[ref.file_path] || primaryFileId
    if (!targetFileId) {
      setSnippet(null)
      setSnippetError(
        `Could not resolve file identifier for ${ref.file_path}.`
      )
      return
    }

    setSnippetLoading(true)
    setSnippetError(null)
    try {
      const start = Math.max(1, (ref.start_line || 1) - 5)
      const end = (ref.end_line || start) + 5
      const content = await fetchProjectFileContent(
        selectedProjectId,
        targetFileId,
        start,
        end
      )
      setSnippet(content)
    } catch (err) {
      setSnippet(null)
      setSnippetError(err.message || 'Failed to load source snippet')
    } finally {
      setSnippetLoading(false)
    }
  }

  const selectedProject =
    projects.find((p) => p.id === selectedProjectId) || null
  const stats = analysis?.statistics
  const unresolvedCount = analysis?.diagnostics?.unresolved_imports?.length ?? 0
  const failedFilesCount = analysis?.diagnostics?.failed_files?.length ?? 0
  const hasCompletedAnalysis = analysis?.status === 'completed'
  const isAnalyzing =
    startingAnalysis ||
    analysis?.status === 'pending' ||
    analysis?.status === 'running'

  return (
    <Layout
      headerRight={
        <HealthStatus
          loading={healthLoading}
          health={health}
          error={healthError}
          onRetry={() => loadHealth()}
        />
      }
    >
      <div className="grid gap-6 lg:grid-cols-12 items-start">
        <aside className="lg:col-span-4 space-y-6 lg:sticky lg:top-20">
          <ProjectUploadForm onUpload={handleUpload} uploading={uploading} />

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-3">
              <div className="flex items-center gap-2">
                <FolderGit2 className="h-4 w-4 text-zinc-400" />
                <CardTitle>Repositories</CardTitle>
              </div>
              <Badge variant="secondary" className="tabular-nums">
                {projects.length}
              </Badge>
            </CardHeader>

            <CardContent className="space-y-3">
              {projectsLoading && (
                <div className="flex items-center gap-2 text-xs text-zinc-400">
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  Loading projects...
                </div>
              )}

              {projectsError && (
                <Alert role="alert" variant="destructive">
                  <AlertCircle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                  <span>{projectsError}</span>
                </Alert>
              )}

              {!projectsLoading && projects.length === 0 && (
                <p className="rounded-lg border border-dashed border-zinc-800 p-4 text-center text-xs text-zinc-500">
                  No projects uploaded yet. Upload a JS/TS ZIP archive above.
                </p>
              )}

              <ul className="space-y-2">
                {projects.map((proj) => {
                  const isSelected = proj.id === selectedProjectId
                  return (
                    <li
                      key={proj.id}
                      className={`group rounded-lg border p-3 transition ${
                        isSelected
                          ? 'border-zinc-500 bg-zinc-800/80'
                          : 'border-zinc-800 bg-zinc-950/60 hover:border-zinc-700'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <button
                          type="button"
                          onClick={() => setSelectedProjectId(proj.id)}
                          className="text-left flex-1 min-w-0 cursor-pointer"
                        >
                          <div className="truncate text-sm font-medium text-zinc-100">
                            {proj.name}
                          </div>
                          <div className="mt-1">
                            <Badge variant="outline" className="text-[10px]">
                              {proj.language}
                            </Badge>
                          </div>
                        </button>
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          onClick={() => handleDeleteProject(proj.id)}
                          className="text-zinc-500 hover:bg-red-500/15 hover:text-red-300"
                          aria-label={`Delete ${proj.name}`}
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </Button>
                      </div>
                    </li>
                  )
                })}
              </ul>
            </CardContent>
          </Card>
        </aside>

        <div className="lg:col-span-8 space-y-6">
          {!selectedProject ? (
            <Card className="border-dashed bg-zinc-900/30">
              <CardContent className="py-14 text-center space-y-2">
                <FolderGit2 className="mx-auto h-7 w-7 text-zinc-600" />
                <h2 className="text-sm font-medium text-zinc-200">
                  Select or upload a repository
                </h2>
                <p className="text-xs text-zinc-500 max-w-md mx-auto">
                  Analyze JS/TS source files with Tree-sitter, inspect the
                  module dependency graph, and investigate stack traces.
                </p>
              </CardContent>
            </Card>
          ) : (
            <>
              <Card>
                <CardContent className="p-5 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2.5">
                        <h2 className="text-base font-semibold tracking-tight text-zinc-50">
                          {selectedProject.name}
                        </h2>
                        <Badge variant="outline">
                          {selectedProject.language}
                        </Badge>
                        {analysis && (
                          <Badge
                            variant={
                              analysis.status === 'completed'
                                ? 'success'
                                : analysis.status === 'failed'
                                  ? 'destructive'
                                  : 'warning'
                            }
                          >
                            {analysis.status}
                          </Badge>
                        )}
                      </div>
                      <p className="text-xs text-zinc-400">
                        Static parsing & dependency extraction overview
                      </p>
                    </div>

                    <Button
                      type="button"
                      onClick={handleAnalyze}
                      disabled={isAnalyzing}
                      size="sm"
                    >
                      {isAnalyzing ? (
                        <>
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                          Analyzing...
                        </>
                      ) : (
                        <>
                          <Play className="h-3.5 w-3.5" />
                          {analysis ? 'Re-run Analysis' : 'Analyze Repository'}
                        </>
                      )}
                    </Button>
                  </div>

                  {analysisError && (
                    <Alert role="alert" variant="destructive">
                      <AlertCircle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                      <span>{analysisError}</span>
                    </Alert>
                  )}

                  {analysis?.status === 'failed' && analysis.error_message && (
                    <Alert role="alert" variant="destructive">
                      <AlertCircle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                      <span>Analysis failed: {analysis.error_message}</span>
                    </Alert>
                  )}

                  {stats && (
                    <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
                      <div className="rounded-lg border border-zinc-800 bg-zinc-950/70 p-3">
                        <div className="text-[11px] text-zinc-400">Files</div>
                        <div className="mt-1 text-lg font-semibold tabular-nums text-zinc-50">
                          {stats.files_discovered}
                        </div>
                      </div>
                      <div className="rounded-lg border border-zinc-800 bg-zinc-950/70 p-3">
                        <div className="text-[11px] text-zinc-400">Parsed</div>
                        <div className="mt-1 text-lg font-semibold tabular-nums text-zinc-50">
                          {stats.files_parsed}
                        </div>
                      </div>
                      <div className="rounded-lg border border-zinc-800 bg-zinc-950/70 p-3">
                        <div className="text-[11px] text-zinc-400">Symbols</div>
                        <div className="mt-1 text-lg font-semibold tabular-nums text-zinc-50">
                          {stats.symbols_extracted}
                        </div>
                      </div>
                      <div className="rounded-lg border border-zinc-800 bg-zinc-950/70 p-3">
                        <div className="text-[11px] text-zinc-400">Imports</div>
                        <div className="mt-1 text-lg font-semibold tabular-nums text-zinc-50">
                          {stats.dependencies_found}
                        </div>
                      </div>
                      <div className="rounded-lg border border-zinc-800 bg-zinc-950/70 p-3">
                        <div className="text-[11px] text-zinc-400">
                          Unresolved
                        </div>
                        <div className="mt-1 text-lg font-semibold tabular-nums text-amber-300">
                          {unresolvedCount}
                        </div>
                      </div>
                    </div>
                  )}

                  {(failedFilesCount > 0 || unresolvedCount > 0) && (
                    <details className="rounded-lg border border-amber-500/25 bg-amber-500/5 px-3.5 py-2.5 text-xs text-amber-200">
                      <summary className="flex items-center gap-2 cursor-pointer font-medium">
                        <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                        <span>
                          Analysis diagnostics ({failedFilesCount} syntax
                          warning(s), {unresolvedCount} unresolved import(s))
                        </span>
                      </summary>
                      <div className="mt-2.5 space-y-2 text-[11px] text-zinc-300 pl-5">
                        {failedFilesCount > 0 && (
                          <div>
                            <div className="font-semibold text-amber-300">
                              Files with syntax warnings:
                            </div>
                            <ul className="list-disc pl-4 mt-1 space-y-0.5">
                              {analysis.diagnostics.failed_files.map(
                                (item, idx) => (
                                  <li key={idx}>
                                    <span className="font-mono">
                                      {item.file_path}
                                    </span>
                                    : {item.reason}
                                  </li>
                                )
                              )}
                            </ul>
                          </div>
                        )}
                        {unresolvedCount > 0 && (
                          <div>
                            <div className="font-semibold text-amber-300">
                              Unresolved imports (first 20):
                            </div>
                            <ul className="list-disc pl-4 mt-1 space-y-0.5">
                              {analysis.diagnostics.unresolved_imports
                                .slice(0, 20)
                                .map((imp, idx) => (
                                  <li key={idx}>
                                    <span className="font-mono">
                                      {imp.source_file}:{imp.line}
                                    </span>{' '}
                                    →{' '}
                                    <span className="font-mono">
                                      {imp.specifier}
                                    </span>
                                  </li>
                                ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    </details>
                  )}
                </CardContent>
              </Card>

              {hasCompletedAnalysis && (
                <DependencyGraph
                  graphData={graphData}
                  graphType={graphType}
                  onGraphTypeChange={setGraphType}
                  loading={graphLoading}
                  error={graphError}
                />
              )}

              <IncidentForm
                onSubmitIncident={handleSubmitIncident}
                hasCompletedAnalysis={hasCompletedAnalysis}
                submitting={submittingIncident}
              />

              <InvestigationPanel
                incidents={incidents}
                selectedIncident={selectedIncident}
                onSelectIncident={setSelectedIncidentId}
                findingsData={findingsData}
                loading={incidentsLoading}
                error={incidentsError}
                canInvestigate={hasCompletedAnalysis}
                onStartInvestigation={handleStartInvestigation}
                onInspectReference={handleInspectReference}
                snippet={snippet}
                snippetLoading={snippetLoading}
                snippetError={snippetError}
                onCloseSnippet={() => {
                  setSnippet(null)
                  setSnippetError(null)
                }}
              />
            </>
          )}
        </div>
      </div>
    </Layout>
  )
}
