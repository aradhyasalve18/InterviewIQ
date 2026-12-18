import { ChevronDown, Info } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Bar as LBar, BarChart, CartesianGrid, Line, LineChart, PolarAngleAxis, PolarGrid, Radar, RadarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Bar, Difficulty, ErrorBanner, Orb, ScoreRing, Section, Spinner, fmtTime } from '../components/ui'
import { api } from '../services/api'
import type { AnswerDetail, Report } from '../types'

const NAMES: Record<string, string> = { relevance: 'Relevance', concept_coverage: 'Concept coverage', similarity: 'Similarity', completeness: 'Completeness', communication: 'Communication' }
const tip = { contentStyle: { background: '#12122a', border: '1px solid rgba(255,255,255,.12)', borderRadius: 12, fontSize: 12 } }
const tone = (s: number) => (s >= 65 ? 'text-emerald-300' : s >= 40 ? 'text-amber-300' : 'text-rose-300')

function Answer({ a }: { a: AnswerDetail }) {
  const [open, setOpen] = useState(false)
  return (
    <div className="rounded-xl border border-white/10 bg-ink-900/50">
      <button className="flex w-full items-center gap-3 p-4 text-left" onClick={() => setOpen(!open)} aria-expanded={open}>
        <span className={`w-12 shrink-0 text-xl font-extrabold ${tone(a.score)}`}>{Math.round(a.score)}</span>
        <span className="flex-1"><span className="block text-sm font-semibold text-white">{a.seq}. {a.question}</span><span className="mt-1 flex flex-wrap gap-1.5"><span className="chip">{a.topic}</span><Difficulty level={a.difficulty} /><span className="chip">{a.predicted_relevance}</span></span></span>
        <ChevronDown className={`h-4 w-4 transition ${open ? 'rotate-180' : ''}`} />
      </button>
      {open && (
        <div className="space-y-4 border-t border-white/10 p-4 text-sm">
          <div><div className="label">Your answer</div><p className="text-slate-200">{a.answer}</p></div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div><div className="label">Covered</div><div className="flex flex-wrap gap-1.5">{a.matched_concepts.length ? a.matched_concepts.map((c) => <span key={c} className="chip !border-emerald-400/30 !text-emerald-300">{c}</span>) : <span className="text-xs text-slate-500">None detected</span>}</div></div>
            <div><div className="label">Missed</div><div className="flex flex-wrap gap-1.5">{a.missed_concepts.length ? a.missed_concepts.map((c) => <span key={c} className="chip !border-rose-400/30 !text-rose-300">{c}</span>) : <span className="text-xs text-slate-500">Nothing missed</span>}</div></div>
          </div>
          <ul className="list-disc space-y-1 pl-5 text-slate-300">{a.feedback.map((f) => <li key={f}>{f}</li>)}</ul>
          <div className="rounded-xl border border-white/10 p-3.5">
            <div className="label">How this score was made (kept separate on purpose)</div>
            <div className="grid gap-2 text-xs sm:grid-cols-2">
              <div>Machine-predicted relevance: <b className="text-white">{a.predicted_relevance}</b> ({Object.entries(a.probabilities).map(([k, v]) => `${k} ${Math.round(v * 100)}%`).join(', ')}). Classifier confidence is not a guarantee of correctness.</div>
              <div>Concept coverage: <b className="text-white">{a.concept_coverage}%</b> | TF-IDF similarity: <b className="text-white">{a.similarity}%</b></div>
              <div>Rule-based indicators: {a.communication.word_count} words, {a.communication.sentence_count} sentences, {a.communication.filler_count} fillers, repetition {Math.round(a.communication.repetition_ratio * 100)}%, readability {a.communication.readability_flesch}</div>
            </div>
            <ul className="mt-2 space-y-0.5 text-xs text-slate-400">{a.formula_lines.map((l) => <li key={l}>{l}</li>)}</ul>
          </div>
          {a.reference_answer && <div><div className="label">Reference answer</div><p className="text-slate-300">{a.reference_answer}</p>{a.misconceptions[0] && <p className="mt-1 text-xs text-slate-500">Common misconception: {a.misconceptions[0]}</p>}</div>}
          <p className="text-xs text-slate-500">Why this question: {a.why_asked}</p>
        </div>
      )}
    </div>
  )
}

