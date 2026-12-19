"""
MandiMitra AI - Farmer Community & Shared Transport Engine
----------------------------------------------------------
Implements:
  - Configurable multi-vehicle recommendation engine (NEVER exceeds payload capacity;
    automatically recommends multi-vehicle combinations if one vehicle is insufficient).
  - Fair cost-sharing engine (proportional weight default + equal split alternative).
  - SQLite-backed community transport requests, matching discovery, interest/acceptance
    workflows, and strict consent-based privacy enforcement.

Honesty & Privacy Guarantees:
  - Vehicle payload capacities & costs are configurable SIMULATED ESTIMATES.
  - Phone numbers & exact pickup locations are NEVER exposed to other farmers
    until BOTH sides explicitly accept the arrangement with contact consent.
  - Demo records are explicitly flagged (`is_demo_record=True`).
  - No farmer, driver, or vehicle is claimed as verified; no real booking occurs.
"""

from __future__ import annotations

import math
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from auth import mask_phone
from database import DB_PATH, get_connection, list_vehicle_types
from location_service import calculate_distance_km
from profit import DataValidationError

TIME_WINDOWS: List[str] = [
    "Early Morning (5 AM – 8 AM)",
    "Morning (7 AM – 10 AM)",
    "Midday (10 AM – 1 PM)",
    "Afternoon (1 PM – 4 PM)",
    "Evening (4 PM – 7 PM)",
    "Flexible",
]


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def estimate_vehicle_trip_cost(vehicle: Dict[str, Any], distance_km: float) -> float:
    """Estimate single vehicle trip cost from configurable base + per-km rate."""
    dist = max(0.0, float(distance_km))
    base = float(vehicle["base_cost_inr"])
    per_km = float(vehicle["cost_per_km_inr"])
    return round(base + dist * per_km, 2)


