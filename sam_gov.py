"""
APEX — SAM.gov Opportunity Discovery
Connects to the official SAM.gov Opportunities API.
Read-only access: retrieves opportunities; never submits bids.
"""

from __future__ import annotations

import os
from datetime import date, timedelta
from typing import Any

import requests


SAM_API_URL = "https://api.sam.gov/opportunities/v2/search"
DEFAULT_TIMEOUT = 30


class SAMGovError(Exception):
    """Raised when SAM.gov returns an API or connection error."""


def search_opportunities(
    keyword: str = "",
    naics: str = "",
    posted_days: int = 30,
    limit: int = 25,
    active_only: bool = True,
) -> list[dict[str, Any]]:
    """
    Search SAM.gov contract opportunities.
    Args:
        keyword: Search phrase for opportunity titles/descriptions.
        naics: Optional six-digit NAICS code.
        posted_days: Number of days back to search (maximum 365).
        limit: Maximum number of results to retrieve (1–1000).
        active_only: Only return opportunities accepting responses.
    Returns:
        A list of normalized opportunity records.
    """

    api_key = os.getenv("SAM_GOV_API_KEY")

    if not api_key:
        raise SAMGovError(
            "SAM_GOV_API_KEY is missing. Add it under your Space secrets."
        )

    posted_days = max(1, min(int(posted_days), 365))
    limit = max(1, min(int(limit), 1000))

    today = date.today()
    posted_from = today - timedelta(days=posted_days)

    params = {
        "api_key": api_key,
        "postedFrom": posted_from.strftime("%m/%d/%Y"),
        "postedTo": today.strftime("%m/%d/%Y"),
        "limit": limit,
        "offset": 0,
    }

    if keyword.strip():
        params["title"] = keyword.strip()

    if naics.strip():
        params["ncode"] = naics.strip()

    if active_only:
        params["active"] = "Yes"

    try:
        response = requests.get(
            SAM_API_URL,
            params=params,
            timeout=DEFAULT_TIMEOUT,
        )

        if response.status_code == 401:
            raise SAMGovError(
                "SAM.gov rejected the API key. Check your SAM_GOV_API_KEY secret."
            )

        if response.status_code == 403:
            raise SAMGovError(
                "SAM.gov denied access. Check your API key and access permissions."
            )

        response.raise_for_status()
        data = response.json()

    except requests.Timeout as exc:
        raise SAMGovError("SAM.gov request timed out. Please try again.") from exc

    except requests.RequestException as exc:
        raise SAMGovError(f"SAM.gov connection failed: {exc}") from exc

    except ValueError as exc:
        raise SAMGovError("SAM.gov returned an invalid response.") from exc

    opportunities = data.get("opportunitiesData", [])

    return [
        normalize_opportunity(item)
        for item in opportunities
    ]


def normalize_opportunity(item: dict[str, Any]) -> dict[str, Any]:
    """Convert SAM.gov records into a consistent APEX format."""

    notice_id = item.get("noticeId", "")
    title = item.get("title", "Untitled opportunity")

    return {
        "notice_id": notice_id,
        "title": title,
        "solicitation_number": item.get("solicitationNumber", ""),
        "agency": item.get("fullParentPathName", ""),
        "department": item.get("department", ""),
        "sub_agency": item.get("subtier", ""),
        "office": item.get("office", ""),
        "naics_code": item.get("naicsCode", ""),
        "psc_code": item.get("classificationCode", ""),
        "set_aside": item.get("typeOfSetAsideDescription", ""),
        "posted_date": item.get("postedDate", ""),
        "response_deadline": item.get("responseDeadLine", ""),
        "description": item.get("description", ""),
        "status": item.get("active", ""),
        "notice_type": item.get("type", ""),
        "url": item.get("uiLink", ""),
    }


def get_opportunity_summary(
    opportunities: list[dict[str, Any]]
) -> dict[str, Any]:
    """Generate basic statistics for a search result."""

    return {
        "total_results": len(opportunities),
        "unique_agencies": len({
            item.get("agency", "")
            for item in opportunities
            if item.get("agency")
        }),
        "unique_naics": len({
            item.get("naics_code", "")
            for item in opportunities
            if item.get("naics_code")
        }),
    }