export default function ReportPage() {
  const { sid = '' } = useParams()
  const [r, setR] = useState<Report | null>(null)
  const [err, setErr] = useState<string | null>(null)
  useEffect(() => { api.report(sid).then((x) => setR(x.report)).catch((e) => setErr(e.message)) }, [sid])
  if (err) return <main className="mx-auto max-w-3xl px-4 py-12"><ErrorBanner message={err} /><Link to="/history" className="btn-ghost mt-4">Back to history</Link></main>
  if (!r) return <div className="grid place-items-center py-32"><Spinner className="h-8 w-8 text-brand-violet" /></div>
  if (!r.answers.length) return <main className="mx-auto max-w-3xl px-4 py-12 text-center"><p className="text-slate-300">No answers were submitted in this interview.</p><Link to="/upload" className="btn-primary mt-5">Start a new interview</Link></main>
  const radar = Object.entries(r.components).map(([k, v]) => ({ k: NAMES[k] ?? k, v }))
  const level = r.overall_score >= 65 ? 'Strong practice session' : r.overall_score >= 40 ? 'Good start with clear gaps' : 'Plenty of room to grow'
  return (
    <main className="mx-auto max-w-5xl space-y-5 px-4 py-8">
      <div className="card flex flex-col items-center gap-6 p-6 sm:flex-row sm:p-8">
        <ScoreRing value={r.overall_score} label="Overall" />
        <div className="flex-1 text-center sm:text-left">
          <h1 className="text-2xl font-extrabold text-white">{level}</h1>
          <p className="mt-1 text-sm text-slate-400">{r.answered} answers in {fmtTime(r.duration_s)}. This is practice feedback from NLP and a classifier trained on synthetic data, not a measure of your ability.</p>
          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            {[['Technical knowledge', r.technical_knowledge], ['Resume knowledge', r.resume_knowledge], ['HR answers', r.hr_score]].map(([t, v]) => (
              <div key={t as string}><div className="mb-1 flex justify-between text-xs text-slate-400"><span>{t}</span><span>{v == null ? 'n/a' : Math.round(v as number)}</span></div>{v != null && <Bar value={v as number} />}</div>
            ))}
          </div>
        </div>
        <div className="hidden lg:block"><Orb size={90} /></div>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Section title="Score components">
          <div className="h-64"><ResponsiveContainer><RadarChart data={radar} outerRadius="72%"><PolarGrid stroke="rgba(255,255,255,.12)" /><PolarAngleAxis dataKey="k" tick={{ fill: '#94a3b8', fontSize: 11 }} /><Radar dataKey="v" stroke="#d946ef" fill="#7c5cff" fillOpacity={0.45} /><Tooltip {...tip} /></RadarChart></ResponsiveContainer></div>
        </Section>
        <Section title="Score by topic">
          <div className="h-64"><ResponsiveContainer><BarChart data={r.topics} layout="vertical" margin={{ left: 10 }}><CartesianGrid stroke="rgba(255,255,255,.06)" horizontal={false} /><XAxis type="number" domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 11 }} /><YAxis type="category" dataKey="topic" width={96} tick={{ fill: '#cbd5e1', fontSize: 11 }} /><Tooltip {...tip} /><LBar dataKey="score" fill="#7c5cff" radius={[0, 6, 6, 0]} /></BarChart></ResponsiveContainer></div>
        </Section>
      </div>

      <Section title="Score and difficulty across the interview">
        <div className="h-56"><ResponsiveContainer><LineChart data={r.timeline}><CartesianGrid stroke="rgba(255,255,255,.06)" /><XAxis dataKey="seq" tick={{ fill: '#94a3b8', fontSize: 11 }} /><YAxis domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 11 }} /><Tooltip {...tip} formatter={(v, _n, p) => [`${v} (${(p.payload as { difficulty: string; topic: string }).difficulty}, ${(p.payload as { topic: string }).topic})`, 'Score']} /><Line type="monotone" dataKey="score" stroke="#22d3ee" strokeWidth={2.5} dot={{ r: 4, fill: '#d946ef' }} /></LineChart></ResponsiveContainer></div>
      </Section>

      <div className="grid gap-5 md:grid-cols-2">
        <Section title="Strong and weak topics">
          <div className="space-y-3 text-sm"><div><div className="label">Strong</div><div className="flex flex-wrap gap-1.5">{r.strong_topics.length ? r.strong_topics.map((t) => <span key={t} className="chip !border-emerald-400/30 !text-emerald-300">{t}</span>) : <span className="text-slate-500">None yet</span>}</div></div>
            <div><div className="label">Needs work</div><div className="flex flex-wrap gap-1.5">{r.weak_topics.length ? r.weak_topics.map((t) => <span key={t} className="chip !border-rose-400/30 !text-rose-300">{t}</span>) : <span className="text-slate-500">None</span>}</div></div>
            {r.most_missed_concepts.length > 0 && <div><div className="label">Concepts you missed most</div><div className="flex flex-wrap gap-1.5">{r.most_missed_concepts.map(([c, n]) => <span key={c} className="chip">{c} x{n}</span>)}</div></div>}</div>
        </Section>
        <Section title="Communication indicators">
          <ul className="space-y-1.5 text-sm text-slate-300"><li>Average answer length: <b className="text-white">{r.communication_summary.avg_words} words</b></li><li>Filler words per answer: <b className="text-white">{r.communication_summary.avg_fillers}</b></li><li>Repetition: <b className="text-white">{Math.round(r.communication_summary.avg_repetition * 100)}%</b></li><li>Readability (Flesch): <b className="text-white">{r.communication_summary.avg_readability}</b></li></ul>
          <p className="mt-3 flex gap-2 text-xs text-slate-500"><Info className="h-4 w-4 shrink-0" />{r.communication_summary.note}</p>
        </Section>
      </div>

      <Section title={`Questions and feedback (${r.answers.length})`}><div className="space-y-3">{r.answers.map((a) => <Answer key={a.seq} a={a} />)}</div></Section>

      {r.recommended.length > 0 && <Section title="Recommended practice"><ul className="space-y-2">{r.recommended.map((p) => <li key={p.question_id} className="rounded-xl border border-white/10 bg-ink-900/50 p-3.5 text-sm"><div className="font-medium text-white">{p.question}</div><div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-400"><span className="chip">{p.topic}</span><Difficulty level={p.difficulty} />{p.why}</div></li>)}</ul></Section>}

      <Section title="How scores are calculated">
        <p className="rounded-lg bg-ink-900/60 p-3 font-mono text-xs text-cyan-200">{r.scoring.formula}</p>
        <ul className="mt-3 space-y-1 text-xs text-slate-400">{Object.entries(r.scoring.definitions).map(([k, v]) => <li key={k}><b className="text-slate-300">{NAMES[k]}</b>: {v}</li>)}</ul>
        <p className="mt-3 text-xs text-slate-500">{r.disclaimer}</p>
      </Section>
      <div className="flex justify-center gap-3 pb-6"><Link to="/configure" className="btn-primary px-6 py-3">Practise again</Link><Link to="/history" className="btn-ghost px-6 py-3">All interviews</Link></div>
    </main>
  )
}
