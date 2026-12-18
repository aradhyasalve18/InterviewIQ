import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ErrorBanner, Spinner } from '../components/ui'
import { api } from '../services/api'
import type { HistoryItem } from '../types'

export default function History() {
  const [items, setItems] = useState<HistoryItem[] | null>(null)
  const [err, setErr] = useState<string | null>(null)
  useEffect(() => { api.history().then(setItems).catch((e) => setErr(e.message)) }, [])
  return (
    <main className="mx-auto max-w-3xl px-4 py-10">
      <h1 className="text-3xl font-extrabold text-white">Interview history</h1>
      <div className="mt-6 space-y-3"><ErrorBanner message={err} />
        {!items && !err && <div className="grid place-items-center py-16"><Spinner className="h-7 w-7 text-brand-violet" /></div>}
        {items?.length === 0 && <div className="card p-8 text-center text-slate-400">No interviews yet. <Link to="/upload" className="text-fuchsia-300 underline">Start your first one.</Link></div>}
        {items?.map((h) => (
          <Link key={h.session_id} to={h.status === 'completed' ? `/report/${h.session_id}` : `/interview/${h.session_id}`} className="card flex items-center gap-4 p-4 transition hover:bg-white/[0.07]">
            <div className="grid h-14 w-14 shrink-0 place-items-center rounded-full bg-gradient-to-br from-brand-violet/30 to-fuchsia-500/30 text-lg font-extrabold text-white">{h.overall_score != null ? Math.round(h.overall_score) : '–'}</div>
            <div className="flex-1"><div className="font-semibold text-white">{h.role} · {h.category}</div><div className="text-xs text-slate-400">{new Date(h.started_at + 'Z').toLocaleString()} · {h.answered} answers</div></div>
            <span className={`chip ${h.status === 'completed' ? '!text-emerald-300' : '!text-amber-300'}`}>{h.status === 'completed' ? 'View report' : 'Resume'}</span>
          </Link>
        ))}
      </div>
    </main>
  )
}
