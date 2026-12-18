"""Adaptive interview engine: question-selection scoring + difficulty adaptation + safeguards.

Question Selection Score (per candidate question) =
    w.topic * TopicRelevance + w.resume * ResumeRelevance + w.prev_answer * PreviousAnswerRelevance
  + w.difficulty * DifficultySuitability + w.unasked * UnaskedBonus
  + graph bonuses (follow-up / foundation / clarification / mention / HR balance) - penalties (topic streak, follow-up depth)
All weights/thresholds live in app/config.py. No LLM is involved: only resume entities, extracted answer terms,
answer scores, the question graph and the interview state are used.
"""
import re
import time
from dataclasses import asdict, dataclass, field

from ..config import ROLE_TOPICS, SELECTION_WEIGHTS, THRESHOLDS, EngineThresholds, SelectionWeights
from ..nlp.skills import RELATED_TOPICS, SKILL_TO_TOPIC
from ml_common.bank import load_questions
from ml_common.text import phrase_tokens, stem

LV = {"Easy": 0, "Medium": 1, "Hard": 2}
LV_NAME = {0: "Easy", 1: "Medium", 2: "Hard"}


@dataclass
class InterviewState:
    config: dict
    threads: list = field(default_factory=list)
    profile_skills: list = field(default_factory=list)
    profile_topics: list = field(default_factory=list)
    project_topics: list = field(default_factory=list)
    asked: list = field(default_factory=list)
    records: list = field(default_factory=list)
    level: int = 1
    since_change: list = field(default_factory=list)
    current: dict | None = None
    thread_id: str | None = None
    thread_depth: int = 0
    topic_streak: int = 0
    last_topic: str | None = None
    last_template: str | None = None
    last_terms: list = field(default_factory=list)
    last_skills: list = field(default_factory=list)
    last_focus: str = ""
    implied_topics: list = field(default_factory=list)
    started_at: float = field(default_factory=time.time)
    finished: bool = False

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "InterviewState":
        return cls(**d)


def _topics_for(skills) -> list[str]:
    return list(dict.fromkeys(SKILL_TO_TOPIC[s] for s in skills if s in SKILL_TO_TOPIC))


