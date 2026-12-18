import { BarChart3, BrainCircuit, FileText, Mic, Route, ShieldCheck } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Orb } from '../components/ui'
import { api } from '../services/api'
import type { Health } from '../types'

const steps = [
  ['Upload your resume', 'The PDF is read locally. spaCy and a custom skills dictionary pull out your internships, projects and technologies.'],
  ['Confirm your profile', 'Fix anything the parser got wrong before the interview starts.'],
  ['Answer one question at a time', 'Type or speak. Each answer decides the next question and its difficulty.'],
  ['Read your report', 'See which concepts you covered, which you missed, and what to practise next.'],
]
const features = [
  [Route, 'Adaptive questioning', 'The next question is chosen by a transparent scoring formula using your resume, your last answer and the question graph.'],
  [BrainCircuit, 'Trained classifier', 'A scikit-learn model rates relevance. Concept coverage and TF-IDF similarity are reported separately.'],
  [Mic, 'Local voice answers', 'Faster-Whisper runs on your machine. Typing always works as a fallback.'],
  [FileText, 'Resume-aware', 'Questions refer to your actual internship, project and tools.'],
  [BarChart3, 'Explainable scores', 'Every score shows its formula, so you can see why it was given.'],
  [ShieldCheck, 'No cloud AI', 'No external generative AI APIs. Your resume stays on your computer.'],
] as const

export default function Landing() {
  const [h, setH] = useState<Health | null>(null)
  const [down, setDown] = useState(false)
  useEffect(() => { api.health().then(setH).catch(() => setDown(true)) }, [])
  return (
    <main className="mx-auto max-w-6xl px-4 pb-20">
      <section className="grid items-center gap-10 py-14 md:grid-cols-[1.2fr_1fr] md:py-20">
        <div>
          <h1 className="text-4xl font-extrabold leading-tight text-white sm:text-5xl">An interviewer that reads your resume and listens to your answers.</h1>
          <p className="mt-5 max-w-xl text-lg text-slate-400">Practise with one question at a time. The next question depends on what you just said, and the difficulty follows how you are doing.</p>
          <div className="mt-8 flex flex-wrap gap-3"><Link to="/upload" className="btn-primary px-6 py-3.5">Start interview</Link><Link to="/history" className="btn-ghost px-6 py-3.5">Past interviews</Link></div>
          <p className="mt-5 text-xs text-slate-500" role="status">
            {down ? 'Backend is offline. Start it with: uvicorn app.main:app --reload' : h ? (h.model_loaded ? `Classifier loaded (${h.model}, held-out macro F1 ${h.test_macro_f1}). ${h.speech.model_cached ? 'Voice ready.' : 'Voice model not downloaded: typing mode works.'}` : 'Classifier missing. Run: python training/train_model.py') : 'Checking backend…'}
          </p>
        </div>
        <div className="relative mx-auto grid place-items-center"><Orb size={260} /><div className="card absolute -bottom-6 left-0 max-w-[15rem] p-3.5 text-sm text-slate-200 shadow-glow">“You mentioned the frontend. What was your specific contribution?”</div></div>
      </section>

      <section className="py-10"><h2 className="mb-6 text-2xl font-bold text-white">How it works</h2>
        <ol className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{steps.map(([t, d], i) => <li key={t} className="card p-5"><div className="mb-3 grid h-8 w-8 place-items-center rounded-full bg-brand-violet/20 text-sm font-bold text-violet-300">{i + 1}</div><h3 className="font-semibold text-white">{t}</h3><p className="mt-1.5 text-sm text-slate-400">{d}</p></li>)}</ol>
      </section>

      <section className="py-10"><h2 className="mb-6 text-2xl font-bold text-white">What is inside</h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{features.map(([Icon, t, d]) => <div key={t} className="card p-5"><Icon className="mb-3 h-5 w-5 text-fuchsia-400" /><h3 className="font-semibold text-white">{t}</h3><p className="mt-1.5 text-sm text-slate-400">{d}</p></div>)}</div>
      </section>
    </main>
  )
}
