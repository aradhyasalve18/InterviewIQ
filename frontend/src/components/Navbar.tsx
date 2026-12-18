import { History, Sparkles } from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'

export default function Navbar() {
  const { pathname } = useLocation()
  if (pathname.startsWith('/interview/')) return null     // distraction-free interview room
  return (
    <header className="sticky top-0 z-20 border-b border-white/5 bg-ink-950/70 backdrop-blur">
      <nav className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5">
        <Link to="/" className="flex items-center gap-2 font-extrabold text-white"><span className="grid h-8 w-8 place-items-center rounded-full bg-gradient-to-br from-brand-violet to-fuchsia-500"><Sparkles className="h-4 w-4" /></span>Adaptive Interview Coach</Link>
        <div className="flex items-center gap-2">
          <Link to="/history" className="btn-ghost !px-3.5 !py-2"><History className="h-4 w-4" />History</Link>
          <Link to="/upload" className="btn-primary !px-4 !py-2">Start</Link>
        </div>
      </nav>
    </header>
  )
}
