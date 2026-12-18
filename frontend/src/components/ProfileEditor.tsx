import { Briefcase, FolderGit2, Plus, Trash2 } from 'lucide-react'
import type { Profile } from '../types'
import { Chips, Section } from './ui'

export default function ProfileEditor({ profile, onChange }: { profile: Profile; onChange: (p: Profile) => void }) {
  const set = (patch: Partial<Profile>) => onChange({ ...profile, ...patch })
  const upExp = (i: number, patch: object) => set({ experience: profile.experience.map((e, k) => (k === i ? { ...e, ...patch } : e)) })
  const upPrj = (i: number, patch: object) => set({ projects: profile.projects.map((e, k) => (k === i ? { ...e, ...patch } : e)) })
  return (
    <div className="space-y-5">
      <Section title="Candidate">
        <div className="grid gap-3 sm:grid-cols-2">
          <div><label className="label" htmlFor="pn">Name</label><input id="pn" className="input" value={profile.name} onChange={(e) => set({ name: e.target.value })} /></div>
          <div><label className="label" htmlFor="pe">Email</label><input id="pe" className="input" value={profile.email} onChange={(e) => set({ email: e.target.value })} /></div>
        </div>
        {profile.education?.[0] && <p className="mt-3 text-xs text-slate-400">Education detected: {profile.education.map((e) => [e.degree, e.institution, e.year].filter(Boolean).join(', ')).join(' | ')}</p>}
      </Section>

      <Section title={`Skills (${profile.skills.length})`}>
        <Chips items={profile.skills} placeholder="Add skill" onAdd={(v) => set({ skills: [...profile.skills, v] })} onRemove={(i) => set({ skills: profile.skills.filter((_, k) => k !== i) })} />
      </Section>

      <Section title="Experience and internships" right={<button className="btn-ghost !px-3 !py-1.5 text-xs" onClick={() => set({ experience: [...profile.experience, { organization: '', role: '', description: '', technologies: [], is_internship: true }] })}><Plus className="h-3.5 w-3.5" />Add</button>}>
        {profile.experience.length === 0 && <p className="text-sm text-slate-400">Nothing detected. Add your internship so the interview can ask about it.</p>}
        <div className="space-y-4">
          {profile.experience.map((e, i) => (
            <div key={i} className="rounded-xl border border-white/10 bg-ink-900/50 p-4">
              <div className="mb-3 flex items-center justify-between"><span className="flex items-center gap-2 text-sm font-semibold text-white"><Briefcase className="h-4 w-4 text-brand-violet" />{e.role || 'Role'}</span>
                <button aria-label="Remove experience" onClick={() => set({ experience: profile.experience.filter((_, k) => k !== i) })} className="text-slate-500 hover:text-rose-300"><Trash2 className="h-4 w-4" /></button></div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div><label className="label">Organization</label><input className="input" value={e.organization} onChange={(ev) => upExp(i, { organization: ev.target.value })} /></div>
                <div><label className="label">Role</label><input className="input" value={e.role} onChange={(ev) => upExp(i, { role: ev.target.value })} /></div>
              </div>
              <label className="label mt-3">What you did</label><textarea className="input min-h-[70px]" value={e.description} onChange={(ev) => upExp(i, { description: ev.target.value })} />
              <label className="label mt-3">Technologies</label>
              <Chips items={e.technologies} placeholder="Add tech" onAdd={(v) => upExp(i, { technologies: [...e.technologies, v] })} onRemove={(k) => upExp(i, { technologies: e.technologies.filter((_, j) => j !== k) })} />
              <label className="mt-3 flex items-center gap-2 text-xs text-slate-300"><input type="checkbox" checked={e.is_internship} onChange={(ev) => upExp(i, { is_internship: ev.target.checked })} />This was an internship</label>
            </div>
          ))}
        </div>
      </Section>

      <Section title="Projects" right={<button className="btn-ghost !px-3 !py-1.5 text-xs" onClick={() => set({ projects: [...profile.projects, { name: 'New project', description: '', technologies: [] }] })}><Plus className="h-3.5 w-3.5" />Add</button>}>
        {profile.projects.length === 0 && <p className="text-sm text-slate-400">No projects detected. Add one to get project-based questions.</p>}
        <div className="space-y-4">
          {profile.projects.map((p, i) => (
            <div key={i} className="rounded-xl border border-white/10 bg-ink-900/50 p-4">
              <div className="mb-3 flex items-center justify-between"><span className="flex items-center gap-2 text-sm font-semibold text-white"><FolderGit2 className="h-4 w-4 text-fuchsia-400" />Project</span>
                <button aria-label="Remove project" onClick={() => set({ projects: profile.projects.filter((_, k) => k !== i) })} className="text-slate-500 hover:text-rose-300"><Trash2 className="h-4 w-4" /></button></div>
              <label className="label">Name</label><input className="input" value={p.name} onChange={(ev) => upPrj(i, { name: ev.target.value })} />
              <label className="label mt-3">Description</label><textarea className="input min-h-[60px]" value={p.description} onChange={(ev) => upPrj(i, { description: ev.target.value })} />
              <label className="label mt-3">Technologies</label>
              <Chips items={p.technologies} placeholder="Add tech" onAdd={(v) => upPrj(i, { technologies: [...p.technologies, v] })} onRemove={(k) => upPrj(i, { technologies: p.technologies.filter((_, j) => j !== k) })} />
            </div>
          ))}
        </div>
      </Section>

      <Section title="Certifications">
        <Chips items={profile.certifications} placeholder="Add certificate" onAdd={(v) => set({ certifications: [...profile.certifications, v] })} onRemove={(i) => set({ certifications: profile.certifications.filter((_, k) => k !== i) })} />
      </Section>
    </div>
  )
}
