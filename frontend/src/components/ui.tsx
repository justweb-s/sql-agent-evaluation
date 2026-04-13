import type { ReactNode } from 'react'

import type { RunJobStatus } from '../types'

export function MetricCard({ label, value, helper }: { label: string; value: string; helper?: string }) {
  return (
    <div className="metric-card">
      <span className="metric-label">{label}</span>
      <strong className="metric-value">{value}</strong>
      {helper ? <span className="metric-helper">{helper}</span> : null}
    </div>
  )
}

export function SectionHeader({
  title,
  description,
  eyebrow,
  actions,
}: {
  title: string
  description?: string
  eyebrow?: string
  actions?: ReactNode
}) {
  return (
    <div className="section-header">
      <div>
        {eyebrow ? <span className="section-eyebrow">{eyebrow}</span> : null}
        <h2>{title}</h2>
        {description ? <p>{description}</p> : null}
      </div>
      {actions ? <div className="section-actions">{actions}</div> : null}
    </div>
  )
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="empty-state enhanced-empty-state">
      <strong>{title}</strong>
      <span>{description}</span>
    </div>
  )
}

export function BreakdownCard({
  title,
  values,
  emptyLabel,
}: {
  title: string
  values: Record<string, number>
  emptyLabel: string
}) {
  const entries = Object.entries(values)

  return (
    <div className="breakdown-card">
      <h4>{title}</h4>
      {entries.length === 0 ? (
        <span className="muted-text">{emptyLabel}</span>
      ) : (
        <div className="badge-list">
          {entries.map(([key, value]) => (
            <span key={`${title}-${key}`} className="stat-pill">
              <strong>{key}</strong>
              <span>{value}</span>
            </span>
          ))}
        </div>
      )}
    </div>
  )
}

export function StatusPill({ status }: { status: RunJobStatus }) {
  return <span className={`status-pill status-${status}`}>{status}</span>
}