class AdaptiveEngine:
    def __init__(self, w: SelectionWeights = SELECTION_WEIGHTS, t: EngineThresholds = THRESHOLDS):
        self.w, self.t = w, t
        qs = load_questions()
        self.static = [q for q in qs if not q.get("template")]
        self.templates = {q["question_id"]: q for q in qs if q.get("template")}
        self.by_id = {q["question_id"]: q for q in qs}
        self._kw = {q["question_id"]: {stem(x) for k in q["keywords"] for x in phrase_tokens(k)} for q in self.static}
        self.topic_vocab: dict[str, set] = {}
        for q in self.static:
            if q["category"] == "Technical":
                self.topic_vocab.setdefault(q["topic"], set()).update(self._kw[q["question_id"]])

    # ------------------------------------------------------------------ state
    def new_state(self, profile: dict, config: dict) -> InterviewState:
        threads = []
        exps = sorted(profile.get("experience", []), key=lambda e: not e.get("is_internship"))
        for i, e in enumerate(exps):
            if e.get("organization") or e.get("role"):
                threads.append({"id": f"exp{i}", "kind": "internship" if e.get("is_internship") else "work", "org": e.get("organization") or "your company",
                                "role": e.get("role", ""), "techs": e.get("technologies", [])})
        for i, p in enumerate(profile.get("projects", [])):
            if p.get("name"):
                threads.append({"id": f"prj{i}", "kind": "project", "name": p["name"], "techs": p.get("technologies", [])})
        for i, c in enumerate(profile.get("certifications", [])[:3]):
            threads.append({"id": f"cert{i}", "kind": "certification", "cert": c, "techs": []})
        skills = profile.get("skills", [])
        proj_skills = [s for p in profile.get("projects", []) for s in p.get("technologies", [])] + [s for e in profile.get("experience", []) for s in e.get("technologies", [])]
        level = {"Easy": 0, "Medium": 1, "Hard": 2}.get(config.get("difficulty"), 1)
        return InterviewState(config=config, threads=threads, profile_skills=skills, profile_topics=_topics_for(skills), project_topics=_topics_for(proj_skills), level=level)

    def should_finish(self, st: InterviewState) -> bool:
        c = st.config
        return st.finished or len(st.records) >= c["num_questions"] or (time.time() - st.started_at) >= c["duration_minutes"] * 60

    # ------------------------------------------------------------- candidates
    def _fill(self, tpl: dict, thread: dict, st: InterviewState) -> dict:
        kind = thread["kind"]
        ctx_label = f"your work at {thread['org']}" if kind in ("internship", "work") else f"the {thread.get('name', '')} project"
        tech = next((s for s in st.last_skills if s in thread["techs"]), None) or (thread["techs"][0] if thread["techs"] else (st.profile_skills[0] if st.profile_skills else "that technology"))
        focus = st.last_focus if st.thread_id == thread["id"] and st.last_focus else ""
        vals = {"org": thread.get("org", ""), "project": thread.get("name", ""), "context": ctx_label, "tech": tech, "cert": thread.get("cert", ""), "focus_lead": f"You mentioned {focus}. " if focus else ""}
        text = re.sub(r"\{(\w+)\}", lambda m: vals.get(m.group(1), m.group(0)), tpl["question"])
        q = {k: v for k, v in tpl.items() if k not in ("points",)}
        q.update({"question": text, "key": f"{tpl['question_id']}@{thread['id']}", "thread_id": thread["id"], "source": "resume", "template_id": tpl["question_id"],
                  "keywords": sorted(set(tpl["keywords"]) | {t.lower() for t in thread["techs"]})})
        return q

    def _candidates(self, st: InterviewState, strict=True) -> list[dict]:
        cat = st.config["category"]
        asked = set(st.asked)
        out = []
        for q in self.static:
            if q["question_id"] in asked:
                continue
            if cat == "technical" and q["category"] == "HR" or cat == "hr" and q["category"] != "HR":
                continue
            if strict and LV[q["difficulty"]] == 2 and q["category"] == "Technical" and not self._topic_passed(st, q["topic"]):
                continue
            out.append({**q, "key": q["question_id"], "source": "bank", "thread_id": None})
        for th in st.threads:
            for tid, tpl in self.templates.items():
                k = f"{tid}@{th['id']}"
                if k in asked:
                    continue
                req, role = tpl["requires"], tpl["role"]
                ok_kind = (req == "experience" and th["kind"] in ("internship", "work")) or (req == "project" and th["kind"] == "project") or \
                          (req == "certification" and th["kind"] == "certification") or (req == "thread" and th["kind"] in ("internship", "work", "project"))
                if not ok_kind:
                    continue
                opened = any(a.startswith(("RES_INT_001@", "RES_PRJ_001@")) and a.endswith("@" + th["id"]) for a in asked)
                if (role == "entry" and (opened and req != "certification")) or (role == "followup" and not opened):
                    continue
                out.append(self._fill(tpl, th, st))
        if st.topic_streak >= self.t.max_topic_streak:    # hard safeguard against getting stuck on one topic
            other = [c for c in out if c["source"] != "bank" or c["topic"] != st.last_topic]
            out = other or out
        return out

    def _topic_passed(self, st, topic) -> bool:
        return any(r["topic"] == topic and r["score"] >= self.t.prereq_min_score for r in st.records)

    # ---------------------------------------------------------------- scoring
    def _target_level(self, st: InterviewState) -> int:
        if not st.records:
            return st.level
        s = st.records[-1]["score"]
        adj = 1 if s >= self.t.strong else (-1 if s < self.t.weak else 0)
        return max(0, min(2, st.level + adj))

    def score_question(self, st: InterviewState, q: dict) -> tuple[float, dict]:
        w, t = self.w, self.t
        last = st.records[-1] if st.records else None
        role_topics = ROLE_TOPICS.get(st.config.get("target_role"), [])
        is_res, is_hr = q["source"] == "resume", q["category"] == "HR"
        terms = set(st.last_terms)
        # topic relevance
        if is_res:
            topic_rel = 1.0 if q["thread_id"] == st.thread_id else 0.7
        elif is_hr:
            topic_rel = 0.3
        else:
            topic_rel = 0.2 + (0.4 if q["topic"] in st.profile_topics else 0) + (0.2 if q["topic"] in role_topics else 0)
            if q["topic"] == st.last_topic:
                topic_rel += 0.2
            elif st.last_topic and q["topic"] in RELATED_TOPICS.get(st.last_topic, []):
                topic_rel += 0.1
            topic_rel = min(1.0, topic_rel)
        # resume relevance
        if is_res:
            idx = next((i for i, th in enumerate(st.threads) if th["id"] == q["thread_id"]), 0)
            resume_rel = max(0.5, 1.0 - 0.05 * idx)
        elif is_hr:
            resume_rel = 0.2
        else:
            resume_rel = 1.0 if q["topic"] in st.project_topics else 0.7 if q["topic"] in st.profile_topics else 0.3 if q["topic"] in role_topics else 0.0
        # previous-answer relevance (overlap between what the candidate just said and the question's concepts)
        if is_res:
            nxt = self.templates.get(st.last_template, {}).get("chain_next") if st.last_template else None
            prev_rel = 1.0 if (nxt == q["template_id"] and st.thread_id == q["thread_id"] and st.thread_depth <= 1) else 0.6 if q["thread_id"] == st.thread_id else 0.1
        elif is_hr:
            prev_rel = 0.0
        else:
            kw = self._kw.get(q["question_id"], set())
            prev_rel = min(1.0, len(kw & terms) / min(3, len(kw))) if kw and terms else 0.0
        diff_suit = 0.8 if is_res else 1 - abs(LV[q["difficulty"]] - self._target_level(st)) / 2
        asked_topics = {r["topic"] for r in st.records}
        unasked = 0.5 + (0.5 if q["topic"] not in asked_topics else 0)
        parts = {"topic_relevance": topic_rel, "resume_relevance": resume_rel, "previous_answer_relevance": prev_rel, "difficulty_suitability": diff_suit, "unasked_bonus": unasked}
        total = w.topic * topic_rel + w.resume * resume_rel + w.prev_answer * prev_rel + w.difficulty * diff_suit + w.unasked * unasked
        bonus = {}
        if last and not is_res and not is_hr:
            if q["question_id"] in self.by_id.get(last["question_id"], {}).get("follow_up_questions", []) and last["score"] >= t.weak:
                bonus["graph_follow_up"] = w.followup_bonus
            if last["score"] < t.weak and (q["question_id"] in self.by_id.get(last["question_id"], {}).get("prerequisites", []) or (q["topic"] == last["topic"] and LV[q["difficulty"]] < LV.get(last["difficulty"], 1))):
                bonus["foundation"] = w.foundation_bonus
            missed = {stem(x) for c in last.get("missed", []) for x in phrase_tokens(c)}
            if missed and missed & self._kw.get(q["question_id"], set()) and q["topic"] == last["topic"]:
                bonus["clarify_missed_concept"] = w.clarify_bonus
            if any(SKILL_TO_TOPIC.get(s) == q["topic"] for s in st.last_skills) or q["topic"] in st.implied_topics:
                bonus["mentioned_in_answer"] = 0.15
        if is_res and last and q["thread_id"] == st.thread_id and st.last_template and self.templates.get(st.last_template, {}).get("chain_next") == q["template_id"] and st.thread_depth <= 1:
            bonus["chain_follow_up"] = w.followup_bonus
        if is_res and q["role"] == "entry" and q["requires"] != "certification":   # open a resume thread: first of all, then again once the basics are covered
            if not st.records:
                bonus["resume_opening"] = 0.20
            elif len(st.records) >= 3:
                bonus["open_new_resume_thread"] = 0.25
        if is_hr and st.config["category"] == "mixed" and len(st.records) >= 3 and sum(r["category"] == "HR" for r in st.records) < 0.25 * len(st.records):
            bonus["hr_balance"] = w.hr_balance_bonus
        if is_hr and st.config["category"] == "hr":
            bonus["hr_mode"] = 0.4
        pen = {}
        if not is_res and not is_hr and q["topic"] == st.last_topic and st.topic_streak >= t.max_topic_streak:
            pen["topic_streak"] = w.streak_penalty
        if is_res and st.thread_depth >= t.max_followup_depth and q["thread_id"] == st.thread_id:
            pen["followup_depth"] = w.depth_penalty
        total += sum(bonus.values()) - sum(pen.values())
        return total, {**{k: round(v, 3) for k, v in parts.items()}, "bonuses": {k: round(v, 3) for k, v in bonus.items()}, "penalties": {k: round(v, 3) for k, v in pen.items()}, "total": round(total, 4)}

    # -------------------------------------------------------------- selection
    def select_next(self, st: InterviewState) -> dict | None:
        if self.should_finish(st):
            st.finished = True
            st.current = None
            return None
        cands = self._candidates(st) or self._candidates(st, strict=False)
        if not cands:
            st.finished, st.current = True, None
            return None
        if st.config["category"] == "hr" and not st.records and "HR_001" not in st.asked:
            best = next(c for c in cands if c["question_id"] == "HR_001")
            bd = {"total": 1.0, "bonuses": {"hr_opening": 1.0}, "penalties": {}}
        else:
            scored = sorted(((*self.score_question(st, c), c) for c in cands), key=lambda x: (-x[0], x[2]["key"]))
            _, bd, best = scored[0]
        q = dict(best)
        q["selection"] = bd
        q["reason"] = self._reason(st, q, bd)
        q["display"] = self._lead_in(st, q, bd) + q["question"]
        st.current = q
        return q

    def _reason(self, st, q, bd) -> str:
        if q["source"] == "resume":
            th = next(t for t in st.threads if t["id"] == q["thread_id"])
            what = th.get("org") or th.get("name") or th.get("cert")
            return f"Based on your resume ({what})" + (" - follow-up to your previous answer" if st.records and st.thread_id == q["thread_id"] else "")
        b = bd["bonuses"]
        if not st.records:
            return "Opening question matched to your skills and target role"
        if "foundation" in b:
            return "Foundational question after a weaker answer, to check the basics"
        if "clarify_missed_concept" in b:
            return "Revisits a concept missing from your previous answer"
        if "mentioned_in_answer" in b:
            return "Follows up on a technology you mentioned"
        if "graph_follow_up" in b:
            return "Deeper follow-up on the previous topic" if LV[q["difficulty"]] >= LV.get(st.records[-1]["difficulty"], 1) else "Related follow-up"
        if "hr_balance" in b or q["category"] == "HR":
            return "Behavioural question for a balanced interview"
        return "Chosen for relevance to your profile and current difficulty level"

    def _lead_in(self, st, q, bd) -> str:
        if not st.records:
            return ""
        b = bd["bonuses"]
        if q["source"] == "bank" and q["category"] == "Technical":
            for s in st.last_skills:
                if SKILL_TO_TOPIC.get(s) == q["topic"]:
                    return f"You mentioned {s}. "
            if q["topic"] in st.implied_topics and st.last_focus:
                return f"You mentioned {st.last_focus}. "
            if "foundation" in b:
                return "Let's revisit a fundamental. "
            if "graph_follow_up" in b and st.records[-1]["score"] >= self.t.strong:
                return "Good. Let's go a little deeper. "
        return ""

    # --------------------------------------------------------------- updating
    def record_answer(self, st: InterviewState, q: dict, answer: str, ev: dict) -> None:
        score = ev["score"]
        st.asked.append(q["key"])
        st.records.append({"seq": len(st.records) + 1, "key": q["key"], "question_id": q["question_id"], "question": q["question"], "display": q.get("display", q["question"]),
                           "topic": q["topic"], "subtopic": q.get("subtopic", ""), "difficulty": q["difficulty"], "category": q["category"], "source": q["source"],
                           "reason": q.get("reason", ""), "selection": q.get("selection", {}), "answer": answer, "score": score, "label": ev["label"],
                           "coverage": ev["concept_coverage"], "matched": ev["matched_concepts"], "missed": ev["missed_concepts"], "level_at_ask": st.level, "eval": ev})
        # difficulty level: smoothed over answers since the last change, never from a single keyword
        st.since_change.append(score)
        win = st.since_change[-self.t.window:]
        if len(win) >= self.t.window:
            avg = sum(win) / len(win)
            if avg >= self.t.strong and st.level < 2:
                st.level += 1; st.since_change = []
            elif avg < self.t.weak and st.level > 0:
                st.level -= 1; st.since_change = []
        # topic / thread bookkeeping
        is_res = q["source"] == "resume"
        if q["category"] != "HR" or True:
            st.topic_streak = st.topic_streak + 1 if q["topic"] == st.last_topic else 1
        st.last_topic = q["topic"]
        if is_res:
            st.thread_depth = st.thread_depth + 1 if st.thread_id == q["thread_id"] else 1
            st.thread_id, st.last_template = q["thread_id"], q["template_id"]
        else:
            st.thread_depth = 0
        trace = ev["nlp"]
        st.last_skills = list(trace["skills"])
        st.last_focus = (trace["focus_terms"][0] if trace["focus_terms"] else "") or (trace["skills"][0] if trace["skills"] else "")
        st.last_terms = sorted({stem(l) for l in trace["lemmas"]} | {stem(x) for s in trace["skills"] for x in phrase_tokens(s)})
        # topics implied by vocabulary overlap with the answer (e.g. "components, props, hooks" -> React)
        terms = set(st.last_terms)
        ranked = sorted(((len(terms & v), t) for t, v in self.topic_vocab.items()), reverse=True)
        st.implied_topics = [t for n, t in ranked[:2] if n >= 2]
        st.current = None
        if self.should_finish(st):
            st.finished = True

    @staticmethod
    def public_question(q: dict | None) -> dict | None:
        """What the candidate may see: never expected answers, concepts or scores."""
        if not q:
            return None
        return {"key": q["key"], "text": q["display"], "topic": q["topic"], "subtopic": q.get("subtopic", ""), "difficulty": q["difficulty"], "category": q["category"],
                "source": q["source"], "context": q["reason"]}
