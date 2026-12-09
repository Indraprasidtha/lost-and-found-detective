"""Local JSON database helpers for The Lost & Found Detective."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent / "items_db.json"

DEFAULT_CATEGORIES: list[str] = [
    "Electronics",
    "Keys & IDs",
    "Bags & Wallets",
    "Accessories",
    "Clothing",
    "Documents & Books",
    "Other",
]

VALID_STATUSES = {"lost", "found"}


def load_items(db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    """Load all lost and found items from the JSON database."""
    if not db_path.exists():
        return []

    try:
        raw_text = db_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RuntimeError(f"Unable to read database file: {exc}") from exc

    if not raw_text.strip():
        return []

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Database file is not valid JSON: {exc}") from exc

    if not isinstance(data, list):
        raise ValueError("Database root must be a JSON array of item records.")

    normalized: list[dict[str, Any]] = []
    for entry in data:
        if isinstance(entry, dict):
            normalized.append(
                {
                    "id": str(entry.get("id", "")).strip(),
                    "status": str(entry.get("status", "lost")).strip().lower(),
                    "item_name": str(entry.get("item_name", "")).strip(),
                    "category": str(entry.get("category", "Other")).strip() or "Other",
                    "location": str(entry.get("location", "")).strip(),
                    "date": str(entry.get("date", "")).strip(),
                    "description": str(entry.get("description", "")).strip(),
                    "contact_hint": str(entry.get("contact_hint", "")).strip(),
                }
            )
    return normalized


def save_items(items: list[dict[str, Any]], db_path: Path = DB_PATH) -> None:
    """Atomically persist all items to the JSON database."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(items, indent=2, ensure_ascii=False) + "\n"

    fd, tmp_name = tempfile.mkstemp(
        dir=str(db_path.parent),
        prefix=".items_db_",
        suffix=".tmp",
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            tmp_file.write(payload)
        os.replace(tmp_name, db_path)
    except Exception:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)
        raise


def generate_next_id(items: list[dict[str, Any]]) -> str:
    """Generate the next sequential LF-XXXX identifier."""
    max_num = 1000
    for item in items:
        item_id = str(item.get("id", ""))
        if item_id.upper().startswith("LF-"):
            suffix = item_id[3:]
            if suffix.isdigit():
                max_num = max(max_num, int(suffix))
    return f"LF-{max_num + 1}"


def add_item(
    *,
    status: str,
    item_name: str,
    category: str,
    location: str,
    date: str,
    description: str,
    contact_hint: str,
    db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Validate and append a new lost or found record to items_db.json."""
    clean_status = status.strip().lower()
    if clean_status not in VALID_STATUSES:
        raise ValueError("Status must be either 'lost' or 'found'.")

    clean_fields = {
        "item_name": item_name.strip(),
        "category": category.strip(),
        "location": location.strip(),
        "date": date.strip(),
        "description": description.strip(),
        "contact_hint": contact_hint.strip(),
    }

    missing = [key.replace("_", " ") for key, val in clean_fields.items() if not val]
    if missing:
        raise ValueError(f"Please fill in all required fields: {', '.join(missing)}.")

    items = load_items(db_path)
    new_record: dict[str, Any] = {
        "id": generate_next_id(items),
        "status": clean_status,
        **clean_fields,
    }
    items.append(new_record)
    save_items(items, db_path)
    return new_record


def filter_items(
    items: list[dict[str, Any]],
    *,
    query: str = "",
    status: str = "All",
    category: str = "All",
    location: str = "All",
    newest_first: bool = True,
) -> list[dict[str, Any]]:
    """Filter and sort lost/found items by search query, status, category, and location."""
    q = query.strip().lower()
    status_norm = status.strip().lower()

    results: list[dict[str, Any]] = []
    for item in items:
        if status_norm in VALID_STATUSES and item.get("status") != status_norm:
            continue
        if category != "All" and item.get("category") != category:
            continue
        if location != "All" and item.get("location") != location:
            continue
        if q:
            haystack = " ".join(
                str(item.get(field, ""))
                for field in ("id", "item_name", "category", "location", "description", "contact_hint")
            ).lower()
            tokens = q.split()
            if not all(token in haystack for token in tokens):
                continue
        results.append(item)

    results.sort(
        key=lambda row: (row.get("date", ""), row.get("id", "")),
        reverse=newest_first,
    )
    return results
