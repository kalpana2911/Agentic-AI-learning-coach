"""Learning Plan Export Tools (.ics Calendar, Markdown, and PDF)."""
import io
import datetime
from typing import Optional, List, Dict, Any

from models.schemas import LearningPlan, UserProfile, ReadinessResult
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


def generate_ics_calendar(
    learning_plan: LearningPlan,
    study_hours_per_day: float = 2.0,
    start_date: Optional[datetime.date] = None
) -> str:
    """
    Generate an RFC-5545 compliant .ics calendar file containing scheduled daily study blocks
    mapped to the weekly topics and practice exercises.
    """
    if start_date is None:
        start_date = datetime.date.today()

    # Find next Monday if today is mid-week for structured schedule
    days_ahead = (7 - start_date.weekday()) % 7
    curr_date = start_date + datetime.timedelta(days=days_ahead if days_ahead > 0 else 0)

    ics_lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Agentic AI Learning Coach//Personalized Learning Schedule//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:Learning Roadmap - {learning_plan.target_role}",
        "X-WR-TIMEZONE:UTC",
    ]

    duration_minutes = int(study_hours_per_day * 60)

    for week_mod in learning_plan.weeks:
        w_num = week_mod.week
        topics_str = ", ".join(week_mod.topics)
        tasks_str = " | ".join(week_mod.practice_tasks) if week_mod.practice_tasks else "Self-study and concept review"

        # Schedule study sessions for 5 study days per week (Monday to Friday)
        for day_idx in range(5):
            session_date = curr_date + datetime.timedelta(days=day_idx)
            dt_start = datetime.datetime.combine(session_date, datetime.time(19, 0, 0)) # 7:00 PM
            dt_end = dt_start + datetime.timedelta(minutes=duration_minutes)

            dt_stamp_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            dt_start_str = dt_start.strftime("%Y%m%dT%H%M%S")
            dt_end_str = dt_end.strftime("%Y%m%dT%H%M%S")
            uid = f"study-w{w_num}-d{day_idx}-{session_date.strftime('%Y%m%d')}@learningcoach.ai"

            summary = f"Study Week {w_num}: {topics_str}"
            description = (
                f"Curriculum Week {w_num} for {learning_plan.target_role}\\n\\n"
                f"Topics: {topics_str}\\n"
                f"Objectives: {', '.join(week_mod.objectives)}\\n"
                f"Practice: {tasks_str}\\n"
                f"Estimated Study: {week_mod.estimated_hours} hrs/week"
            )

            ics_lines.extend([
                "BEGIN:VEVENT",
                f"UID:{uid}",
                f"DTSTAMP:{dt_stamp_str}",
                f"DTSTART:{dt_start_str}",
                f"DTEND:{dt_end_str}",
                f"SUMMARY:{summary}",
                f"DESCRIPTION:{description}",
                "STATUS:CONFIRMED",
                "TRANSP:OPAQUE",
                "END:VEVENT",
            ])

        # Advance to next Monday
        curr_date += datetime.timedelta(days=7)

    ics_lines.append("END:VCALENDAR")
    return "\r\n".join(ics_lines)


