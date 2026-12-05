"""
APEX — Audit Logging
Apes of AI
Records system activity in an append-only JSONL file.
Do not store API keys, passwords, access tokens, or raw
solicitation document contents in the audit log.
"""

from __future__ import annotations

import json
import os
import threading
import uuid

from datetime import datetime, timezone
from typing import Any


# ==================================================
# CONFIGURATION
# ==================================================

AUDIT_DIRECTORY = os.environ.get(
    "APEX_AUDIT_DIR",
    "/tmp/apex_audit",
)

AUDIT_FILE = os.path.join(
    AUDIT_DIRECTORY,
    "apex_audit.jsonl",
)

AUDIT_LOCK = threading.Lock()

SENSITIVE_KEYWORDS = (
    "token",
    "secret",
    "password",
    "authorization",
    "api_key",
    "apikey",
    "credential",
)


# ==================================================
# DATA PROTECTION
# ==================================================

def sanitize_details(value: Any) -> Any:
    """Remove sensitive values before they enter the audit log."""

    if isinstance(value, dict):
        cleaned = {}

        for key, item in value.items():
            key_text = str(key).lower()

            if any(
                keyword in key_text
                for keyword in SENSITIVE_KEYWORDS
            ):
                cleaned[str(key)] = "[REDACTED]"
            else:
                cleaned[str(key)] = sanitize_details(item)

        return cleaned

    if isinstance(value, list):
        return [
            sanitize_details(item)
            for item in value
        ]

    if isinstance(value, tuple):
        return [
            sanitize_details(item)
            for item in value
        ]

    if isinstance(value, (str, int, float, bool)) or value is None:
        return value

    return str(value)


# ==================================================
# EVENT LOGGING
# ==================================================

def log_event(
    event_type: str,
    status: str = "SUCCESS",
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Record one system activity event.
    Returns the event record after successfully writing it.
    """

    if not event_type or not str(event_type).strip():
        raise ValueError("An event type is required.")

    os.makedirs(
        AUDIT_DIRECTORY,
        exist_ok=True,
    )

    event = {
        "event_id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "application": "APEX",
        "event_type": str(event_type),
        "status": str(status).upper(),
        "details": sanitize_details(details or {}),
    }

    with AUDIT_LOCK:
        with open(
            AUDIT_FILE,
            "a",
            encoding="utf-8",
        ) as file:

            file.write(
                json.dumps(
                    event,
                    ensure_ascii=False,
                    default=str,
                ) + "\n"
            )

    return event


# ==================================================
# AUDIT RETRIEVAL
# ==================================================

def read_audit_log(
    limit: int = 500,
) -> list[dict[str, Any]]:
    """Read the most recent audit events."""

    if not os.path.exists(AUDIT_FILE):
        return []

    limit = max(1, min(int(limit), 5000))

    events = []

    with AUDIT_LOCK:
        with open(
            AUDIT_FILE,
            "r",
            encoding="utf-8",
        ) as file:

            for line in file:
                line = line.strip()

                if not line:
                    continue

                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    # Skip incomplete or malformed records.
                    continue

    return events[-limit:][::-1]


# ==================================================
# AUDIT STATISTICS
# ==================================================

def get_audit_summary() -> dict[str, Any]:
    """Return basic audit activity statistics."""

    events = read_audit_log(limit=5000)

    event_types = {}

    for event in events:
        event_type = event.get(
            "event_type",
            "UNKNOWN",
        )

        event_types[event_type] = (
            event_types.get(event_type, 0) + 1
        )

    successful = sum(
        event.get("status") == "SUCCESS"
        for event in events
    )

    failed = sum(
        event.get("status") == "FAILED"
        for event in events
    )

    return {
        "total_events": len(events),
        "successful_events": successful,
        "failed_events": failed,
        "event_types": event_types,
        "log_file": AUDIT_FILE,
    }


# ==================================================
# AUDIT EXPORT
# ==================================================

def export_audit_json() -> str:
    """Export the current audit history as a JSON file."""

    os.makedirs(
        AUDIT_DIRECTORY,
        exist_ok=True,
    )

    export_path = os.path.join(
        AUDIT_DIRECTORY,
        "APEX_Audit_Log.json",
    )

    data = {
        "application": "APEX",
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "summary": get_audit_summary(),
        "events": read_audit_log(limit=5000),
    }

    with open(
        export_path,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False,
        )

    return export_path
