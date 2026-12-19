"""
MandiMitra AI - SQLite Database Layer
-------------------------------------
Provides persistent local storage for:
  - App preferences (returning-user language selection)
  - Farmer profiles, locations, language preferences & hashed credentials
  - Persistent local session tokens
  - Configurable agricultural transport vehicle types & payload capacities
  - Community transport-sharing requests & participants (with consent-based contact sharing)

All seeded demo rows are explicitly flagged (`is_demo=1` / `is_demo_record=1`)
and clearly labelled as simulated demonstration records.
"""

from __future__ import annotations

import hashlib
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

DB_PATH = Path(__file__).parent / "mandimitra.db"

DEFAULT_VEHICLES: List[Dict[str, Any]] = [
    {
        "code": "small_goods_auto",
        "name": "Small Goods Auto",
        "name_te": "చిన్న గూడ్స్ ఆటో",
        "capacity_kg": 500.0,
        "base_cost_inr": 650.0,
        "cost_per_km_inr": 14.0,
        "description_en": "3-wheeler goods auto ideal for small local loads up to configured capacity (estimate).",
        "description_te": "నిర్దేశించిన సామర్థ్యం వరకు చిన్న స్థానిక లోడ్లకు అనుకూలమైన 3-చక్రాల ఆటో (అంచనా).",
    },
    {
        "code": "tata_ace_mini",
        "name": "Tata Ace / Mini Goods Vehicle",
        "name_te": "టాటా ఏస్ / మినీ గూడ్స్ వాహనం",
        "capacity_kg": 750.0,
        "base_cost_inr": 950.0,
        "cost_per_km_inr": 18.0,
        "description_en": "Compact 4-wheeler mini goods carrier for 1–2 farmers (estimate).",
        "description_te": "1–2 రైతులకు అనుకూలమైన చిన్న 4-చక్రాల గూడ్స్ వాహనం (అంచనా).",
    },
    {
        "code": "mini_pickup",
        "name": "Mini Pickup",
        "name_te": "మినీ పికప్",
        "capacity_kg": 1200.0,
        "base_cost_inr": 1350.0,
        "cost_per_km_inr": 22.0,
        "description_en": "Light utility mini pickup suitable for short regional mandi trips (estimate).",
        "description_te": "సమీప మార్కెట్ ప్రయాణాలకు అనుకూలమైన మినీ పికప్ వాహనం (అంచనా).",
    },
    {
        "code": "pickup_truck",
        "name": "Pickup Truck",
        "name_te": "పికప్ ట్రక్",
        "capacity_kg": 1700.0,
        "base_cost_inr": 1750.0,
        "cost_per_km_inr": 26.0,
        "description_en": "Standard agricultural pickup truck for pooled medium loads (estimate).",
        "description_te": "మధ్యస్థ స్థాయి ఉమ్మడి లోడ్లకు అనుకూలమైన పికప్ ట్రక్ (అంచనా).",
    },
    {
        "code": "medium_goods_vehicle",
        "name": "Medium Goods Vehicle",
        "name_te": "మీడియం గూడ్స్ వాహనం",
        "capacity_kg": 3500.0,
        "base_cost_inr": 2900.0,
        "cost_per_km_inr": 36.0,
        "description_en": "Medium truck for multi-farmer shared district mandi runs (estimate).",
        "description_te": "బహుళ రైతుల జిల్లా మార్కెట్ ప్రయాణాలకు మీడియం ట్రక్ (అంచనా).",
    },
    {
        "code": "large_truck",
        "name": "Large Truck",
        "name_te": "పెద్ద ట్రక్",
        "capacity_kg": 7500.0,
        "base_cost_inr": 4800.0,
        "cost_per_km_inr": 52.0,
        "description_en": "Heavy agricultural truck for bulk pooled harvest shipments (estimate).",
        "description_te": "పెద్ద పరిమాణపు ఉమ్మడి పంట రవాణాకు పెద్ద ట్రక్ (అంచనా).",
    },
]


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def hash_secret(secret_text: str, salt: Optional[str] = None) -> tuple[str, str]:
    """Hash a password/PIN using PBKDF2-HMAC-SHA256 with random salt."""
    if not salt:
        salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        secret_text.encode("utf-8"),
        salt.encode("utf-8"),
        120_000,
    )
    return dk.hex(), salt