def generate_markdown_roadmap(
    learning_plan: LearningPlan,
    user_profile: UserProfile,
    readiness_result: Optional[ReadinessResult] = None
) -> str:
    """
    Generate a comprehensive, beautifully structured Markdown study roadmap.
    """
    md_lines = [
        f"# 🎓 Personalized Learning Roadmap: {learning_plan.target_role}",
        f"**Learner**: {user_profile.name} | **Experience**: {user_profile.experience} | **Daily Study**: {user_profile.study_hours_per_day} hrs/day",
        f"**Total Timeline**: {learning_plan.duration_weeks} Weeks | **Total Commitment**: {learning_plan.total_hours:.1f} Hours",
        "",
    ]

    if readiness_result:
        md_lines.extend([
            "## 📊 Current Readiness Baseline",
            f"- **Verified Role Readiness**: `{readiness_result.readiness_percentage:.1f}%`",
            f"- **Validated Skills**: {', '.join(readiness_result.validated_skills) if readiness_result.validated_skills else 'None validated yet'}",
            f"- **Core Skills to Master**: {', '.join(readiness_result.missing_skills) if readiness_result.missing_skills else 'All core skills mastered'}",
            "",
        ])

    md_lines.extend([
        "## 🗺️ Weekly Curriculum & Action Items",
        "| Week | Focus Topics | Objectives | Est. Hours | Practice Tasks |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ])

    for w in learning_plan.weeks:
        topics = "<br>• ".join(w.topics)
        objectives = "<br>• ".join(w.objectives)
        tasks = "<br>• ".join(w.practice_tasks) if w.practice_tasks else "Core concept revision"
        md_lines.append(f"| **Week {w.week}** | • {topics} | • {objectives} | {w.estimated_hours:.1f}h | • {tasks} |")

    md_lines.extend([
        "",
        "## 🎯 Milestone Checklist",
        "- [ ] Complete Week 1-2 foundational modules and pass diagnostic quiz $\\ge 7.0/10$",
        "- [ ] Build hands-on mini-projects for middle weeks",
        "- [ ] Achieve 80%+ overall verified role readiness",
        "- [ ] Tailor resume bullets and apply for target positions",
        "",
        "---",
        "*Generated by Agentic AI Personalized Learning Coach*",
    ])

    return "\n".join(md_lines)


def generate_pdf_roadmap(
    learning_plan: LearningPlan,
    user_profile: UserProfile,
    readiness_result: Optional[ReadinessResult] = None
) -> bytes:
    """
    Generate a professional, publication-quality PDF learning guide using ReportLab.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#475569"),
        spaceAfter=12,
    )
    section_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#1e293b"),
        spaceBefore=14,
        spaceAfter=8,
    )
    body_style = ParagraphStyle(
        'BodyTextCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#334155"),
    )
    bold_cell = ParagraphStyle(
        'BoldCell',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#0f172a"),
    )

    elements = []

    # Title & Metadata
    elements.append(Paragraph(f"🎓 Personalized Learning Roadmap: {learning_plan.target_role}", title_style))
    meta_text = (
        f"<b>Learner:</b> {user_profile.name} &nbsp;|&nbsp; "
        f"<b>Experience:</b> {user_profile.experience} &nbsp;|&nbsp; "
        f"<b>Daily Study:</b> {user_profile.study_hours_per_day} hrs/day &nbsp;|&nbsp; "
        f"<b>Duration:</b> {learning_plan.duration_weeks} Weeks ({learning_plan.total_hours:.0f} Total Hours)"
    )
    elements.append(Paragraph(meta_text, subtitle_style))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#3b82f6"), spaceAfter=14))

    # Readiness Summary Box
    if readiness_result:
        elements.append(Paragraph("📊 Baseline Role Readiness", section_style))
        readiness_pct = readiness_result.readiness_percentage
        readiness_text = (
            f"<b>Current Validated Readiness:</b> {readiness_pct:.1f}% &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"<b>Validated Skills:</b> {', '.join(readiness_result.validated_skills) if readiness_result.validated_skills else 'None'} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"<b>Priority Gaps:</b> {', '.join(readiness_result.missing_skills[:3]) if readiness_result.missing_skills else 'None'}"
        )
        elements.append(Paragraph(readiness_text, body_style))
        elements.append(Spacer(1, 10))

    # Weekly Curriculum Table
    elements.append(Paragraph("🗺️ Weekly Curriculum & Milestones", section_style))

    table_data = [
        [
            Paragraph("<b>Week</b>", bold_cell),
            Paragraph("<b>Topics</b>", bold_cell),
            Paragraph("<b>Learning Objectives</b>", bold_cell),
            Paragraph("<b>Hours</b>", bold_cell),
            Paragraph("<b>Practice Projects</b>", bold_cell),
        ]
    ]

    for w in learning_plan.weeks:
        topics_p = Paragraph("<br/>• " + "<br/>• ".join(w.topics), body_style)
        objectives_p = Paragraph("<br/>• " + "<br/>• ".join(w.objectives), body_style)
        tasks_p = Paragraph("<br/>• " + "<br/>• ".join(w.practice_tasks) if w.practice_tasks else "Concept mastery", body_style)
        hours_p = Paragraph(f"<b>{w.estimated_hours:.0f}h</b>", bold_cell)
        week_p = Paragraph(f"<b>W{w.week}</b>", bold_cell)

        table_data.append([week_p, topics_p, objectives_p, hours_p, tasks_p])

    table = Table(table_data, colWidths=[35, 115, 175, 45, 160])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor("#0f172a")),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
    ]))
    elements.append(table)

    # Footer spacer & certification stamp
    elements.append(Spacer(1, 16))
    elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#94a3b8"), spaceAfter=8))
    footer_text = "Generated automatically by Agentic AI Personalized Learning Coach • Deterministic Curriculum Engine"
    elements.append(Paragraph(footer_text, subtitle_style))

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
