import { Link } from 'react-router-dom'

import { EmptyState } from '../components/ui'

export function NotFoundPage() {
  return (
    <div className="page-grid">
      <section className="panel stack-gap panel-wide">
        <EmptyState
          title="Page not found"
          description="The page you requested does not exist in the benchmark dashboard."
        />
        <div className="header-action-row">
          <Link className="primary-button link-button" to="/datasets">
            Go to datasets
          </Link>
          <Link className="secondary-button link-button" to="/runs">
            Go to runs
          </Link>
        </div>
      </section>
    </div>
  )
}
