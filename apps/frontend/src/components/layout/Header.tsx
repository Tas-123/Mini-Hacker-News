
function Header() {
  return (
    <header className="site-header">
      <div className="header-inner">
        <a className="brand" href="/" aria-label="Mini Hacker News home">
          <span className="brand-mark">M</span>
          <span>
            <strong>MINI HACKER</strong>
            <small>NEWS</small>
          </span>
        </a>

        <nav className="main-nav" aria-label="Main navigation">
          <a className="nav-link active" href="/#latest">News</a>
          <a className="nav-link" href="/#categories">Categories</a>
          <a className="nav-link" href="/#trending">Trending</a>
          <a className="nav-link" href="/#about">About</a>
        </nav>

        <a className="header-button" href="/#latest">
          Explore News <span>↗</span>
        </a>
      </div>
    </header>
  )
}

export default Header
