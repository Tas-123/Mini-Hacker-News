import { useEffect, useState, type ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { fetchCurrentUser } from '../../api/auth'
import type { UserPublic } from '../../types/api'
import Header from '../layout/Header'
import Footer from '../layout/Footer'

type RequireAdminProps = {
  children: (user: UserPublic) => ReactNode
}

function RequireAdmin({ children }: RequireAdminProps) {
  const location = useLocation()
  const [user, setUser] = useState<UserPublic | null>(null)
  const [checked, setChecked] = useState(false)

  useEffect(() => {
    const controller = new AbortController()

    fetchCurrentUser(controller.signal)
      .then((currentUser) => {
        setUser(currentUser)
        setChecked(true)
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') {
          return
        }
        setUser(null)
        setChecked(true)
      })

    return () => controller.abort()
  }, [])

  if (!checked) {
    return (
      <div className="site-shell">
        <Header />
        <main className="content-section">
          <div className="empty-state">
            <span>⌘</span>
            <h3>Checking session...</h3>
            <p>Verifying administrator authorization.</p>
          </div>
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

