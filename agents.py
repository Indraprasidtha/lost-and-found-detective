"""AI Detective matching agent using google-genai with deterministic fallback."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from dotenv import dotenv_values, load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, Field

ENV_PATH = Path(__file__).resolve().parent / ".env"
DEFAULT_MODEL = "gemini-2.5-flash"

_PLACEHOLDER_KEYS = {
    "your_gemini_api_key_here",
    "your-api-key",
    "your_api_key",
    "changeme",
    "placeholder",
    "none",
    "null",
}

_STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "at",
    "be",
    "by",
    "for",
    "from",
    "has",
    "have",
    "in",
    "inside",
    "into",
    "is",
    "it",
    "its",
    "near",
    "of",
    "on",
    "or",
    "that",
    "the",
    "to",
    "with",
}


class MatchCandidate(BaseModel):
    """Structured candidate match returned by the AI Detective."""

    item_id: str = Field(description="Exact ID of the candidate item from the database.")
    confidence: int = Field(ge=0, le=100, description="Match confidence score from 0 to 100.")
    confidence_label: Literal["High", "Medium", "Low"] = Field(
        description="Tier label: High (75-100), Medium (45-74), or Low (0-44)."
    )
    reasoning: str = Field(
        description="Concise 1-3 sentence explanation of why this item matches or where gaps remain."
    )
    detective_clues: list[str] = Field(
        default_factory=list,
        description="Specific overlapping clues (color, brand, markings, location, timeframe).",
    )
    verification_questions: list[str] = Field(
        default_factory=list,
        description="2-3 safe follow-up questions to verify ownership without giving away private details.",
    )
    next_steps: str = Field(
        description="Short actionable recommendation for contacting or handing off the item."
    )


class DetectiveReport(BaseModel):
    """Complete structured response from the detective matching run."""

    summary: str = Field(description="High-level investigation summary in 1-2 sentences.")
    matches: list[MatchCandidate] = Field(
        default_factory=list,
        description="Ranked list of candidate matches ordered from highest to lowest confidence.",
    )
    general_tips: list[str] = Field(
        default_factory=list,
        description="Practical tips for verifying or recovering this type of item.",
    )


@dataclass
class DetectiveMatchResult:
    """Result container delivered to the Streamlit UI."""

    report: DetectiveReport
    used_fallback: bool
    mode_label: str
    notice_level: Literal["success", "warning", "error", "info"]
    notice_message: str
    candidate_items: dict[str, dict[str, Any]]
    model_name: str = DEFAULT_MODEL


def load_environment() -> None:
    """Load environment variables from the project .env file if present."""
    load_dotenv(dotenv_path=ENV_PATH, override=False)


def _is_placeholder_key(raw_key: str) -> bool:
    lowered = raw_key.lower()
    return (
        lowered in _PLACEHOLDER_KEYS
        or lowered.startswith("your_")
        or lowered.startswith("your-")
    )


def _get_gemini_api_key() -> str:
    """Return GEMINI_API_KEY from environment or project .env without leaking secrets."""
    load_environment()
    env_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if env_key and not _is_placeholder_key(env_key):
        return env_key

    if ENV_PATH.exists():
        file_values = dotenv_values(ENV_PATH)
        file_key = str(file_values.get("GEMINI_API_KEY") or "").strip()
        if file_key:
            return file_key

    return env_key


def get_api_key_status() -> tuple[bool, str]:
    """Validate whether GEMINI_API_KEY is present and plausible without leaking it."""
    raw_key = _get_gemini_api_key()

    if not raw_key:
        return (
            False,
            "GEMINI_API_KEY was not found. Add `GEMINI_API_KEY=...` to your `.env` file to enable Live Gemini AI matching.",
        )
    if _is_placeholder_key(raw_key):
        return (
            False,
            "GEMINI_API_KEY appears to be a placeholder value. Replace it with a valid key in `.env`.",
        )
    if len(raw_key) < 16:
        return (
            False,
            "GEMINI_API_KEY in `.env` looks incomplete or invalid. Please verify your key.",
        )
    return True, "Live Gemini AI key is configured."


def _confidence_tier(score: int) -> Literal["High", "Medium", "Low"]:
    if score >= 75:
        return "High"
    if score >= 45:
        return "Medium"
    return "Low"


def _tokenize(text: str) -> set[str]:
    tokens = set(re.findall(r"[a-z0-9]+", text.lower()))
    return {tok for tok in tokens if len(tok) > 1 and tok not in _STOP_WORDS}


def _pluralize(count: int, singular: str, plural: str | None = None) -> str:
    word = singular if count == 1 else (plural or f"{singular}s")
    return f"{count} {word}"


def _clean_clue(clue: str) -> str:
    cleaned = " ".join(clue.strip().split()).rstrip(".")
    if not cleaned:
        return ""
    if cleaned[0].islower():
        cleaned = cleaned[0].upper() + cleaned[1:]
    return cleaned


def _extract_reference_markers(item: dict[str, Any]) -> set[str]:
    """Extract unique ticket numbers, extensions, and IDs from a record."""
    text = " ".join(
        str(item.get(field, ""))
        for field in ("id", "location", "contact_hint", "description")
    )
    markers: set[str] = set()
    for match in re.findall(r"#[\w-]+|\bLF-\d+\b|\bext\.?\s*\d+\b", text, flags=re.IGNORECASE):
        markers.add(re.sub(r"\s+", " ", match.strip().lower()))
    return markers


def _references_other_candidate(
    text: str,
    current_id: str,
    item_lookup: dict[str, dict[str, Any]],
) -> bool:
    """Detect whether candidate guidance accidentally cites another candidate's ID or ticket."""
    if not text.strip():
        return False

    lowered = text.lower()
    current_item = item_lookup.get(current_id, {})
    current_markers = _extract_reference_markers(current_item)

    for other_id, other_item in item_lookup.items():
        if other_id == current_id:
            continue
        if other_id.lower() in lowered:
            return True
        other_markers = _extract_reference_markers(other_item) - current_markers
        for marker in other_markers:
            if marker in lowered:
                return True
    return False


def _build_candidate_next_steps(
    item: dict[str, Any],
    ai_next_steps: str = "",
    item_lookup: dict[str, dict[str, Any]] | None = None,
) -> str:
    """Ensure next steps reflect only this specific candidate's location and contact hint."""
    item_id = str(item.get("id", "")).strip()
    status = str(item.get("status", "found")).strip().lower()
    location = str(item.get("location", "")).strip() or "the reported location"
    contact_hint = str(item.get("contact_hint", "")).strip() or "Check with the local lost-and-found desk"

    if status == "found":
        anchored = (
            f"To claim {item_id} (reported at {location}), verify identifying details via: "
            f"{contact_hint}."
        )
    else:
        anchored = (
            f"For {item_id} (reported lost at {location}), coordinate verification via: "
            f"{contact_hint}."
        )

    cleaned_ai = " ".join(ai_next_steps.strip().split())
    if not cleaned_ai:
        return anchored

    if item_lookup and _references_other_candidate(cleaned_ai, item_id, item_lookup):
        return anchored

    lowered_ai = cleaned_ai.lower()
    has_contact = contact_hint.lower() in lowered_ai
    has_location = location.lower() in lowered_ai
    if has_contact and has_location:
        return cleaned_ai

    details_missing: list[str] = []
    if not has_location:
        details_missing.append(f"Location: {location}")
    if not has_contact:
        details_missing.append(f"Contact: {contact_hint}")
    return f"{cleaned_ai.rstrip('.')} ({item_id} — {'; '.join(details_missing)})."


def _date_proximity_points(date_a: str, date_b: str) -> tuple[int, str | None]:
    try:
        dt_a = datetime.strptime(date_a.strip(), "%Y-%m-%d")
        dt_b = datetime.strptime(date_b.strip(), "%Y-%m-%d")
    except ValueError:
        return 0, None

    diff_days = abs((dt_a - dt_b).days)
    if diff_days == 0:
        return 12, "Reported on the same date"
    if diff_days <= 2:
        return 8, f"Reported within {_pluralize(diff_days, 'day')}"
    if diff_days <= 7:
        return 4, f"Reported within {_pluralize(diff_days, 'day')}"
    return 0, None


