"""
MandiMitra AI - Advanced Agricultural Decision Support Engines
--------------------------------------------------------------
Pure Python calculation modules for the 4 quantitative advanced features:
  1. Future Market Decision Simulator
  2. Smart Harvest Rescue
  3. AI Price Negotiation Coach
  4. Shared Truck Optimizer

Design principles:
- Zero Gemini/AI dependencies: ALL math happens deterministically in Python.
- Reuses `profit.py` helpers (`COST_BASE_KG`, `DataValidationError`, `calculate_market_profits`).
- Clearly labels simulated demo data and user assumptions; never invents real
  buyers, truck availability, or verified market offers.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional

import pandas as pd

from profit import (
    COST_BASE_KG,
    DataValidationError,
    calculate_market_profits,
)

# Editable illustrative baseline freshness assumptions (days after harvest).
# Always surfaced as editable assumptions for the farmer, NOT guaranteed shelf life.
DEFAULT_FRESHNESS_DAYS: Dict[str, int] = {
    "Tomato": 5,
    "Onion": 30,
    "Potato": 25,
    "Rice": 90,
    "Wheat": 90,
    "Chilli": 45,
    "Cotton": 120,
}

# General (non-verified, illustrative) rescue categories per crop.
# Deliberately contains NO fake company names, phone numbers, or live availability claims.
RESCUE_OPTIONS_BY_CROP: Dict[str, Dict[str, List[str]]] = {
    "Tomato": {
        "buyer_types": [
            "Local wholesale vegetable traders (check current demand first)",
            "Nearby restaurants, catering units, or hostel kitchens",
            "District Farmer Producer Organizations (FPOs) collecting bulk produce",
        ],
        "processing_options": [
            "Puree, paste, ketchup, or sauce processing units",
            "Sun-dried or dehydrated tomato flake processors",
            "Local chutney/pickling small enterprises",
        ],
        "donation_channels": [
            "Local registered food-recovery NGOs or community kitchens",
            "Nearby charitable trusts, shelters, or mid-day meal programs (verify acceptance rules)",
            "Community refrigeration or temple/civic langar kitchens",
        ],
    },
    "Onion": {
        "buyer_types": [
            "Local retail vegetable shops and pushcart vendors",
            "Bulk institutional kitchens (canteens, caterers, hotels)",
            "Regional onion grading or aggregation traders",
        ],
        "processing_options": [
            "Dehydrated onion flakes, powder, or fried-onion units",
            "Commercial pickle and masala blend makers",
            "Short-term ventilated curing/storage sheds (if bulbs are dry & firm)",
        ],
        "donation_channels": [
            "Community kitchens and shelter meal programs",
            "Local charitable food drives or NGOs",
        ],
    },
    "Potato": {
        "buyer_types": [
            "Local wholesale markets and neighborhood vendors",
            "Hostel, hotel, and catering bulk buyers",
            "Cold-storage operators offering short-term paid space",
        ],
        "processing_options": [
            "Chips, crisps, or French-fry processing units",
            "Potato flour, starch, or dehydrated flake units",
            "Ready-to-cook frozen or snack manufacturers",
        ],
        "donation_channels": [
            "Community kitchens, shelters, and charitable trusts",
            "Local NGOs distributing dry staple rations",
        ],
    },
    "Rice": {
        "buyer_types": [
            "Local rice mills and grain traders",
            "Neighborhood kirana stores or cooperative consumer stores",
            "Bulk caterers, hostels, or institutional mess buyers",
        ],
        "processing_options": [
            "Poha (flattened rice) or puffed-rice mills",
            "Rice flour, idli/dosa batter, or snack processors",
            "Properly sealed dry-grain storage for staged selling",
        ],
        "donation_channels": [
            "Registered NGOs and charitable grain banks",
            "Community kitchens, orphanages, and old-age homes",
        ],
    },
    "Wheat": {
        "buyer_types": [
            "Local chakki/flour mills and grain mandis",
            "Wholesale grain traders or cooperative societies",
            "Bakery supply distributors",
        ],
        "processing_options": [
            "Whole-wheat atta, semolina (sooji), or maida milling",
            "Dalia (cracked wheat) or packaged dry staple conversion",
            "Dry moisture-safe bagged storage",
        ],
        "donation_channels": [
            "Community kitchens and charitable food banks",
            "Local NGOs accepting dry grain donations",
        ],
    },
    "Chilli": {
        "buyer_types": [
            "Regional spice traders and dry-chilli yards",
            "Local pickle, chutney, and masala makers",
            "Hotel/restaurant supply aggregators",
        ],
        "processing_options": [
            "Sun-drying and grinding into chilli powder or flakes",
            "Spice blend/masala or pickle processing units",
            "Moisture-sealed dry storage (only when properly dried)",
        ],
        "donation_channels": [
            "Community kitchens accepting dry spice staples",
            "Local charitable meal programs (confirm usable quantity first)",
        ],
    },
    "Cotton": {
        "buyer_types": [
            "Local ginning mills and spinning mill depots",
            "Regional cotton cooperative societies",
            "Registered textile procurement agents",
        ],
        "processing_options": [
            "Contract ginning into lint and cottonseed (verify local ginning charges)",
            "Grading dry clean cotton separately from stained lots",
            "Protected dry raised storage while evaluating bids",
        ],
        "donation_channels": [
            "Cotton is a non-food fiber crop — food donation channels do not apply.",
            "Consider local craft cooperatives, handloom groups, or vocational training centers if donating small clean quantities.",
        ],
    },
}

DEFAULT_RESCUE_OPTIONS: Dict[str, List[str]] = {
    "buyer_types": [
        "Local wholesale traders or neighboring mandis",
        "Institutional kitchens, restaurants, or cooperative societies",
        "Farmer Producer Organizations (FPOs) for bulk pooling",
    ],
    "processing_options": [
        "Local drying, grading, milling, or packaging units suited to the crop",
        "Small-scale value-added food processing enterprises",
    ],
    "donation_channels": [
        "Local registered food-recovery NGOs or community kitchens (verify acceptance criteria)",
        "Charitable trusts or civic meal programs",
    ],
}

# Clearly labelled simulated demonstration rows for Feature 4: Shared Truck Optimizer
DEFAULT_SHARED_TRUCK_FARMERS: List[Dict[str, Any]] = [
    {"farmer_id": "Demo Farmer A", "crop": "Tomato", "quantity_kg": 800.0, "individual_cost": 3200.0},
    {"farmer_id": "Demo Farmer B", "crop": "Onion", "quantity_kg": 700.0, "individual_cost": 2900.0},
    {"farmer_id": "Demo Farmer C", "crop": "Potato", "quantity_kg": 500.0, "individual_cost": 2300.0},
]


# -----------------------------------------------------------------------------
# Feature 1: Future Market Decision Simulator
# -----------------------------------------------------------------------------
def _compute_core_metrics(
    quantity_kg: float,
    selling_price: float,
    transport_expense: float,
    handling_expense: float,
    storage_expense: float,
    spoilage_pct: float,
) -> Dict[str, float]:
    """Core 6 MandiMitra formulas reused identically for baseline & simulation."""
    gross_revenue = quantity_kg * selling_price
    spoiled_qty = quantity_kg * spoilage_pct / 100.0
    saleable_qty = quantity_kg - spoiled_qty
    actual_revenue = saleable_qty * selling_price
    spoilage_loss = gross_revenue - actual_revenue
    total_expenses = transport_expense + handling_expense + storage_expense
    net_profit = actual_revenue - total_expenses
    net_per_kg = net_profit / quantity_kg if quantity_kg > 0 else 0.0
    margin_pct = (net_profit / gross_revenue * 100.0) if gross_revenue > 0 else 0.0
    return {
        "selling_price": round(selling_price, 2),
        "transport_expense": round(transport_expense, 2),
        "handling_expense": round(handling_expense, 2),
        "storage_expense": round(storage_expense, 2),
        "spoilage_percent": round(spoilage_pct, 2),
        "gross_revenue": round(gross_revenue, 2),
        "spoiled_quantity_kg": round(spoiled_qty, 2),
        "saleable_quantity_kg": round(saleable_qty, 2),
        "actual_revenue": round(actual_revenue, 2),
        "spoilage_loss_inr": round(spoilage_loss, 2),
        "total_expenses": round(total_expenses, 2),
        "estimated_net_profit": round(net_profit, 2),
        "net_per_kg": round(net_per_kg, 2),
        "profit_margin_pct": round(margin_pct, 2),
    }


def simulate_market_scenario(
    market_row: Dict[str, Any],
    quantity_kg: float,
    sim_selling_price: float,
    sim_transport_expense: float,
    sim_spoilage_percent: float,
) -> Dict[str, Any]:
    """
    Compare original market baseline (scaled to `quantity_kg`) against a
    farmer-simulated future scenario (price, transport, spoilage sliders).
    """
    try:
        qty = float(quantity_kg)
        sim_price = float(sim_selling_price)
        sim_transport = float(sim_transport_expense)
        sim_spoil = float(sim_spoilage_percent)
    except (TypeError, ValueError) as exc:
        raise DataValidationError("Simulation inputs must be valid numbers.") from exc

    if qty <= 0:
        raise DataValidationError("Quantity must be greater than 0 kg.")
    if sim_price < 0:
        raise DataValidationError("Simulated selling price cannot be negative.")
    if sim_transport < 0:
        raise DataValidationError("Simulated transportation expense cannot be negative.")
    if not (0.0 <= sim_spoil <= 100.0):
        raise DataValidationError("Spoilage percentage must be between 0% and 100%.")

    scale = qty / COST_BASE_KG
    orig_price = float(market_row["selling_price"])
    orig_transport = float(market_row["transport_cost"]) * scale
    handling = float(market_row["handling_cost"]) * scale
    storage = float(market_row["storage_cost"]) * scale
    orig_spoil = float(market_row["spoilage_percent"])

    original = _compute_core_metrics(qty, orig_price, orig_transport, handling, storage, orig_spoil)
    simulated = _compute_core_metrics(qty, sim_price, sim_transport, handling, storage, sim_spoil)

    profit_delta = round(simulated["estimated_net_profit"] - original["estimated_net_profit"], 2)
    orig_profit = original["estimated_net_profit"]
    profit_delta_pct = (
        round((profit_delta / abs(orig_profit)) * 100.0, 2) if orig_profit != 0 else 0.0
    )

    return {
        "data_label": "Simulated baseline from market_data.csv + user-adjusted what-if scenario (NOT live forecasts)",
        "crop": str(market_row["crop"]),
        "market": str(market_row["market"]),
        "quantity_kg": round(qty, 2),
        "original": original,
        "simulated": simulated,
        "deltas": {
            "selling_price_delta": round(sim_price - orig_price, 2),
            "transport_delta": round(sim_transport - orig_transport, 2),
            "spoilage_pct_delta": round(sim_spoil - orig_spoil, 2),
            "spoiled_qty_delta_kg": round(
                simulated["spoiled_quantity_kg"] - original["spoiled_quantity_kg"], 2
            ),
            "saleable_qty_delta_kg": round(
                simulated["saleable_quantity_kg"] - original["saleable_quantity_kg"], 2
            ),
            "revenue_delta": round(simulated["actual_revenue"] - original["actual_revenue"], 2),
            "expense_delta": round(simulated["total_expenses"] - original["total_expenses"], 2),
            "profit_delta": profit_delta,
            "profit_delta_pct": profit_delta_pct,
        },
    }


# -----------------------------------------------------------------------------
# Feature 2: Smart Harvest Rescue
# -----------------------------------------------------------------------------
def evaluate_harvest_rescue(
    crop: str,
    unsold_quantity_kg: float,
    harvest_date: date,
    freshness_period_days: int,
    min_acceptable_price: float,
    market_df: Optional[pd.DataFrame] = None,
    reference_date: Optional[date] = None,
) -> Dict[str, Any]:
    """
    Evaluate urgency, value at risk, and general rescue options for unsold produce.
    All urgency labels are transparently derived from user-provided freshness assumptions.
    """
    clean_crop = str(crop or "").strip()
    if not clean_crop:
        raise DataValidationError("Please select or enter a crop name.")

    try:
        qty = float(unsold_quantity_kg)
        freshness_days = int(freshness_period_days)
        min_price = float(min_acceptable_price)
    except (TypeError, ValueError) as exc:
        raise DataValidationError("Quantity, freshness period, and minimum price must be valid numbers.") from exc

    if qty <= 0:
        raise DataValidationError("Unsold quantity must be greater than 0 kg.")
    if freshness_days <= 0:
        raise DataValidationError("Estimated freshness period must be at least 1 day.")
    if min_price < 0:
        raise DataValidationError("Minimum acceptable selling price cannot be negative.")

    ref_date = reference_date or date.today()
    days_since_harvest = (ref_date - harvest_date).days
    harvest_in_future = days_since_harvest < 0
    effective_age = max(0, days_since_harvest)
    days_remaining = freshness_days - effective_age
    freshness_remaining_pct = round(max(0.0, min(100.0, (days_remaining / freshness_days) * 100.0)), 1)

    if harvest_in_future:
        urgency_level = "LOW"
        urgency_label = "Scheduled / Future Harvest Date"
        urgency_color = "#0284C7"
        urgency_reason = (
            f"Harvest date is {abs(days_since_harvest)} day(s) after the reference date "
            f"({ref_date.isoformat()}). Check freshness once harvested."
        )
    elif days_remaining <= 0:
        urgency_level = "CRITICAL"
        urgency_label = "Past Estimated Freshness Window"
        urgency_color = "#B91C1C"
        urgency_reason = (
            f"Produce age ({effective_age} day(s)) has reached or exceeded your assumed "
            f"{freshness_days}-day freshness window. Inspect quality immediately before selling or donating."
        )
    elif days_remaining <= 1 or freshness_remaining_pct <= 20.0:
        urgency_level = "CRITICAL"
        urgency_label = "Critical — Act Immediately"
        urgency_color = "#DC2626"
        urgency_reason = (
            f"Only {days_remaining} day(s) ({freshness_remaining_pct:.1f}%) remain in your assumed "
            f"{freshness_days}-day freshness window."
        )
    elif days_remaining <= 3 or freshness_remaining_pct <= 45.0:
        urgency_level = "HIGH"
        urgency_label = "High Urgency — Prioritize Sale or Rescue"
        urgency_color = "#D97706"
        urgency_reason = (
            f"{days_remaining} day(s) ({freshness_remaining_pct:.1f}%) remain in your assumed "
            f"{freshness_days}-day freshness window."
        )
    elif freshness_remaining_pct <= 70.0:
        urgency_level = "MODERATE"
        urgency_label = "Moderate Urgency — Plan Channels"
        urgency_color = "#CA8A04"
        urgency_reason = (
            f"{days_remaining} day(s) ({freshness_remaining_pct:.1f}%) remain in your assumed "
            f"{freshness_days}-day freshness window."
        )
    else:
        urgency_level = "LOW"
        urgency_label = "Low Urgency — Healthy Buffer"
        urgency_color = "#15803D"
        urgency_reason = (
            f"{days_remaining} day(s) ({freshness_remaining_pct:.1f}%) remain in your assumed "
            f"{freshness_days}-day freshness window."
        )

    estimated_value_min = round(qty * min_price, 2)

    # Reuse existing simulated market comparison engine if crop is in market_data.csv
    alt_markets: List[Dict[str, Any]] = []
    if market_df is not None and not market_df.empty:
        try:
            sim_res = calculate_market_profits(market_df, clean_crop, qty)
            for _, r in sim_res.head(3).iterrows():
                alt_markets.append(
                    {
                        "rank": int(r["rank"]),
                        "market": str(r["market"]),
                        "selling_price": float(r["selling_price"]),
                        "spoilage_percent": float(r["spoilage_percent"]),
                        "estimated_net_profit": float(r["estimated_net_profit"]),
                        "net_per_kg": float(r["net_per_kg"]),
                        "meets_min_price": float(r["selling_price"]) >= min_price,
                    }
                )
        except DataValidationError:
            alt_markets = []

    options = RESCUE_OPTIONS_BY_CROP.get(clean_crop, DEFAULT_RESCUE_OPTIONS)

    return {
        "data_label": (
            "Urgency is calculated from USER-PROVIDED freshness assumptions. "
            "Alternative market figures are simulated demo data (NOT live availability). "
            "Buyer, processing, and donation lists are general categories — NOT verified live opportunities."
        ),
        "crop": clean_crop,
        "unsold_quantity_kg": round(qty, 2),
        "harvest_date": harvest_date.isoformat(),
        "reference_date": ref_date.isoformat(),
        "days_since_harvest": int(days_since_harvest),
        "freshness_period_days": int(freshness_days),
        "days_remaining": int(days_remaining),
        "freshness_remaining_pct": freshness_remaining_pct,
        "min_acceptable_price": round(min_price, 2),
        "estimated_value_at_min_price": estimated_value_min,
        "urgency_level": urgency_level,
        "urgency_label": urgency_label,
        "urgency_color": urgency_color,
        "urgency_reason": urgency_reason,
        "simulated_alternative_markets": alt_markets,
        "general_buyer_types": options["buyer_types"],
        "processing_options": options["processing_options"],
        "donation_channels": options["donation_channels"],
    }


# -----------------------------------------------------------------------------
# Feature 3: AI Price Negotiation Coach
# -----------------------------------------------------------------------------
def evaluate_buyer_offer(
    crop: str,
    quantity_kg: float,
    transport_cost: float,
    handling_cost: float,
    storage_cost: float,
    spoilage_percent: float,
    buyer_offer_price: float,
    desired_profit: float,
) -> Dict[str, Any]:
    """
    Evaluate a buyer's per-kg offer against farmer expenses, spoilage,
    break-even selling price, and target selling price for desired profit.
    """
    clean_crop = str(crop or "").strip()
    if not clean_crop:
        raise DataValidationError("Please enter or select a crop name.")

    try:
        qty = float(quantity_kg)
        t_cost = float(transport_cost)
        h_cost = float(handling_cost)
        s_cost = float(storage_cost)
        spoil_pct = float(spoilage_percent)
        offer = float(buyer_offer_price)
        desired = float(desired_profit)
    except (TypeError, ValueError) as exc:
        raise DataValidationError("All numeric inputs must be valid numbers.") from exc

    if qty <= 0:
        raise DataValidationError("Available quantity must be greater than 0 kg.")
    if t_cost < 0 or h_cost < 0 or s_cost < 0:
        raise DataValidationError("Transportation, handling, and storage expenses cannot be negative.")
    if not (0.0 <= spoil_pct < 100.0):
        raise DataValidationError("Spoilage percentage must be between 0% and less than 100%.")
    if offer < 0:
        raise DataValidationError("Buyer's offered price cannot be negative.")
    if desired < 0:
        raise DataValidationError("Desired profit cannot be negative.")

    spoiled_qty = qty * spoil_pct / 100.0
    saleable_qty = qty - spoiled_qty
    total_expenses = t_cost + h_cost + s_cost

    break_even_price = total_expenses / saleable_qty
    target_price = (total_expenses + desired) / saleable_qty
    estimated_revenue = saleable_qty * offer
    estimated_net_profit = estimated_revenue - total_expenses
    gap_to_desired_profit = estimated_net_profit - desired
    offer_vs_breakeven = offer - break_even_price
    offer_vs_target = offer - target_price
    cost_per_input_kg = total_expenses / qty

    if offer + 1e-9 >= target_price:
        verdict = "Meets or Exceeds Target"
        verdict_code = "MEETS_TARGET"
    elif estimated_net_profit > 0:
        verdict = "Profitable (Below Desired Target)"
        verdict_code = "BELOW_TARGET"
    elif abs(estimated_net_profit) <= 0.01:
        verdict = "Break-Even (Zero Profit)"
        verdict_code = "BREAK_EVEN"
    else:
        verdict = "Loss-Making Offer"
        verdict_code = "LOSS"

    return {
        "data_label": "Calculations based solely on user-entered costs, spoilage, offer, and desired profit.",
        "crop": clean_crop,
        "quantity_kg": round(qty, 2),
        "spoiled_quantity_kg": round(spoiled_qty, 2),
        "saleable_quantity_kg": round(saleable_qty, 2),
        "spoilage_percent": round(spoil_pct, 2),
        "transport_cost": round(t_cost, 2),
        "handling_cost": round(h_cost, 2),
        "storage_cost": round(s_cost, 2),
        "handling_and_storage_cost": round(h_cost + s_cost, 2),
        "total_expenses": round(total_expenses, 2),
        "cost_per_input_kg": round(cost_per_input_kg, 2),
        "break_even_price": round(break_even_price, 2),
        "target_selling_price": round(target_price, 2),
        "buyer_offer_price": round(offer, 2),
        "desired_profit": round(desired, 2),
        "estimated_revenue": round(estimated_revenue, 2),
        "estimated_net_profit": round(estimated_net_profit, 2),
        "gap_to_desired_profit": round(gap_to_desired_profit, 2),
        "offer_vs_breakeven_per_kg": round(offer_vs_breakeven, 2),
        "offer_vs_target_per_kg": round(offer_vs_target, 2),
        "verdict": verdict,
        "verdict_code": verdict_code,
    }


# -----------------------------------------------------------------------------
# Feature 4: Shared Truck Optimizer
# -----------------------------------------------------------------------------
def optimize_shared_truck(
    farmers: List[Dict[str, Any]],
    vehicle_capacity_kg: float,
    shared_vehicle_cost: float,
) -> Dict[str, Any]:
    """
    Calculate proportional shared vehicle transport cost allocation and
    savings for multiple farmers pooling a single vehicle.

    Allocation formula:
      Farmer Share %          = (Farmer Qty / Total Qty) × 100
      Allocated Shared Cost   = (Farmer Qty / Total Qty) × Shared Vehicle Cost
      Individual Savings      = Individual Cost − Allocated Shared Cost
    """
    if not farmers:
        raise DataValidationError("Add at least one farmer to optimize shared transport costs.")

    try:
        capacity = float(vehicle_capacity_kg)
        shared_cost = float(shared_vehicle_cost)
    except (TypeError, ValueError) as exc:
        raise DataValidationError("Vehicle capacity and shared vehicle cost must be valid numbers.") from exc

    if capacity <= 0:
        raise DataValidationError("Shared vehicle capacity must be greater than 0 kg.")
    if shared_cost < 0:
        raise DataValidationError("Shared vehicle cost cannot be negative.")

    cleaned_rows: List[Dict[str, Any]] = []
    for idx, f in enumerate(farmers, start=1):
        fid = str(f.get("farmer_id", "")).strip() or f"Farmer {idx}"
        crop_name = str(f.get("crop", "")).strip() or "Unspecified"
        try:
            qty = float(f.get("quantity_kg", 0))
            ind_cost = float(f.get("individual_cost", 0))
        except (TypeError, ValueError) as exc:
            raise DataValidationError(f"Invalid numeric values for '{fid}'.") from exc

        if qty <= 0:
            raise DataValidationError(f"Produce quantity for '{fid}' must be greater than 0 kg.")
        if ind_cost < 0:
            raise DataValidationError(f"Individual transport cost for '{fid}' cannot be negative.")

        cleaned_rows.append(
            {
                "farmer_id": fid,
                "crop": crop_name,
                "quantity_kg": qty,
                "individual_cost": ind_cost,
            }
        )

    total_qty = sum(r["quantity_kg"] for r in cleaned_rows)
    total_individual_cost = sum(r["individual_cost"] for r in cleaned_rows)
    capacity_utilization_pct = (total_qty / capacity) * 100.0
    over_capacity = total_qty > capacity
    excess_qty_kg = max(0.0, total_qty - capacity)

    allocations: List[Dict[str, Any]] = []
    for r in cleaned_rows:
        share_ratio = r["quantity_kg"] / total_qty
        allocated = share_ratio * shared_cost
        savings = r["individual_cost"] - allocated
        savings_pct = (savings / r["individual_cost"] * 100.0) if r["individual_cost"] > 0 else 0.0
        allocations.append(
            {
                "farmer_id": r["farmer_id"],
                "crop": r["crop"],
                "quantity_kg": round(r["quantity_kg"], 2),
                "share_pct": round(share_ratio * 100.0, 2),
                "individual_cost": round(r["individual_cost"], 2),
                "allocated_shared_cost": round(allocated, 2),
                "savings": round(savings, 2),
                "savings_pct": round(savings_pct, 2),
                "individual_cost_per_kg": round(r["individual_cost"] / r["quantity_kg"], 2),
                "shared_cost_per_kg": round(allocated / r["quantity_kg"], 2),
            }
        )

    combined_savings = round(total_individual_cost - shared_cost, 2)
    combined_savings_pct = (
        round((combined_savings / total_individual_cost) * 100.0, 2)
        if total_individual_cost > 0
        else 0.0
    )

    return {
        "data_label": (
            "Demonstration/user-entered transport estimates (SIMULATED). "
            "Does NOT verify actual truck availability or real-time farmer matching."
        ),
        "farmer_count": len(allocations),
        "total_quantity_kg": round(total_qty, 2),
        "vehicle_capacity_kg": round(capacity, 2),
        "capacity_utilization_pct": round(capacity_utilization_pct, 1),
        "over_capacity": over_capacity,
        "excess_quantity_kg": round(excess_qty_kg, 2),
        "remaining_capacity_kg": round(max(0.0, capacity - total_qty), 2),
        "total_individual_cost": round(total_individual_cost, 2),
        "shared_vehicle_cost": round(shared_cost, 2),
        "combined_savings": combined_savings,
        "combined_savings_pct": combined_savings_pct,
        "allocations": allocations,
    }
