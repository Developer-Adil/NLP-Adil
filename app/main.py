from pathlib import Path
import shutil
from fastapi import FastAPI, Request, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .database import init_db, save_analysis, get_match, recent_matches
from .nlp_engine import extract_text_from_file, analyze_resume
from .report_generator import create_pdf_report

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

app = FastAPI(title="NLP Powered Resume", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

@app.on_event("startup")
def on_startup():
    init_db()

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "history": recent_matches(5)})

@app.post("/analyze", response_class=HTMLResponse)
async def analyze(
    request: Request,
    resume: UploadFile = File(...),
    job_description: str = Form(...)
):
    if not resume.filename:
        raise HTTPException(status_code=400, detail="Please upload a resume file.")
    if not job_description.strip():
        raise HTTPException(status_code=400, detail="Please enter a job description.")

    allowed = {".pdf", ".docx", ".txt"}
    suffix = Path(resume.filename).suffix.lower()
    if suffix not in allowed:
        raise HTTPException(status_code=400, detail="Unsupported file format. Upload PDF, DOCX, or TXT.")

    file_path = UPLOAD_DIR / resume.filename
    with file_path.open("wb") as buffer:
        shutil.copyfileobj(resume.file, buffer)

    try:
        raw_text = extract_text_from_file(file_path)
        if not raw_text.strip():
            raise ValueError("No readable text found in this file.")
        profile, analysis = analyze_resume(raw_text, job_description)
        resume_id, match_id = save_analysis(profile, analysis)
        return templates.TemplateResponse("result.html", {
            "request": request,
            "profile": profile,
            "analysis": analysis,
            "match_id": match_id,
            "resume_id": resume_id
        })
    except Exception as exc:
        return templates.TemplateResponse("error.html", {"request": request, "message": str(exc)})

@app.get("/download/{match_id}")
def download_report(match_id: int):
    data = get_match(match_id)
    if not data:
        raise HTTPException(status_code=404, detail="Report not found")
    pdf_path = create_pdf_report(match_id, data)
    return FileResponse(path=str(pdf_path), filename=pdf_path.name, media_type="application/pdf")

@app.get("/history", response_class=HTMLResponse)
def history(request: Request):
    return templates.TemplateResponse("history.html", {"request": request, "history": recent_matches(30)})
