import sqlite3
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "resume_ai.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS resume_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_name TEXT,
            email TEXT,
            phone TEXT,
            raw_text TEXT,
            summary TEXT,
            created_at TEXT
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS skills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resume_id INTEGER,
            skill_name TEXT,
            category TEXT,
            confidence REAL,
            FOREIGN KEY(resume_id) REFERENCES resume_profiles(id)
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS job_matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resume_id INTEGER,
            job_text TEXT,
            ats_score REAL,
            keyword_score REAL,
            semantic_score REAL,
            section_score REAL,
            format_score REAL,
            matched_skills TEXT,
            missing_skills TEXT,
            suggestions TEXT,
            created_at TEXT,
            FOREIGN KEY(resume_id) REFERENCES resume_profiles(id)
        )
    ''')
    conn.commit()
    conn.close()


def save_analysis(profile, analysis):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO resume_profiles(candidate_name, email, phone, raw_text, summary, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (
        profile.get("name", "Not detected"),
        profile.get("email", "Not detected"),
        profile.get("phone", "Not detected"),
        profile.get("raw_text", ""),
        profile.get("summary", ""),
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))
    resume_id = cur.lastrowid

    for item in profile.get("skills_detail", []):
        cur.execute('''
            INSERT INTO skills(resume_id, skill_name, category, confidence)
            VALUES (?, ?, ?, ?)
        ''', (resume_id, item["name"], item["category"], item["confidence"]))

    cur.execute('''
        INSERT INTO job_matches(
            resume_id, job_text, ats_score, keyword_score, semantic_score, section_score, format_score,
            matched_skills, missing_skills, suggestions, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        resume_id,
        analysis.get("job_text", ""),
        analysis.get("ats_score", 0),
        analysis.get("keyword_score", 0),
        analysis.get("semantic_score", 0),
        analysis.get("section_score", 0),
        analysis.get("format_score", 0),
        ", ".join(analysis.get("matched_skills", [])),
        ", ".join(analysis.get("missing_skills", [])),
        "\n".join(analysis.get("suggestions", [])),
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))
    match_id = cur.lastrowid
    conn.commit()
    conn.close()
    return resume_id, match_id


def get_match(match_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('''
        SELECT rp.*, jm.*
        FROM job_matches jm
        JOIN resume_profiles rp ON rp.id = jm.resume_id
        WHERE jm.id = ?
    ''', (match_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def recent_matches(limit=10):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('''
        SELECT jm.id, rp.candidate_name, rp.email, jm.ats_score, jm.created_at
        FROM job_matches jm
        JOIN resume_profiles rp ON rp.id = jm.resume_id
        ORDER BY jm.id DESC LIMIT ?
    ''', (limit,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows
