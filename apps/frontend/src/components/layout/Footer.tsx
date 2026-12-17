
import { Link } from 'react-router-dom'

function Footer() {
  return (
    <footer className="site-footer" id="about">
      <Link className="brand footer-brand" to="/">
        <span className="brand-mark">M</span>
        <span>
          <strong>MINI HACKER</strong>
          <small>NEWS</small>
        </span>
      </Link>

      <p>Cybersecurity news. Clear, relevant, independent.</p>

      <span>© 2026 Mini Hacker News</span>
    </footer>
  )
}

export default Footer
