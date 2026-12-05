"""
APEX — Solicitation Document Intelligence
Apes of AI
Extracts and organizes information from uploaded PDF
government solicitation documents.
Uses deterministic text extraction and keyword detection.
Does not make legal or eligibility determinations.
"""

from __future__ import annotations

import os
import re
from collections import defaultdict
from typing import Any

import fitz


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

MAX_FILE_SIZE_MB = 50
MAX_PAGES = 500

SECTION_PATTERNS = {
    "Scope of Work": [
        r"statement of work",
        r"scope of work",
        r"performance work statement",
        r"pws",
        r"technical requirements",
        r"work requirements",
    ],
    "Submission Instructions": [
        r"submission instructions",
        r"proposal submission",
        r"submission requirements",
        r"submit proposals",
        r"proposal format",
        r"electronic submission",
    ],
    "Evaluation Criteria": [
        r"evaluation criteria",
        r"basis of award",
        r"evaluation factors",
        r"source selection",
        r"award criteria",
    ],
    "Past Performance": [
        r"past performance",
        r"relevant experience",
        r"similar contracts",
        r"performance references",
    ],
    "Staffing and Key Personnel": [
        r"key personnel",
        r"staffing requirements",
        r"personnel qualifications",
        r"labor categories",
        r"minimum qualifications",
    ],
    "Security Requirements": [
        r"security requirements",
        r"security clearance",
        r"facility clearance",
        r"personnel clearance",
        r"cmmc",
        r"controlled unclassified information",
        r"\bcui\b",
    ],
    "Certifications and Compliance": [
        r"certifications",
        r"certification requirements",
        r"compliance requirements",
        r"fedramp",
        r"nist",
        r"iso 27001",
        r"section 508",
    ],
    "Deliverables": [
        r"deliverables",
        r"delivery schedule",
        r"technical reports",
        r"project milestones",
        r"acceptance criteria",
    ],
}


# --------------------------------------------------
# PDF TEXT EXTRACTION
# --------------------------------------------------

class SolicitationError(Exception):
    """Raised when a solicitation cannot be processed."""


def extract_pdf_text(pdf_path: str) -> dict[str, Any]:
    """
    Extract text from a PDF using PyMuPDF.
    Returns page-level text and document metadata.
    """

    if not pdf_path or not os.path.isfile(pdf_path):
        raise SolicitationError(
            "The uploaded PDF could not be found."
        )

    file_size = os.path.getsize(pdf_path)

    if file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise SolicitationError(
            f"PDF exceeds the {MAX_FILE_SIZE_MB} MB file limit."
        )

    if not pdf_path.lower().endswith(".pdf"):
        raise SolicitationError(
            "Please upload a PDF document."
        )

    try:
        document = fitz.open(pdf_path)

        if document.is_encrypted:
            if not document.authenticate(""):
                raise SolicitationError(
                    "This PDF is password-protected."
                )

        if len(document) == 0:
            raise SolicitationError(
                "The PDF contains no pages."
            )

        if len(document) > MAX_PAGES:
            raise SolicitationError(
                f"PDF exceeds the {MAX_PAGES}-page processing limit."
            )

        pages = []

        for page_number, page in enumerate(document, start=1):
            text = page.get_text("text").strip()

            pages.append({
                "page": page_number,
                "text": text,
            })

        metadata = document.metadata or {}

        full_text = "\n\n".join(
            page["text"] for page in pages
        )

        document.close()

        if not full_text.strip():
            raise SolicitationError(
                "No readable text was extracted. "
                "The PDF may be scanned or image-based and require OCR."
            )

        return {
            "filename": os.path.basename(pdf_path),
            "page_count": len(pages),
            "metadata": metadata,
            "pages": pages,
            "full_text": full_text,
            "character_count": len(full_text),
        }

    except SolicitationError:
        raise

    except Exception as exc:
        raise SolicitationError(
            f"Unable to read PDF: {exc}"
        ) from exc


# --------------------------------------------------
# TEXT MATCHING
# --------------------------------------------------

def find_keyword_matches(
    text: str,
    keywords: list[str],
) -> list[dict[str, str]]:
    """Find keywords and return surrounding text."""

    matches = []
    seen = set()

    for keyword in keywords:

        pattern = re.compile(
            re.escape(keyword),
            re.IGNORECASE,
        )

        for match in pattern.finditer(text):

            start = max(0, match.start() - 180)
            end = min(len(text), match.end() + 260)

            snippet = re.sub(
                r"\s+",
                " ",
                text[start:end],
            ).strip()

            key = (keyword.lower(), snippet)

            if key not in seen:
                matches.append({
                    "keyword": keyword,
                    "excerpt": snippet,
                })
                seen.add(key)

    return matches


# --------------------------------------------------
# SECTION DETECTION
# --------------------------------------------------

def identify_sections(text: str) -> dict[str, Any]:
    """Identify relevant contracting sections."""

    results = {}

    for section, patterns in SECTION_PATTERNS.items():

        matches = []

        for pattern in patterns:

            for match in re.finditer(
                pattern,
                text,
                re.IGNORECASE,
            ):

                start = max(0, match.start() - 200)
                end = min(len(text), match.end() + 500)

                excerpt = re.sub(
                    r"\s+",
                    " ",
                    text[start:end],
                ).strip()

                matches.append({
                    "matched_term": match.group(0),
                    "excerpt": excerpt,
                })

        results[section] = {
            "found": bool(matches),
            "matches": matches[:5],
        }

    return results


# --------------------------------------------------
# CONTRACTING DATA EXTRACTION
# --------------------------------------------------

