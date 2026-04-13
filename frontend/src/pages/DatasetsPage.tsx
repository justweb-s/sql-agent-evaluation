import { FormEvent, useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import { fetchDatasets, startRunJob, uploadDataset } from '../api'
import { EmptyState, MetricCard, SectionHeader } from '../components/ui'
import type { Dataset } from '../types'

export function DatasetPage() {
  const navigate = useNavigate()
  const [datasets, setDatasets] = useState<Dataset[]>([])
  const [selectedDatasetId, setSelectedDatasetId] = useState('')
  const [datasetName, setDatasetName] = useState('')
  const [runLabel, setRunLabel] = useState('')
  const [datasetFile, setDatasetFile] = useState<File | null>(null)
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [startingRun, setStartingRun] = useState(false)
  const [error, setError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')

  const selectedDataset = useMemo(
    () => datasets.find((dataset) => dataset.id === selectedDatasetId) ?? null,
    [datasets, selectedDatasetId],
  )

  useEffect(() => {
    void loadDatasets()
  }, [])

  async function loadDatasets() {
    setLoading(true)
    setError('')
    try {
      const datasetItems = await fetchDatasets()
      setDatasets(datasetItems)
      if (datasetItems.length > 0) {
        setSelectedDatasetId((current) => current || datasetItems[0].id)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load datasets.')
    } finally {
      setLoading(false)
    }
  }

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!datasetFile) {
      setError('Select a dataset JSON file before uploading.')
      return
    }

    setUploading(true)
    setError('')
    setSuccessMessage('')
    try {
      const dataset = await uploadDataset(datasetFile, datasetName)
      const refreshedDatasets = await fetchDatasets()
      setDatasets(refreshedDatasets)
      setSelectedDatasetId(dataset.id)
      setDatasetFile(null)
      setDatasetName('')
      setSuccessMessage(`Dataset '${dataset.name}' uploaded successfully.`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to upload dataset.')
    } finally {
      setUploading(false)
    }
  }

  async function handleStartRun() {
    if (!selectedDatasetId) {
      setError('Select a dataset before starting a run.')
      return
    }

    setStartingRun(true)
    setError('')
    setSuccessMessage('')
    try {
      const job = await startRunJob(selectedDatasetId, runLabel)
      setRunLabel('')
      setSuccessMessage(`Run job '${job.job_id}' started successfully.`)
      navigate(`/run-jobs/${job.job_id}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to start benchmark run.')
    } finally {
      setStartingRun(false)
    }
  }

  return (
    <div className="page-grid">
      <section className="hero">
        <div>
          <span className="eyebrow">Datasets</span>
          <h1>Upload datasets and launch benchmarks</h1>
          <p>Choose a benchmark dataset, upload your own JSON, and start async benchmark jobs with live status tracking.</p>
        </div>
        <div className="hero-status">
          <MetricCard label="Datasets" value={String(datasets.length)} />
          <MetricCard label="Upload" value={uploading ? 'Busy' : 'Ready'} helper="JSON schema compatible" />
          <MetricCard label="Run mode" value="Async" helper="Live status enabled" />
        </div>
      </section>

      {error ? <div className="banner banner-error">{error}</div> : null}
      {successMessage ? <div className="banner banner-success">{successMessage}</div> : null}

      <div className="dashboard-grid">
        <section className="panel stack-gap">
          <SectionHeader
            eyebrow="Datasets"
            title="Upload dataset"
            description="Upload a JSON file compatible with the benchmark schema and make it available to the backend."
          />
          <form className="stack-gap" onSubmit={handleUpload}>
            <label className="field">
              <span>Dataset name</span>
              <input value={datasetName} onChange={(event) => setDatasetName(event.target.value)} placeholder="Optional display name" />
            </label>
            <label className="field">
              <span>Dataset JSON file</span>
              <input
                type="file"
                accept="application/json"
                onChange={(event) => setDatasetFile(event.target.files?.[0] ?? null)}
              />
            </label>
            <button className="primary-button" type="submit" disabled={uploading}>
              {uploading ? 'Uploading...' : 'Upload dataset'}
            </button>
            <div className="supporting-note">Uploaded files are stored in `backend_data/datasets/` and become immediately available for new runs.</div>
          </form>
        </section>

        <section className="panel stack-gap">
          <SectionHeader
            eyebrow="Execution"
            title="Run benchmark"
            description="Choose a dataset and launch a background benchmark job with live polling."
          />
          <label className="field">
            <span>Dataset</span>
            <select value={selectedDatasetId} onChange={(event) => setSelectedDatasetId(event.target.value)}>
              <option value="">Select a dataset</option>
              {datasets.map((dataset) => (
                <option key={dataset.id} value={dataset.id}>
                  {dataset.name} ({dataset.example_count} examples)
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            <span>Run label</span>
            <input value={runLabel} onChange={(event) => setRunLabel(event.target.value)} placeholder="Optional run label" />
          </label>
          <button className="primary-button" type="button" onClick={handleStartRun} disabled={startingRun || !selectedDatasetId}>
            {startingRun ? 'Queueing benchmark...' : 'Start benchmark run'}
          </button>
          {selectedDataset ? (
            <div className="dataset-meta-box">
              <strong>{selectedDataset.name}</strong>
              <span>{selectedDataset.example_count} examples</span>
              <span>{selectedDataset.categories.join(', ')}</span>
              <span>{selectedDataset.source}</span>
              <span>{selectedDataset.database_path || 'Using default database configuration'}</span>
            </div>
          ) : null}
          <div className="supporting-note">The UI now starts the run asynchronously and polls a lightweight Django job endpoint until completion.</div>
        </section>

        <section className="panel stack-gap panel-wide">
          <SectionHeader
            eyebrow="Catalog"
            title="Available datasets"
            description="Inspect dataset metadata and a preview of the first examples returned by the backend."
          />
          {loading ? (
            <EmptyState title="Loading datasets" description="Fetching builtin and uploaded datasets from the Django API." />
          ) : datasets.length === 0 ? (
            <EmptyState title="No datasets available" description="Upload a dataset JSON file to start benchmarking custom scenarios." />
          ) : (
            <div className="dataset-list">
              {datasets.map((dataset) => (
                <article key={dataset.id} className={`dataset-card ${dataset.id === selectedDatasetId ? 'selected' : ''}`}>
                  <div className="dataset-card-header">
                    <div>
                      <h3>{dataset.name}</h3>
                      <p>{dataset.description || 'No description provided.'}</p>
                    </div>
                    <button className="secondary-button" type="button" onClick={() => setSelectedDatasetId(dataset.id)}>
                      Select
                    </button>
                  </div>
                  <div className="chip-row">
                    <span className="chip">{dataset.source}</span>
                    <span className="chip">{dataset.example_count} examples</span>
                    {dataset.database_path ? <span className="chip chip-neutral">custom database</span> : null}
                    {dataset.categories.map((category) => (
                      <span className="chip" key={`${dataset.id}-${category}`}>
                        {category}
                      </span>
                    ))}
                  </div>
                  <div className="preview-table-wrapper">
                    <table>
                      <thead>
                        <tr>
                          <th>ID</th>
                          <th>Question</th>
                          <th>Category</th>
                          <th>Difficulty</th>
                        </tr>
                      </thead>
                      <tbody>
                        {dataset.preview.map((row) => (
                          <tr key={row.id}>
                            <td>{row.id}</td>
                            <td>{row.question}</td>
                            <td>{row.category}</td>
                            <td>{row.difficulty || 'n/a'}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <div className="dataset-footer-meta">
                    <span><strong>Path:</strong> {dataset.path}</span>
                    <span><strong>Database:</strong> {dataset.database_path || 'default benchmark DB'}</span>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  )
}
