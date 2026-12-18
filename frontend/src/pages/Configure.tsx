import { useEffect, useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { ErrorBanner, Section, Spinner } from '../components/ui'
import { useApp } from '../context/AppContext'
import { api } from '../services/api'
import type { InterviewConfig } from '../types'

function Seg<T extends string>({ value, options, onChange, label }: { value: T; options: { v: T; t: string; d?: string }[]; onChange: (v: T) => void; label: string }) {
  return (
    <div role="radiogroup" aria-label={label} className="grid gap-2 sm:grid-cols-[repeat(auto-fit,minmax(130px,1fr))]">
      {options.map((o) => (
        <button key={o.v} role="radio" aria-checked={value === o.v} onClick={() => onChange(o.v)}
          className={`rounded-xl border px-3.5 py-3 text-left text-sm transition ${value === o.v ? 'border-brand-violet bg-brand-violet/15 text-white' : 'border-white/10 bg-white/[0.03] text-slate-300 hover:bg-white/[0.07]'}`}>
          <div className="font-semibold">{o.t}</div>{o.d && <div className="mt-0.5 text-xs text-slate-400">{o.d}</div>}
        </button>
      ))}
    </div>
  )
}

export default function Configure() {
  const { resumeId, config, setConfig } = useApp()
  const nav = useNavigate()
  const [roles, setRoles] = useState<string[]>([config.target_role])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => { api.roles().then((r) => setRoles(r.roles)).catch(() => undefined) }, [])
  if (resumeId == null) return <Navigate to="/upload" replace />
  const up = (p: Partial<InterviewConfig>) => setConfig({ ...config, ...p })

  async function start() {
    setBusy(true); setError(null)
    try { const r = await api.start(resumeId!, config); nav(`/interview/${r.session_id}`, { state: { mode: config.answer_mode } }) } catch (e) { setError((e as Error).message); setBusy(false) }
  }
  return (
    <main className="mx-auto max-w-3xl px-4 py-10">
      <h1 className="text-3xl font-extrabold text-white">Set up your interview</h1>
      <p className="mt-2 text-slate-400">Choose how the session runs. Questions still adapt to your resume and answers.</p>
      <div className="mt-6 space-y-5">
        <ErrorBanner message={error} onClose={() => setError(null)} />
        <Section title="Target role">
          <select aria-label="Target role" className="input" value={config.target_role} onChange={(e) => up({ target_role: e.target.value })}>{roles.map((r) => <option key={r}>{r}</option>)}</select>
        </Section>
        <Section title="Interview type"><Seg label="Interview type" value={config.category} onChange={(v) => up({ category: v })} options={[{ v: 'mixed', t: 'Mixed', d: 'Technical plus behavioural' }, { v: 'technical', t: 'Technical', d: 'Resume and concepts' }, { v: 'hr', t: 'HR', d: 'Behavioural questions' }]} /></Section>
        <Section title="Starting difficulty"><Seg label="Difficulty" value={config.difficulty} onChange={(v) => up({ difficulty: v })} options={[{ v: 'Adaptive', t: 'Adaptive', d: 'Starts medium' }, { v: 'Easy', t: 'Easy' }, { v: 'Medium', t: 'Medium' }, { v: 'Hard', t: 'Hard' }]} /></Section>
        <Section title="Length">
          <div className="grid gap-6 sm:grid-cols-2">
            <div><label className="label" htmlFor="nq">Number of questions: <b className="text-white">{config.num_questions}</b></label><input id="nq" type="range" min={3} max={20} value={config.num_questions} onChange={(e) => up({ num_questions: +e.target.value })} className="w-full accent-fuchsia-500" /></div>
            <div><label className="label" htmlFor="dm">Time limit: <b className="text-white">{config.duration_minutes} min</b></label><input id="dm" type="range" min={5} max={60} step={5} value={config.duration_minutes} onChange={(e) => up({ duration_minutes: +e.target.value })} className="w-full accent-fuchsia-500" /></div>
          </div>
        </Section>
        <Section title="How will you answer?"><Seg label="Answer mode" value={config.answer_mode} onChange={(v) => up({ answer_mode: v })} options={[{ v: 'text', t: 'Type', d: 'Always available' }, { v: 'voice', t: 'Speak', d: 'Local speech-to-text, editable before submit' }]} /></Section>
        <div className="flex justify-end"><button className="btn-primary px-8 py-3.5" onClick={start} disabled={busy}>{busy && <Spinner className="h-4 w-4" />}Begin interview</button></div>
      </div>
    </main>
  )
}
