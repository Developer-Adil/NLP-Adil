from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(exist_ok=True)


def create_pdf_report(match_id: int, data: dict) -> Path:
    filename = f"resume_analysis_report_{match_id}.pdf"
    path = REPORT_DIR / filename
    doc = SimpleDocTemplate(str(path), pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    title = ParagraphStyle("TitleBlue", parent=styles["Title"], textColor=colors.HexColor("#123E8A"), fontSize=20, spaceAfter=14)
    h2 = ParagraphStyle("Heading", parent=styles["Heading2"], textColor=colors.HexColor("#0F172A"), fontSize=13, spaceBefore=12)
    body = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=10, leading=14)

    story = []
    story.append(Paragraph("NLP Powered Resume - Analysis Report", title))
    story.append(Paragraph(f"Candidate: {data.get('candidate_name', 'Not detected')}", body))
    story.append(Paragraph(f"Email: {data.get('email', 'Not detected')} | Phone: {data.get('phone', 'Not detected')}", body))
    story.append(Spacer(1, 12))

    score_table = Table([
        ["ATS Score", "Keyword", "Semantic", "Sections", "Formatting"],
        [f"{data.get('ats_score', 0)}%", f"{data.get('keyword_score', 0)}%", f"{data.get('semantic_score', 0)}%", f"{data.get('section_score', 0)}%", f"{data.get('format_score', 0)}%"]
    ])
    score_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#123E8A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(score_table)

    story.append(Paragraph("Matched Skills", h2))
    story.append(Paragraph(data.get("matched_skills") or "No matched skills detected.", body))

    story.append(Paragraph("Missing Skills", h2))
    story.append(Paragraph(data.get("missing_skills") or "No major missing skills detected.", body))

    story.append(Paragraph("Improvement Suggestions", h2))
    suggestions = (data.get("suggestions") or "").split("\n")
    for s in suggestions:
        if s.strip():
            story.append(Paragraph("• " + s.strip(), body))

    story.append(Paragraph("Extracted Resume Summary", h2))
    story.append(Paragraph((data.get("summary") or "")[:1000], body))
    doc.build(story)
    return path
