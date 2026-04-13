import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'

import { fetchRunJobs, fetchRuns } from '../api'
import { EmptyState, MetricCard, SectionHeader, StatusPill } from '../components/ui'
import { formatTimestamp, getRunBestAccuracy } from '../lib/formatters'
import type { RunJob, RunListItem } from '../types'

const ACTIVE_STATUSES = new Set(['queued', 'running'])

export function RunsPage() {
  const [runs, setRuns] = useState<RunListItem[]>([])
  const [jobs, setJobs] = useState<RunJob[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const activeJobs = useMemo(() => jobs.filter((job) => ACTIVE_STATUSES.has(job.status)), [jobs])

  const loadData = useCallback(async () => {
    try {
      const [runItems, jobItems] = await Promise.all([fetchRuns(), fetchRunJobs()])
      setRuns(runItems)
      setJobs(jobItems)
      setError('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load runs.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadData()
  }, [loadData])

  useEffect(() => {
    const intervalId = window.setInterval(() => {
      void loadData()
    }, 5000)

    return () => window.clearInterval(intervalId)
  }, [loadData])

  return (
    <div className="page-grid">
      <section className="hero">
        <div>
          <span className="eyebrow">Runs</span>
          <h1>Track live jobs and inspect completed runs</h1>
          <p>Poll active benchmark jobs, monitor their status, and jump into detailed summary analysis when they finish.</p>
        </div>
        <div className="hero-status">
          <MetricCard label="Completed runs" value={String(runs.length)} />
          <MetricCard label="Active jobs" value={String(activeJobs.length)} helper="Queued or running" />
          <MetricCard label="Refresh" value="5s" helper="Automatic polling" />
        </div>
      </section>

      {error ? <div className="banner banner-error">{error}</div> : null}

      <div className="dashboard-grid">
        <section className="panel stack-gap">
          <SectionHeader
            eyebrow="Live"
            title="Run jobs"
            description="Background benchmark executions started from the datasets page."
            actions={<button className="secondary-button" type="button" onClick={() => void loadData()}>Refresh now</button>}
          />
          {loading ? (
            <EmptyState title="Loading jobs" description="Fetching active and historical run jobs from the Django API." />
          ) : jobs.length === 0 ? (
            <EmptyState title="No jobs available" description="Start a run from the datasets page to create a live-tracked benchmark job." />
          ) : (
            <div className="job-list">
              {jobs.map((job) => (
                <article key={job.job_id} className="job-card">
                  <div className="job-card-header">
                    <div>
                      <strong>{job.dataset.name}</strong>
                      <div className="muted-text">Job {job.job_id}</div>
                    </div>
                    <StatusPill status={job.status} />
                  </div>
                  <div className="job-meta-list">
                    <span><strong>Created:</strong> {formatTimestamp(job.created_at)}</span>
                    <span><strong>Updated:</strong> {formatTimestamp(job.updated_at)}</span>
                    <span><strong>Run label:</strong> {job.run_label || 'n/a'}</span>
                    <span><strong>Run name:</strong> {job.run_name || 'pending'}</span>
                  </div>
                  <div className="job-actions">
                    <Link className="secondary-button link-button" to={`/run-jobs/${job.job_id}`}>
                      Open job
                    </Link>
                    {job.run_name ? (
                      <Link className="primary-button link-button" to={`/runs/${encodeURIComponent(job.run_name)}`}>
                        Open run
                      </Link>
                    ) : null}
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>

        <section className="panel stack-gap panel-wide">
          <SectionHeader
            eyebrow="History"
            title="Completed runs"
            description="Browse completed runs discovered from the shared results directory."
          />
          {loading ? (
            <EmptyState title="Loading runs" description="Reading completed benchmark runs from the backend." />
          ) : runs.length === 0 ? (
            <EmptyState title="No runs yet" description="Start a benchmark job to populate this history panel." />
          ) : (
            <div className="run-list routed-run-list">
              {runs.map((run) => (
                <Link key={run.run_name} to={`/runs/${encodeURIComponent(run.run_name)}`} className="run-list-item routed-link-card">
                  <strong>{run.run_name}</strong>
                  <span>{run.dataset_name || 'Unknown dataset'}</span>
                  <span>{formatTimestamp(run.timestamp)}</span>
                  <span className="run-list-meta">Best accuracy: {getRunBestAccuracy(run)}</span>
                </Link>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  )
}
