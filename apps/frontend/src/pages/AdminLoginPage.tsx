import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { loginAdmin } from '../api/auth'
import Header from '../components/layout/Header'
import Footer from '../components/layout/Footer'
import '../App.css'

function AdminLoginPage() {
  const navigate = useNavigate()
  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!identifier.trim() || !password) {
      setError('Please enter your email or username and password.')
      return
    }

    setSubmitting(true)
    setError(null)

    try {
      const result = await loginAdmin(identifier.trim(), password)
      if (result.user.role !== 'admin') {
        setError('Admin privileges are required to access this area.')
        return
      }
      navigate('/admin', { replace: true })
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to sign in.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="site-shell">
      <Header />
      <main className="content-section">
        <Link className="back-link" to="/">← Back to news</Link>

        <div className="admin-card">
          <div className="section-kicker">ADMINISTRATION</div>
          <h1>Newsroom <span>Sign In</span></h1>
          <p>Sign in with an administrator account to continue.</p>

          <form className="admin-form" onSubmit={handleSubmit}>
            <label className="admin-field">
              <span>Email or username</span>
              <input
                type="text"
                autoComplete="username"
                value={identifier}
                onChange={(event) => setIdentifier(event.target.value)}
                placeholder="admin@example.com"
                disabled={submitting}
              />
            </label>

            <label className="admin-field">
              <span>Password</span>
              <input
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="••••••••"
                disabled={submitting}
              />
            </label>

            {error && <div className="admin-error" role="alert">{error}</div>}

            <button className="admin-submit" type="submit" disabled={submitting}>
              {submitting ? 'Signing in...' : 'Sign in →'}
            </button>
          </form>
        </div>
      </main>
      <Footer />
    </div>
  )
}

export default AdminLoginPage

