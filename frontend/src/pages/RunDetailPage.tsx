import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { fetchRunDetail } from '../api'
import { RunDetailContent } from '../components/RunDetailContent'
import { EmptyState, SectionHeader } from '../components/ui'
import type { RunDetail } from '../types'

export function RunDetailPage() {
  const { runName } = useParams<{ runName: string }>()
  const [runDetail, setRunDetail] = useState<RunDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadRunDetail = useCallback(async () => {
    if (!runName) {
      setLoading(false)
      setRunDetail(null)
      return
    }

    setLoading(true)
    try {
      const detail = await fetchRunDetail(runName)
      setRunDetail(detail)
      setError('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load run detail.')
    } finally {
      setLoading(false)
    }
  }, [runName])

  useEffect(() => {
    void loadRunDetail()
  }, [loadRunDetail])

  return (
    <div className="page-grid">
      <section className="panel stack-gap panel-wide">
        <SectionHeader
          eyebrow="Run analysis"
          title={runName ? `Run ${runName}` : 'Run detail'}
          description="Detailed breakdown of benchmark outcomes, comparisons, and artifacts."
          actions={
            <div className="header-action-row">
              <button className="secondary-button" type="button" onClick={() => void loadRunDetail()}>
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
          <EmptyState title="Loading run detail" description="Retrieving summary, config, and artifact metadata for the selected run." />
        ) : !runDetail ? (
          <EmptyState title="Run not found" description="The selected run is not available or has not finished yet." />
        ) : (
          <RunDetailContent runDetail={runDetail} />
        )}
      </section>
    </div>
  )
}
