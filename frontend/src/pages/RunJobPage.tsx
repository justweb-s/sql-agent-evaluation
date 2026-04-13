import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { fetchRunJob } from '../api'
import { EmptyState, MetricCard, SectionHeader, StatusPill } from '../components/ui'
import { formatTimestamp } from '../lib/formatters'
import type { RunJob } from '../types'

const ACTIVE_STATUSES = new Set(['queued', 'running'])

export function RunJobPage() {
  const { jobId } = useParams<{ jobId: string }>()
  const [job, setJob] = useState<RunJob | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const isActive = useMemo(() => (job ? ACTIVE_STATUSES.has(job.status) : false), [job])

  const loadJob = useCallback(async () => {
    if (!jobId) {
      setLoading(false)
      setJob(null)
      return
    }

    try {
      const jobDetail = await fetchRunJob(jobId)
      setJob(jobDetail)
      setError('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load run job.')
    } finally {
      setLoading(false)
    }
  }, [jobId])

  useEffect(() => {
    setLoading(true)
    void loadJob()
  }, [loadJob])

  useEffect(() => {
    if (!isActive) {
      return
    }

    const intervalId = window.setInterval(() => {
      void loadJob()
    }, 2000)

    return () => window.clearInterval(intervalId)
  }, [isActive, loadJob])

  return (
    <div className="page-grid">
      <section className="panel stack-gap panel-wide">
        <SectionHeader
          eyebrow="Live job"
          title={jobId ? `Run job ${jobId}` : 'Run job detail'}
          description="Live status for an asynchronous benchmark execution."
          actions={
            <div className="header-action-row">
              <button className="secondary-button" type="button" onClick={() => void loadJob()}>
                Refresh
              </button>
              <Link className="secondary-button link-button" to="/runs">
                Back to runs
              </Link>
            </div>
          }
        />

        {error ? <div className="banner banner-error">{error}</div> : null}

        {loading ? (
          <EmptyState title="Loading run job" description="Retrieving live status from the Django polling endpoint." />
        ) : !job ? (
          <EmptyState title="Job not found" description="The requested run job does not exist." />
        ) : (
          <div className="stack-gap">
            <div className="job-hero-card">
              <div>
                <span className="section-eyebrow">{job.dataset.name}</span>
                <h2 className="run-title">{job.run_name || `Job ${job.job_id}`}</h2>
                <p className="run-subtitle">
                  Created {formatTimestamp(job.created_at)} and updated {formatTimestamp(job.updated_at)}.
                </p>
              </div>
              <StatusPill status={job.status} />
            </div>

            <div className="metric-grid">
              <MetricCard label="Status" value={job.status} helper={isActive ? 'Polling every 2 seconds' : 'Terminal state reached'} />
              <MetricCard label="Dataset" value={job.dataset.name} helper={`${job.dataset.example_count} examples`} />
              <MetricCard label="Started" value={job.started_at ? formatTimestamp(job.started_at) : 'Pending'} />
              <MetricCard label="Finished" value={job.finished_at ? formatTimestamp(job.finished_at) : 'Pending'} />
            </div>

            <div className="two-column-grid">
              <div className="subpanel">
                <h3>Execution metadata</h3>
                <div className="artifact-list">
                  <span><strong>Job id:</strong> {job.job_id}</span>
                  <span><strong>Run label:</strong> {job.run_label || 'n/a'}</span>
                  <span><strong>Run name:</strong> {job.run_name || 'pending'}</span>
                  <span><strong>Dataset path:</strong> {job.dataset.path}</span>
                </div>
              </div>

              <div className="subpanel">
                <h3>Next actions</h3>
                <div className="job-actions vertical-actions">
                  <Link className="secondary-button link-button" to="/datasets">
                    Start another run
                  </Link>
                  <Link className="secondary-button link-button" to="/runs">
                    View run history
                  </Link>
                  {job.run_name ? (
                    <Link className="primary-button link-button" to={`/runs/${encodeURIComponent(job.run_name)}`}>
                      Open completed run
                    </Link>
                  ) : null}
                </div>
              </div>
            </div>

            {job.status === 'failed' ? (
              <div className="subpanel stack-gap">
                <h3>Failure details</h3>
                <div className="artifact-list">
                  <span><strong>Error type:</strong> {job.error_type || 'Unknown error'}</span>
                  <span><strong>Error:</strong> {job.error || 'No error message available.'}</span>
                </div>
                {job.traceback ? <pre className="traceback-box">{job.traceback}</pre> : null}
              </div>
            ) : null}

            {job.status === 'succeeded' ? (
              <div className="subpanel stack-gap">
                <h3>Artifacts</h3>
                <div className="artifact-list">
                  <span><strong>Run directory:</strong> {job.run_dir || 'n/a'}</span>
                  <span><strong>Config path:</strong> {job.config_path || 'n/a'}</span>
                  <span><strong>Summary JSON:</strong> {job.summary_json_path || 'n/a'}</span>
                  <span><strong>CSV:</strong> {job.latest_csv_path || 'n/a'}</span>
                  <span><strong>Summary Markdown:</strong> {job.latest_summary_path || 'n/a'}</span>
                </div>
              </div>
            ) : null}
          </div>
        )}
      </section>
    </div>
  )
}