# -----------------------------------------------------------------------------
# Vehicle Recommendation Engine (Pure Python — Never Exceeds Capacity)
# -----------------------------------------------------------------------------
def recommend_vehicles(
    total_quantity_kg: float,
    vehicles: Optional[List[Dict[str, Any]]] = None,
    distance_km: float = 25.0,
    preferred_vehicle_code: Optional[str] = None,
    db_path: Path = DB_PATH,
) -> Dict[str, Any]:
    """
    Recommend the smallest suitable single vehicle OR an optimal multi-vehicle
    combination that carries `total_quantity_kg` WITHOUT exceeding payload capacity.
    """
    try:
        qty = float(total_quantity_kg)
        dist = max(0.0, float(distance_km))
    except (TypeError, ValueError) as exc:
        raise DataValidationError("Quantity and distance must be valid numbers.") from exc

    if qty <= 0:
        raise DataValidationError("Total produce quantity must be greater than 0 kg.")

    catalog = vehicles if vehicles is not None else list_vehicle_types(active_only=True, db_path=db_path)
    valid_catalog = [v for v in catalog if float(v.get("capacity_kg", 0)) > 0]
    if not valid_catalog:
        raise DataValidationError("No configured transport vehicles are available.")

    # Sort ascending by capacity
    sorted_vehicles = sorted(valid_catalog, key=lambda v: (float(v["capacity_kg"]), estimate_vehicle_trip_cost(v, dist)))

    # Compute trip cost for each vehicle option
    enriched: List[Dict[str, Any]] = []
    for v in sorted_vehicles:
        cap = float(v["capacity_kg"])
        enriched.append(
            {
                **v,
                "capacity_kg": cap,
                "estimated_trip_cost": estimate_vehicle_trip_cost(v, dist),
                "fits_single": cap >= qty,
            }
        )

    # 1. Check smallest single vehicle that fits without exceeding capacity
    single_fits = [v for v in enriched if v["fits_single"]]
    if single_fits:
        best_single = single_fits[0]
        # Respect preferred vehicle if user picked one that fits safely
        preferred_obj = None
        if preferred_vehicle_code:
            match = [v for v in single_fits if v["code"] == preferred_vehicle_code]
            if match:
                preferred_obj = match[0]

        chosen = best_single
        plan = [{"vehicle": chosen, "count": 1, "subtotal_cost": chosen["estimated_trip_cost"], "subtotal_capacity_kg": chosen["capacity_kg"]}]
        total_cap = chosen["capacity_kg"]
        total_cost = chosen["estimated_trip_cost"]
        summary_label = f"1 × {chosen['name']}"
        if preferred_obj and preferred_obj["code"] != chosen["code"]:
            pref_note = (
                f"Smallest fitting vehicle is {chosen['name']} ({chosen['capacity_kg']:.0f} kg cap). "
                f"Your preferred {preferred_obj['name']} also fits ({preferred_obj['capacity_kg']:.0f} kg cap, est. ₹{preferred_obj['estimated_trip_cost']:,.0f})."
            )
        else:
            pref_note = f"Smallest suitable vehicle that fits {qty:,.0f} kg without exceeding payload capacity."

        return {
            "mode": "single_vehicle",
            "total_quantity_kg": round(qty, 2),
            "distance_km": round(dist, 1),
            "total_vehicles": 1,
            "total_capacity_kg": round(total_cap, 2),
            "utilization_pct": round((qty / total_cap) * 100.0, 1),
            "unused_capacity_kg": round(total_cap - qty, 2),
            "estimated_total_cost": round(total_cost, 2),
            "summary_label": summary_label,
            "note": pref_note,
            "plan": plan,
            "is_simulated_estimate": True,
            "verified_availability": False,
        }

    # 2. Multi-vehicle combination when NO single vehicle has enough payload capacity.
    # Use greedy largest-vehicle chunks + cheapest single vehicle for the remainder.
    largest = enriched[-1]
    largest_cap = largest["capacity_kg"]
    full_count = int(qty // largest_cap)
    remainder = round(qty - full_count * largest_cap, 2)

    counts: Dict[str, int] = {}
    if full_count > 0:
        counts[largest["code"]] = full_count

    if remainder > 0:
        rem_fits = [v for v in enriched if v["capacity_kg"] >= remainder]
        rem_vehicle = min(rem_fits, key=lambda v: v["estimated_trip_cost"]) if rem_fits else largest
        counts[rem_vehicle["code"]] = counts.get(rem_vehicle["code"], 0) + 1

    # Also compare all-(full_count + 1) largest vehicles vs mixed combo and pick cheaper
    all_largest_count = math.ceil(qty / largest_cap)
    all_largest_cost = all_largest_count * largest["estimated_trip_cost"]
    by_code = {v["code"]: v for v in enriched}
    mixed_cost = sum(by_code[code]["estimated_trip_cost"] * cnt for code, cnt in counts.items())

    if all_largest_cost < mixed_cost:
        counts = {largest["code"]: all_largest_count}

    plan = []
    total_cap = 0.0
    total_cost = 0.0
    total_vehicles = 0
    label_parts = []
    for code, cnt in counts.items():
        v = by_code[code]
        sub_cap = v["capacity_kg"] * cnt
        sub_cost = v["estimated_trip_cost"] * cnt
        plan.append(
            {
                "vehicle": v,
                "count": cnt,
                "subtotal_capacity_kg": round(sub_cap, 2),
                "subtotal_cost": round(sub_cost, 2),
            }
        )
        total_cap += sub_cap
        total_cost += sub_cost
        total_vehicles += cnt
        label_parts.append(f"{cnt} × {v['name']}")

    return {
        "mode": "multi_vehicle",
        "total_quantity_kg": round(qty, 2),
        "distance_km": round(dist, 1),
        "total_vehicles": total_vehicles,
        "total_capacity_kg": round(total_cap, 2),
        "utilization_pct": round((qty / total_cap) * 100.0, 1),
        "unused_capacity_kg": round(total_cap - qty, 2),
        "estimated_total_cost": round(total_cost, 2),
        "summary_label": " + ".join(label_parts),
        "note": (
            f"No single configured vehicle can carry {qty:,.0f} kg safely "
            f"(largest cap: {largest_cap:,.0f} kg). Recommending a multi-vehicle combination."
        ),
        "plan": plan,
        "is_simulated_estimate": True,
        "verified_availability": False,
    }


# -----------------------------------------------------------------------------
# Fair Cost-Sharing Engine (Proportional Weight Default + Equal Split Option)
# -----------------------------------------------------------------------------
def calculate_shared_costs(
    participants: List[Dict[str, Any]],
    shared_total_cost: float,
    allocation_method: str = "proportional_weight",
) -> Dict[str, Any]:
    """
    Allocate shared transport cost fairly among farmers.
    Supported methods:
      - "proportional_weight" (default): cost share proportional to produce kg
      - "equal_split": equal share per farmer
    """
    if not participants:
        raise DataValidationError("At least one farmer is required for cost allocation.")

    try:
        shared_cost = float(shared_total_cost)
    except (TypeError, ValueError) as exc:
        raise DataValidationError("Shared vehicle cost must be a valid number.") from exc

    if shared_cost < 0:
        raise DataValidationError("Shared vehicle cost cannot be negative.")

    cleaned: List[Dict[str, Any]] = []
    for i, p in enumerate(participants, start=1):
        fid = str(p.get("farmer_id", "")).strip() or f"Farmer {i}"
        qty = float(p.get("quantity_kg", 0))
        ind_cost = float(p.get("individual_cost", 0))
        if qty <= 0:
            raise DataValidationError(f"Quantity for '{fid}' must be greater than 0 kg.")
        if ind_cost < 0:
            raise DataValidationError(f"Individual cost for '{fid}' cannot be negative.")
        cleaned.append(
            {
                "farmer_id": fid,
                "crop": str(p.get("crop", "Mixed")).strip() or "Mixed",
                "quantity_kg": qty,
                "individual_cost": ind_cost,
            }
        )

    total_qty = sum(r["quantity_kg"] for r in cleaned)
    total_ind = sum(r["individual_cost"] for r in cleaned)
    n = len(cleaned)

    allocations: List[Dict[str, Any]] = []
    for r in cleaned:
        if allocation_method == "equal_split":
            share_ratio = 1.0 / n
        else:
            share_ratio = r["quantity_kg"] / total_qty
        alloc_cost = share_ratio * shared_cost
        savings = r["individual_cost"] - alloc_cost
        savings_pct = (savings / r["individual_cost"] * 100.0) if r["individual_cost"] > 0 else 0.0
        allocations.append(
            {
                **r,
                "quantity_kg": round(r["quantity_kg"], 2),
                "individual_cost": round(r["individual_cost"], 2),
                "share_pct": round(share_ratio * 100.0, 2),
                "allocated_shared_cost": round(alloc_cost, 2),
                "savings": round(savings, 2),
                "savings_pct": round(savings_pct, 2),
                "individual_cost_per_kg": round(r["individual_cost"] / r["quantity_kg"], 2),
                "shared_cost_per_kg": round(alloc_cost / r["quantity_kg"], 2),
            }
        )

    combined_savings = round(total_ind - shared_cost, 2)
    combined_savings_pct = round((combined_savings / total_ind) * 100.0, 2) if total_ind > 0 else 0.0

    return {
        "allocation_method": allocation_method,
        "farmer_count": n,
        "total_quantity_kg": round(total_qty, 2),
        "total_individual_cost": round(total_ind, 2),
        "shared_total_cost": round(shared_cost, 2),
        "combined_savings": combined_savings,
        "combined_savings_pct": combined_savings_pct,
        "allocations": allocations,
    }


# -----------------------------------------------------------------------------
# Database Community Workflows (with Privacy Protection)
# -----------------------------------------------------------------------------
def create_transport_request(
    farmer_id: int,
    crop: str,
    quantity_kg: float,
    approx_pickup_location: str,
    exact_pickup_location: str,
    destination_market: str,
    pickup_date: date,
    time_window: str,
    preferred_vehicle_code: Optional[str],
    contact_preference: str,
    individual_est_cost: float,
    est_distance_km: float = 25.0,
    pickup_lat: Optional[float] = None,
    pickup_lon: Optional[float] = None,
    db_path: Path = DB_PATH,
) -> int:
    if float(quantity_kg) <= 0:
        raise DataValidationError("Produce quantity must be greater than 0 kg.")
    if not approx_pickup_location.strip():
        raise DataValidationError("Please provide an approximate pickup area (village/town).")
    if not destination_market.strip():
        raise DataValidationError("Please specify a destination market.")
    if float(individual_est_cost) < 0:
        raise DataValidationError("Estimated individual transport cost cannot be negative.")

    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO transport_requests
            (farmer_id, crop, quantity_kg, approx_pickup_location, exact_pickup_location,
             pickup_lat, pickup_lon, destination_market, pickup_date, time_window,
             preferred_vehicle_code, contact_preference, individual_est_cost, est_distance_km,
             status, is_demo_record, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'open', 0, ?, ?)
            """,
            (
                int(farmer_id),
                crop.strip(),
                float(quantity_kg),
                approx_pickup_location.strip(),
                (exact_pickup_location or approx_pickup_location).strip(),
                pickup_lat,
                pickup_lon,
                destination_market.strip(),
                pickup_date.isoformat(),
                time_window,
                preferred_vehicle_code,
                contact_preference,
                float(individual_est_cost),
                max(1.0, float(est_distance_km)),
                now,
                now,
            ),
        )
        conn.commit()
        return int(cur.lastrowid)


def _fetch_participants_for_request(
    request_id: int,
    viewer_farmer_id: int,
    owner_farmer_id: int,
    db_path: Path = DB_PATH,
) -> List[Dict[str, Any]]:
    """
    Return participants for a request with strict privacy:
    exact location and phone number are ONLY revealed when BOTH sides accepted
    and consent flags are set (or when viewer is the participant themselves).
    """
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT p.*, f.full_name, f.phone, f.is_demo
            FROM transport_participants p
            JOIN farmers f ON f.id = p.farmer_id
            WHERE p.request_id = ?
            ORDER BY p.created_at ASC
            """,
            (int(request_id),),
        ).fetchall()

    result: List[Dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        is_self = int(item["farmer_id"]) == int(viewer_farmer_id)
        is_owner = int(owner_farmer_id) == int(viewer_farmer_id)
        accepted = item["status"] == "accepted"
        can_see_contact = is_self or (is_owner and accepted and bool(item["contact_shared_consent"]))
        result.append(
            {
                "id": int(item["id"]),
                "request_id": int(item["request_id"]),
                "farmer_id": int(item["farmer_id"]),
                "farmer_name": str(item["full_name"]),
                "crop": str(item["crop"]),
                "quantity_kg": float(item["quantity_kg"]),
                "individual_est_cost": float(item["individual_est_cost"]),
                "approx_location": str(item["approx_location"]),
                "exact_location": str(item["exact_location"]) if can_see_contact else None,
                "contact_phone": str(item["phone"]) if can_see_contact else None,
                "phone_masked": mask_phone(str(item["phone"])),
                "contact_shared_consent": bool(item["contact_shared_consent"]),
                "owner_contact_shared": bool(item["owner_contact_shared"]),
                "status": str(item["status"]),
                "note": str(item["note"] or ""),
                "is_demo": bool(item["is_demo"]),
                "contact_visible": can_see_contact,
            }
        )
    return result


def list_open_transport_requests(
    viewer_farmer_id: int,
    viewer_lat: Optional[float] = None,
    viewer_lon: Optional[float] = None,
    destination_filter: str = "",
    crop_filter: str = "",
    db_path: Path = DB_PATH,
) -> List[Dict[str, Any]]:
    """List open sharing opportunities with privacy-safe fields and matching metrics."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT r.*, f.full_name AS owner_name, f.phone AS owner_phone, f.is_demo AS owner_is_demo
            FROM transport_requests r
            JOIN farmers f ON f.id = r.farmer_id
            WHERE r.status IN ('open', 'matched')
            ORDER BY r.pickup_date ASC, r.created_at DESC
            """
        ).fetchall()

    results: List[Dict[str, Any]] = []
    dest_f = (destination_filter or "").strip().lower()
    crop_f = (crop_filter or "").strip().lower()

    for r in rows:
        item = dict(r)
        if dest_f and dest_f not in item["destination_market"].lower():
            continue
        if crop_f and crop_f != "all" and crop_f != item["crop"].lower():
            continue

        owner_id = int(item["farmer_id"])
        is_owner = owner_id == int(viewer_farmer_id)
        participants = _fetch_participants_for_request(item["id"], viewer_farmer_id, owner_id, db_path=db_path)
        active_participants = [p for p in participants if p["status"] in ("interested", "accepted")]
        accepted_participants = [p for p in participants if p["status"] == "accepted"]

        viewer_part = next((p for p in participants if p["farmer_id"] == int(viewer_farmer_id)), None)
        mutual_contact_ok = is_owner or (
            viewer_part is not None
            and viewer_part["status"] == "accepted"
            and viewer_part["owner_contact_shared"]
        )

        combined_qty = float(item["quantity_kg"]) + sum(p["quantity_kg"] for p in active_participants)
        combined_ind_cost = float(item["individual_est_cost"]) + sum(p["individual_est_cost"] for p in active_participants)

        dist_from_viewer: Optional[float] = None
        if viewer_lat is not None and viewer_lon is not None and item["pickup_lat"] is not None and item["pickup_lon"] is not None:
            dist_from_viewer = calculate_distance_km(viewer_lat, viewer_lon, float(item["pickup_lat"]), float(item["pickup_lon"]))

        rec = recommend_vehicles(
            total_quantity_kg=combined_qty,
            distance_km=float(item["est_distance_km"] or 25.0),
            preferred_vehicle_code=item["preferred_vehicle_code"],
            db_path=db_path,
        )

        results.append(
            {
                "id": int(item["id"]),
                "owner_id": owner_id,
                "owner_name": str(item["owner_name"]),
                "owner_phone_masked": mask_phone(str(item["owner_phone"])),
                "owner_contact_phone": str(item["owner_phone"]) if mutual_contact_ok else None,
                "owner_contact_visible": mutual_contact_ok,
                "crop": str(item["crop"]),
                "quantity_kg": float(item["quantity_kg"]),
                "approx_pickup_location": str(item["approx_pickup_location"]),
                "exact_pickup_location": str(item["exact_pickup_location"]) if mutual_contact_ok else None,
                "destination_market": str(item["destination_market"]),
                "pickup_date": str(item["pickup_date"]),
                "time_window": str(item["time_window"]),
                "preferred_vehicle_code": item["preferred_vehicle_code"],
                "contact_preference": str(item["contact_preference"]),
                "individual_est_cost": float(item["individual_est_cost"]),
                "est_distance_km": float(item["est_distance_km"] or 25.0),
                "distance_from_viewer_km": dist_from_viewer,
                "status": str(item["status"]),
                "is_demo_record": bool(item["is_demo_record"]),
                "is_owner": is_owner,
                "participants": participants,
                "accepted_count": len(accepted_participants),
                "active_participant_count": len(active_participants),
                "combined_quantity_kg": round(combined_qty, 2),
                "combined_individual_cost": round(combined_ind_cost, 2),
                "recommended_vehicle": rec,
                "viewer_participation": viewer_part,
            }
        )

    # Sort by nearest distance first when known, else pickup date
    results.sort(key=lambda x: (x["distance_from_viewer_km"] if x["distance_from_viewer_km"] is not None else 9999.0, x["pickup_date"]))
    return results


