import type { AnswerResult, Health, HistoryItem, InterviewConfig, Profile, Progress, Question, Report, UploadResult } from '../types'

const BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? ''

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) { super(message); this.status = status }
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try { res = await fetch(`${BASE}${path}`, init) } catch { throw new ApiError('Cannot reach the server. Is the backend running on port 8000?', 0) }
  if (!res.ok) {
    let msg = `Request failed (${res.status})`
    try { const j = await res.json(); msg = j?.error?.message ?? j?.detail ?? msg } catch { /* keep default */ }
    throw new ApiError(msg, res.status)
  }
  return res.json() as Promise<T>
}
const json = (method: string, body: unknown): RequestInit => ({ method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })

export const api = {
  health: () => req<Health>('/api/health'),
  roles: () => req<{ roles: string[] }>('/api/interview/meta/options'),
  uploadResume: (file: File) => { const f = new FormData(); f.append('file', file); return req<UploadResult>('/api/resume/upload', { method: 'POST', body: f }) },
  saveProfile: (id: number, p: Profile) => req<{ profile: Profile }>(`/api/resume/${id}/profile`, json('PUT', p)),
  start: (resume_id: number, config: InterviewConfig) => req<{ session_id: string; question: Question; progress: Progress }>('/api/interview/start', json('POST', { resume_id, config })),
  question: (sid: string) => req<{ finished: boolean; question: Question | null; progress: Progress }>(`/api/interview/${sid}/question`),
  answer: (sid: string, answer: string, input_mode: 'text' | 'voice') => req<AnswerResult>(`/api/interview/${sid}/answer`, json('POST', { answer, input_mode })),
  finish: (sid: string) => req<{ finished: boolean }>(`/api/interview/${sid}/finish`, { method: 'POST' }),
  transcribe: (sid: string, blob: Blob) => { const f = new FormData(); f.append('audio', blob, 'answer.webm'); return req<{ text: string; duration_s: number }>(`/api/interview/${sid}/transcribe`, { method: 'POST', body: f }) },
  report: (sid: string) => req<{ session_id: string; started_at: string; report: Report }>(`/api/interview/${sid}/report`),
  history: () => req<HistoryItem[]>('/api/interview/history'),
}
