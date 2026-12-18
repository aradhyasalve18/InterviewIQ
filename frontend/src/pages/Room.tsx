import { ArrowRight, CheckCircle2, Clock, Mic, Send, Square, Volume2, VolumeX } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import { Difficulty, ErrorBanner, Orb, Spinner, fmtTime } from '../components/ui'
import { useRecorder } from '../hooks/useRecorder'
import { useSpeech } from '../hooks/useSpeech'
import { api } from '../services/api'
import type { Progress, Question } from '../types'

type Phase = 'loading' | 'answering' | 'analyzing' | 'recorded'

export default function Room() {
  const { sid = '' } = useParams()
  const nav = useNavigate()
  const wantsVoice = (useLocation().state as { mode?: string } | null)?.mode === 'voice'
  const [phase, setPhase] = useState<Phase>('loading')
  const [q, setQ] = useState<Question | null>(null)
  const [next, setNext] = useState<Question | null>(null)
  const [finished, setFinished] = useState(false)
  const [prog, setProg] = useState<Progress | null>(null)
  const [remaining, setRemaining] = useState(0)
  const [text, setText] = useState('')
  const [viaVoice, setViaVoice] = useState(false)
  const [transcribing, setTranscribing] = useState(false)
  const [note, setNote] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const area = useRef<HTMLTextAreaElement>(null)
  const tts = useSpeech()

  const onAudio = useCallback(async (blob: Blob) => {
    setTranscribing(true); setError(null); setNote(null)
    try {
      const r = await api.transcribe(sid, blob)
      setText((t) => (t ? t + ' ' : '') + r.text); setViaVoice(true); setNote('Transcribed locally. Check the text and edit it before you submit.')
      area.current?.focus()
    } catch (e) { setError((e as Error).message + ' You can type your answer instead.') } finally { setTranscribing(false) }
  }, [sid])
  const rec = useRecorder(onAudio)

  useEffect(() => {
    api.question(sid).then((r) => {
      setProg(r.progress); setRemaining(r.progress.remaining_s)
      if (r.finished || !r.question) { nav(`/report/${sid}`, { replace: true }); return }
      setQ(r.question); setPhase('answering')
    }).catch((e) => setError(e.message))
  }, [sid, nav])
  useEffect(() => { const t = setInterval(() => setRemaining((s) => Math.max(0, s - 1)), 1000); return () => clearInterval(t) }, [])
  useEffect(() => { if (q && tts.supported && wantsVoice) tts.speak(q.text) }, [q?.key]) // eslint-disable-line react-hooks/exhaustive-deps

  async function submit() {
    if (!text.trim()) return setError('Write or record an answer first.')
    setPhase('analyzing'); setError(null); tts.cancel()
    try {
      const r = await api.answer(sid, text.trim(), viaVoice ? 'voice' : 'text')
      setProg(r.progress); setFinished(r.finished); setNext(r.next_question); setPhase('recorded')
    } catch (e) { setError((e as Error).message); setPhase('answering') }
  }
  function goNext() {
    if (finished || !next) return nav(`/report/${sid}`)
    setQ(next); setNext(null); setText(''); setViaVoice(false); setNote(null); setPhase('answering')
  }
  async function endEarly() {
    if (!confirm('End the interview now and see your report?')) return
    try { await api.finish(sid); nav(`/report/${sid}`) } catch (e) { setError((e as Error).message) }
  }

  const pct = prog ? (prog.answered / prog.total) * 100 : 0
  const busy = phase === 'analyzing'
  return (
    <main className="mx-auto flex min-h-screen max-w-3xl flex-col px-4 py-5">
      <header className="flex items-center justify-between gap-3 text-sm">
        <button onClick={endEarly} className="text-slate-400 hover:text-white">End interview</button>
        <span className="font-semibold text-white">{prog ? `Question ${Math.min(prog.answered + (phase === 'recorded' ? 0 : 1), prog.total)} of ${prog.total}` : ''}</span>
        <span className="flex items-center gap-1.5 text-slate-300" aria-label="Time remaining"><Clock className="h-4 w-4" />{fmtTime(remaining)}</span>
      </header>
      <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-white/10" role="progressbar" aria-valuenow={Math.round(pct)} aria-valuemin={0} aria-valuemax={100}><div className="h-full rounded-full bg-gradient-to-r from-brand-violet to-fuchsia-500 transition-all" style={{ width: `${pct}%` }} /></div>

      <div className="flex flex-1 flex-col justify-center gap-6 py-6">
        <ErrorBanner message={error} onClose={() => setError(null)} />
        {phase === 'loading' && !error && <div className="grid place-items-center py-24"><Spinner className="h-8 w-8 text-brand-violet" /></div>}

        {q && phase !== 'loading' && (
          <>
            <div className="flex flex-col items-center gap-5 text-center">
              <Orb size={96} live={rec.recording || busy} />
              <div className="flex flex-wrap items-center justify-center gap-2">
                <span className="chip">{q.category === 'Resume' ? 'From your resume' : q.category}</span><span className="chip">{q.topic}</span><Difficulty level={q.difficulty} />
              </div>
              <h1 className="text-2xl font-bold leading-snug text-white sm:text-3xl" aria-live="polite">{q.text}</h1>
              <p className="text-xs text-slate-500">{q.context}</p>
              {tts.supported && <button className="btn-ghost !px-3.5 !py-2 text-xs" onClick={() => (tts.speaking ? tts.cancel() : tts.speak(q.text))}>{tts.speaking ? <><VolumeX className="h-4 w-4" />Stop</> : <><Volume2 className="h-4 w-4" />Read aloud</>}</button>}
            </div>

            {phase === 'recorded' ? (
              <div className="card flex flex-col items-center gap-4 p-6 text-center">
                <CheckCircle2 className="h-8 w-8 text-emerald-400" />
                <p className="font-semibold text-white">Answer recorded</p><p className="text-sm text-slate-400">Your detailed feedback appears in the report when the interview ends.</p>
                <button className="btn-primary px-7 py-3" onClick={goNext} autoFocus>{finished || !next ? 'View my report' : 'Next question'}<ArrowRight className="h-4 w-4" /></button>
              </div>
            ) : (
              <div className="card p-4 sm:p-5">
                <label htmlFor="ans" className="sr-only">Your answer</label>
                <textarea id="ans" ref={area} value={text} onChange={(e) => setText(e.target.value)} disabled={busy || rec.recording} rows={6} maxLength={4000}
                  placeholder={rec.recording ? 'Listening… press stop when you are done.' : 'Type your answer here, or use the microphone.'} className="input resize-y !bg-transparent" />
                {note && <p className="mt-2 text-xs text-cyan-300">{note}</p>}
                {(rec.error) && <p className="mt-2 text-xs text-amber-300">{rec.error}</p>}
                <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-3">
                    <div className="relative">
                      {rec.recording && <span className="mic-ring absolute inset-0 rounded-full bg-fuchsia-500/50" aria-hidden />}
                      <button aria-label={rec.recording ? 'Stop recording' : 'Start recording'} onClick={rec.recording ? rec.stop : rec.start} disabled={busy || transcribing || !rec.supported}
                        className={`relative grid h-14 w-14 place-items-center rounded-full text-white shadow-glow transition disabled:opacity-40 ${rec.recording ? 'bg-rose-500' : 'bg-gradient-to-br from-brand-violet to-fuchsia-500 hover:brightness-110'}`}>
                        {rec.recording ? <Square className="h-5 w-5 fill-current" /> : <Mic className="h-6 w-6" />}
                      </button>
                    </div>
                    <div className="text-xs text-slate-400" role="status">
                      {rec.recording ? <span className="text-rose-300">Recording {fmtTime(rec.seconds)}</span> : transcribing ? <span className="flex items-center gap-1.5 text-cyan-300"><Spinner className="h-3.5 w-3.5" />Transcribing locally…</span> : rec.supported ? 'Tap to speak' : 'Microphone not available: type instead'}
                    </div>
                  </div>
                  <button className="btn-primary px-6 py-3" onClick={submit} disabled={busy || rec.recording || transcribing || !text.trim()}>
                    {busy ? <><Spinner className="h-4 w-4" />Analysing your answer…</> : <>Submit answer<Send className="h-4 w-4" /></>}
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </main>
  )
}
