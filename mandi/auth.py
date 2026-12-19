"""
MandiMitra AI - Farmer Authentication & Profile Management
----------------------------------------------------------
Handles farmer registration, validation, login, logout, profile updates,
and privacy helpers using SQLite (`database.py`).

Security Notes:
- Passwords/PINs are hashed with PBKDF2-HMAC-SHA256 and a random per-user salt.
- Phone number alone is NEVER treated as verified authentication.
- If no SMS OTP provider is configured in `.env`, the app clearly operates in
  local DEMO MODE and NEVER pretends an OTP was sent.
- Private contact details (phone numbers, exact addresses) are never returned
  to other users unless explicit consent-based acceptance exists.
"""

from __future__ import annotations

import hmac
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from database import (
    DB_PATH,
    create_session_token,
    delete_session_token,
    get_connection,
    get_farmer_by_session_token,
    hash_secret,
    set_app_preference,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def normalize_phone(raw_phone: str) -> str:
    """Strip spaces/dashes/+91 prefix to store a normalized 10-digit Indian mobile number."""
    digits = re.sub(r"\D", "", str(raw_phone or ""))
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits


def mask_phone(phone: str) -> str:
    """Safely mask a phone number for privacy display (e.g., ******3210)."""
    norm = normalize_phone(phone)
    if len(norm) >= 4:
        return "*" * max(0, len(norm) - 4) + norm[-4:]
    return "****"


def is_otp_provider_configured() -> bool:
    """Check if a legitimate SMS OTP provider is configured via environment variables."""
    return bool(
        os.getenv("OTP_PROVIDER_API_KEY", "").strip()
        or (os.getenv("TWILIO_ACCOUNT_SID", "").strip() and os.getenv("TWILIO_AUTH_TOKEN", "").strip())
    )


def sanitize_farmer_profile(row: Dict[str, Any]) -> Dict[str, Any]:
    """Return safe profile dictionary WITHOUT exposing password hash or salt."""
    return {
        "id": int(row["id"]),
        "full_name": str(row["full_name"]),
        "phone": str(row["phone"]),
        "phone_masked": mask_phone(str(row["phone"])),
        "village": str(row["village"]),
        "district": str(row["district"]),
        "state": str(row["state"]),
        "latitude": row["latitude"],
        "longitude": row["longitude"],
        "location_permission": bool(row["location_permission"]),
        "preferred_language": str(row["preferred_language"]),
        "is_demo": bool(row["is_demo"]),
        "created_at": str(row["created_at"]),
        "updated_at": str(row["updated_at"]),
    }


def register_farmer(
    full_name: str,
    phone: str,
    pin: str,
    village: str,
    district: str,
    state: str,
    preferred_language: str = "English",
    location_permission: bool = False,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    db_path: Path = DB_PATH,
) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str], Optional[str]]:
    """
    Validate and register a new farmer account in SQLite.
    Returns (success, safe_profile, session_token, error_key_or_message).
    """
    name = (full_name or "").strip()
    norm_phone = normalize_phone(phone)
    pin_clean = str(pin or "").strip()
    vill = (village or "").strip()
    dist = (district or "").strip()
    st_name = (state or "").strip()
    lang = preferred_language if preferred_language in ("English", "Telugu") else "English"

    if len(name) < 2:
        return False, None, None, "err_invalid_name"
    if not re.fullmatch(r"[6-9]\d{9}", norm_phone):
        return False, None, None, "err_invalid_phone"
    if len(pin_clean) < 4:
        return False, None, None, "err_invalid_pin"
    if not vill or not dist or not st_name:
        return False, None, None, "err_missing_location"

    pin_h, pin_s = hash_secret(pin_clean)
    now = _utc_now_iso()

    with get_connection(db_path) as conn:
        exists = conn.execute("SELECT id FROM farmers WHERE phone = ?", (norm_phone,)).fetchone()
        if exists:
            return False, None, None, "err_phone_exists"

        cur = conn.execute(
            """
            INSERT INTO farmers
            (full_name, phone, pin_hash, pin_salt, village, district, state,
             latitude, longitude, location_permission, preferred_language, is_demo, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
            """,
            (
                name,
                norm_phone,
                pin_h,
                pin_s,
                vill,
                dist,
                st_name,
                latitude,
                longitude,
                1 if location_permission else 0,
                lang,
                now,
                now,
            ),
        )
        farmer_id = int(cur.lastrowid)
        conn.commit()
        row = conn.execute("SELECT * FROM farmers WHERE id = ?", (farmer_id,)).fetchone()

    token = create_session_token(farmer_id, db_path=db_path)
    set_app_preference("preferred_language", lang, db_path=db_path)
    return True, sanitize_farmer_profile(dict(row)), token, None


