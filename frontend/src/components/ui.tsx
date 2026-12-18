import { AlertTriangle, Loader2, X } from 'lucide-react'
import { useState, type ReactNode } from 'react'

export const Spinner = ({ className = '' }: { className?: string }) => <Loader2 className={`animate-spin ${className}`} aria-hidden />

export function ErrorBanner({ message, onClose }: { message: string | null; onClose?: () => void }) {
  if (!message) return null
  return (
    <div role="alert" className="flex items-start gap-3 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3.5 text-sm text-rose-200">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" /><p className="flex-1">{message}</p>
      {onClose && <button onClick={onClose} aria-label="Dismiss"><X className="h-4 w-4" /></button>}
    </div>
  )
}

export function Orb({ size = 160, live = false }: { size?: number; live?: boolean }) {
  return <div className={`orb ${live ? 'live' : ''}`} style={{ width: size, height: size }} aria-hidden />
}

export function ScoreRing({ value, size = 150, label }: { value: number; size?: number; label?: string }) {
  const r = size / 2 - 10, c = 2 * Math.PI * r, off = c * (1 - Math.max(0, Math.min(100, value)) / 100)
  return (
    <div className="relative" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <defs><linearGradient id="ring" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#22d3ee" /><stop offset="1" stopColor="#d946ef" /></linearGradient></defs>
        <circle cx={size / 2} cy={size / 2} r={r} stroke="rgba(255,255,255,.08)" strokeWidth="10" fill="none" />
        <circle cx={size / 2} cy={size / 2} r={r} stroke="url(#ring)" strokeWidth="10" fill="none" strokeLinecap="round" strokeDasharray={c} strokeDashoffset={off} />
      </svg>
      <div className="absolute inset-0 grid place-items-center text-center"><div><div className="text-4xl font-extrabold text-white">{Math.round(value)}</div>{label && <div className="text-xs text-slate-400">{label}</div>}</div></div>
    </div>
  )
}

export function Bar({ value, color = 'from-brand-violet to-fuchsia-500' }: { value: number; color?: string }) {
  return <div className="h-2 w-full overflow-hidden rounded-full bg-white/10"><div className={`h-full rounded-full bg-gradient-to-r ${color}`} style={{ width: `${Math.max(2, Math.min(100, value))}%` }} /></div>
}

export function Chips({ items, onRemove, onAdd, placeholder = 'Add…' }: { items: string[]; onRemove?: (i: number) => void; onAdd?: (v: string) => void; placeholder?: string }) {
  const [v, setV] = useState('')
  return (
    <div className="flex flex-wrap items-center gap-2">
      {items.map((s, i) => (
        <span key={s + i} className="chip">{s}{onRemove && <button aria-label={`Remove ${s}`} onClick={() => onRemove(i)} className="text-slate-500 hover:text-rose-300"><X className="h-3 w-3" /></button>}</span>
      ))}
      {onAdd && (
        <input value={v} onChange={(e) => setV(e.target.value)} placeholder={placeholder} aria-label={placeholder} className="w-28 rounded-full border border-dashed border-white/20 bg-transparent px-3 py-1 text-xs placeholder:text-slate-500 focus:border-brand-violet focus:outline-none"
          onKeyDown={(e) => { if (e.key === 'Enter' && v.trim()) { e.preventDefault(); onAdd(v.trim()); setV('') } }} onBlur={() => { if (v.trim()) { onAdd(v.trim()); setV('') } }} />
      )}
    </div>
  )
}

export const Section = ({ title, children, right }: { title: string; children: ReactNode; right?: ReactNode }) => (
  <section className="card p-5 sm:p-6"><div className="mb-4 flex items-center justify-between gap-3"><h2 className="text-base font-bold text-white">{title}</h2>{right}</div>{children}</section>
)

export const Difficulty = ({ level }: { level: string }) => {
  const n = { Easy: 1, Medium: 2, Hard: 3 }[level] ?? 2
  return <span className="chip" title={`Difficulty: ${level}`}><span className="flex gap-0.5">{[1, 2, 3].map((i) => <span key={i} className={`h-1.5 w-3 rounded-full ${i <= n ? 'bg-fuchsia-400' : 'bg-white/15'}`} />)}</span>{level}</span>
}

export const fmtTime = (s: number) => `${Math.floor(s / 60).toString().padStart(2, '0')}:${(s % 60).toString().padStart(2, '0')}`