@contextmanager
def get_connection(db_path: Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(str(db_path), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path = DB_PATH) -> None:
    """Create database tables and seed default vehicles + demo community records."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS app_preferences (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS farmers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                phone TEXT NOT NULL UNIQUE,
                pin_hash TEXT NOT NULL,
                pin_salt TEXT NOT NULL,
                village TEXT NOT NULL,
                district TEXT NOT NULL,
                state TEXT NOT NULL,
                latitude REAL,
                longitude REAL,
                location_permission INTEGER NOT NULL DEFAULT 0,
                preferred_language TEXT NOT NULL DEFAULT 'English',
                is_demo INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                farmer_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY (farmer_id) REFERENCES farmers (id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS vehicle_types (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                name_te TEXT NOT NULL,
                capacity_kg REAL NOT NULL,
                base_cost_inr REAL NOT NULL,
                cost_per_km_inr REAL NOT NULL,
                description_en TEXT NOT NULL,
                description_te TEXT NOT NULL,
                is_simulated_estimate INTEGER NOT NULL DEFAULT 1,
                active INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS transport_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_id INTEGER NOT NULL,
                crop TEXT NOT NULL,
                quantity_kg REAL NOT NULL,
                approx_pickup_location TEXT NOT NULL,
                exact_pickup_location TEXT NOT NULL,
                pickup_lat REAL,
                pickup_lon REAL,
                destination_market TEXT NOT NULL,
                pickup_date TEXT NOT NULL,
                time_window TEXT NOT NULL,
                preferred_vehicle_code TEXT,
                contact_preference TEXT NOT NULL DEFAULT 'Share after mutual acceptance',
                individual_est_cost REAL NOT NULL DEFAULT 0,
                est_distance_km REAL NOT NULL DEFAULT 25,
                status TEXT NOT NULL DEFAULT 'open',
                is_demo_record INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (farmer_id) REFERENCES farmers (id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS transport_participants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id INTEGER NOT NULL,
                farmer_id INTEGER NOT NULL,
                crop TEXT NOT NULL,
                quantity_kg REAL NOT NULL,
                approx_location TEXT NOT NULL,
                exact_location TEXT NOT NULL,
                individual_est_cost REAL NOT NULL DEFAULT 0,
                contact_shared_consent INTEGER NOT NULL DEFAULT 0,
                owner_contact_shared INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'interested',
                note TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE (request_id, farmer_id),
                FOREIGN KEY (request_id) REFERENCES transport_requests (id) ON DELETE CASCADE,
                FOREIGN KEY (farmer_id) REFERENCES farmers (id) ON DELETE CASCADE
            );
            """
        )

        # Seed default configurable vehicle types
        for v in DEFAULT_VEHICLES:
            conn.execute(
                """
                INSERT OR IGNORE INTO vehicle_types
                (code, name, name_te, capacity_kg, base_cost_inr, cost_per_km_inr,
                 description_en, description_te, is_simulated_estimate, active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, 1)
                """,
                (
                    v["code"],
                    v["name"],
                    v["name_te"],
                    v["capacity_kg"],
                    v["base_cost_inr"],
                    v["cost_per_km_inr"],
                    v["description_en"],
                    v["description_te"],
                ),
            )

        # Seed demo farmer profiles & transport requests once (explicitly marked is_demo=1)
        demo_count = conn.execute("SELECT COUNT(*) FROM farmers WHERE is_demo = 1").fetchone()[0]
        if demo_count == 0:
            now = _utc_now_iso()
            pin_h, pin_s = hash_secret("1234")
            demo_farmers = [
                ("Ramesh (Demo)", "9000000001", pin_h, pin_s, "Tenali", "Guntur", "Andhra Pradesh", 16.2428, 80.6400, 1, "Telugu", 1, now, now),
                ("Lakshmi (Demo)", "9000000002", pin_h, pin_s, "Mangalagiri", "Guntur", "Andhra Pradesh", 16.4307, 80.5681, 1, "Telugu", 1, now, now),
                ("Suresh (Demo)", "9000000003", pin_h, pin_s, "Ponnur", "Guntur", "Andhra Pradesh", 16.0688, 80.5516, 1, "English", 1, now, now),
            ]
            ids: List[int] = []
            for row in demo_farmers:
                cur = conn.execute(
                    """
                    INSERT INTO farmers
                    (full_name, phone, pin_hash, pin_salt, village, district, state,
                     latitude, longitude, location_permission, preferred_language, is_demo, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    row,
                )
                ids.append(int(cur.lastrowid))

            tomorrow = (date.today() + timedelta(days=1)).isoformat()
            day_after = (date.today() + timedelta(days=2)).isoformat()
            demo_reqs = [
                (
                    ids[0], "Tomato", 650.0, "Tenali area, Guntur", "Demo Address — Tenali (hidden)",
                    16.2428, 80.6400, "Regional Cold-Chain Hub", tomorrow, "Early Morning (5 AM – 8 AM)",
                    "mini_pickup", "Share after mutual acceptance", 2200.0, 28.0, "open", 1, now, now,
                ),
                (
                    ids[1], "Onion", 450.0, "Mangalagiri area, Guntur", "Demo Address — Mangalagiri (hidden)",
                    16.4307, 80.5681, "Cooperative Grading Center", tomorrow, "Morning (7 AM – 10 AM)",
                    "tata_ace_mini", "Share after mutual acceptance", 1650.0, 22.0, "open", 1, now, now,
                ),
                (
                    ids[2], "Chilli", 900.0, "Ponnur area, Guntur", "Demo Address — Ponnur (hidden)",
                    16.0688, 80.5516, "Quality Grading Spice Hub", day_after, "Afternoon (1 PM – 4 PM)",
                    "pickup_truck", "Share after mutual acceptance", 3100.0, 35.0, "open", 1, now, now,
                ),
            ]
            for dr in demo_reqs:
                conn.execute(
                    """
                    INSERT INTO transport_requests
                    (farmer_id, crop, quantity_kg, approx_pickup_location, exact_pickup_location,
                     pickup_lat, pickup_lon, destination_market, pickup_date, time_window,
                     preferred_vehicle_code, contact_preference, individual_est_cost, est_distance_km,
                     status, is_demo_record, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    dr,
                )
        conn.commit()


# -----------------------------------------------------------------------------
# App Preferences (persists returning user's selected language)
# -----------------------------------------------------------------------------
def get_app_preference(key: str, default: Optional[str] = None, db_path: Path = DB_PATH) -> Optional[str]:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT value FROM app_preferences WHERE key = ?", (key,)).fetchone()
        return str(row["value"]) if row else default


def set_app_preference(key: str, value: str, db_path: Path = DB_PATH) -> None:
    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO app_preferences (key, value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
            """,
            (key, value, now),
        )
        conn.commit()


# -----------------------------------------------------------------------------
# Session Token Helpers
# -----------------------------------------------------------------------------
def create_session_token(farmer_id: int, days_valid: int = 7, db_path: Path = DB_PATH) -> str:
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=days_valid)
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO sessions (token, farmer_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token, farmer_id, now.isoformat(timespec="seconds"), expires.isoformat(timespec="seconds")),
        )
        conn.commit()
    return token


def get_farmer_by_session_token(token: str, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    now_iso = _utc_now_iso()
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT f.* FROM sessions s
            JOIN farmers f ON f.id = s.farmer_id
            WHERE s.token = ? AND s.expires_at > ?
            """,
            (token, now_iso),
        ).fetchone()
        return dict(row) if row else None


def delete_session_token(token: str, db_path: Path = DB_PATH) -> None:
    if not token:
        return
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
        conn.commit()


# -----------------------------------------------------------------------------
# Vehicle Catalog Helpers
# -----------------------------------------------------------------------------
def list_vehicle_types(active_only: bool = True, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    query = "SELECT * FROM vehicle_types"
    if active_only:
        query += " WHERE active = 1"
    query += " ORDER BY capacity_kg ASC"
    with get_connection(db_path) as conn:
        rows = conn.execute(query).fetchall()
        return [dict(r) for r in rows]


def add_custom_vehicle_type(
    name: str,
    capacity_kg: float,
    base_cost_inr: float,
    cost_per_km_inr: float,
    description_en: str = "User-configured agricultural transport vehicle (estimate).",
    db_path: Path = DB_PATH,
) -> int:
    code = "custom_" + "".join(ch if ch.isalnum() else "_" for ch in name.lower().strip()).strip("_")[:28]
    code = f"{code}_{secrets.token_hex(2)}"
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO vehicle_types
            (code, name, name_te, capacity_kg, base_cost_inr, cost_per_km_inr,
             description_en, description_te, is_simulated_estimate, active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, 1)
            """,
            (code, name.strip(), name.strip(), capacity_kg, base_cost_inr, cost_per_km_inr, description_en, description_en),
        )
        conn.commit()
        return int(cur.lastrowid)
