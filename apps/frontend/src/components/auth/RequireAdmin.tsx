import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { fetchCurrentUser } from '../../api/auth'
import { useApiResource } from '../../hooks/useApiResource'
import type { UserPublic } from '../../types/api'
import Header from '../layout/Header'
import Footer from '../layout/Footer'
import EmptyState from '../ui/EmptyState'

type RequireAdminProps = {
  children: (user: UserPublic) => ReactNode
}

function RequireAdmin({ children }: RequireAdminProps) {
  const location = useLocation()
  const { data: user, loading } = useApiResource<UserPublic>(
    (signal) => fetchCurrentUser(signal),
    [],
  )

  if (loading) {
    return (
      <div className="site-shell">
        <Header />
        <main className="content-section">
          <EmptyState
            icon="⌘"
            title="Checking session..."
            message="Verifying administrator authorization."
          />
        </main>
        <Footer />
      </div>
    )
  }

  if (!user || user.role !== 'admin') {
    return <Navigate to="/admin/login" replace state={{ from: location.pathname }} />
  }

  return <>{children(user)}</>
}

export default RequireAdmin