def extract_naics_codes(text: str) -> list[str]:
    """Find likely NAICS codes and nearby context."""

    matches = re.finditer(
        r"\bNAICS\b.{0,80}?\b(\d{6})\b",
        text,
        re.IGNORECASE,
    )

    return list(dict.fromkeys(
        match.group(1) for match in matches
    ))


def extract_psc_codes(text: str) -> list[str]:
    """Find likely Product Service Codes."""

    matches = re.finditer(
        r"\b(?:PSC|Product Service Code)\b"
        r"[\s:#-]{0,30}([A-Z0-9]{4})\b",
        text,
        re.IGNORECASE,
    )

    return list(dict.fromkeys(
        match.group(1).upper() for match in matches
    ))


def extract_solicitation_numbers(text: str) -> list[str]:
    """Find labels and nearby solicitation identifiers."""

    patterns = [
        r"Solicitation Number\s*[:#]?\s*"
        r"([A-Z0-9][A-Z0-9\-]{3,30})",

        r"Solicitation No\.?\s*[:#]?\s*"
        r"([A-Z0-9][A-Z0-9\-]{3,30})",
    ]

    results = []

    for pattern in patterns:
        results.extend(
            match.group(1)
            for match in re.finditer(
                pattern,
                text,
                re.IGNORECASE,
            )
        )

    return list(dict.fromkeys(results))


# --------------------------------------------------
# DEADLINE DETECTION
# --------------------------------------------------

def extract_deadline_candidates(
    text: str,
) -> list[dict[str, str]]:
    """
    Identify dates appearing near deadline-related language.
    These are candidates requiring human verification,
    not confirmed submission deadlines.
    """

    patterns = [
        r"\b\d{1,2}/\d{1,2}/\d{2,4}\b",
        r"\b(?:January|February|March|April|May|June|July|"
        r"August|September|October|November|December)"
        r"\s+\d{1,2},?\s+\d{4}\b",
    ]

    deadline_terms = [
        "response deadline",
        "proposal due",
        "submission deadline",
        "offers due",
        "closing date",
        "responses must be received",
        "questions due",
        "quotation due",
    ]

    candidates = []

    for pattern in patterns:

        for match in re.finditer(
            pattern,
            text,
            re.IGNORECASE,
        ):

            start = max(0, match.start() - 180)
            end = min(len(text), match.end() + 180)

            context = re.sub(
                r"\s+",
                " ",
                text[start:end],
            ).strip()

            if any(
                term in context.lower()
                for term in deadline_terms
            ):
                candidates.append({
                    "date": match.group(0),
                    "context": context,
                    "verification_required": True,
                })

    return candidates[:30]


# --------------------------------------------------
# REQUIREMENT DETECTION
# --------------------------------------------------

def extract_requirements(text: str) -> dict[str, Any]:

    requirement_keywords = {
        "Technical Requirements": [
            "artificial intelligence",
            "machine learning",
            "large language model",
            "software development",
            "cloud computing",
            "data analytics",
            "system integration",
            "cybersecurity",
            "automation",
        ],

        "Business Requirements": [
            "small business",
            "small business set-aside",
            "service-disabled veteran-owned",
            "sdvosb",
            "woman-owned",
            "8(a)",
            "hubzone",
            "joint venture",
        ],

        "Security Requirements": [
            "security clearance",
            "secret clearance",
            "top secret",
            "cmmc",
            "cui",
            "nist 800-171",
            "fedramp",
        ],

        "Experience Requirements": [
            "past performance",
            "relevant experience",
            "years of experience",
            "similar projects",
            "contract references",
        ],

        "Submission Requirements": [
            "technical proposal",
            "price proposal",
            "cost proposal",
            "volume i",
            "volume ii",
            "electronic submission",
            "proposal format",
        ],
    }

    results = {}

    for category, keywords in requirement_keywords.items():

        results[category] = find_keyword_matches(
            text,
            keywords,
        )[:15]

    return results


# --------------------------------------------------
# DOCUMENT COMPLETENESS
# --------------------------------------------------

def assess_document_quality(
    document: dict[str, Any],
) -> dict[str, Any]:

    empty_pages = [
        page["page"]
        for page in document["pages"]
        if not page["text"].strip()
    ]

    readable_pages = (
        document["page_count"] - len(empty_pages)
    )

    return {
        "total_pages": document["page_count"],
        "readable_pages": readable_pages,
        "empty_pages": empty_pages,
        "character_count": document["character_count"],
        "possible_scanned_pages": bool(empty_pages),
        "ocr_recommended": bool(empty_pages),
    }


# --------------------------------------------------
# MAIN ANALYSIS FUNCTION
# --------------------------------------------------

def analyze_solicitation_pdf(
    pdf_path: str,
) -> dict[str, Any]:
    """
    Complete deterministic solicitation analysis.
    Returns extracted text, sections, requirements,
    identifiers, deadline candidates, and document quality.
    """

    document = extract_pdf_text(pdf_path)

    text = document["full_text"]

    sections = identify_sections(text)

    requirements = extract_requirements(text)

    deadlines = extract_deadline_candidates(text)

    quality = assess_document_quality(document)

    return {
        "filename": document["filename"],

        "document_metadata": document["metadata"],

        "document_quality": quality,

        "identifiers": {
            "solicitation_numbers": (
                extract_solicitation_numbers(text)
            ),
            "naics_codes": extract_naics_codes(text),
            "psc_codes": extract_psc_codes(text),
        },

        "detected_sections": sections,

        "detected_requirements": requirements,

        "deadline_candidates": deadlines,

        "review_notes": [
            "Extracted information is based on document text.",
            "Keyword matches do not establish mandatory requirements.",
            "Deadline candidates require manual verification.",
            "Review all amendments and attachments.",
            "Confirm eligibility and compliance with the complete solicitation.",
        ],

        "extracted_text": text,
    }
