import { useEffect, useMemo, useState } from 'react'

import type { AgentMetrics, FailureExample, RunDetail, SummaryComparisonMetrics } from '../types'
import { formatPercent, formatSigned, formatTimestamp, getMetricLeader } from '../lib/formatters'
import { BreakdownCard, EmptyState, MetricCard, SectionHeader } from './ui'

export function RunDetailContent({ runDetail }: { runDetail: RunDetail }) {
  const [selectedFailureAgent, setSelectedFailureAgent] = useState('')

  const agentEntries = useMemo(
    () => Object.entries(runDetail.summary.by_agent ?? {}) as [string, AgentMetrics][],
    [runDetail],
  )
  const categoryEntries = useMemo(
    () => Object.entries(runDetail.summary.by_category ?? {}) as [string, Record<string, number>][],
    [runDetail],
  )
  const comparisonEntries = useMemo(
    () => Object.entries(runDetail.summary.comparison ?? {}) as [string, SummaryComparisonMetrics][],
    [runDetail],
  )
  const evaluationModeEntries = useMemo(
    () => Object.entries(runDetail.summary.evaluation_modes ?? {}) as [string, Record<string, number>][],
    [runDetail],
  )
  const errorTypeEntries = useMemo(
    () => Object.entries(runDetail.summary.error_types ?? {}) as [string, Record<string, number>][],
    [runDetail],
  )
  const failureEntries = useMemo(
    () => Object.entries(runDetail.summary.failure_examples ?? {}) as [string, FailureExample[]][],
    [runDetail],
  )

  useEffect(() => {
    if (failureEntries.length === 0) {
      setSelectedFailureAgent('')
      return
    }

    setSelectedFailureAgent((current) => {
      if (failureEntries.some(([agent]) => agent === current)) {
        return current
      }
      return failureEntries[0][0]
    })
  }, [failureEntries])

  const runConfig = runDetail.config ?? {}
  const runTimestamp = typeof runConfig.timestamp === 'string' ? formatTimestamp(runConfig.timestamp) : 'No timestamp'
  const runDatasetName = typeof runConfig.dataset_name === 'string' ? runConfig.dataset_name : 'Unknown dataset'
  const runModelName = typeof runConfig.model_name === 'string' ? runConfig.model_name : 'n/a'
  const runJudgeModel = typeof runConfig.judge_model_name === 'string' ? runConfig.judge_model_name : 'n/a'
  const runTopK = typeof runConfig.top_k === 'number' ? String(runConfig.top_k) : 'n/a'

  const accuracyLeader = getMetricLeader(agentEntries, 'accuracy', 'max')
  const speedLeader = getMetricLeader(agentEntries, 'avg_latency_seconds', 'min')
  const reliabilityLeader = getMetricLeader(agentEntries, 'success_rate', 'max')
  const visibleFailures = failureEntries.find(([agent]) => agent === selectedFailureAgent)?.[1] ?? []

  return (
    <div className="stack-gap">
      <SectionHeader
        eyebrow="Analysis"
        title="Run detail"
        description="Inspect summary metrics, comparison deltas, breakdowns, and failure examples for the selected run."
      />

      <div className="run-overview-header">
        <div>
          <span className="section-eyebrow">{runDatasetName}</span>
          <h3 className="run-title">{runDetail.run_name}</h3>
          <p className="run-subtitle">
            Executed on {runTimestamp} using `model={runModelName}` and `judge={runJudgeModel}`.
          </p>
        </div>
        <div className="badge-list compact-badges">
          <span className="stat-pill"><strong>Top K</strong><span>{runTopK}</span></span>
          <span className="stat-pill"><strong>Rows</strong><span>{runDetail.summary.rows ?? 0}</span></span>
          <span className="stat-pill"><strong>Examples</strong><span>{runDetail.summary.examples ?? 0}</span></span>
        </div>
      </div>

      <div className="metric-grid">
        <MetricCard label="Dataset" value={runDatasetName} helper="Evaluation target" />
        <MetricCard label="Best accuracy" value={accuracyLeader} helper="Highest-performing agent" />
        <MetricCard label="Fastest agent" value={speedLeader} helper="Lowest average latency" />
        <MetricCard label="Most reliable" value={reliabilityLeader} helper="Highest success rate" />
        <MetricCard label="CSV" value={runDetail.results_csv_path ? 'Available' : 'Missing'} helper="Detailed results" />
      </div>

      <div className="agent-overview-grid">
        {agentEntries.map(([agent, metrics]) => (
          <div key={agent} className="overview-card">
            <div className="overview-card-header">
              <div>
                <span className="section-eyebrow">Agent</span>
                <h3>{agent}</h3>
              </div>
              <span className="score-badge">{formatPercent(metrics.accuracy)}</span>
            </div>
            <div className="badge-list">
              <span className="stat-pill"><strong>Success</strong><span>{formatPercent(metrics.success_rate)}</span></span>
              <span className="stat-pill"><strong>Latency</strong><span>{metrics.avg_latency_seconds.toFixed(4)}s</span></span>
              <span className="stat-pill"><strong>Avg steps</strong><span>{metrics.avg_intermediate_steps.toFixed(2)}</span></span>
              <span className="stat-pill"><strong>Failures</strong><span>{metrics.failure_count}</span></span>
              <span className="stat-pill"><strong>Rows</strong><span>{metrics.rows}</span></span>
            </div>
          </div>
        ))}
      </div>

      {comparisonEntries.length > 0 ? (
        <div className="comparison-grid">
          {comparisonEntries.map(([comparisonName, metrics]) => (
            <div key={comparisonName} className="comparison-card">
              <span className="section-eyebrow">Agent comparison</span>
              <h3>{comparisonName}</h3>
              <div className="comparison-metrics">
                <MetricCard
                  label="Accuracy delta"
                  value={formatSigned(metrics.accuracy_delta)}
                  helper="Positive means the first agent is more accurate"
                />
                <MetricCard
                  label="Latency delta"
                  value={`${formatSigned(metrics.latency_delta_seconds)}s`}
                  helper="Negative means the first agent is faster"
                />
                <MetricCard
                  label="Step delta"
                  value={formatSigned(metrics.step_delta, 2)}
                  helper="Positive means more average reasoning steps"
                />
              </div>
            </div>
          ))}
        </div>
      ) : null}

      <div className="two-column-grid">
        <div className="subpanel">
          <h3>Metrics by agent</h3>
          <div className="preview-table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Agent</th>
                  <th>Accuracy</th>
                  <th>Success</th>
                  <th>Latency</th>
                  <th>Avg Steps</th>
                </tr>
              </thead>
              <tbody>
                {agentEntries.map(([agent, metrics]) => (
                  <tr key={agent}>
                    <td>{agent}</td>
                    <td>{metrics.accuracy.toFixed(4)}</td>
                    <td>{metrics.success_rate.toFixed(4)}</td>
                    <td>{metrics.avg_latency_seconds.toFixed(4)}</td>
                    <td>{metrics.avg_intermediate_steps.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="subpanel">
          <h3>Run configuration</h3>
          <div className="artifact-list">
            <span><strong>Dataset:</strong> {runDatasetName}</span>
            <span><strong>Timestamp:</strong> {runTimestamp}</span>
            <span><strong>Model:</strong> {runModelName}</span>
            <span><strong>Judge model:</strong> {runJudgeModel}</span>
            <span><strong>Top K:</strong> {runTopK}</span>
          </div>
        </div>
      </div>

      <div className="two-column-grid">
        <div className="subpanel">
          <h3>Evaluation modes</h3>
          <div className="stack-gap compact-gap">
            {evaluationModeEntries.length === 0 ? (
              <span className="muted-text">No evaluation mode breakdown available.</span>
            ) : (
              evaluationModeEntries.map(([agent, values]) => (
                <BreakdownCard key={`modes-${agent}`} title={agent} values={values} emptyLabel="No evaluation modes recorded." />
              ))
            )}
          </div>
        </div>

        <div className="subpanel">
          <h3>Error type breakdown</h3>
          <div className="stack-gap compact-gap">
            {errorTypeEntries.length === 0 ? (
              <span className="muted-text">No error type breakdown available.</span>
            ) : (
              errorTypeEntries.map(([agent, values]) => (
                <BreakdownCard
                  key={`errors-${agent}`}
                  title={agent}
                  values={values}
                  emptyLabel="No execution or runtime errors recorded."
                />
              ))
            )}
          </div>
        </div>
      </div>

      <div className="two-column-grid">
        <div className="subpanel">
          <h3>Accuracy by category</h3>
          <div className="preview-table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Category</th>
                  <th>Agents</th>
                </tr>
              </thead>
              <tbody>
                {categoryEntries.map(([category, metrics]) => (
                  <tr key={category}>
                    <td>{category}</td>
                    <td>{Object.entries(metrics).map(([agent, value]) => `${agent}: ${value.toFixed(4)}`).join(' | ')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="subpanel">
          <h3>Run artifacts</h3>
          <div className="artifact-list">
            <span><strong>Run directory:</strong> {runDetail.run_dir}</span>
            <span><strong>CSV:</strong> {runDetail.results_csv_path || 'Not found'}</span>
            <span><strong>Summary Markdown:</strong> {runDetail.summary_markdown_path || 'Not found'}</span>
          </div>
        </div>
      </div>

      <div className="subpanel">
        <div className="failure-header">
          <div>
            <h3>Failure examples</h3>
            <p className="muted-text">Inspect the examples where an agent produced an incorrect answer.</p>
          </div>
          <div className="failure-tabs">
            {failureEntries.map(([agent, failures]) => (
              <button
                key={`failure-tab-${agent}`}
                type="button"
                className={`pill-button ${selectedFailureAgent === agent ? 'selected' : ''}`}
                onClick={() => setSelectedFailureAgent(agent)}
              >
                {agent} ({failures.length})
              </button>
            ))}
          </div>
        </div>
        {failureEntries.length === 0 ? (
          <EmptyState title="No failures recorded" description="This run has no stored failure examples in the summary payload." />
        ) : visibleFailures.length === 0 ? (
          <EmptyState title="No failures recorded" description="This agent has no stored failure examples in the summary payload." />
        ) : (
          <div className="failure-grid">
            {visibleFailures.map((failure) => (
              <article key={`${selectedFailureAgent}-${failure.example_id}`} className="failure-card">
                <div className="badge-list compact-badges">
                  <span className="stat-pill"><strong>Example</strong><span>{failure.example_id}</span></span>
                  <span className="stat-pill"><strong>Category</strong><span>{failure.category}</span></span>
                  <span className="stat-pill"><strong>Error</strong><span>{failure.error_type || 'n/a'}</span></span>
                </div>
                <div className="failure-copy">
                  <div>
                    <span className="failure-label">Question</span>
                    <p>{failure.question}</p>
                  </div>
                  <div>
                    <span className="failure-label">Predicted answer</span>
                    <p>{failure.predicted_answer || 'No answer returned.'}</p>
                  </div>
                  <div>
                    <span className="failure-label">Judge reasoning</span>
                    <p>{failure.judge_reasoning || 'No judge reasoning available.'}</p>
                  </div>
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
