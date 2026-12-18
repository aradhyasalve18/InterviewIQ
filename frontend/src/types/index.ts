export interface Experience { organization: string; role: string; duration?: string; description: string; technologies: string[]; is_internship: boolean }
export interface Project { name: string; description: string; technologies: string[] }
export interface Education { degree: string; institution: string; year: string }
export interface Profile {
  name: string; email: string; phone?: string; links?: string[]; education: Education[]; skills: string[]
  experience: Experience[]; projects: Project[]; certifications: string[]; summary?: string; [k: string]: unknown
}
export interface UploadResult { resume_id: number; filename: string; profile: Profile; warnings: string[]; stats: { pages: number; characters: number; sentences: number; tokens: number; spacy_model: string; sections_found: string[] } }
export interface InterviewConfig { target_role: string; category: 'technical' | 'hr' | 'mixed'; difficulty: 'Easy' | 'Medium' | 'Hard' | 'Adaptive'; duration_minutes: number; num_questions: number; answer_mode: 'text' | 'voice' }
export interface Question { key: string; text: string; topic: string; subtopic: string; difficulty: 'Easy' | 'Medium' | 'Hard'; category: string; source: string; context: string }
export interface Progress { answered: number; total: number; elapsed_s: number; duration_s: number; remaining_s: number; difficulty_level: string }
export interface AnswerResult { accepted: boolean; finished: boolean; next_question: Question | null; progress: Progress }
export interface AnswerDetail {
  seq: number; question: string; topic: string; category: string; difficulty: string; why_asked: string; answer: string; score: number; predicted_relevance: string
  probabilities: Record<string, number>; similarity: number; concept_coverage: number; matched_concepts: string[]; missed_concepts: string[]; components: Record<string, number>
  communication: { word_count: number; sentence_count: number; filler_count: number; repetition_ratio: number; readability_flesch: number; avg_sentence_length: number }
  formula_lines: string[]; reference_answer: string; explanation: string; misconceptions: string[]; feedback: string[]
}
export interface Report {
  overall_score: number; answered: number; duration_s: number; note?: string; components: Record<string, number>; technical_knowledge: number | null; hr_score: number | null; resume_knowledge: number | null
  topics: { topic: string; score: number; questions: number }[]; strong_topics: string[]; weak_topics: string[]; most_missed_concepts: [string, number][]
  timeline: { seq: number; score: number; difficulty: string; topic: string }[]
  communication_summary: { avg_words: number; avg_fillers: number; avg_repetition: number; avg_readability: number; note: string }
  answers: AnswerDetail[]; recommended: { question_id: string; question: string; topic: string; difficulty: string; why: string }[]
  scoring: { formula: string; weights: Record<string, number>; definitions: Record<string, string>; thresholds: Record<string, number> }; disclaimer: string
}
export interface HistoryItem { session_id: string; started_at: string; status: string; overall_score: number | null; role: string; category: string; answered: number; candidate: string }
export interface Health { status: string; model_loaded: boolean; model?: string; test_macro_f1?: number; spacy_model: string; questions: number; speech: { library_installed: boolean; model_cached: boolean } }