def _default_verification_questions(item: dict[str, Any]) -> list[str]:
    category = item.get("category", "Other")
    if category == "Electronics":
        return [
            "What specific cable, case mark, or serial/lockscreen detail distinguishes this device?",
            "Approximately what battery level or unique sticker/scuff was on it?",
        ]
    if category == "Keys & IDs":
        return [
            "How many keys are on the ring and what color or brand is the fob/keychain?",
            "Are there any small attachments or tags on the keyring?",
        ]
    if category == "Bags & Wallets":
        return [
            "What cards, loyalty stamps, or initials/markings are inside or embossed on the item?",
            "Can you describe any non-sensitive contents or pocket arrangement?",
        ]
    return [
        "Can you describe a subtle mark, sticker, tag, or wear spot not listed in the headline?",
        "Roughly what time of day was the item lost or turned in at that location?",
    ]


def _heuristic_fallback(
    target_item: dict[str, Any],
    opposite_items: list[dict[str, Any]],
    max_results: int = 5,
) -> DetectiveReport:
    """Score opposite-status candidates deterministically when Gemini is unavailable."""
    target_name_tokens = _tokenize(str(target_item.get("item_name", "")))
    target_desc_tokens = _tokenize(str(target_item.get("description", "")))
    target_loc_tokens = _tokenize(str(target_item.get("location", "")))
    target_all_tokens = target_name_tokens | target_desc_tokens
    target_category = str(target_item.get("category", "")).strip().lower()
    target_date = str(target_item.get("date", "")).strip()

    scored: list[tuple[int, dict[str, Any], list[str], str]] = []

    for candidate in opposite_items:
        score = 0
        clues: list[str] = []

        cand_cat = str(candidate.get("category", "")).strip().lower()
        if target_category and cand_cat == target_category:
            score += 24
            clues.append(f"Category match: {candidate.get('category')}")

        cand_loc_tokens = _tokenize(str(candidate.get("location", "")))
        loc_overlap = sorted(target_loc_tokens & cand_loc_tokens)
        if loc_overlap:
            loc_ratio = len(loc_overlap) / max(1, len(target_loc_tokens | cand_loc_tokens))
            loc_pts = min(24, int(round(10 + 18 * loc_ratio)))
            score += loc_pts
            clues.append(f"Location match: {', '.join(loc_overlap[:4])}")

        cand_name_tokens = _tokenize(str(candidate.get("item_name", "")))
        name_overlap = sorted(target_name_tokens & cand_name_tokens)
        if name_overlap:
            name_pts = min(24, 8 * len(name_overlap))
            score += name_pts
            clues.append(f"Title keywords: {', '.join(name_overlap[:4])}")

        cand_desc_tokens = _tokenize(str(candidate.get("description", "")))
        all_overlap = sorted(target_all_tokens & (cand_name_tokens | cand_desc_tokens))
        extra_overlap = [tok for tok in all_overlap if tok not in name_overlap]
        if extra_overlap:
            desc_pts = min(24, 5 * len(extra_overlap))
            score += desc_pts
            clues.append(f"Trait clues: {', '.join(extra_overlap[:5])}")

        date_pts, date_clue = _date_proximity_points(target_date, str(candidate.get("date", "")))
        if date_pts > 0 and date_clue:
            score += date_pts
            clues.append(date_clue)

        score = max(5, min(95, score))
        if score >= 20 or len(opposite_items) <= max_results:
            if clues:
                reason = (
                    f"Heuristic keyword and attribute check found {_pluralize(len(clues), 'overlapping signal')}: "
                    + "; ".join(clues[:3])
                    + "."
                )
            else:
                reason = "Minimal direct keyword overlap; included as a low-confidence lead from opposite-status reports."
            scored.append((score, candidate, clues, reason))

    scored.sort(key=lambda row: row[0], reverse=True)
    top_scored = scored[:max_results]

    candidates: list[MatchCandidate] = []
    for score, item, clues, reason in top_scored:
        cleaned_clues = [c for c in (_clean_clue(raw) for raw in clues) if c]
        candidates.append(
            MatchCandidate(
                item_id=str(item["id"]),
                confidence=score,
                confidence_label=_confidence_tier(score),
                reasoning=reason,
                detective_clues=cleaned_clues or ["Opposite-status match candidate"],
                verification_questions=_default_verification_questions(item),
                next_steps=_build_candidate_next_steps(item),
            )
        )

    summary = (
        f"Evaluated {_pluralize(len(opposite_items), 'opposite-status report')} using local attribute matching "
        f"and surfaced {_pluralize(len(candidates), 'ranked lead')}."
        if candidates
        else "No strong local keyword or location overlap was found among opposite-status reports."
    )

    return DetectiveReport(
        summary=summary,
        matches=candidates,
        general_tips=[
            "Ask the other party to confirm 1-2 hidden details (stickers, serial digits, contents) before handing over items.",
            "Meet at a staffed lost-and-found desk or public reception counter for safe verification.",
        ],
    )


