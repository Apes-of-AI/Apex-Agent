"""
APEX AI Solicitation Intelligence Reports
Converts the structured output from llm_analyzer.py into a
human-readable Markdown report.
This report is preliminary decision support. It does not establish
legal compliance, contractor eligibility, or a final bid decision.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import datetime, timezone
from typing import Any


def _clean_filename(value: str) -> str:
    """Return a filesystem-safe filename component."""
    name = os.path.splitext(os.path.basename(str(value or "Solicitation")))[0]
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._-")
    return name[:80] or "Solicitation"


def _display_value(value: Any) -> str:
    """Convert structured values into readable Markdown text."""
    if value is None:
        return "Not identified in the supplied analysis."

    if isinstance(value, bool):
        return "Yes" if value else "No"

    if isinstance(value, (int, float)):
        return str(value)

    if isinstance(value, str):
        return value.strip() or "Not identified in the supplied analysis."

    if isinstance(value, dict):
        lines = []
        for key, item in value.items():
            if str(key).startswith("_"):
                continue
            label = str(key).replace("_", " ").strip().title()
            if isinstance(item, (dict, list)):
                lines.append(f"**{label}:**")
                lines.append(_display_value(item))
            else:
                lines.append(f"**{label}:** {_display_value(item)}")
        return "\n\n".join(lines) if lines else "No details provided."

    if isinstance(value, list):
        if not value:
            return "No items identified."

        lines = []
        for item in value:
            if isinstance(item, dict):
                # Preserve evidence and other structured details.
                parts = []
                for key, detail in item.items():
                    if str(key).startswith("_"):
                        continue
                    label = str(key).replace("_", " ").strip().title()
                    parts.append(f"**{label}:** {_display_value(detail)}")
                lines.append("- " + "; ".join(parts))
            else:
                lines.append(f"- {_display_value(item)}")
        return "\n".join(lines)

    return str(value)


def _section(title: str, content: Any) -> str:
    return f"## {title}\n\n{_display_value(content)}\n"


def generate_ai_intelligence_markdown(
    ai_analysis: dict,
    source_filename: str | None = None,
) -> str:
    """
    Generate a Markdown intelligence report from the AI analysis result.
    Args:
        ai_analysis: Structured dictionary returned by
            analyze_solicitation_with_ai().
        source_filename: Optional original solicitation filename.
    Returns:
        Complete Markdown report as a string.
    """
    if not isinstance(ai_analysis, dict) or not ai_analysis:
        raise ValueError("A valid AI solicitation analysis is required.")

    metadata = ai_analysis.get("_apex_metadata", {})
    generated_at = datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )
    source = source_filename or ai_analysis.get(
        "source_filename",
        "Not provided",
    )

    lines = [
        "# APEX AI Solicitation Intelligence Report",
        "",
        "**Apes of AI**",
        "",
        f"- **Source document:** {source}",
        f"- **Generated:** {generated_at}",
        f"- **AI model:** {metadata.get('model', 'Not recorded')}",
        "- **Report type:** AI-assisted solicitation interpretation",
        "",
        "---",
        "",
        "## Executive Summary",
        "",
        _display_value(ai_analysis.get("executive_summary")),
        "",
        _section(
            "Government Objective",
            ai_analysis.get("government_objective"),
        ),
        _section(
            "Required Deliverables",
            ai_analysis.get("required_deliverables"),
        ),
        _section(
            "Technical Requirements",
            ai_analysis.get("technical_requirements"),
        ),
        _section(
            "Mandatory Qualifications",
            ai_analysis.get("mandatory_qualifications"),
        ),
        _section(
            "Security and Compliance",
            ai_analysis.get("security_and_compliance"),
        ),
        _section(
            "Submission Requirements",
            ai_analysis.get("submission_requirements"),
        ),
        _section(
            "Performance Risks",
            ai_analysis.get("performance_risks"),
        ),
        _section(
            "Missing or Ambiguous Information",
            ai_analysis.get("missing_or_ambiguous_information"),
        ),
        _section(
            "Questions for the Contracting Officer",
            ai_analysis.get("questions_for_contracting_officer"),
        ),
        _section(
            "Potential Business Fit",
            ai_analysis.get("potential_business_fit"),
        ),
        _section(
            "Evidence and Supporting Excerpts",
            ai_analysis.get("evidence_and_citations"),
        ),
        _section(
            "Assumptions",
            ai_analysis.get("assumptions"),
        ),
        _section(
            "Confidence Assessment",
            ai_analysis.get("confidence"),
        ),
        "## APEX Human Review Checklist",
        "",
        "- [ ] Verify every requirement against the complete official solicitation.",
        "- [ ] Review all solicitation amendments and attachments.",
        "- [ ] Confirm submission instructions, deadlines, and delivery method.",
        "- [ ] Confirm applicable NAICS, PSC, and set-aside information.",
        "- [ ] Verify company eligibility and any required registrations or certifications.",
        "- [ ] Evaluate staffing, technical capability, schedule, and past-performance requirements.",
        "- [ ] Review security, privacy, data-handling, and compliance obligations.",
        "- [ ] Confirm pricing assumptions and contract terms.",
        "- [ ] Complete an independent bid/no-bid review.",
        "",
        "## Report Limitations",
        "",
        "This report is an AI-generated interpretation of the evidence "
        "provided to APEX. It may omit context, misunderstand language, "
        "or produce incomplete interpretations. Extracted text may not "
        "include every page, attachment, table, amendment, or incorporated "
        "document. Supporting excerpts and interpretations must be checked "
        "against the complete official solicitation.",
        "",
        "APEX does not determine legal compliance, establish contractor "
        "eligibility, guarantee award outcomes, or make the final bid/no-bid "
        "decision. A qualified human reviewer remains responsible for "
        "validating all findings.",
        "",
        "---",
        "",
        f"*Generated by APEX | Apes of AI | {generated_at}*",
        "",
    ]

    return "\n".join(lines)


def save_ai_intelligence_report(
    ai_analysis: dict,
    source_filename: str | None = None,
    output_dir: str | None = None,
) -> str:
    """
    Save the AI intelligence report and return its local file path.
    """
    markdown = generate_ai_intelligence_markdown(
        ai_analysis=ai_analysis,
        source_filename=source_filename,
    )

    report_directory = output_dir or tempfile.mkdtemp(
        prefix="apex_ai_intelligence_"
    )
    os.makedirs(report_directory, exist_ok=True)

    source = source_filename or ai_analysis.get(
        "source_filename",
        "Solicitation",
    )
    safe_source = _clean_filename(source)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = (
        f"APEX_AI_Intelligence_{safe_source}_{timestamp}.md"
    )
    filepath = os.path.join(report_directory, filename)

    with open(filepath, "w", encoding="utf-8") as report_file:
        report_file.write(markdown)

    return filepath
