import { CheckCircle2, FileUp, RefreshCw } from 'lucide-react'
import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import ProfileEditor from '../components/ProfileEditor'
import { ErrorBanner, Spinner } from '../components/ui'
import { useApp } from '../context/AppContext'
import { api } from '../services/api'
import type { UploadResult } from '../types'

const MAX_MB = 8

export default function Upload() {
  const { profile, resumeId, setResume, setProfile } = useApp()
  const nav = useNavigate()
  const input = useRef<HTMLInputElement>(null)
  const [busy, setBusy] = useState<'upload' | 'save' | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [info, setInfo] = useState<UploadResult | null>(null)
  const [drag, setDrag] = useState(false)

  async function handle(file?: File) {
    if (!file) return
    const ext = file.name.split('.').pop()?.toLowerCase()
    if (!['pdf', 'docx'].includes(ext || '')) return setError('Please choose a PDF (or DOCX) file.')
    if (file.size > MAX_MB * 1024 * 1024) return setError(`That file is larger than ${MAX_MB} MB.`)
    if (file.size === 0) return setError('That file is empty.')
    setError(null); setBusy('upload')
    try { const r = await api.uploadResume(file); setInfo(r); setResume(r.resume_id, r.profile) } catch (e) { setError((e as Error).message) } finally { setBusy(null) }
  }
  async function confirm() {
    if (!profile || resumeId == null) return
    setBusy('save'); setError(null)
    try { const r = await api.saveProfile(resumeId, profile); setProfile(r.profile as typeof profile); nav('/configure') } catch (e) { setError((e as Error).message) } finally { setBusy(null) }
  }

  return (
    <main className="mx-auto max-w-3xl px-4 py-10">
      <h1 className="text-3xl font-extrabold text-white">Your resume</h1>
      <p className="mt-2 text-slate-400">Upload a text-based PDF. We extract your skills, internships and projects. You can correct anything before the interview.</p>
      <div className="mt-6 space-y-5">
        <ErrorBanner message={error} onClose={() => setError(null)} />
        {!profile || busy === 'upload' ? (
          <div role="button" tabIndex={0} aria-label="Upload resume" onClick={() => input.current?.click()} onKeyDown={(e) => e.key === 'Enter' && input.current?.click()}
            onDragOver={(e) => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)} onDrop={(e) => { e.preventDefault(); setDrag(false); handle(e.dataTransfer.files[0]) }}
            className={`card grid cursor-pointer place-items-center gap-3 border-dashed p-12 text-center transition ${drag ? 'border-brand-violet bg-brand-violet/10' : ''}`}>
            {busy === 'upload' ? <><Spinner className="h-8 w-8 text-brand-violet" /><p className="font-semibold text-white">Extracting text, entities and skills…</p><p className="text-xs text-slate-400">PDF text, tokenisation, spaCy NER, skills dictionary</p></>
              : <><FileUp className="h-9 w-9 text-brand-violet" /><p className="font-semibold text-white">Drop your resume here or click to browse</p><p className="text-xs text-slate-400">PDF or DOCX, up to {MAX_MB} MB. Scanned images are not supported.</p></>}
            <input ref={input} type="file" accept=".pdf,.docx" className="hidden" onChange={(e) => handle(e.target.files?.[0])} />
          </div>
        ) : (
          <>
            <div className="card flex flex-wrap items-center justify-between gap-3 p-4">
              <p className="flex items-center gap-2 text-sm text-emerald-300"><CheckCircle2 className="h-4 w-4" />{info ? `${info.filename}: ${info.stats.pages} page(s), ${info.stats.sentences} sentences, ${info.stats.tokens} tokens analysed` : 'Resume loaded from this session'}</p>
              <button className="btn-ghost !px-3 !py-2 text-xs" onClick={() => { setInfo(null); setProfile(null as never); input.current?.click() }}><RefreshCw className="h-3.5 w-3.5" />Use another file</button>
              <input ref={input} type="file" accept=".pdf,.docx" className="hidden" onChange={(e) => handle(e.target.files?.[0])} />
            </div>
            {info?.warnings.map((w) => <div key={w} className="rounded-xl border border-amber-400/30 bg-amber-400/10 p-3 text-sm text-amber-200">{w}</div>)}
            <p className="text-sm text-slate-400">Review what was extracted. This is what your interview questions are built from.</p>
            <ProfileEditor profile={profile} onChange={setProfile} />
            <div className="sticky bottom-4 flex justify-end"><button className="btn-primary px-7 py-3.5" onClick={confirm} disabled={busy === 'save'}>{busy === 'save' && <Spinner className="h-4 w-4" />}Confirm profile and continue</button></div>
          </>
        )}
      </div>
    </main>
  )
}
