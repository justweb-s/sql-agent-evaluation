import type { Dataset, RunDetail, RunJob, RunListItem, StartedRun } from './types'

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000/api'

async function parseJsonResponse<T>(response: Response): Promise<T> {
  const payload = await response.json().catch(() => ({}))
  if (!response.ok) {
    const detail = typeof payload?.detail === 'string' ? payload.detail : 'Request failed.'
    throw new Error(detail)
  }
  return payload as T
}

export async function fetchDatasets(): Promise<Dataset[]> {
  const response = await fetch(`${API_BASE}/datasets/`)
  const payload = await parseJsonResponse<{ datasets: Dataset[] }>(response)
  return payload.datasets
}

export async function uploadDataset(file: File, name: string): Promise<Dataset> {
  const formData = new FormData()
  formData.append('file', file)
  if (name.trim()) {
    formData.append('name', name.trim())
  }

  const response = await fetch(`${API_BASE}/datasets/upload/`, {
    method: 'POST',
    body: formData,
  })
  return parseJsonResponse<Dataset>(response)
}

export async function fetchRuns(): Promise<RunListItem[]> {
  const response = await fetch(`${API_BASE}/runs/`)
  const payload = await parseJsonResponse<{ runs: RunListItem[] }>(response)
  return payload.runs
}

export async function startRun(datasetId: string, runLabel: string): Promise<StartedRun> {
  const response = await fetch(`${API_BASE}/runs/start/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      dataset_id: datasetId,
      run_label: runLabel.trim(),
    }),
  })
  return parseJsonResponse<StartedRun>(response)
}

export async function startRunJob(datasetId: string, runLabel: string): Promise<RunJob> {
  const response = await fetch(`${API_BASE}/runs/start/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      dataset_id: datasetId,
      run_label: runLabel.trim(),
      async_mode: true,
    }),
  })
  return parseJsonResponse<RunJob>(response)
}

export async function fetchRunDetail(runName: string): Promise<RunDetail> {
  const response = await fetch(`${API_BASE}/runs/${encodeURIComponent(runName)}/`)
  return parseJsonResponse<RunDetail>(response)
}

export async function fetchRunJobs(activeOnly = false): Promise<RunJob[]> {
  const query = activeOnly ? '?active_only=true' : ''
  const response = await fetch(`${API_BASE}/run-jobs/${query}`)
  const payload = await parseJsonResponse<{ jobs: RunJob[] }>(response)
  return payload.jobs
}

export async function fetchRunJob(jobId: string): Promise<RunJob> {
  const response = await fetch(`${API_BASE}/run-jobs/${encodeURIComponent(jobId)}/`)
  return parseJsonResponse<RunJob>(response)
}
