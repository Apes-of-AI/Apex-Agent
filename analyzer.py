"""
APEX — Opportunity Analysis Engine
Apes of AI
Provides transparent, preliminary opportunity scoring.
Scores are decision-support indicators, not final bid decisions.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any


AI_KEYWORDS = [
    "artificial intelligence",
    "machine learning",
    "large language model",
    "llm",
    "ai agent",
    "autonomous agent",
    "generative ai",
    "natural language processing",
    "data analytics",
    "intelligent automation",
    "software development",
    "workflow automation",
    "decision support",
]

TARGET_NAICS_PREFIXES = [
    "5415",  # Computer systems design and related services
    "5417",  # Scientific research and development
    "6114",  # Business schools and computer training
]

NOTICE_TYPES = {
    "solicitation": 15,
    "combined synopsis/solicitation": 15,
    "presolicitation": 12,
    "sources sought": 10,
    "request for information": 10,
    "special notice": 5,
}


def parse_date(value: str | None) -> date | None:
    """Parse SAM.gov date strings safely."""

    if not value:
        return None

    try:
        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        ).date()
    except (ValueError, TypeError):
        try:
            return date.fromisoformat(value[:10])
        except (ValueError, TypeError):
            return None


def analyze_opportunity(
    opportunity: dict[str, Any],
    today: date | None = None,
) -> dict[str, Any]:
    """
    Score an opportunity using available SAM.gov metadata.
    Maximum score: 100.
    Categories:
        AI/service relevance: 40
        NAICS alignment: 20
        Notice type: 15
        Deadline status: 15
        Data completeness: 10
    """

    today = today or date.today()

    title = str(opportunity.get("title") or "").lower()
    description = str(opportunity.get("description") or "").lower()
    naics = str(opportunity.get("naics_code") or "")
    notice_type = str(opportunity.get("notice_type") or "").lower()

    posted = parse_date(opportunity.get("posted_date"))
    deadline = parse_date(opportunity.get("response_deadline"))

    score = 0
    reasons = []
    warnings = []

    # --------------------------------------------------
    # 1. AI / SERVICE RELEVANCE — 40 POINTS
    # --------------------------------------------------

    search_text = f"{title} {description}"

    matched_keywords = [
        keyword
        for keyword in AI_KEYWORDS
        if keyword in search_text
    ]

    if matched_keywords:
        relevance_score = min(40, len(matched_keywords) * 10)
        score += relevance_score

        reasons.append(
            "Relevant capability keywords: "
            + ", ".join(matched_keywords)
        )
    else:
        relevance_score = 0
        warnings.append(
            "No direct AI, software, or automation keywords identified."
        )

    # --------------------------------------------------
    # 2. NAICS ALIGNMENT — 20 POINTS
    # --------------------------------------------------

    naics_score = 0

    if naics:
        if any(
            naics.startswith(prefix)
            for prefix in TARGET_NAICS_PREFIXES
        ):
            naics_score = 20
            reasons.append(
                f"NAICS {naics} falls within a target technology, "
                "R&D, or training category."
            )
        else:
            naics_score = 5
            warnings.append(
                f"NAICS {naics} requires additional fit review."
            )
    else:
        warnings.append("NAICS code is missing.")

    score += naics_score

    # --------------------------------------------------
    # 3. NOTICE TYPE — 15 POINTS
    # --------------------------------------------------

    notice_score = 0

    for notice_name, points in NOTICE_TYPES.items():
        if notice_name in notice_type:
            notice_score = points
            break

    score += notice_score

    if "sources sought" in notice_type:
        reasons.append(
            "Sources Sought: potential opportunity to introduce "
            "Apes of AI's capabilities to the government."
        )
    elif "request for information" in notice_type or "rfi" in notice_type:
        reasons.append(
            "RFI: potential market research and capability feedback."
        )
    elif "presolicitation" in notice_type:
        reasons.append(
            "Presolicitation: monitor for the upcoming solicitation."
        )

    # --------------------------------------------------
    # 4. DEADLINE STATUS — 15 POINTS
    # --------------------------------------------------

    deadline_score = 0
    deadline_status = "Unknown"

    if posted and deadline and deadline < posted:
        deadline_status = "Date inconsistency"
        warnings.append(
            "Response deadline precedes posting date. "
            "Verify the SAM.gov notice."
        )

    elif deadline:
        days_remaining = (deadline - today).days

        if days_remaining < 0:
            deadline_status = "Expired"
            warnings.append("Response deadline has passed.")

        elif days_remaining == 0:
            deadline_status = "Due today"
            deadline_score = 10
            warnings.append(
                "Deadline is today. Verify exact submission time and timezone."
            )

        elif days_remaining <= 7:
            deadline_status = "Due within 7 days"
            deadline_score = 15
            warnings.append(
                "Short response window. Review immediately."
            )

        else:
            deadline_status = "Open"
            deadline_score = 15

    else:
        deadline_status = "No deadline listed"
        deadline_score = 8
        warnings.append(
            "No response deadline provided. Check the notice."
        )

    score += deadline_score

    # --------------------------------------------------
    # 5. DATA COMPLETENESS — 10 POINTS
    # --------------------------------------------------

    completeness_fields = [
        opportunity.get("title"),
        opportunity.get("agency"),
        opportunity.get("naics_code"),
        opportunity.get("posted_date"),
        opportunity.get("url"),
    ]

    completeness_score = (
        sum(bool(value) for value in completeness_fields) * 2
    )

    score += completeness_score

    # --------------------------------------------------
    # FINAL SCORE AND RECOMMENDATION
    # --------------------------------------------------

    score = min(100, score)

    if deadline_status in ["Expired", "Date inconsistency"]:
        recommendation = "VERIFY / DO NOT PURSUE AS OPEN"
    elif score >= 70:
        recommendation = "HIGH PRIORITY — REVIEW"
    elif score >= 45:
        recommendation = "MODERATE PRIORITY — INVESTIGATE"
    else:
        recommendation = "LOW PRIORITY — MONITOR"

    return {
        "notice_id": opportunity.get("notice_id"),
        "title": opportunity.get("title"),
        "agency": opportunity.get("agency"),
        "naics_code": naics,
        "notice_type": opportunity.get("notice_type"),
        "score": score,
        "recommendation": recommendation,
        "deadline_status": deadline_status,
        "matched_keywords": matched_keywords,
        "reasons": reasons,
        "warnings": warnings,
        "url": opportunity.get("url"),
    }


def analyze_opportunities(
    opportunities: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Analyze and rank a list of opportunities."""

    results = [
        analyze_opportunity(opportunity)
        for opportunity in opportunities
    ]

    return sorted(
        results,
        key=lambda item: item["score"],
        reverse=True,
    )