def login_farmer(
    phone: str,
    pin: str,
    db_path: Path = DB_PATH,
) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str], Optional[str]]:
    """
    Authenticate a returning farmer using normalized phone + PBKDF2-verified PIN.
    Returns (success, safe_profile, session_token, error_key).
    """
    norm_phone = normalize_phone(phone)
    pin_clean = str(pin or "").strip()
    if not norm_phone or not pin_clean:
        return False, None, None, "err_login_required"

    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM farmers WHERE phone = ?", (norm_phone,)).fetchone()
        if not row:
            return False, None, None, "err_login_failed"

        computed_hash, _ = hash_secret(pin_clean, salt=str(row["pin_salt"]))
        if not hmac.compare_digest(computed_hash, str(row["pin_hash"])):
            return False, None, None, "err_login_failed"

    profile = sanitize_farmer_profile(dict(row))
    token = create_session_token(profile["id"], db_path=db_path)
    set_app_preference("preferred_language", profile["preferred_language"], db_path=db_path)
    return True, profile, token, None


def restore_session(token: str, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    row = get_farmer_by_session_token(token, db_path=db_path)
    return sanitize_farmer_profile(row) if row else None


def logout_farmer(token: str, db_path: Path = DB_PATH) -> None:
    delete_session_token(token, db_path=db_path)


def update_farmer_profile(
    farmer_id: int,
    full_name: str,
    village: str,
    district: str,
    state: str,
    preferred_language: str,
    location_permission: bool,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    db_path: Path = DB_PATH,
) -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
    """Update a farmer's own profile, language preference, and location."""
    name = (full_name or "").strip()
    vill = (village or "").strip()
    dist = (district or "").strip()
    st_name = (state or "").strip()
    lang = preferred_language if preferred_language in ("English", "Telugu") else "English"

    if len(name) < 2:
        return False, None, "err_invalid_name"
    if not vill or not dist or not st_name:
        return False, None, "err_missing_location"

    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE farmers
            SET full_name = ?, village = ?, district = ?, state = ?,
                preferred_language = ?, location_permission = ?,
                latitude = ?, longitude = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                name,
                vill,
                dist,
                st_name,
                lang,
                1 if location_permission else 0,
                latitude,
                longitude,
                now,
                int(farmer_id),
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM farmers WHERE id = ?", (int(farmer_id),)).fetchone()
        if not row:
            return False, None, "err_login_failed"

    set_app_preference("preferred_language", lang, db_path=db_path)
    return True, sanitize_farmer_profile(dict(row)), None


def update_farmer_language(farmer_id: int, language: str, db_path: Path = DB_PATH) -> None:
    """Persist language switch immediately for the logged-in farmer."""
    lang = language if language in ("English", "Telugu") else "English"
    set_app_preference("preferred_language", lang, db_path=db_path)
    with get_connection(db_path) as conn:
        conn.execute(
            "UPDATE farmers SET preferred_language = ?, updated_at = ? WHERE id = ?",
            (lang, _utc_now_iso(), int(farmer_id)),
        )
        conn.commit()