def _is_auth_error(exc: Exception) -> bool:
    if isinstance(exc, genai_errors.APIError):
        code = getattr(exc, "code", None)
        if code in (400, 401, 403):
            msg = str(exc).lower()
            if code in (401, 403) or any(
                term in msg for term in ("api key", "api_key", "invalid", "unauthenticated", "permission")
            ):
                return True
    msg = str(exc).lower()
    return any(
        term in msg
        for term in ("api_key_invalid", "api key not valid", "invalid api key", "unauthorized", "permission denied")
    )


def _build_prompt(target_item: dict[str, Any], opposite_items: list[dict[str, Any]], max_results: int) -> str:
    target_json = json.dumps(target_item, indent=2, ensure_ascii=False)
    candidates_json = json.dumps(opposite_items, indent=2, ensure_ascii=False)
    return (
        f"Investigate this target report and rank up to {max_results} plausible matching candidates "
        "from the opposite-status database records.\n\n"
        "Scoring guidance:\n"
        "- 80-100 (High): Strong alignment across item type/brand, distinguishing features, location proximity, and date.\n"
        "- 45-79 (Medium): Partial match on category/location/timeframe or plausible description similarity with minor uncertainty.\n"
        "- 10-44 (Low): Weak or speculative lead worth a quick check only if nothing stronger exists.\n"
        "- Only cite exact `item_id` values present in the candidate list below. Omit completely unrelated items.\n"
        "- For each matched candidate, base `next_steps`, `detective_clues`, and `verification_questions` strictly on that single candidate's own `item_id`, `location`, and `contact_hint`. Never copy another candidate's desk ticket, locker, extension, or location.\n"
        "- Provide concise, practical detective clues and safe verification questions that protect against false claims.\n\n"
        f"TARGET ITEM:\n{target_json}\n\n"
        f"OPPOSITE-STATUS CANDIDATES:\n{candidates_json}\n"
    )


