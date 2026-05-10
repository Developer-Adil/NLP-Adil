import re
import math
from pathlib import Path
from collections import Counter
from pdfminer.high_level import extract_text as pdf_extract_text
from docx import Document

try:
    import spacy
    try:
        nlp = spacy.load("en_core_web_sm")
    except Exception:
        nlp = None
except Exception:
    nlp = None

try:
    from sentence_transformers import SentenceTransformer, util
    model = SentenceTransformer("paraphrase-MiniLM-L3-v2")
except Exception:
    model = None
    util = None

SKILL_CATEGORIES = {
    "Programming": ["python", "java", "javascript", "typescript", "c", "c++", "php", "ruby", "sql"],
    "Frontend": ["html", "css", "react", "bootstrap", "tailwind", "jquery", "vite", "next.js"],
    "Backend": ["fastapi", "django", "flask", "node", "express", "rest api", "api", "jwt"],
    "Database": ["sqlite", "mysql", "postgresql", "mongodb", "dbms", "database"],
    "AI & NLP": ["nlp", "machine learning", "deep learning", "spacy", "transformers", "sentence transformers", "regex", "ner", "text extraction"],
    "Tools": ["git", "github", "vs code", "postman", "docker", "figma", "canva"],
    "Soft Skills": ["communication", "teamwork", "problem solving", "leadership", "adaptability", "creativity"]
}
ALL_SKILLS = sorted({skill for skills in SKILL_CATEGORIES.values() for skill in skills}, key=len, reverse=True)

SECTION_KEYWORDS = [
    "summary", "objective", "skills", "technical skills", "education", "experience",
    "projects", "certifications", "training", "internship", "achievements", "contact"
]


def extract_text_from_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        text = pdf_extract_text(str(path))
    elif suffix == ".docx":
        doc = Document(str(path))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.extend(cell.text for cell in row.cells)
        text = "\n".join(parts)
    elif suffix == ".txt":
        text = path.read_text(encoding="utf-8", errors="ignore")
    else:
        raise ValueError("Unsupported file format. Please upload PDF, DOCX, or TXT file.")
    return text or ""


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[\u2022\u25cf\u25aa\u2013\u2014]", " - ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_email(text: str) -> str:
    match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
    return match.group(0) if match else "Not detected"


