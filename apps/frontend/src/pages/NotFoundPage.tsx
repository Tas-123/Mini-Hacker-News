
import { Link } from 'react-router-dom'
import Header from '../components/layout/Header'
import Footer from '../components/layout/Footer'
import '../App.css'

function NotFoundPage() {
  return (
    <div className="site-shell">
      <Header />

      <main className="content-section">
        <div className="empty-state">
          <span>404</span>
          <h1>Page not found</h1>
          <p>
            The page you're looking for doesn't exist or may have been moved.
          </p>

          <Link to="/">Return to homepage →</Link>
        </div>
      </main>

      <Footer />
    </div>
  )
}

export default NotFoundPage
