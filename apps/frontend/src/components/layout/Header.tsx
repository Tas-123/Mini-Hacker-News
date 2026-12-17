
import { Link } from 'react-router-dom'

function Header() {
  return (
    <header className="site-header">
      <div className="header-inner">
        <Link className="brand" to="/" aria-label="Mini Hacker News home">
          <span className="brand-mark">M</span>
          <span>
            <strong>MINI HACKER</strong>
            <small>NEWS</small>
          </span>
        </Link>

        <nav className="main-nav" aria-label="Main navigation">
          <Link className="nav-link active" to="/#latest">News</Link>
          <Link className="nav-link" to="/#categories">Categories</Link>
          <Link className="nav-link" to="/#trending">Trending</Link>
          <Link className="nav-link" to="/#about">About</Link>
        </nav>

        <Link className="header-button" to="/#latest">
          Explore News <span>↗</span>
        </Link>
      </div>
    </header>
  )
}

export default Header
