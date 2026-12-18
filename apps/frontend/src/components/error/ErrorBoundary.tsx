import { Component, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import Header from '../layout/Header'
import Footer from '../layout/Footer'

type ErrorBoundaryProps = {
  children: ReactNode
}

type ErrorBoundaryState = {
  hasError: boolean
}

class ErrorBoundary extends Component<
  ErrorBoundaryProps,
  ErrorBoundaryState
> {
  state: ErrorBoundaryState = { hasError: false }

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true }
  }

  componentDidCatch(error: unknown) {
    console.error('Unhandled rendering error:', error)
  }

  handleRetry = () => {
    this.setState({ hasError: false })
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="site-shell">
          <Header />
          <main className="content-section">
            <div className="empty-state" role="alert">
              <span>⚠</span>
              <h1>Something went wrong</h1>
              <p>
                An unexpected error occurred while rendering this page.
                Please try again or return to the homepage.
              </p>
              <button type="button" onClick={this.handleRetry}>
                Try again
              </button>
              <Link to="/">Back to homepage</Link>
            </div>
          </main>
          <Footer />
        </div>
      )
    }

    return this.props.children
  }
}

export default ErrorBoundary
