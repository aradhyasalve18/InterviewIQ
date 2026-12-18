import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import type { InterviewConfig, Profile } from '../types'

interface Ctx {
  resumeId: number | null; profile: Profile | null; config: InterviewConfig
  setResume: (id: number, p: Profile) => void; setProfile: (p: Profile) => void; setConfig: (c: InterviewConfig) => void
}
const defaultConfig: InterviewConfig = { target_role: 'Full Stack Developer', category: 'mixed', difficulty: 'Adaptive', duration_minutes: 30, num_questions: 10, answer_mode: 'text' }
const C = createContext<Ctx | null>(null)

export function AppProvider({ children }: { children: ReactNode }) {
  const saved = JSON.parse(sessionStorage.getItem('aic') || 'null')
  const [resumeId, setId] = useState<number | null>(saved?.resumeId ?? null)
  const [profile, setProfile] = useState<Profile | null>(saved?.profile ?? null)
  const [config, setConfig] = useState<InterviewConfig>(saved?.config ?? defaultConfig)
  useEffect(() => { sessionStorage.setItem('aic', JSON.stringify({ resumeId, profile, config })) }, [resumeId, profile, config])
  return <C.Provider value={{ resumeId, profile, config, setResume: (id, p) => { setId(id); setProfile(p) }, setProfile, setConfig }}>{children}</C.Provider>
}
export const useApp = () => { const c = useContext(C); if (!c) throw new Error('AppProvider missing'); return c }