def find_matches(
    target_item: dict[str, Any],
    all_items: list[dict[str, Any]],
    *,
    max_results: int = 5,
    model_name: str = DEFAULT_MODEL,
) -> DetectiveMatchResult:
    """Match a lost or found item against opposite-status database entries via Gemini."""
    target_status = str(target_item.get("status", "lost")).strip().lower()
    target_id = str(target_item.get("id", "")).strip()

    opposite_items = [
        item
        for item in all_items
        if item.get("status") != target_status and item.get("id") != target_id
    ]
    item_lookup = {str(item["id"]): item for item in opposite_items if item.get("id")}

    if not opposite_items:
        empty_report = DetectiveReport(
            summary="There are currently no opposite-status reports in the database to compare against.",
            matches=[],
            general_tips=[
                "Submit your report in the 'Report Lost / Found Item' tab so future entries can match against it.",
            ],
        )
        return DetectiveMatchResult(
            report=empty_report,
            used_fallback=False,
            mode_label="No Candidates Available",
            notice_level="info",
            notice_message="No opposite-status records exist in items_db.json yet.",
            candidate_items={},
        )

    key_ok, key_message = get_api_key_status()
    if not key_ok:
        fallback_report = _heuristic_fallback(target_item, opposite_items, max_results=max_results)
        return DetectiveMatchResult(
            report=fallback_report,
            used_fallback=True,
            mode_label="Offline Heuristic Fallback",
            notice_level="warning",
            notice_message=f"{key_message} Showing Offline Heuristic Fallback matches instead.",
            candidate_items=item_lookup,
            model_name=model_name,
        )

    api_key = _get_gemini_api_key()

    try:
        client = genai.Client(api_key=api_key)
        prompt = _build_prompt(target_item, opposite_items, max_results=max_results)
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=(
                    "You are The Lost & Found Detective, an analytical investigator matching lost and found "
                    "property reports. Compare physical traits, brands, colors, markings, locations, and dates "
                    "objectively. Never invent item IDs or details not present in the input, and never mix "
                    "one candidate's location, desk ticket, or contact_hint into another candidate's output."
                ),
                response_mime_type="application/json",
                response_schema=DetectiveReport,
                temperature=0.2,
            ),
        )

        report: DetectiveReport | None = None
        if getattr(response, "parsed", None) is not None:
            parsed = response.parsed
            report = parsed if isinstance(parsed, DetectiveReport) else DetectiveReport.model_validate(parsed)
        elif getattr(response, "text", None):
            report = DetectiveReport.model_validate_json(response.text)

        if report is None:
            raise ValueError("Empty structured response from Gemini.")

        valid_matches: list[MatchCandidate] = []
        seen_ids: set[str] = set()
        for match in report.matches:
            if match.item_id not in item_lookup or match.item_id in seen_ids:
                continue
            seen_ids.add(match.item_id)
            matched_item = item_lookup[match.item_id]
            clamped_conf = max(0, min(100, int(match.confidence)))
            cleaned_clues = [c for c in (_clean_clue(raw) for raw in match.detective_clues) if c]
            cleaned_questions = [q.strip() for q in match.verification_questions if q.strip()]
            grounded_next_steps = _build_candidate_next_steps(
                matched_item,
                ai_next_steps=match.next_steps,
                item_lookup=item_lookup,
            )
            valid_matches.append(
                match.model_copy(
                    update={
                        "confidence": clamped_conf,
                        "confidence_label": _confidence_tier(clamped_conf),
                        "detective_clues": cleaned_clues or ["Matched via Gemini semantic comparison"],
                        "verification_questions": cleaned_questions or _default_verification_questions(matched_item),
                        "next_steps": grounded_next_steps,
                    }
                )
            )

        valid_matches.sort(key=lambda m: m.confidence, reverse=True)
        valid_matches = valid_matches[:max_results]

        if not valid_matches:
            fallback_report = _heuristic_fallback(target_item, opposite_items, max_results=max_results)
            return DetectiveMatchResult(
                report=fallback_report,
                used_fallback=True,
                mode_label="Offline Heuristic Fallback (No Strong AI Match)",
                notice_level="info",
                notice_message=(
                    "Live Gemini AI found no high-confidence semantic match. Showing closest Offline Heuristic "
                    "Fallback leads for manual review."
                ),
                candidate_items=item_lookup,
                model_name=model_name,
            )

        cleaned_report = report.model_copy(update={"matches": valid_matches})
        return DetectiveMatchResult(
            report=cleaned_report,
            used_fallback=False,
            mode_label="Live Gemini AI",
            notice_level="success",
            notice_message=(
                f"Live Gemini AI ({model_name}) analyzed {_pluralize(len(opposite_items), 'candidate report')} "
                f"and ranked {_pluralize(len(valid_matches), 'match', 'matches')}."
            ),
            candidate_items=item_lookup,
            model_name=model_name,
        )

    except Exception as exc:
        fallback_report = _heuristic_fallback(target_item, opposite_items, max_results=max_results)
        if _is_auth_error(exc):
            return DetectiveMatchResult(
                report=fallback_report,
                used_fallback=True,
                mode_label="Offline Heuristic Fallback",
                notice_level="error",
                notice_message=(
                    "Gemini rejected the configured GEMINI_API_KEY (invalid or unauthorized). "
                    "Update `.env` with a valid key. Showing Offline Heuristic Fallback matches meanwhile."
                ),
                candidate_items=item_lookup,
                model_name=model_name,
            )

        return DetectiveMatchResult(
            report=fallback_report,
            used_fallback=True,
            mode_label="Offline Heuristic Fallback",
            notice_level="warning",
            notice_message=(
                "Live Gemini AI could not be reached or returned an invalid response. "
                "Showing Offline Heuristic Fallback matches instead."
            ),
            candidate_items=item_lookup,
            model_name=model_name,
        )
