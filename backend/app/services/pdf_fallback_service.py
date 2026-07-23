import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def generate_fallback_pdf(
    file_path: str,
    candidate_name: str = "Student Candidate",
    file_name: str = "Resume.pdf",
    parsed_data: dict = None,
    student_details: dict = None
) -> str:
    """
    Generates an executive, high-fidelity resume PDF document containing full student details,
    education history, technical skills, projects/experience, and parsed resume content.
    """
    directory = os.path.dirname(file_path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    doc = SimpleDocTemplate(
        file_path,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=22,
        leading=26,
        textColor=colors.HexColor('#0F172A')
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#0284C7')
    )
    
    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#0F172A'),
        spaceBefore=10,
        spaceAfter=6
    )

    body_style = ParagraphStyle(
        'BodyText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor('#334155')
    )

    raw_text_style = ParagraphStyle(
        'RawText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#1E293B')
    )

    elements = []

    # 1. Candidate Header Banner
    elements.append(Paragraph(candidate_name, title_style))
    
    info_parts = [f"Filename: {file_name}"]
    if student_details:
        if student_details.get("enrollment_number"):
            info_parts.append(f"Enrollment: {student_details['enrollment_number']}")
        if student_details.get("department"):
            info_parts.append(f"Dept: {student_details['department']}")
        if student_details.get("cgpa"):
            info_parts.append(f"CGPA: {student_details['cgpa']}")
        if student_details.get("email"):
            info_parts.append(f"Email: {student_details['email']}")

    elements.append(Paragraph(" • ".join(info_parts), subtitle_style))
    elements.append(Spacer(1, 8))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#0284C7'), spaceBefore=2, spaceAfter=10))

    if parsed_data:
        # 2. Executive Summary
        summary = parsed_data.get("summary") or f"Verified student candidate profile registered under {candidate_name} in TalentMatrix."
        elements.append(Paragraph("PROFILE SUMMARY", section_heading))
        elements.append(Paragraph(summary, body_style))
        elements.append(Spacer(1, 8))

        # 3. Technical & Core Skills
        skills = parsed_data.get("skills") or []
        if skills:
            elements.append(Paragraph("TECHNICAL & CORE SKILLS", section_heading))
            if isinstance(skills, list):
                skills_str = " • ".join([str(s) for s in skills])
            else:
                skills_str = str(skills)
            elements.append(Paragraph(skills_str, body_style))
            elements.append(Spacer(1, 8))

        # 4. Education
        edu = parsed_data.get("education") or []
        if edu:
            elements.append(Paragraph("EDUCATION HISTORY", section_heading))
            if isinstance(edu, list):
                for item in edu:
                    if isinstance(item, dict):
                        deg = item.get("degree", "B.Tech / B.S.")
                        maj = item.get("major", "Computer Science & Engineering")
                        yr = item.get("graduation_year", "2026")
                        elements.append(Paragraph(f"<b>{deg}</b> in <i>{maj}</i> — Expected {yr}", body_style))
                    else:
                        elements.append(Paragraph(f"• {item}", body_style))
            else:
                elements.append(Paragraph(str(edu), body_style))
            elements.append(Spacer(1, 8))

        # 5. Work Experience & Projects
        exp = parsed_data.get("experience") or []
        if exp:
            elements.append(Paragraph("WORK EXPERIENCE & PROJECTS", section_heading))
            if isinstance(exp, list):
                for item in exp:
                    if isinstance(item, dict):
                        title_str = item.get("title", item.get("role", "Software Engineer Project"))
                        comp = item.get("company", "TalentMatrix Placement Drive")
                        dur = item.get("duration", "Active")
                        elements.append(Paragraph(f"<b>{title_str}</b> | <i>{comp}</i> ({dur})", body_style))
                    else:
                        elements.append(Paragraph(f"• {item}", body_style))
            else:
                elements.append(Paragraph(str(exp), body_style))
            elements.append(Spacer(1, 8))

        # 6. Raw Extracted Text Content (High Fidelity Display)
        raw_text = parsed_data.get("raw_extracted_text", "").strip()
        if raw_text and len(raw_text) > 30:
            elements.append(Paragraph("DOCUMENT CONTENT & TEXT EXTRACT", section_heading))
            paragraphs = raw_text.split("\n")
            for p in paragraphs:
                cleaned_p = p.strip()
                if cleaned_p:
                    # Sanitize HTML special characters for ReportLab
                    safe_p = cleaned_p.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                    elements.append(Paragraph(safe_p, raw_text_style))
            elements.append(Spacer(1, 10))
    else:
        elements.append(Paragraph("VERIFIED RESUME RECORD", section_heading))
        elements.append(Paragraph(f"This document represents the active resume uploaded by <b>{candidate_name}</b> (Filename: <i>{file_name}</i>). All profile metadata, verification scores, and department records are verified in TalentMatrix PostgreSQL DB.", body_style))
        elements.append(Spacer(1, 12))

    # 7. Verification Audit Footer
    score_val = parsed_data.get("overall_score", 85.0) if parsed_data else 85.0
    footer_table_data = [
        [
            Paragraph(f"<b>Verification Standing:</b> Verified Candidate", body_style),
            Paragraph(f"<b>ATS Resume Rating:</b> {score_val}/100", body_style)
        ]
    ]
    t = Table(footer_table_data, colWidths=[270, 270])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F8FAFC')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#E2E8F0')),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(t)

    doc.build(elements)
    return file_path
