import { ArrowRight } from 'lucide-react'
import { MotionConfig } from 'motion/react'
import { useEffect } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'

export function MarketingChrome({ dark = false, children }: { dark?: boolean; children: React.ReactNode }) {
  const { pathname } = useLocation()
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'auto' })
  }, [pathname])

  return (
    <MotionConfig reducedMotion="user">
      <div className="marg-landing">
        <Link
          to="/"
          className={`marg-brand-float ${dark ? 'is-dark' : ''}`}
          aria-label="MARG home"
        >
          <img src="/marg.svg" alt="" width={36} height={36} />
          <span>
            MARG
            <small>HIGHWAY GOVERNANCE</small>
          </span>
        </Link>

        <nav className={`marg-nav-pill ${dark ? 'is-dark' : ''}`} aria-label="Primary navigation">
          <NavLink to="/about" className={({ isActive }) => `marg-nav-item ${isActive ? 'is-active' : ''}`}>
            About
          </NavLink>
          <NavLink to="/working" className={({ isActive }) => `marg-nav-item ${isActive ? 'is-active' : ''}`}>
            Working
          </NavLink>
          <Link to="/projects" className="marg-nav-console">
            Go to console
            <ArrowRight size={14} aria-hidden="true" />
          </Link>
        </nav>

        <main>{children}</main>

        <footer className={`site-footer ${dark ? 'is-dark' : ''}`}>
          <div className="footer-inner">
            <div className="footer-brand">
              <img src="/marg.svg" alt="" width={28} height={28} />
              <div>
                <strong>MARG · Highway Evidence Workspace</strong>
                <span>Multi-source Audit and Road Governance</span>
              </div>
            </div>

            <div className="footer-links">
              <Link to="/">Home</Link>
              <Link to="/about">About</Link>
              <Link to="/working">Working</Link>
              <Link to="/projects">Console</Link>
              <Link to="/field">Field App</Link>
            </div>
          </div>
        </footer>
      </div>
    </MotionConfig>
  )
}
