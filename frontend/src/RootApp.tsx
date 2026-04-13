import { Navigate, NavLink, Route, Routes } from 'react-router-dom'
import { DatasetPage } from './pages/DatasetsPage'
import { NotFoundPage } from './pages/NotFoundPage'
import { RunDetailPage } from './pages/RunDetailPage'
import { RunJobPage } from './pages/RunJobPage'
import { RunsPage } from './pages/RunsPage'

function AppNavigation() {
  return (
    <header className="topbar">
      <div>
        <span className="eyebrow">SQL Agent Benchmark</span>
        <h1 className="topbar-title">Control Panel</h1>
        <p className="topbar-subtitle">Dataset management, live benchmark jobs, and run analysis in a routed React UI.</p>
      </div>
      <nav className="topbar-nav">
        <NavLink to="/datasets" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          Datasets
        </NavLink>
        <NavLink to="/runs" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
          Runs
        </NavLink>
      </nav>
    </header>
  )
}

export default function RootApp() {
  return (
    <div className="router-shell">
      <div className="app-shell">
        <AppNavigation />
        <main className="page-shell">
          <Routes>
            <Route path="/" element={<Navigate to="/datasets" replace />} />
            <Route path="/datasets" element={<DatasetPage />} />
            <Route path="/runs" element={<RunsPage />} />
            <Route path="/runs/:runName" element={<RunDetailPage />} />
            <Route path="/run-jobs/:jobId" element={<RunJobPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Routes>
        </main>
      </div>
    </div>
  )
}