def extract_phone(text: str) -> str:
    patterns = [
        r"(?:\+91[\s-]?)?[6-9]\d{9}",
        r"(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}"
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(0)
    return "Not detected"


def extract_name(text: str) -> str:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    for line in lines[:8]:
        if "@" in line or re.search(r"\d{6,}", line):
            continue
        words = line.split()
        if 2 <= len(words) <= 4 and all(w.replace(".", "").isalpha() for w in words):
            return line.title()
    if nlp:
        doc = nlp(text[:1000])
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                return ent.text.title()
    return "Not detected"


def detect_sections(text: str):
    lower = text.lower()
    found = []
    for sec in SECTION_KEYWORDS:
        if re.search(rf"\b{re.escape(sec)}\b", lower):
            found.append(sec.title())
    return sorted(set(found))


def extract_skills(text: str):
    lower = text.lower()
    found = []
    detail = []
    for category, skills in SKILL_CATEGORIES.items():
        for skill in skills:
            pattern = rf"(?<![a-zA-Z0-9]){re.escape(skill)}(?![a-zA-Z0-9])"
            if re.search(pattern, lower):
                confidence = 0.92 if any(key in lower for key in ["project", "developed", "built", "created", "implemented"]) else 0.75
                found.append(skill.title())
                detail.append({"name": skill.title(), "category": category, "confidence": confidence})
    return sorted(set(found)), detail


def summarize_resume(text: str) -> str:
    cleaned = clean_text(text)
    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    if sentences and len(sentences[0]) > 30:
        return sentences[0][:300]
    return cleaned[:300]


def extract_job_skills(job_text: str):
    return extract_skills(job_text)[0]


def keyword_score(resume_skills, job_skills):
    if not job_skills:
        return 60
    resume_set = {s.lower() for s in resume_skills}
    job_set = {s.lower() for s in job_skills}
    matched = resume_set.intersection(job_set)
    return round((len(matched) / len(job_set)) * 100, 2)


def simple_cosine_similarity(a: str, b: str) -> float:
    def tokens(x):
        return re.findall(r"[a-zA-Z]+", x.lower())
    ca, cb = Counter(tokens(a)), Counter(tokens(b))
    common = set(ca) & set(cb)
    numerator = sum(ca[t] * cb[t] for t in common)
    den_a = math.sqrt(sum(v * v for v in ca.values()))
    den_b = math.sqrt(sum(v * v for v in cb.values()))
    if den_a == 0 or den_b == 0:
        return 0.0
    return numerator / (den_a * den_b)


def semantic_score(resume_text: str, job_text: str):
    if not job_text.strip():
        return 50
    if model and util:
        emb1 = model.encode(resume_text[:4000], convert_to_tensor=True)
        emb2 = model.encode(job_text[:2000], convert_to_tensor=True)
        sim = util.cos_sim(emb1, emb2).item()
    else:
        sim = simple_cosine_similarity(resume_text, job_text)
    return round(max(0, min(1, sim)) * 100, 2)


def section_score(sections):
    required = {"Summary", "Skills", "Education", "Projects", "Contact"}
    section_set = set(sections)
    return round((len(required.intersection(section_set)) / len(required)) * 100, 2)


def formatting_score(raw_text: str):
    score = 100
    if len(raw_text.strip()) < 500:
        score -= 25
    if raw_text.count("|") > 20:
        score -= 15
    if len(re.findall(r"[^\x00-\x7F]", raw_text)) > 50:
        score -= 10
    if len(raw_text.splitlines()) < 5:
        score -= 10
    return max(40, score)


def make_suggestions(profile, analysis):
    suggestions = []
    if analysis["missing_skills"]:
        suggestions.append("Add relevant missing skills only if you genuinely know them: " + ", ".join(analysis["missing_skills"][:8]) + ".")
    if "Projects" not in profile["sections"]:
        suggestions.append("Add a Projects section with problem, technology used, features, and result.")
    if "Summary" not in profile["sections"] and "Objective" not in profile["sections"]:
        suggestions.append("Add a 2-3 line professional summary targeted to the job role.")
    if profile["email"] == "Not detected" or profile["phone"] == "Not detected":
        suggestions.append("Keep email and phone number clearly visible at the top of the resume.")
    if analysis["format_score"] < 80:
        suggestions.append("Use simple ATS-friendly formatting: clear headings, no heavy tables, no icons, and readable text.")
    if analysis["semantic_score"] < 55:
        suggestions.append("Rewrite project and experience points using the same role-related language as the job description.")
    suggestions.append("Use action verbs like Developed, Implemented, Designed, Integrated, Optimized, and Tested in project bullets.")
    return suggestions


def analyze_resume(raw_text: str, job_text: str):
    cleaned = clean_text(raw_text)
    skills, skills_detail = extract_skills(cleaned)
    sections = detect_sections(raw_text)
    profile = {
        "name": extract_name(raw_text),
        "email": extract_email(raw_text),
        "phone": extract_phone(raw_text),
        "raw_text": raw_text,
        "cleaned_text": cleaned,
        "summary": summarize_resume(raw_text),
        "skills": skills,
        "skills_detail": skills_detail,
        "sections": sections,
    }

    job_skills = extract_job_skills(job_text)
    resume_set = {s.lower() for s in skills}
    job_set = {s.lower() for s in job_skills}
    matched = sorted({s.title() for s in resume_set.intersection(job_set)})
    missing = sorted({s.title() for s in job_set.difference(resume_set)})

    k_score = keyword_score(skills, job_skills)
    sem_score = semantic_score(cleaned, job_text)
    sec_score = section_score(sections)
    fmt_score = formatting_score(raw_text)
    ats = round((k_score * 0.35) + (sem_score * 0.30) + (sec_score * 0.20) + (fmt_score * 0.15), 2)

    analysis = {
        "job_text": job_text,
        "job_skills": job_skills,
        "matched_skills": matched,
        "missing_skills": missing,
        "keyword_score": k_score,
        "semantic_score": sem_score,
        "section_score": sec_score,
        "format_score": fmt_score,
        "ats_score": ats,
    }
    analysis["suggestions"] = make_suggestions(profile, analysis)
    return profile, analysis