def express_interest_in_request(
    request_id: int,
    farmer_id: int,
    crop: str,
    quantity_kg: float,
    approx_location: str,
    exact_location: str,
    individual_est_cost: float,
    contact_shared_consent: bool,
    note: str = "",
    db_path: Path = DB_PATH,
) -> None:
    if float(quantity_kg) <= 0:
        raise DataValidationError("Produce quantity must be greater than 0 kg.")
    if float(individual_est_cost) < 0:
        raise DataValidationError("Individual transport cost cannot be negative.")

    with get_connection(db_path) as conn:
        req = conn.execute("SELECT farmer_id, status FROM transport_requests WHERE id = ?", (int(request_id),)).fetchone()
        if not req:
            raise DataValidationError("Transport request not found.")
        if int(req["farmer_id"]) == int(farmer_id):
            raise DataValidationError("You cannot join your own transport request.")
        if req["status"] == "closed":
            raise DataValidationError("This transport request is already closed.")

        now = _utc_now_iso()
        conn.execute(
            """
            INSERT INTO transport_participants
            (request_id, farmer_id, crop, quantity_kg, approx_location, exact_location,
             individual_est_cost, contact_shared_consent, owner_contact_shared,
             status, note, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 'interested', ?, ?, ?)
            ON CONFLICT(request_id, farmer_id) DO UPDATE SET
                crop = excluded.crop,
                quantity_kg = excluded.quantity_kg,
                approx_location = excluded.approx_location,
                exact_location = excluded.exact_location,
                individual_est_cost = excluded.individual_est_cost,
                contact_shared_consent = excluded.contact_shared_consent,
                status = 'interested',
                note = excluded.note,
                updated_at = excluded.updated_at
            """,
            (
                int(request_id),
                int(farmer_id),
                crop.strip(),
                float(quantity_kg),
                approx_location.strip(),
                (exact_location or approx_location).strip(),
                float(individual_est_cost),
                1 if contact_shared_consent else 0,
                (note or "").strip(),
                now,
                now,
            ),
        )
        conn.commit()


