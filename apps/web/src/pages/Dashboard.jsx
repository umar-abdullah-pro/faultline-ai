import { useCallback, useEffect, useState } from 'react'
import { Layout } from '../components/Layout.jsx'
import { HealthStatus } from '../components/HealthStatus.jsx'
import { ProjectUploadForm } from '../components/ProjectUploadForm.jsx'
import { DependencyGraph } from '../components/DependencyGraph.jsx'
import { IncidentForm } from '../components/IncidentForm.jsx'
import { InvestigationPanel } from '../components/InvestigationPanel.jsx'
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

  // Load latest analysis and incidents when selected project changes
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

  // Poll analysis status every 2s while pending or running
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

  // Fetch graph whenever a completed analysis or graphType changes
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

  // Load selected incident details and findings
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

  // Poll findings every 2s while investigation is running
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
      <div className="grid gap-6 lg:grid-cols-12">
        <aside className="lg:col-span-4 space-y-6">
          <ProjectUploadForm onUpload={handleUpload} uploading={uploading} />

          <section className="rounded-xl border border-slate-800 bg-slate-900/50 p-5 space-y-3">
            <h2 className="text-base font-semibold text-white">Projects</h2>

            {projectsLoading && (
              <p className="text-xs text-slate-400">Loading projects...</p>
            )}

            {projectsError && (
              <p role="alert" className="text-xs text-rose-300">
                {projectsError}
              </p>
            )}

            {!projectsLoading && projects.length === 0 && (
              <p className="text-xs text-slate-400">
                No projects uploaded yet. Upload a JS/TS ZIP archive above.
              </p>
            )}

            <ul className="space-y-2">
              {projects.map((proj) => {
                const isSelected = proj.id === selectedProjectId
                return (
                  <li
                    key={proj.id}
                    className={`rounded-lg border p-3 transition ${
                      isSelected
                        ? 'border-indigo-500/60 bg-indigo-500/10'
                        : 'border-slate-800 bg-slate-950/40 hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <button
                        type="button"
                        onClick={() => setSelectedProjectId(proj.id)}
                        className="text-left flex-1 cursor-pointer"
                      >
                        <div className="text-sm font-medium text-white">
                          {proj.name}
                        </div>
                        <div className="text-xs text-slate-400">
                          {proj.language}
                        </div>
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteProject(proj.id)}
                        className="rounded px-2 py-1 text-xs text-slate-400 hover:bg-rose-500/20 hover:text-rose-300 cursor-pointer"
                        aria-label={`Delete ${proj.name}`}
                      >
                        Delete
                      </button>
                    </div>
                  </li>
                )
              })}
            </ul>
          </section>
        </aside>

        <div className="lg:col-span-8 space-y-6">
          {!selectedProject ? (
            <section className="rounded-xl border border-dashed border-slate-800 bg-slate-900/30 p-8 text-center">
              <h2 className="text-base font-medium text-slate-200">
                Select or upload a repository
              </h2>
              <p className="mt-1 text-xs text-slate-400">
                Analyze JS/TS source files with Tree-sitter, inspect the
                dependency graph, and investigate stack traces.
              </p>
            </section>
          ) : (
            <>
              <section className="rounded-xl border border-slate-800 bg-slate-900/50 p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h2 className="text-lg font-semibold text-white">
                      {selectedProject.name}
                    </h2>
                    <p className="text-xs text-slate-400">
                      Language: {selectedProject.language}
                      {analysis ? ` · Analysis: ${analysis.status}` : ''}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={handleAnalyze}
                    disabled={
                      startingAnalysis ||
                      analysis?.status === 'pending' ||
                      analysis?.status === 'running'
                    }
                    className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-medium text-white hover:bg-indigo-500 disabled:opacity-50 transition cursor-pointer"
                  >
                    {startingAnalysis ||
                    analysis?.status === 'pending' ||
                    analysis?.status === 'running'
                      ? 'Analyzing...'
                      : analysis
                        ? 'Re-run Analysis'
                        : 'Analyze Repository'}
                  </button>
                </div>

                {analysisError && (
                  <p
                    role="alert"
                    className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300"
                  >
                    {analysisError}
                  </p>
                )}

                {analysis?.status === 'failed' && analysis.error_message && (
                  <p
                    role="alert"
                    className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-300"
                  >
                    Analysis failed: {analysis.error_message}
                  </p>
                )}

                {stats && (
                  <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
                    <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                      <div className="text-[11px] text-slate-400">Files</div>
                      <div className="text-lg font-semibold text-white">
                        {stats.files_discovered}
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                      <div className="text-[11px] text-slate-400">Parsed</div>
                      <div className="text-lg font-semibold text-white">
                        {stats.files_parsed}
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                      <div className="text-[11px] text-slate-400">Symbols</div>
                      <div className="text-lg font-semibold text-white">
                        {stats.symbols_extracted}
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                      <div className="text-[11px] text-slate-400">Imports</div>
                      <div className="text-lg font-semibold text-white">
                        {stats.dependencies_found}
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                      <div className="text-[11px] text-slate-400">
                        Unresolved
                      </div>
                      <div className="text-lg font-semibold text-amber-300">
                        {unresolvedCount}
                      </div>
                    </div>
                  </div>
                )}

                {(failedFilesCount > 0 || unresolvedCount > 0) && (
                  <details className="rounded-lg border border-amber-500/30 bg-amber-500/5 px-3 py-2 text-xs text-amber-200">
                    <summary className="cursor-pointer font-medium">
                      Analysis diagnostics ({failedFilesCount} syntax warning(s),{' '}
                      {unresolvedCount} unresolved import(s))
                    </summary>
                    <div className="mt-2 space-y-2 text-[11px] text-slate-300">
                      {failedFilesCount > 0 && (
                        <div>
                          <div className="font-semibold text-amber-300">
                            Files with syntax warnings:
                          </div>
                          <ul className="list-disc pl-4">
                            {analysis.diagnostics.failed_files.map((item, idx) => (
                              <li key={idx}>
                                <span className="font-mono">{item.file_path}</span>:{' '}
                                {item.reason}
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                      {unresolvedCount > 0 && (
                        <div>
                          <div className="font-semibold text-amber-300">
                            Unresolved imports (first 20):
                          </div>
                          <ul className="list-disc pl-4">
                            {analysis.diagnostics.unresolved_imports
                              .slice(0, 20)
                              .map((imp, idx) => (
                                <li key={idx}>
                                  <span className="font-mono">
                                    {imp.source_file}:{imp.line}
                                  </span>{' '}
                                  → <span className="font-mono">{imp.specifier}</span>
                                </li>
                              ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  </details>
                )}
              </section>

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
