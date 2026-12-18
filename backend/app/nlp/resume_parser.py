"""Resume text extraction (PyMuPDF / python-docx) and structured profile building."""
import io
import re

from .pipeline import clean_text, get_nlp
from .skills import SKILLS, STRICT_SINGLE

HEADINGS = {
    "education": {"education", "academic background", "academics", "qualifications", "educational qualifications"},
    "experience": {"experience", "work experience", "professional experience", "internships", "internship", "internship experience", "employment", "work history", "industrial experience"},
    "projects": {"projects", "academic projects", "personal projects", "project work", "key projects", "technical projects"},
    "skills": {"skills", "technical skills", "core competencies", "technologies", "tech stack", "skills & tools", "skills and tools", "technical proficiency"},
    "certifications": {"certifications", "certificates", "courses", "licenses & certifications", "certifications & courses", "licenses and certifications"},
    "other": {"achievements", "awards", "extracurricular", "extracurricular activities", "positions of responsibility", "summary", "objective", "profile", "career objective", "professional summary", "interests", "hobbies", "languages", "references"},
}
HEAD_LOOKUP = {v: k for k, vs in HEADINGS.items() for v in vs}
BULLET = re.compile(r"^\s*[•\-\*▪●◦‣–·\u2022\uf0b7\uf0a7]\s+")
ROLE_WORDS = r"(intern(?:ship)?|trainee|developer|engineer|analyst|associate|consultant|researcher|designer|administrator|architect|scientist|apprentice|programmer|volunteer|assistant|lead|manager)"
ROLE_RE = re.compile(r"([A-Za-z\.\-\+/& ]{0,40}?\b" + ROLE_WORDS + r"\b(?: [A-Za-z]+)?)", re.I)
DATE_RE = re.compile(r"((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? ?\d{4}|\b\d{1,2}/\d{4}|\b(?:19|20)\d{2})\s*(?:[-–—to]+)\s*((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? ?\d{4}|\b\d{1,2}/\d{4}|\b(?:19|20)\d{2}|present|current|ongoing)", re.I)
EMAIL_RE = re.compile(r"[\w\.\-+]+@[\w\-]+\.[\w\.\-]+")
PHONE_RE = re.compile(r"(?:\+\d{1,3}[ -]?)?(?:\d[ -]?){9,12}\d")
LINK_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:github\.com|linkedin\.com|gitlab\.com)/[\w\-/\.]+", re.I)
DEGREE_RE = re.compile(r"\b(b\.?\s?tech|b\.?\s?e\.?|bachelor[^,|\n]*|m\.?\s?tech|master[^,|\n]*|mca|bca|b\.?\s?sc|m\.?\s?sc|diploma[^,|\n]*|hsc|ssc|12th|10th|mba|ph\.?d)\b", re.I)
INSTITUTION_RE = re.compile(r"[A-Z][\w\.\s&'\-]*(?:college|university|institute|school|academy|polytechnic)[\w\s&'\-\.]*", re.I)
SEP = re.compile(r"\s*[|•·]\s*|\s+[–—-]\s+|\s{3,}")


class ResumeError(ValueError):
    pass


def extract_text(data: bytes, filename: str) -> tuple[str, int]:
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext == "pdf":
        try:
            try:
                import pymupdf as fitz
            except ImportError:
                import fitz
            with fitz.open(stream=data, filetype="pdf") as doc:
                pages = [p.get_text("text") for p in doc]
        except Exception as e:  # corrupt or encrypted pdf
            raise ResumeError("This PDF could not be read. It may be corrupted or password protected.") from e
        text = "\n".join(pages)
        if len(text.strip()) < 40:
            raise ResumeError("No selectable text found. Scanned/image-only PDFs are not supported (no OCR). Export a text-based PDF instead.")
        return text, len(pages)
    if ext == "docx":
        try:
            import docx
            d = docx.Document(io.BytesIO(data))
            text = "\n".join(p.text for p in d.paragraphs)
            for t in d.tables:
                for r in t.rows:
                    text += "\n" + " | ".join(c.text for c in r.cells)
        except Exception as e:
            raise ResumeError("This DOCX file could not be read.") from e
        if len(text.strip()) < 40:
            raise ResumeError("The document has too little text to analyse.")
        return text, 1
    raise ResumeError("Unsupported file type. Upload a PDF (or DOCX).")


