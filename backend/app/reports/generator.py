from __future__ import annotations

import io
from html import escape
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_markdown_report(
    *,
    title: str,
    domain: str,
    scan_date: str,
    overall_score: float,
    category_scores: dict[str, Any],
    findings: list[dict[str, Any]],
    ai_summary: dict[str, Any] | None = None,
    brand_name: str = "LostRevenue",
) -> str:
    lines = [
        f"# {title}",
        "",
        f"**Prepared by:** {brand_name}  ",
        f"**Website:** {domain}  ",
        f"**Audit Date:** {scan_date}  ",
        f"**Conversion Health Score:** {overall_score}/100 *(heuristic assessment, not a measured conversion rate)*",
        "",
        "## Category Breakdown",
        "",
        "| Category | Score |",
        "| --- | --- |",
    ]
    for k, v in category_scores.items():
        lines.append(f"| {k.replace('_', ' ').title()} | {v}/100 |")

    if ai_summary and ai_summary.get("executive_summary"):
        lines.extend(["", "## Executive Summary", "", ai_summary["executive_summary"]])

    lines.extend(["", "## Prioritized Findings & Evidence", ""])
    for idx, f in enumerate(findings, start=1):
        lines.extend(
            [
                f"### {idx}. {f['title']} (`{f['severity'].upper()}` | Confidence: `{f['confidence']}`)",
                f"- **Page:** {f['affected_page']} ({f.get('location', 'Page')})",
                f"- **Category:** {f['category'].replace('_', ' ').title()} | **Priority Score:** {f.get('priority_score', 0)}/100",
                f"- **Observed Evidence:** {f['evidence']}",
                f"- **Why It Matters:** {f['why_it_matters']}",
                f"- **Recommended Fix:** {f['recommended_fix']}",
                "",
            ]
        )

    lines.extend(
        [
            "---",
            "*Note: Website scans identify observed technical and heuristic UX barriers. "
            "Actual financial impact requires user-supplied analytics or conversion data.*",
        ]
    )
    return "\n".join(lines)


def generate_pdf_report(
    *,
    title: str,
    domain: str,
    scan_date: str,
    overall_score: float,
    category_scores: dict[str, Any],
    findings: list[dict[str, Any]],
    ai_summary: dict[str, Any] | None = None,
    brand_name: str = "LostRevenue",
) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, rightMargin=48, leftMargin=48, topMargin=48, bottomMargin=48)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("LRTitle", parent=styles["Heading1"], fontSize=20, textColor=colors.HexColor("#0f172a"), spaceAfter=6)
    sub_style = ParagraphStyle("LRSub", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#475569"), spaceAfter=14)
    h2_style = ParagraphStyle("LRH2", parent=styles["Heading2"], fontSize=13, textColor=colors.HexColor("#0f172a"), spaceBefore=12, spaceAfter=6)
    body_style = ParagraphStyle("LRBody", parent=styles["Normal"], fontSize=9.5, leading=13.5, textColor=colors.HexColor("#1e293b"))

    story = [
        Paragraph(escape(title), title_style),
        Paragraph(
            f"Prepared by {escape(brand_name)} &bull; Website: {escape(domain)} &bull; Date: {escape(scan_date)} &bull; "
            f"Conversion Health Score: <b>{overall_score}/100</b>",
            sub_style,
        ),
    ]

    if ai_summary and ai_summary.get("executive_summary"):
        story.append(Paragraph("Executive Summary", h2_style))
        story.append(Paragraph(escape(ai_summary["executive_summary"]), body_style))
        story.append(Spacer(1, 8))

    if category_scores:
        story.append(Paragraph("Category Scores", h2_style))
        rows = [["Category", "Score"]] + [
            [k.replace("_", " ").title(), f"{v}/100"] for k, v in category_scores.items()
        ]
        table = Table(rows, colWidths=[300, 100])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(table)
        story.append(Spacer(1, 10))

    story.append(Paragraph("Prioritized Findings", h2_style))
    for idx, f in enumerate(findings[:20], start=1):
        story.append(
            Paragraph(
                f"<b>{idx}. {escape(f['title'])}</b> [{escape(f['severity'].upper())} | Confidence: {escape(f['confidence'])}]",
                body_style,
            )
        )
        story.append(Paragraph(f"<i>Evidence:</i> {escape(f['evidence'])}", body_style))
        story.append(Paragraph(f"<i>Recommended Fix:</i> {escape(f['recommended_fix'])}", body_style))
        story.append(Spacer(1, 6))

    story.append(Spacer(1, 10))
    story.append(
        Paragraph(
            "<i>Disclaimer: Heuristic website conversion health assessment based on observed technical and UX signals. "
            "Not a measured conversion rate or guaranteed revenue projection.</i>",
            sub_style,
        )
    )

    doc.build(story)
    return buf.getvalue()


def generate_score_card_svg(
    *,
    domain: str,
    score: float,
    scan_date: str,
    key_finding: str,
    brand_name: str = "LostRevenue",
) -> str:
    accent = "#10b981" if score >= 75 else "#f59e0b" if score >= 50 else "#ef4444"
    safe_domain = escape(domain[:45])
    safe_finding = escape(key_finding[:85])
    safe_brand = escape(brand_name[:32])
    safe_date = escape(scan_date[:16])

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="420" viewBox="0 0 800 420">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#1e293b"/>
    </linearGradient>
  </defs>
  <rect width="800" height="420" rx="20" fill="url(#bg)"/>
  <text x="48" y="64" fill="#94a3b8" font-family="Inter, Arial, sans-serif" font-size="16" font-weight="600">{safe_brand} • CONVERSION HEALTH REPORT</text>
  <text x="48" y="114" fill="#f8fafc" font-family="Inter, Arial, sans-serif" font-size="34" font-weight="700">{safe_domain}</text>
  <text x="48" y="146" fill="#94a3b8" font-family="Inter, Arial, sans-serif" font-size="15">Audited on {safe_date}</text>
  <rect x="48" y="185" width="460" height="110" rx="12" fill="#0b1220" stroke="#334155"/>
  <text x="68" y="218" fill="#94a3b8" font-family="Inter, Arial, sans-serif" font-size="13" font-weight="600">TOP OBSERVED OPPORTUNITY</text>
  <text x="68" y="252" fill="#e2e8f0" font-family="Inter, Arial, sans-serif" font-size="16">{safe_finding}</text>
  <circle cx="640" cy="210" r="82" fill="#0b1220" stroke="{accent}" stroke-width="12"/>
  <text x="640" y="216" text-anchor="middle" fill="#f8fafc" font-family="Inter, Arial, sans-serif" font-size="44" font-weight="700">{score}</text>
  <text x="640" y="246" text-anchor="middle" fill="#94a3b8" font-family="Inter, Arial, sans-serif" font-size="14">OUT OF 100</text>
  <text x="48" y="376" fill="#64748b" font-family="Inter, Arial, sans-serif" font-size="13">Stop losing customers. Find the leaks. Fix the experience.</text>
</svg>"""