def respond_to_participant(
    participant_id: int,
    owner_farmer_id: int,
    decision: str,
    share_owner_contact: bool = False,
    db_path: Path = DB_PATH,
) -> None:
    """Owner accepts or declines a farmer's interest in joining their trip."""
    if decision not in ("accepted", "declined"):
        raise DataValidationError("Decision must be 'accepted' or 'declined'.")

    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT p.request_id, r.farmer_id AS owner_id
            FROM transport_participants p
            JOIN transport_requests r ON r.id = p.request_id
            WHERE p.id = ?
            """,
            (int(participant_id),),
        ).fetchone()
        if not row or int(row["owner_id"]) != int(owner_farmer_id):
            raise DataValidationError("Not authorized to update this participation request.")

        conn.execute(
            """
            UPDATE transport_participants
            SET status = ?, owner_contact_shared = ?, updated_at = ?
            WHERE id = ?
            """,
            (decision, 1 if (decision == "accepted" and share_owner_contact) else 0, now, int(participant_id)),
        )
        if decision == "accepted":
            conn.execute(
                "UPDATE transport_requests SET status = 'matched', updated_at = ? WHERE id = ?",
                (now, int(row["request_id"])),
            )
        conn.commit()


def withdraw_participation(participant_id: int, farmer_id: int, db_path: Path = DB_PATH) -> None:
    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        conn.execute(
            "UPDATE transport_participants SET status = 'withdrawn', owner_contact_shared = 0, updated_at = ? WHERE id = ? AND farmer_id = ?",
            (now, int(participant_id), int(farmer_id)),
        )
        conn.commit()


def update_request_status(request_id: int, owner_farmer_id: int, status: str, db_path: Path = DB_PATH) -> None:
    if status not in ("open", "matched", "closed"):
        raise DataValidationError("Invalid request status.")
    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        conn.execute(
            "UPDATE transport_requests SET status = ?, updated_at = ? WHERE id = ? AND farmer_id = ?",
            (status, now, int(request_id), int(owner_farmer_id)),
        )
        conn.commit()


def list_my_requests(farmer_id: int, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    all_open_plus = _list_requests_by_owner(farmer_id, db_path=db_path)
    return all_open_plus


def _list_requests_by_owner(owner_id: int, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM transport_requests WHERE farmer_id = ? ORDER BY created_at DESC",
            (int(owner_id),),
        ).fetchall()
    out: List[Dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        participants = _fetch_participants_for_request(item["id"], owner_id, owner_id, db_path=db_path)
        active = [p for p in participants if p["status"] in ("interested", "accepted")]
        combined_qty = float(item["quantity_kg"]) + sum(p["quantity_kg"] for p in active)
        rec = recommend_vehicles(combined_qty, distance_km=float(item["est_distance_km"] or 25.0), db_path=db_path)
        out.append(
            {
                **item,
                "participants": participants,
                "combined_quantity_kg": round(combined_qty, 2),
                "recommended_vehicle": rec,
            }
        )
    return out


def list_my_joined_trips(farmer_id: int, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT p.*, r.destination_market, r.pickup_date, r.time_window,
                   r.approx_pickup_location AS owner_approx_location,
                   r.exact_pickup_location AS owner_exact_location,
                   r.farmer_id AS owner_id, r.quantity_kg AS owner_qty,
                   r.est_distance_km, r.status AS request_status, r.is_demo_record,
                   f.full_name AS owner_name, f.phone AS owner_phone
            FROM transport_participants p
            JOIN transport_requests r ON r.id = p.request_id
            JOIN farmers f ON f.id = r.farmer_id
            WHERE p.farmer_id = ?
            ORDER BY p.updated_at DESC
            """,
            (int(farmer_id),),
        ).fetchall()

    trips: List[Dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        reveal = item["status"] == "accepted" and bool(item["owner_contact_shared"])
        trips.append(
            {
                "participant_id": int(item["id"]),
                "request_id": int(item["request_id"]),
                "owner_name": str(item["owner_name"]),
                "owner_phone_masked": mask_phone(str(item["owner_phone"])),
                "owner_contact_phone": str(item["owner_phone"]) if reveal else None,
                "owner_approx_location": str(item["owner_approx_location"]),
                "owner_exact_location": str(item["owner_exact_location"]) if reveal else None,
                "contact_visible": reveal,
                "destination_market": str(item["destination_market"]),
                "pickup_date": str(item["pickup_date"]),
                "time_window": str(item["time_window"]),
                "crop": str(item["crop"]),
                "quantity_kg": float(item["quantity_kg"]),
                "individual_est_cost": float(item["individual_est_cost"]),
                "status": str(item["status"]),
                "request_status": str(item["request_status"]),
                "is_demo_record": bool(item["is_demo_record"]),
            }
        )
    return trips
