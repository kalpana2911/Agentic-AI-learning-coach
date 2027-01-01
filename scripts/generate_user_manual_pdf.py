"""
Professional PDF User Manual Generator for AI Personalized Learning & Skill-Gap Coach.
Built using ReportLab 5.x.
"""

import os
import sys

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
    PageBreak,
    HRFlowable,
)
from reportlab.pdfgen import canvas


class NumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to dynamically compute total pages and draw running headers/footers.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#64748b"))

        # Skip running header on cover page (page 1)
        if self._pageNumber > 1:
            self.drawString(36, 11 * inch - 28, "AI Personalized Learning & Skill-Gap Coach — Official User Manual")
            self.setFont("Helvetica", 8)
            self.drawRightString(8.5 * inch - 36, 11 * inch - 28, "v2.5 Enterprise Edition")
            self.setStrokeColor(colors.HexColor("#cbd5e1"))
            self.setLineWidth(0.75)
            self.line(36, 11 * inch - 32, 8.5 * inch - 36, 11 * inch - 32)

        # Footer on all pages
        self.setStrokeColor(colors.HexColor("#cbd5e1"))
        self.setLineWidth(0.75)
        self.line(36, 36, 8.5 * inch - 36, 36)

        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748b"))
        self.drawString(36, 24, "CONFIDENTIAL & USER GUIDE • Agentic AI Learning Coach")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(8.5 * inch - 36, 24, page_str)
        self.restoreState()


