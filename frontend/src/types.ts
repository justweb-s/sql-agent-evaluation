export type DatasetPreviewRow = {
  id: string
  question: string
  category: string
  difficulty: string | null
}

export type Dataset = {
  id: string
  name: string
  description: string | null
  path: string
  source: string
  example_count: number
  categories: string[]
  database_path: string | null
  database_url: string | null
  preview: DatasetPreviewRow[]
}

export type AgentMetrics = {
  rows: number
  failure_count: number
  accuracy: number
  success_rate: number
  avg_latency_seconds: number
  avg_intermediate_steps: number
}

export type SummaryComparisonMetrics = {
  accuracy_delta: number
  latency_delta_seconds: number
  step_delta: number
}

export type FailureExample = {
  example_id: string
  category: string
  question: string
  predicted_answer: string
  judge_reasoning: string
  error_type: string
}

export type RunSummary = {
  rows?: number
  examples?: number
  by_agent?: Record<string, AgentMetrics>
  by_category?: Record<string, Record<string, number>>
  evaluation_modes?: Record<string, Record<string, number>>
  error_types?: Record<string, Record<string, number>>
  failure_examples?: Record<string, FailureExample[]>
  comparison?: Record<string, SummaryComparisonMetrics>
}

export type RunListItem = {
  run_name: string
  run_dir: string
  timestamp: string | null
  dataset_name: string | null
  dataset_path: string | null
  dataset_size: number | null
  summary: RunSummary
}

export type RunDetail = {
  run_name: string
  run_dir: string
  config: Record<string, unknown>
  summary: RunSummary
  results_csv_path: string | null
  summary_markdown_path: string | null
}

export type StartedRun = {
  run_name: string
  run_dir: string
  dataset: Dataset
  summary: RunSummary
  config_path: string
  summary_json_path: string
  latest_csv_path: string
  latest_summary_path: string
}

export type RunJobStatus = 'queued' | 'running' | 'succeeded' | 'failed'

export type RunJob = {
  job_id: string
  status: RunJobStatus
  mode: 'async'
  created_at: string
  updated_at: string
  started_at: string | null
  finished_at: string | null
  dataset: Dataset
  run_label: string
  run_name: string | null
  run_dir: string | null
  summary: RunSummary | null
  config_path: string | null
  summary_json_path: string | null
  latest_csv_path: string | null
  latest_summary_path: string | null
  error: string | null
  error_type: string | null
  traceback: string | null
}