def split_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"header": []}
    cur = "header"
    for line in text.splitlines():
        key = re.sub(r"[:\s]+$", "", line.strip().lower())
        key = re.sub(r"^[^a-z]+", "", key)
        if key in HEAD_LOOKUP and len(line.strip()) < 40:
            cur = HEAD_LOOKUP[key]
            sections.setdefault(cur, [])
            continue
        sections.setdefault(cur, []).append(line)
    return sections


def _clean_seg(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip(" |-–—,:;•")


def extract_name(header_lines: list[str], nlp) -> str:
    for line in header_lines[:6]:
        l = line.strip()
        if not l or EMAIL_RE.search(l) or re.search(r"\d", l) or len(l.split()) > 5:
            continue
        if re.fullmatch(r"[A-Za-z][A-Za-z\.\-' ]{2,40}", l):
            return l.title() if l.isupper() else l
    doc = nlp.nlp(" ".join(header_lines[:5]))
    for e in doc.ents:
        if e.label_ == "PERSON":
            return e.text
    return ""


def extract_skills(text: str, skills_lines: list[str], nlp) -> dict:
    found = nlp.find_skills(nlp.nlp(text))
    cats = {"languages": [], "frameworks": [], "databases": [], "tools": [], "concepts": []}
    for s in found:
        cats[SKILLS[s][0]].append(s)
    for line in skills_lines:  # strict single-letter languages only inside the skills section
        for tok in re.split(r"[,;|/•:\s]+", line):
            if tok in STRICT_SINGLE and tok not in cats["languages"]:
                cats["languages"].append(tok)
    flat = [s for c in cats.values() for s in c]
    return {"by_category": cats, "all": flat}


def _entries(lines: list[str]) -> list[tuple[list[str], list[str]]]:
    """Groups lines into (header_lines, bullet_lines) entries."""
    entries, head, body = [], [], []
    for raw in lines:
        l = raw.rstrip()
        if not l.strip():
            continue
        if BULLET.match(l):
            body.append(BULLET.sub("", l).strip())
        else:
            if body or (head and len(head) >= 3):
                entries.append((head, body)); head, body = [], []
            head.append(l.strip())
    if head or body:
        entries.append((head, body))
    return entries


def parse_experience(lines: list[str], nlp, skill_names: set[str]) -> list[dict]:
    out = []
    for head, body in _entries(lines):
        htext = " | ".join(head)
        if not htext and not body:
            continue
        dm = DATE_RE.search(htext)
        duration = f"{dm.group(1)} - {dm.group(2)}" if dm else ""
        h = re.sub(r"\(\s*\)|\[\s*\]", "", DATE_RE.sub("", htext))
        segs = [_clean_seg(s) for s in SEP.split(h) if _clean_seg(s)]
        role, org = "", ""
        for s in segs:
            m = ROLE_RE.search(s)
            at = re.search(r"^(.*?)\s+(?:at|@)\s+(.+)$", s, re.I)
            if m and not role:
                if at and re.search(ROLE_WORDS, at.group(1), re.I):
                    role, org = _clean_seg(at.group(1)), org or _clean_seg(at.group(2))
                else:
                    role = _clean_seg(m.group(1))
            elif not org and not (m and role):
                org = s
        if not org:
            doc = nlp.nlp(htext)
            org = next((e.text for e in doc.ents if e.label_ == "ORG"), "")
        desc = " ".join(body)
        techs = [s for s in nlp.find_skills(nlp.nlp(htext + " " + desc))]
        if not role and not org:
            continue
        out.append({"organization": org, "role": role, "duration": duration, "description": desc, "technologies": techs,
                    "is_internship": bool(re.search(r"intern|trainee|apprentice", role + " " + htext, re.I))})
    return out


def parse_projects(lines: list[str], nlp) -> list[dict]:
    out = []
    for head, body in _entries(lines):
        if not head:
            continue
        title = head[0]
        tech_line = next((l for l in head[1:] + body if re.match(r"(tech(nolog(y|ies))?|stack|tools|built (with|using))[^:]*[:\-]", l, re.I)), "")
        name = _clean_seg(re.split(r"\s+[|–—-]\s+|\s*\(|\s*\||:\s", title)[0])
        if not name:
            continue
        desc = " ".join(l for l in body if l != tech_line)
        rest = " ".join(head[1:])
        techs = nlp.find_skills(nlp.nlp(" ".join([title, tech_line, rest, desc])))
        out.append({"name": name, "description": (rest + " " + desc).strip(), "technologies": techs})
    return out


def parse_education(lines: list[str]) -> list[dict]:
    out, text = [], [l.strip() for l in lines if l.strip()]
    i = 0
    while i < len(text):
        line = text[i]
        block = line + (" | " + text[i + 1] if i + 1 < len(text) and not DEGREE_RE.search(text[i + 1]) is None and not DEGREE_RE.search(line) else "")
        d, inst = DEGREE_RE.search(block), INSTITUTION_RE.search(block)
        if d or inst:
            ym = re.search(r"((?:19|20)\d{2}\s*[-–—]\s*(?:(?:19|20)\d{2}|present)|(?:19|20)\d{2})", block, re.I)
            deg = _clean_seg(d.group(0)) if d else ""
            if d:
                tail = re.match(r"\.?\s+in\s+([A-Za-z &]+?)(?=\s*[|,(]|\s*$|\s+\d)", block[d.end():])
                deg = deg + (" in " + tail.group(1).strip() if tail else "")
            out.append({"degree": deg, "institution": _clean_seg(inst.group(0)) if inst else "", "year": ym.group(1) if ym else ""})
        i += 1
    seen, uniq = set(), []
    for e in out:  # drop near-duplicates created by the look-ahead
        k = (e["institution"].lower(), e["degree"].lower())
        if k not in seen and (e["degree"] or e["institution"]):
            seen.add(k); uniq.append(e)
    return uniq[:5]


def parse_resume(data: bytes, filename: str) -> dict:
    raw, pages = extract_text(data, filename)
    text = clean_text(raw)
    nlp = get_nlp()
    sec = split_sections(text)
    skills = extract_skills(text, sec.get("skills", []), nlp)
    skill_names = set(skills["all"])
    exp = parse_experience(sec.get("experience", []), nlp, skill_names)
    proj = parse_projects(sec.get("projects", []), nlp)
    certs = [_clean_seg(BULLET.sub("", l)) for l in sec.get("certifications", []) if len(l.strip()) > 3][:10]
    header_txt = "\n".join(sec.get("header", []))
    analysis = nlp.analyze(text[:6000])
    profile = {
        "name": extract_name(sec.get("header", []), nlp), "email": (EMAIL_RE.search(text) or [""])[0] if EMAIL_RE.search(text) else "",
        "phone": (PHONE_RE.search(header_txt).group(0).strip() if PHONE_RE.search(header_txt) else ""), "links": list(dict.fromkeys(LINK_RE.findall(text)))[:4],
        "education": parse_education(sec.get("education", [])), "skills": skills["all"], "skills_by_category": skills["by_category"],
        "experience": exp, "projects": proj, "certifications": certs,
        "summary": " ".join(l.strip() for l in sec.get("other", [])[:3])[:300],
    }
    warnings = []
    if not exp:
        warnings.append("No internship/work experience section was detected. Add it manually below so the interview can ask about it.")
    if not proj:
        warnings.append("No projects were detected. Add your projects manually for project-based questions.")
    if len(skills["all"]) < 3:
        warnings.append("Very few skills were detected. Please add your technical skills.")
    stats = {"pages": pages, "characters": len(text), "sentences": len(analysis["sentences"]), "tokens": analysis["token_count"],
             "entities": analysis["entities"][:15], "spacy_model": nlp.model_name, "sections_found": [k for k in sec if k not in ("header",) and sec[k]]}
    return {"profile": profile, "text": text, "stats": stats, "warnings": warnings}
