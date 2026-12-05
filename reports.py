"""APEX intelligence report generator.
Converts deterministic solicitation analysis results into downloadable
Markdown reports. This module does not make bid/no-bid decisions.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from typing import Any


REPORT_DIR = "/tmp/apex_reports"


def _clean_filename(value: str) -> str:
    """Convert a value into a safe filename."""
    value = re.sub(r"[^A-Za-z0-9._-]+", "_", str(value))
    return value.strip("._-")[:80] or "solicitation"


def _format_value(value: Any, indent: int = 0) -> str:
    """Format nested values as readable Markdown."""
    prefix = "  " * indent

    if value is None:
        return "Not provided"

    if isinstance(value, bool):
        return "Yes" if value else "No"

    if isinstance(value, dict):
        if not value:
            return "Not provided"

        lines = []
        for key, item in value.items():
            label = str(key).replace("_", " ").title()

            if isinstance(item, (dict, list)):
                lines.append(f"{prefix}- **{label}:**")
                lines.append(_format_value(item, indent + 1))
            else:
                lines.append(
                    f"{prefix}- **{label}:** {item if item not in (None, '') else 'Not provided'}"
                )

        return "\n".join(lines)

    if isinstance(value, list):
        if not value:
            return "None identified"

        lines = []
        for item in value:
            if isinstance(item, (dict, list)):
                lines.append(f"{prefix}-")
                lines.append(_format_value(item, indent + 1))
            else:
                lines.append(f"{prefix}- {item}")

        return "\n".join(lines)

    return str(value)


def _section(title: str, content: Any) -> str:
    """Build a report section."""
    return f"\n## {title}\n\n{_format_value(content)}\n"


def generate_solicitation_markdown(analysis: dict[str, Any]) -> str:
    """Generate a complete Markdown report from PDF analysis results."""

    if not isinstance(analysis, dict):
        raise ValueError("The solicitation analysis must be a dictionary.")

    filename = analysis.get("filename", "Uploaded solicitation")
    metadata = analysis.get("metadata", {})
    quality = analysis.get("quality", {})
    identifiers = analysis.get("identifiers", {})
    sections = analysis.get("sections", {})
    requirements = analysis.get("requirements", {})
    deadlines = analysis.get("deadline_candidates", [])
    review_notes = analysis.get("review_notes", [])
    extracted_text = analysis.get("extracted_text", "")

    generated_at = datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M UTC"
    )

    report = [
        "# APEX — Solicitation Intelligence Report",
        "",
        f"**Source document:** {filename}",
        f"**Report generated:** {generated_at}",
        "**Analysis method:** Deterministic document extraction",
        "",
        "> This report organizes information extracted from the uploaded "
        "document. It is decision support, not a legal review, eligibility "
        "determination, or final bid/no-bid recommendation. Verify all "
        "requirements against the official solicitation and its amendments.",
        "",
        "---",
        "",
        "## Executive Summary",
        "",
        "This report summarizes the document metadata, identified "
        "solicitation information, detected sections, extracted requirements, "
        "and possible deadline references.",
        "",
    ]

    report.append(_section("Document Metadata", metadata))
    report.append(_section("Document Quality Assessment", quality))
    report.append(_section("Solicitation Identifiers", identifiers))
    report.append(_section("Detected Solicitation Sections", sections))
    report.append(_section("Extracted Requirements", requirements))
    report.append(_section("Potential Deadlines — Verify Manually", deadlines))
    report.append(_section("Review Notes and Warnings", review_notes))

    if extracted_text:
        text = str(extracted_text).strip()
        report.extend([
            "\n## Extracted Document Text\n",
            "<details>",
            "<summary>Expand extracted text</summary>",
            "",
            "```text",
            text,
            "```",
            "",
            "</details>",
            "",
        ])

    report.extend([
        "\n---",
        "",
        "## Required Human Review",
        "",
        "- Confirm the solicitation is still active on SAM.gov.",
        "- Review every amendment and attachment.",
        "- Verify submission instructions, deadline, and time zone.",
        "- Confirm NAICS, PSC, set-aside, and eligibility requirements.",
        "- Review security, staffing, experience, and certification requirements.",
        "- Confirm Apes of AI can perform the work with available resources.",
        "- Make the final bid/no-bid decision only after reviewing the complete solicitation.",
        "",
        "**APEX — Apes of AI Opportunity Intelligence**",
        "",
    ])

    return "\n".join(report)


def save_solicitation_report(
    analysis: dict[str, Any],
    output_dir: str = REPORT_DIR,
) -> str:
    """Generate and save a Markdown report. Returns its file path."""

    os.makedirs(output_dir, exist_ok=True)

    filename = analysis.get("filename", "solicitation")
    base_name = _clean_filename(
        os.path.splitext(os.path.basename(str(filename)))[0]
    )

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    report_name = f"APEX_{base_name}_{timestamp}.md"
    report_path = os.path.join(output_dir, report_name)

    markdown = generate_solicitation_markdown(analysis)

    with open(report_path, "w", encoding="utf-8") as report_file:
        report_file.write(markdown)

    return report_path