def build_manual_pdf(output_filename="AI_Learning_Coach_User_Manual.pdf"):
    doc = SimpleDocTemplate(
        output_filename,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=40,
        bottomMargin=40,
    )

    styles = getSampleStyleSheet()

    # Custom Palette
    c_primary = colors.HexColor("#1e1b4b")   # Deep navy
    c_accent = colors.HexColor("#6366f1")    # Indigo purple
    c_purple_dark = colors.HexColor("#4338ca")
    c_secondary = colors.HexColor("#0f766e") # Deep teal
    c_text_dark = colors.HexColor("#0f172a") # Slate 900
    c_text_body = colors.HexColor("#334155") # Slate 700
    c_text_muted = colors.HexColor("#64748b")# Slate 500
    c_bg_card = colors.HexColor("#f8fafc")   # Slate 50
    c_bg_tint = colors.HexColor("#ede9fe")   # Soft violet
    c_border = colors.HexColor("#cbd5e1")    # Slate 300
    c_success = colors.HexColor("#15803d")   # Green 700

    # Typography styles
    title_style = ParagraphStyle(
        "CoverTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=24,
        leading=29,
        textColor=c_primary,
    )
    subtitle_style = ParagraphStyle(
        "CoverSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=c_accent,
    )
    h1_style = ParagraphStyle(
        "Header1",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=19,
        textColor=c_primary,
        spaceBefore=12,
        spaceAfter=5,
        keepWithNext=True,
    )
    h2_style = ParagraphStyle(
        "Header2",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=c_purple_dark,
        spaceBefore=8,
        spaceAfter=3,
        keepWithNext=True,
    )
    h3_style = ParagraphStyle(
        "Header3",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=13,
        textColor=c_text_dark,
        spaceBefore=5,
        spaceAfter=2,
        keepWithNext=True,
    )
    body_style = ParagraphStyle(
        "BodyDark",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12.5,
        textColor=c_text_body,
        spaceAfter=4,
    )
    bullet_style = ParagraphStyle(
        "BulletText",
        parent=body_style,
        leftIndent=10,
        bulletIndent=3,
        spaceAfter=2.5,
    )
    code_inline_style = ParagraphStyle(
        "CodeInline",
        parent=styles["Normal"],
        fontName="Courier",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#b91c1c"),
    )
    callout_text_style = ParagraphStyle(
        "CalloutText",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=12,
        textColor=c_primary,
    )
    table_cell_style = ParagraphStyle(
        "TableCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.5,
        leading=10.5,
        textColor=c_text_body,
    )
    table_cell_bold = ParagraphStyle(
        "TableCellBold",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=10.5,
        textColor=c_text_dark,
    )
    table_header_style = ParagraphStyle(
        "TableHeader",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=11,
        textColor=colors.white,
    )

    story = []

    # =========================================================================
    # PAGE 1: COVER & EXECUTIVE OVERVIEW
    # =========================================================================
    hero_table_data = [
        [
            Paragraph("AI Personalized Learning & Skill-Gap Coach", title_style),
        ],
        [
            Paragraph("Comprehensive User Manual & System Guide • Enterprise Edition v2.5", subtitle_style),
        ],
        [
            Spacer(1, 2),
        ],
        [
            Paragraph(
                "<b>Architectural Foundation:</b> LangGraph Cyclic State Machine • Deterministic Decision Engine • "
                "Streamlit Responsive UI • SQLite Persistence • Model Context Protocol (MCP) • Multi-LLM Orchestration",
                table_cell_style
            ),
        ]
    ]
    hero_table = Table(hero_table_data, colWidths=[540])
    hero_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#f5f3ff")),
        ('BOX', (0, 0), (-1, -1), 1.5, c_accent),
        ('LEFTPADDING', (0, 0), (-1, -1), 14),
        ('RIGHTPADDING', (0, 0), (-1, -1), 14),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
    ]))
    story.append(hero_table)
    story.append(Spacer(1, 8))

    meta_data = [
        [
            Paragraph("<b>Target Audience:</b> Learners, Job Candidates, Technical Coaches, Mentors", table_cell_style),
            Paragraph("<b>Release Version:</b> v2.5 Production Ready", table_cell_style),
        ],
        [
            Paragraph("<b>Supported Roles:</b> AI Engineer, Data Engineer, ML Engineer, Data Analyst", table_cell_style),
            Paragraph("<b>Core Philosophy:</b> <i>Claimed Skills != Validated Skills</i>", table_cell_style),
        ],
        [
            Paragraph("<b>Verified Catalog:</b> 82 Real-World Courses across 7 Industry Platforms", table_cell_style),
            Paragraph("<b>Assessment Engine:</b> 100% Deterministic (Instant 0.001s Evaluation)", table_cell_style),
        ],
    ]
    meta_table = Table(meta_data, colWidths=[270, 270])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ('BOX', (0, 0), (-1, -1), 0.75, c_border),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 8))

    callout_data = [[
        Paragraph(
            "<b>Executive Overview:</b> The AI Personalized Learning & Skill-Gap Coach is an enterprise-grade agentic "
            "platform that replaces static study plans with a closed-loop mastery engine. "
            "Rather than trusting self-reported resume skills, the application validates technical competencies through "
            "rigorous diagnostic assessments, mock technical interviews, and automated GitHub repository inspections. "
            "Identified skill gaps automatically trigger targeted curriculum modifications and curated course recommendations "
            "from verified industry platforms (Coursera, Udemy, freeCodeCamp, DeepLearning.AI, Google, Microsoft, Hugging Face).",
            callout_text_style,
        )
    ]]
    callout_table = Table(callout_data, colWidths=[540])
    callout_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#ede9fe")),
        ('LINELEFT', (0, 0), (0, -1), 3.5, c_accent),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
    ]))
    story.append(callout_table)
    story.append(Spacer(1, 10))

    story.append(Paragraph("Manual Structure & Quick Navigation", h2_style))
    toc_data = [
        [
            Paragraph("<b>Chapter</b>", table_header_style),
            Paragraph("<b>Title & Key Focus Areas</b>", table_header_style),
            Paragraph("<b>Primary Tabs / Modules</b>", table_header_style),
        ],
        [
            Paragraph("<b>1</b>", table_cell_bold),
            Paragraph("<b>System Architecture & Core Principles:</b> Agentic loop, Claimed vs. Validated, LangGraph cycle.", table_cell_style),
            Paragraph("Platform Foundation & State Machine", table_cell_style),
        ],
        [
            Paragraph("<b>2</b>", table_cell_bold),
            Paragraph("<b>Candidate Onboarding & Dashboard:</b> Resume upload, skill extraction, role benchmark matching.", table_cell_style),
            Paragraph("Tab 1: Dashboard & Profile", table_cell_style),
        ],
        [
            Paragraph("<b>3</b>", table_cell_bold),
            Paragraph("<b>Interactive Mock Interview:</b> Audio/text interview engine, evaluation rubrics, skill validation.", table_cell_style),
            Paragraph("Tab 2: AI Mock Interview", table_cell_style),
        ],
        [
            Paragraph("<b>4</b>", table_cell_bold),
            Paragraph("<b>JD Matching & ATS Optimization:</b> Match scoring, keyword density, gap breakdown.", table_cell_style),
            Paragraph("Tab 3: JD Match & ATS", table_cell_style),
        ],
        [
            Paragraph("<b>5</b>", table_cell_bold),
            Paragraph("<b>Skill-Gap Analysis & Prioritization:</b> Critical missing skills, dependency trees, 1-click routing.", table_cell_style),
            Paragraph("Tab 4: Skill Gap Analysis", table_cell_style),
        ],
        [
            Paragraph("<b>6</b>", table_cell_bold),
            Paragraph("<b>Skills & Courses Module:</b> 82 verified courses, 7 platforms, faceted filters, enrollment tracking.", table_cell_style),
            Paragraph("Tab 5: 📚 Skills & Courses", table_cell_style),
        ],
        [
            Paragraph("<b>7</b>", table_cell_bold),
            Paragraph("<b>Diagnostic Quizzes Assessment:</b> Deterministic MCQ evaluation (< 1ms), coaching verdicts, validation.", table_cell_style),
            Paragraph("Tab 6: 📝 Diagnostic Quiz", table_cell_style),
        ],
        [
            Paragraph("<b>8</b>", table_cell_bold),
            Paragraph("<b>Adaptive Learning Roadmap:</b> Multi-week dynamic schedule, milestone tracking, auto-sync.", table_cell_style),
            Paragraph("Tab 7: Learning Roadmap", table_cell_style),
        ],
        [
            Paragraph("<b>9</b>", table_cell_bold),
            Paragraph("<b>Autonomous Agent & Observability:</b> Next Best Action router, MCP telemetry, GitHub reviews.", table_cell_style),
            Paragraph("Tabs 8, 9, 10: AI Coach, MCP, Projects", table_cell_style),
        ],
        [
            Paragraph("<b>10</b>", table_cell_bold),
            Paragraph("<b>Installation, Configuration & Troubleshooting:</b> Step-by-step setup, SQLite schema, FAQs.", table_cell_style),
            Paragraph("Admin, DevOps, Environment Guide", table_cell_style),
        ],
    ]
    toc_table = Table(toc_data, colWidths=[36, 324, 180])
    toc_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('BOX', (0, 0), (-1, -1), 0.75, c_border),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(toc_table)
    story.append(PageBreak())

    # =========================================================================
    # PAGE 2: ARCHITECTURE & ONBOARDING (CH 1 & CH 2)
    # =========================================================================
    story.append(Paragraph("Chapter 1: System Architecture & Core Philosophy", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=c_accent, spaceBefore=1, spaceAfter=6))

    story.append(Paragraph("1.1 The Golden Principle: Claimed Skills != Validated Skills", h2_style))
    story.append(Paragraph(
        "Traditional learning apps take user resumes at face value. If a user lists 'Python' and 'Docker', the app assumes "
        "mastery and suggests advanced concepts. In contrast, the Agentic AI Learning Coach maintains a strict distinction "
        "between <b>Claimed Skills</b> (found in resumes or manual input) and <b>Validated Skills</b> (proven through passing "
        "diagnostic assessments with score &ge; 7.0/10, technical mock interviews, or GitHub code reviews). "
        "Until a skill is validated, role readiness remains conservative. If a prerequisite skill is weak, "
        "the engine actively prioritizes foundational reinforcement.",
        body_style,
    ))

    story.append(Paragraph("1.2 Cyclic LangGraph Workflow Nodes", h2_style))
    nodes_data = [
        [
            Paragraph("<b>Node Name</b>", table_header_style),
            Paragraph("<b>Execution Mode</b>", table_header_style),
            Paragraph("<b>Responsibility & Output</b>", table_header_style),
        ],
        [
            Paragraph("<b>Profile Analysis</b>", table_cell_bold),
            Paragraph("Deterministic", table_cell_style),
            Paragraph("Normalizes skills via 200+ alias map; populates candidate state.", table_cell_style),
        ],
        [
            Paragraph("<b>Skill Gap Analysis</b>", table_cell_bold),
            Paragraph("Deterministic", table_cell_style),
            Paragraph("Compares candidate skills against target role benchmark requirements.", table_cell_style),
        ],
        [
            Paragraph("<b>Plan Generation</b>", table_cell_bold),
            Paragraph("Rule-Based", table_cell_style),
            Paragraph("Generates structured weekly roadmap tailored to study hours/day.", table_cell_style),
        ],
        [
            Paragraph("<b>Answer Evaluation</b>", table_cell_bold),
            Paragraph("Deterministic (0.001s)", table_cell_style),
            Paragraph("Grades quiz answers instantly against verified questions without network lag.", table_cell_style),
        ],
        [
            Paragraph("<b>Adaptive Learning</b>", table_cell_bold),
            Paragraph("Agentic Policy", table_cell_style),
            Paragraph("Applies 4-tier coaching decision (revision, practice, progress, advanced).", table_cell_style),
        ],
        [
            Paragraph("<b>Progress Tracking</b>", table_cell_bold),
            Paragraph("Deterministic", table_cell_style),
            Paragraph("Maintains historical attempts, score averages, and claimed vs validated status.", table_cell_style),
        ],
        [
            Paragraph("<b>Role Readiness</b>", table_cell_bold),
            Paragraph("Deterministic Math", table_cell_style),
            Paragraph("Computes overall readiness percentage strictly from validated core skills.", table_cell_style),
        ],
        [
            Paragraph("<b>Resource Recommender</b>", table_cell_bold),
            Paragraph("MCP Layer + Local", table_cell_style),
            Paragraph("Selects dependency-aware learning resources from verified 82-course catalog.", table_cell_style),
        ],
        [
            Paragraph("<b>Next Best Action Router</b>", table_cell_bold),
            Paragraph("Deterministic Rules", table_cell_style),
            Paragraph("Directs candidate: take quiz, review prereq, study course, or mock interview.", table_cell_style),
        ],
    ]
    nodes_table = Table(nodes_data, colWidths=[120, 110, 310])
    nodes_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_purple_dark),
        ('BOX', (0, 0), (-1, -1), 0.75, c_border),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(nodes_table)
    story.append(Spacer(1, 8))

    story.append(Paragraph("Chapter 2: User Onboarding & Candidate Profile (Tab 1)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=c_accent, spaceBefore=1, spaceAfter=6))
    story.append(Paragraph(
        "<b>Step-by-Step Onboarding:</b><br/>"
        "1. <b>Resume Upload:</b> Drag-and-drop any PDF, DOCX, or TXT resume into the sidebar. Name and technical skills are extracted automatically.<br/>"
        "2. <b>Target Role:</b> Choose from <i>AI Engineer</i>, <i>Data Engineer</i>, <i>ML Engineer</i>, or <i>Data Analyst</i>.<br/>"
        "3. <b>Commitment Settings:</b> Configure daily study hours (e.g. 2.0 hrs/day) and target duration (e.g. 8 weeks).<br/>"
        "4. <b>Dashboard Cards:</b> Real-time metric cards display Overall Role Readiness (%), Validated Skills Count, Identified Gaps, and Milestone Week.",
        body_style,
    ))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 3: SKILLS & COURSES MODULE (TAB 5)
    # =========================================================================
    story.append(Paragraph("Chapter 3: Verified Skills & Courses Module (Tab 5)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=c_accent, spaceBefore=1, spaceAfter=6))

    story.append(Paragraph("3.1 Module Purpose & Zero-Hallucination Policy", h2_style))
    story.append(Paragraph(
        "The <b>📚 Skills & Courses</b> module provides a fully integrated learning catalog and tracking hub. "
        "In accordance with production safety requirements, <b>zero course URLs or metadata are generated by LLMs</b>. "
        "All course recommendations are retrieved from a verified, maintained catalog of <b>82 real-world courses</b> "
        "originating from trusted platforms: Coursera, Udemy, freeCodeCamp, DeepLearning.AI, Google Cloud Skills Boost, "
        "Microsoft Learn, and Hugging Face.",
        body_style,
    ))

    story.append(Paragraph("3.2 Skills Readiness Dashboard", h2_style))
    skills_dash_data = [
        [
            Paragraph("<b>Metric Card</b>", table_header_style),
            Paragraph("<b>Value / Indicator</b>", table_header_style),
            Paragraph("<b>Purpose & Behavioral Logic</b>", table_header_style),
        ],
        [
            Paragraph("<b>Role Requirements</b>", table_cell_bold),
            Paragraph("Total required skills for role", table_cell_style),
            Paragraph("Dynamically retrieved from benchmark profile (e.g. 7 core + 6 additional).", table_cell_style),
        ],
        [
            Paragraph("<b>Skills Acquired</b>", table_cell_bold),
            Paragraph("Green badge count", table_cell_style),
            Paragraph("Skills extracted from resume or successfully passed in diagnostic testing.", table_cell_style),
        ],
        [
            Paragraph("<b>Identified Gaps</b>", table_cell_bold),
            Paragraph("Red badge count", table_cell_style),
            Paragraph("Missing competencies prioritized for immediate course recommendations.", table_cell_style),
        ],
        [
            Paragraph("<b>Skills in Progress</b>", table_cell_bold),
            Paragraph("Orange badge count", table_cell_style),
            Paragraph("Skills linked to courses currently marked 'In Progress' by the user.", table_cell_style),
        ],
        [
            Paragraph("<b>Skill Readiness %</b>", table_cell_bold),
            Paragraph("Progress bar (0-100%)", table_cell_style),
            Paragraph("Weighted proportion of acquired role skills relative to role demand.", table_cell_style),
        ],
    ]
    skills_dash_table = Table(skills_dash_data, colWidths=[120, 130, 290])
    skills_dash_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_accent),
        ('BOX', (0, 0), (-1, -1), 0.75, c_border),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(skills_dash_table)
    story.append(Spacer(1, 8))

    story.append(Paragraph("3.3 Multi-Faceted Search & Filtering", h2_style))
    story.append(Paragraph(
        "Learners can filter and search across the entire verified catalog through 6 synchronized controls:<br/>"
        "&bull; <b>Search by Name/Skill:</b> Full-text substring search across course titles, skills, and descriptions.<br/>"
        "&bull; <b>Difficulty Level:</b> Beginner, Intermediate, and Advanced.<br/>"
        "&bull; <b>Cost Filter:</b> All, Free Only (freeCodeCamp, Microsoft, Google), or Paid / Subscription.<br/>"
        "&bull; <b>Category Filter:</b> Machine Learning, Generative AI, Data Engineering, Data Science, Cloud & DevOps, Core Engineering.<br/>"
        "&bull; <b>Platform Filter:</b> Coursera, Udemy, DeepLearning.AI, freeCodeCamp, Google Cloud, Microsoft Learn, Hugging Face.<br/>"
        "&bull; <b>Sorting:</b> By Relevance & Rating, or Estimated Duration (Shortest to Longest).",
        body_style,
    ))

    story.append(Spacer(1, 6))
    story.append(Paragraph("3.4 Course Progress Tracking & Persistence", h2_style))
    story.append(Paragraph(
        "Every course card features interactive buttons: <b>'Start Learning'</b> (transitions to In Progress), "
        "<b>'Mark Completed'</b> (marks completed), and <b>'Go to Course'</b> (opens official URL in new tab). "
        "All states persist in SQLite under the candidate's isolated user record. "
        "In accordance with the <i>Claimed != Validated</i> rule, completing a course does NOT automatically validate a skill "
        "without passing a diagnostic assessment.",
        body_style,
    ))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 4: SKILL GAPS, QUIZZES & FLASHCARDS (TABS 4 & 6)
    # =========================================================================
    story.append(Paragraph("Chapter 4: Skill Gaps & Diagnostic Quizzes (Tabs 4 & 6)", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=c_accent, spaceBefore=1, spaceAfter=6))

    story.append(Paragraph("4.1 Skill-Gap Analysis & One-Click Course Navigation (Tab 4)", h2_style))
    story.append(Paragraph(
        "In Tab 4, candidate competencies are analyzed against the selected job role. Gaps are categorized into "
        "<b>High Impact</b> (missing core skills), <b>Medium Impact</b> (missing additional skills), and <b>Low Impact / Electives</b>. "
        "Beside every identified missing skill, a prominent <b>'View Recommended Courses'</b> button is provided. "
        "Clicking this button automatically navigates the learner to the <b>📚 Skills & Courses</b> tab, pre-filtering "
        "courses specifically mapped to that missing skill.",
        body_style,
    ))

    story.append(Paragraph("4.2 Instant Deterministic Diagnostic Assessments (Tab 6)", h2_style))
    story.append(Paragraph(
        "1. <b>Configurable Quiz Generation:</b> Select Topic / Skill from role requirements, difficulty (Easy/Medium/Hard), "
        "and question count (1 to 10).<br/>"
        "2. <b>Instant 0.001s Evaluation:</b> Answer evaluation is executed deterministically without LLM network timeouts. "
        "Answers are evaluated instantaneously upon form submission.<br/>"
        "3. <b>Comprehensive Performance Scoreboard:</b> Renders Final Score (out of 10.0), Percentage (%), "
        "Number Correct (e.g. 4/5), and Coaching Verdict (<i>Needs Revision, Developing, Good, Strong</i>).<br/>"
        "4. <b>Question-by-Question Feedback:</b> Expandable review cards show submitted answer, correct answer, "
        "detailed technical rationale, and specific missing concepts to review.<br/>"
        "5. <b>Automated Adaptive Trigger:</b> A passing score (&ge; 7.0/10) automatically validates the skill in "
        "SQLite and unlocks subsequent milestones; scores below 7.0 automatically insert revision tasks.",
        body_style,
    ))

    story.append(Spacer(1, 6))
    story.append(Paragraph("4.3 Diagnostic Assessment Evaluation Rubric & Adaptive Action Matrix", h2_style))
    story.append(Paragraph(
        "Submitted answers are evaluated instantaneously against reference rubrics without network latency. "
        "The coaching engine maps performance directly to deterministic adaptive actions:",
        body_style,
    ))

    rubric_data = [
        [
            Paragraph("<b>Score Range</b>", table_header_style),
            Paragraph("<b>Coaching Verdict</b>", table_header_style),
            Paragraph("<b>Skill Validation</b>", table_header_style),
            Paragraph("<b>Adaptive Learning Decision</b>", table_header_style),
        ],
        [
            Paragraph("<b>0.0 - 3.9 / 10</b>", table_cell_bold),
            Paragraph("<font color='#b91c1c'><b>Needs Revision</b></font>", table_cell_style),
            Paragraph("Unvalidated (0 pts)", table_cell_style),
            Paragraph("Downgrades difficulty to Easy; schedules foundational prerequisite course.", table_cell_style),
        ],
        [
            Paragraph("<b>4.0 - 6.9 / 10</b>", table_cell_bold),
            Paragraph("<font color='#d97706'><b>Developing</b></font>", table_cell_style),
            Paragraph("Unvalidated (Developing)", table_cell_style),
            Paragraph("Inserts targeted practice exercises and reinforces practical code labs.", table_cell_style),
        ],
        [
            Paragraph("<b>7.0 - 8.9 / 10</b>", table_cell_bold),
            Paragraph("<font color='#15803d'><b>Good</b></font>", table_cell_style),
            Paragraph("<b>Validated (Passed)</b>", table_cell_style),
            Paragraph("Unlocks downstream dependencies; advances to next sequential topic.", table_cell_style),
        ],
        [
            Paragraph("<b>9.0 - 10.0 / 10</b>", table_cell_bold),
            Paragraph("<font color='#4338ca'><b>Strong (Mastery)</b></font>", table_cell_style),
            Paragraph("<b>Validated (Mastery)</b>", table_cell_style),
            Paragraph("Awards full validation credit; accelerates learner toward capstone projects.", table_cell_style),
        ],
    ]
    rubric_table = Table(rubric_data, colWidths=[90, 110, 110, 230])
    rubric_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_secondary),
        ('BOX', (0, 0), (-1, -1), 0.75, c_border),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(rubric_table)
    story.append(PageBreak())

    # =========================================================================
    # PAGE 5: INTERVIEW, ATS, ROADMAP, AGENT & MCP (TABS 2, 3, 7, 8, 9, 10)
    # =========================================================================
    story.append(Paragraph("Chapter 5: Interviews, ATS, Roadmap & Autonomous Agent", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=c_accent, spaceBefore=1, spaceAfter=6))

    story.append(Paragraph("5.1 AI Mock Interview & ATS JD Matcher (Tabs 2 & 3)", h2_style))
    story.append(Paragraph(
        "<b>AI Mock Interviewer (Tab 2):</b> Conducts realistic technical interview rounds with text or audio transcript inputs. "
        "Scores Technical Accuracy (1-10), Communication Clarity, and STAR Structure. High scores directly validate skills.<br/>"
        "<b>JD Match & ATS Analyzer (Tab 3):</b> Pastes real job descriptions to compute ATS match percentage, "
        "identifies missing core keywords, and suggests specific resume phrasing enhancements.",
        body_style,
    ))

    story.append(Paragraph("5.2 Adaptive Learning Roadmap (Tab 7)", h2_style))
    story.append(Paragraph(
        "Tab 7 organizes the curriculum into a multi-week schedule. Enrolled courses from Tab 5 appear directly attached to "
        "their respective weekly topics. Assessment performance dynamically triggers plan modifications: diagnostic failures "
        "automatically insert reinforcement checkpoints.",
        body_style,
    ))

    story.append(Paragraph("5.3 Next Best Action Router & Autonomous Agent Loop (Tab 8)", h2_style))
    router_data = [
        [
            Paragraph("<b>Candidate State Condition</b>", table_header_style),
            Paragraph("<b>Next Best Action</b>", table_header_style),
            Paragraph("<b>Automated Coach Recommendation</b>", table_header_style),
        ],
        [
            Paragraph("No validated skills in profile", table_cell_style),
            Paragraph("<b>TAKE_QUIZ</b>", table_cell_bold),
            Paragraph("Schedule foundational diagnostic assessment to establish baseline.", table_cell_style),
        ],
        [
            Paragraph("Diagnostic score < 5.0 / 10", table_cell_style),
            Paragraph("<b>REVIEW_PREREQUISITE</b>", table_cell_bold),
            Paragraph("Direct candidate to prerequisite course before retaking quiz.", table_cell_style),
        ],
        [
            Paragraph("Diagnostic score 5.0 - 6.9", table_cell_style),
            Paragraph("<b>PRACTICE_EXERCISES</b>", table_cell_bold),
            Paragraph("Provide hands-on coding exercises and targeted flashcards.", table_cell_style),
        ],
        [
            Paragraph("Core skills validated >= 70%", table_cell_style),
            Paragraph("<b>START_PROJECT</b>", table_cell_bold),
            Paragraph("Assign practical capstone project to prove end-to-end integration.", table_cell_style),
        ],
        [
            Paragraph("Role readiness >= 85%", table_cell_style),
            Paragraph("<b>MOCK_INTERVIEW</b>", table_cell_bold),
            Paragraph("Launch comprehensive behavioral & technical mock interview.", table_cell_style),
        ],
    ]
    router_table = Table(router_data, colWidths=[160, 140, 240])
    router_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('BOX', (0, 0), (-1, -1), 0.75, c_border),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(router_table)
    story.append(Spacer(1, 6))

    story.append(Paragraph("5.4 MCP Observability & Project Inspection (Tabs 9 & 10)", h2_style))
    story.append(Paragraph(
        "<b>Model Context Protocol (Tab 9):</b> Live telemetry displays execution counts, sub-millisecond latencies, "
        "and offline fallback events for Learning Resource and GitHub Review MCP servers.<br/>"
        "<b>GitHub Project Review (Tab 10):</b> Submits GitHub repositories for automated architectural inspection, "
        "code evidence verification, and formal skill validation.",
        body_style,
    ))
    story.append(PageBreak())

    # =========================================================================
    # PAGE 6: INSTALLATION, CONFIGURATION & TROUBLESHOOTING
    # =========================================================================
    story.append(Paragraph("Chapter 6: Installation, Configuration & FAQ", h1_style))
    story.append(HRFlowable(width="100%", thickness=1, color=c_accent, spaceBefore=1, spaceAfter=6))

    story.append(Paragraph("6.1 Setup & Running Instructions", h2_style))
    story.append(Paragraph(
        "<b>1. Requirements:</b> Python 3.11 - 3.13 on Windows, macOS, or Linux.<br/>"
        "<b>2. Install Dependencies:</b> <font name='Courier'>pip install -r requirements.txt</font><br/>"
        "<b>3. Environment Configuration (.env):</b><br/>"
        "<font name='Courier'>OPENROUTER_API_KEY=your_key_here<br/>"
        "DATABASE_PATH=database/learning_coach.db<br/>"
        "MCP_ENABLED=true</font><br/>"
        "<b>4. Launch App:</b> <font name='Courier'>streamlit run app.py</font> (accessible at http://localhost:8501)",
        body_style,
    ))

    story.append(Spacer(1, 4))
    story.append(Paragraph("6.2 SQLite Database Architecture", h2_style))
    db_schema_data = [
        [
            Paragraph("<b>Table Name</b>", table_header_style),
            Paragraph("<b>Primary Key / Keys</b>", table_header_style),
            Paragraph("<b>Contents & Associated Functions</b>", table_header_style),
        ],
        [
            Paragraph("<font name='Courier'>users</font>", table_cell_bold),
            Paragraph("id (TEXT)", table_cell_style),
            Paragraph("Candidate name, email, target role, experience level, timestamps.", table_cell_style),
        ],
        [
            Paragraph("<font name='Courier'>courses</font>", table_cell_bold),
            Paragraph("id (TEXT)", table_cell_style),
            Paragraph("Catalog of 82 verified courses: title, provider, skill, url, difficulty, cost.", table_cell_style),
        ],
        [
            Paragraph("<font name='Courier'>user_course_progress</font>", table_cell_bold),
            Paragraph("id (TEXT), user_id, course_id", table_cell_style),
            Paragraph("Tracks 'Not Started', 'In Progress', 'Completed' statuses per user.", table_cell_style),
        ],
        [
            Paragraph("<font name='Courier'>quiz_attempts</font>", table_cell_bold),
            Paragraph("id (TEXT), user_id", table_cell_style),
            Paragraph("Historical assessment records, topics, attempt numbers, scores.", table_cell_style),
        ],
        [
            Paragraph("<font name='Courier'>skill_validations</font>", table_cell_bold),
            Paragraph("id (TEXT), user_id, skill", table_cell_style),
            Paragraph("Claimed vs Validated status, assessment score, source proof.", table_cell_style),
        ],
        [
            Paragraph("<font name='Courier'>mcp_tool_logs</font>", table_cell_bold),
            Paragraph("id (TEXT), server_name", table_cell_style),
            Paragraph("Tool execution telemetry, sanitized arguments, latency in ms.", table_cell_style),
        ],
    ]
    db_table = Table(db_schema_data, colWidths=[130, 130, 280])
    db_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), c_primary),
        ('BOX', (0, 0), (-1, -1), 0.75, c_border),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ('TOPPADDING', (0, 0), (-1, -1), 2.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(db_table)

    story.append(Spacer(1, 6))
    story.append(Paragraph("6.3 Frequently Asked Questions (FAQ)", h2_style))
    story.append(Paragraph("<b>Q: Are quiz answers evaluated by an external LLM?</b><br/>"
                           "A: No. Multiple-choice questions are evaluated 100% deterministically by comparing against verified correct answers. "
                           "This guarantees sub-millisecond evaluation without network timeouts or hallucinations.", bullet_style))
    story.append(Paragraph("<b>Q: Does completing a course automatically mark a skill as mastered?</b><br/>"
                           "A: No. In compliance with the <i>Claimed != Validated</i> policy, completing a course changes course status to Completed, "
                           "but true skill validation requires demonstrating proficiency on a diagnostic assessment (>=7.0) or mock interview.", bullet_style))
    story.append(Paragraph("<b>Q: What happens if the Model Context Protocol (MCP) server is offline?</b><br/>"
                           "A: The system automatically engages its built-in fallback layer, serving learning resources directly from the local JSON "
                           "catalog without disruption. Fallback flags are recorded in observability telemetry.", bullet_style))

    story.append(Spacer(1, 10))
    signoff_data = [[
        Paragraph(
            "<b>Agentic AI Learning Coach — Enterprise Manual v2.5</b><br/>"
            "Developed with Python, Streamlit, LangGraph, and Model Context Protocol.<br/>"
            "&copy; 2026 AI Personalized Learning & Skill-Gap Coach System. All rights reserved.",
            table_cell_style,
        )
    ]]
    signoff_table = Table(signoff_data, colWidths=[540])
    signoff_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ('BOX', (0, 0), (-1, -1), 1, c_border),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(signoff_table)

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Successfully generated user manual at: {output_filename}")


if __name__ == "__main__":
    out_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "AI_Learning_Coach_User_Manual.pdf")
    out_file = os.path.abspath(out_file)
    build_manual_pdf(out_file)
