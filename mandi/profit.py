"""
MandiMitra AI - Profit Calculation Engine
-----------------------------------------
Pure Python + Pandas engine that loads simulated market data, validates user
inputs, scales per-quintal (100 kg) demonstration costs linearly with quantity,
computes exact profit/loss figures for each market, and ranks markets by
estimated net profit.

Dataset Unit Assumption:
- selling_price: INR per kg
- transport_cost, handling_cost, storage_cost: INR per 100 kg (1 quintal)
- spoilage_percent: percentage (0 to 100) of total quantity lost before sale
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

REQUIRED_COLUMNS = [
    "crop",
    "market",
    "selling_price",
    "transport_cost",
    "handling_cost",
    "storage_cost",
    "spoilage_percent",
]

NUMERIC_COLUMNS = [
    "selling_price",
    "transport_cost",
    "handling_cost",
    "storage_cost",
    "spoilage_percent",
]

COST_BASE_KG = 100.0

TRANSPORT_MODES: Dict[str, Dict[str, Any]] = {
    "Market Baseline (Simulated)": {
        "mode": "multiplier",
        "value": 1.0,
        "description": "Uses each market's baseline simulated transport rate per 100 kg.",
    },
    "Shared Tempo / Group Load (-20% est.)": {
        "mode": "multiplier",
        "value": 0.80,
        "description": "Applies an illustrative 20% discount to baseline transport cost for shared loading.",
    },
    "Own Vehicle (-15% est.)": {
        "mode": "multiplier",
        "value": 0.85,
        "description": "Applies an illustrative 15% reduction versus baseline hired transport cost.",
    },
    "Express / Hired Mini-Truck (+20% est.)": {
        "mode": "multiplier",
        "value": 1.20,
        "description": "Applies an illustrative 20% premium over baseline transport cost for dedicated/express haulage.",
    },
    "Custom Cost per kg (INR/kg)": {
        "mode": "per_kg",
        "value": None,
        "description": "Replaces transport cost for all markets with your entered INR/kg rate.",
    },
    "Custom Total Transport Cost (INR)": {
        "mode": "flat_total",
        "value": None,
        "description": "Replaces transport cost for all markets with your entered total INR amount.",
    },
}


class DataValidationError(Exception):
    """Raised when market CSV data or farmer inputs fail validation."""


def format_inr(amount: float, decimals: int = 2, show_sign: bool = False) -> str:
    """Format a number in Indian Rupee notation (e.g., ₹1,24,500.00)."""
    try:
        value = float(amount)
    except (TypeError, ValueError):
        return "₹0.00"

    sign = ""
    if value < 0:
        sign = "-"
        value = abs(value)
    elif show_sign and value > 0:
        sign = "+"

    fixed = f"{value:.{decimals}f}"
    if "." in fixed:
        int_part, dec_part = fixed.split(".")
        dec_str = f".{dec_part}"
    else:
        int_part = fixed
        dec_str = ""

    if len(int_part) > 3:
        last_three = int_part[-3:]
        remaining = int_part[:-3]
        groups: List[str] = []
        while len(remaining) > 2:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        if remaining:
            groups.insert(0, remaining)
        formatted_int = ",".join(groups) + "," + last_three
    else:
        formatted_int = int_part

    return f"{sign}₹{formatted_int}{dec_str}"


def format_kg(quantity: float, decimals: int = 1) -> str:
    """Format weight cleanly in kilograms."""
    try:
        value = float(quantity)
    except (TypeError, ValueError):
        return "0.0 kg"
    return f"{value:,.{decimals}f} kg"


def load_market_data(csv_path: str | Path = "market_data.csv") -> Tuple[pd.DataFrame, List[str]]:
    """
    Load and validate the simulated market CSV dataset.

    Returns:
        (cleaned_dataframe, warning_messages)
    Raises:
        DataValidationError for missing file, empty file, missing columns, or no valid rows.
    """
    path = Path(csv_path)
    if not path.exists():
        raise DataValidationError(
            f"Market dataset file '{path.name}' was not found at '{path}'. "
            "Please restore 'market_data.csv' in the project folder."
        )

    try:
        df = pd.read_csv(path)
    except pd.errors.EmptyDataError as exc:
        raise DataValidationError(
            f"Market dataset file '{path.name}' is empty. Please add simulated market rows."
        ) from exc
    except Exception as exc:
        raise DataValidationError(
            f"Could not read market dataset '{path.name}': {exc}"
        ) from exc

    if df.empty:
        raise DataValidationError(
            f"Market dataset file '{path.name}' has no market rows."
        )

    df.columns = [str(c).strip().lower() for c in df.columns]
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise DataValidationError(
            f"Dataset is missing required columns: {', '.join(missing_cols)}."
        )

    warnings: List[str] = []
    df = df.copy()
    df["crop"] = df["crop"].astype(str).str.strip()
    df["market"] = df["market"].astype(str).str.strip()

    # Drop completely empty text identifiers
    bad_text_mask = (df["crop"] == "") | (df["market"] == "") | df["crop"].isna() | df["market"].isna()
    if bad_text_mask.any():
        warnings.append(f"Skipped {int(bad_text_mask.sum())} row(s) with missing crop or market names.")
        df = df[~bad_text_mask].copy()

    # Convert numeric columns safely
    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    bad_num_mask = df[NUMERIC_COLUMNS].isna().any(axis=1)
    if bad_num_mask.any():
        warnings.append(f"Skipped {int(bad_num_mask.sum())} row(s) with non-numeric or missing values.")
        df = df[~bad_num_mask].copy()

    # Guard against impossible values
    invalid_range_mask = (
        (df["selling_price"] < 0)
        | (df["transport_cost"] < 0)
        | (df["handling_cost"] < 0)
        | (df["storage_cost"] < 0)
        | (df["spoilage_percent"] < 0)
        | (df["spoilage_percent"] > 100)
    )
    if invalid_range_mask.any():
        warnings.append(
            f"Skipped {int(invalid_range_mask.sum())} row(s) with negative values or spoilage outside 0-100%."
        )
        df = df[~invalid_range_mask].copy()

    if df.empty:
        raise DataValidationError(
            "No valid market rows remain after validating 'market_data.csv'."
        )

    return df.reset_index(drop=True), warnings


def get_available_crops(df: pd.DataFrame) -> List[str]:
    """Return sorted unique crop names from the dataset."""
    if df is None or df.empty or "crop" not in df.columns:
        return []
    return sorted(df["crop"].dropna().astype(str).str.strip().unique().tolist())


def _resolve_transport_cost(
    base_transport_per_100kg: float,
    quantity_kg: float,
    transport_mode: str,
    custom_transport_value: Optional[float],
) -> float:
    """Calculate total transport expense (INR) for the given quantity and preference."""
    config = TRANSPORT_MODES.get(transport_mode, TRANSPORT_MODES["Market Baseline (Simulated)"])
    mode = config["mode"]

    if mode == "multiplier":
        factor = float(config["value"])
        return base_transport_per_100kg * (quantity_kg / COST_BASE_KG) * factor

    if mode == "per_kg":
        rate = 0.0 if custom_transport_value is None else float(custom_transport_value)
        if rate < 0:
            raise DataValidationError("Custom transport cost per kg cannot be negative.")
        return rate * quantity_kg

    if mode == "flat_total":
        flat = 0.0 if custom_transport_value is None else float(custom_transport_value)
        if flat < 0:
            raise DataValidationError("Custom total transport cost cannot be negative.")
        return flat

    return base_transport_per_100kg * (quantity_kg / COST_BASE_KG)


def calculate_market_profits(
    df: pd.DataFrame,
    crop: str,
    quantity_kg: float,
    transport_mode: str = "Market Baseline (Simulated)",
    custom_transport_value: Optional[float] = None,
    spoilage_adjustment_pct: float = 0.0,
) -> pd.DataFrame:
    """
    Calculate and rank market-wise profits for the selected crop and quantity.

    Core exact formulas implemented:
      1. Gross Revenue       = Quantity × Selling Price
      2. Spoiled Quantity    = Quantity × Spoilage Percentage / 100
      3. Saleable Quantity   = Quantity − Spoiled Quantity
      4. Actual Revenue      = Saleable Quantity × Selling Price
      5. Total Expenses      = Transportation + Handling + Storage
      6. Estimated Net Profit = Actual Revenue − Total Expenses

    Returns a DataFrame sorted descending by `estimated_net_profit` with `rank` starting at 1.
    """
    if df is None or df.empty:
        raise DataValidationError("Market dataset is empty. No calculations can be performed.")

    if not crop or not str(crop).strip():
        raise DataValidationError("Please select a valid crop.")

    try:
        qty = float(quantity_kg)
    except (TypeError, ValueError) as exc:
        raise DataValidationError("Quantity must be a valid positive number.") from exc

    if qty <= 0:
        raise DataValidationError("Quantity must be greater than 0 kg.")

    if qty > 10_000_000:
        raise DataValidationError("Quantity looks unusually high. Please enter 10,000,000 kg or less.")

    if custom_transport_value is not None:
        try:
            custom_val = float(custom_transport_value)
        except (TypeError, ValueError) as exc:
            raise DataValidationError("Custom transport cost must be a valid number.") from exc
        if custom_val < 0:
            raise DataValidationError("Custom transport cost cannot be negative.")
    else:
        custom_val = None

    crop_df = df[df["crop"].str.lower() == str(crop).strip().lower()].copy()
    if crop_df.empty:
        raise DataValidationError(f"No market records found for crop '{crop}'.")

    scale_factor = qty / COST_BASE_KG
    rows: List[Dict[str, Any]] = []

    for _, row in crop_df.iterrows():
        selling_price = float(row["selling_price"])
        base_transport = float(row["transport_cost"])
        base_handling = float(row["handling_cost"])
        base_storage = float(row["storage_cost"])
        base_spoilage_pct = float(row["spoilage_percent"])

        effective_spoilage_pct = max(0.0, min(100.0, base_spoilage_pct + float(spoilage_adjustment_pct)))

        # Scaled expenses (base CSV values are per 100 kg / quintal)
        transport_expense = _resolve_transport_cost(base_transport, qty, transport_mode, custom_val)
        handling_expense = base_handling * scale_factor
        storage_expense = base_storage * scale_factor

        # Core 6 formulas
        gross_revenue = qty * selling_price
        spoiled_quantity = qty * effective_spoilage_pct / 100.0
        saleable_quantity = qty - spoiled_quantity
        actual_revenue = saleable_quantity * selling_price
        total_expenses = transport_expense + handling_expense + storage_expense
        estimated_net_profit = actual_revenue - total_expenses

        # Helpful derived metrics
        spoilage_loss_inr = gross_revenue - actual_revenue
        net_per_kg = estimated_net_profit / qty
        profit_margin_pct = (estimated_net_profit / gross_revenue * 100.0) if gross_revenue > 0 else 0.0
        expense_ratio_pct = (total_expenses / gross_revenue * 100.0) if gross_revenue > 0 else 0.0

        rows.append(
            {
                "crop": str(row["crop"]),
                "market": str(row["market"]),
                "quantity_kg": round(qty, 2),
                "selling_price": round(selling_price, 2),
                "base_transport_per_100kg": round(base_transport, 2),
                "base_handling_per_100kg": round(base_handling, 2),
                "base_storage_per_100kg": round(base_storage, 2),
                "spoilage_percent": round(effective_spoilage_pct, 2),
                "gross_revenue": round(gross_revenue, 2),
                "spoiled_quantity_kg": round(spoiled_quantity, 2),
                "saleable_quantity_kg": round(saleable_quantity, 2),
                "actual_revenue": round(actual_revenue, 2),
                "spoilage_loss_inr": round(spoilage_loss_inr, 2),
                "transport_expense": round(transport_expense, 2),
                "handling_expense": round(handling_expense, 2),
                "storage_expense": round(storage_expense, 2),
                "total_expenses": round(total_expenses, 2),
                "estimated_net_profit": round(estimated_net_profit, 2),
                "net_per_kg": round(net_per_kg, 2),
                "profit_margin_pct": round(profit_margin_pct, 2),
                "expense_ratio_pct": round(expense_ratio_pct, 2),
            }
        )

    result_df = pd.DataFrame(rows)
    result_df = result_df.sort_values(
        by=["estimated_net_profit", "actual_revenue", "spoilage_percent"],
        ascending=[False, False, True],
    ).reset_index(drop=True)
    result_df.insert(0, "rank", range(1, len(result_df) + 1))
    return result_df


def build_analysis_context(
    results_df: pd.DataFrame,
    crop: str,
    quantity_kg: float,
    farmer_name: str = "",
    location: str = "",
    selling_requirements: str = "",
    transport_mode: str = "Market Baseline (Simulated)",
) -> Dict[str, Any]:
    """
    Build a structured, JSON-serializable summary of Python-calculated results
    to share with the dashboard, sustainability view, and Gemini AI helper.
    """
    if results_df is None or results_df.empty:
        raise DataValidationError("Cannot build summary context from empty market results.")

    best = results_df.iloc[0].to_dict()
    second_best = results_df.iloc[1].to_dict() if len(results_df) > 1 else None
    worst = results_df.iloc[-1].to_dict()

    highest_price_row = results_df.sort_values(
        by=["selling_price", "estimated_net_profit"], ascending=[False, False]
    ).iloc[0].to_dict()

    lowest_spoilage_row = results_df.sort_values(
        by=["spoilage_percent", "estimated_net_profit"], ascending=[True, False]
    ).iloc[0].to_dict()

    highest_spoilage_row = results_df.sort_values(
        by=["spoilage_percent", "spoiled_quantity_kg"], ascending=[False, False]
    ).iloc[0].to_dict()

    profit_gap_top_two = (
        round(float(best["estimated_net_profit"]) - float(second_best["estimated_net_profit"]), 2)
        if second_best
        else 0.0
    )
    profit_gap_vs_worst = round(float(best["estimated_net_profit"]) - float(worst["estimated_net_profit"]), 2)
    price_trap = str(highest_price_row["market"]) != str(best["market"])
    price_trap_diff = round(
        float(best["estimated_net_profit"]) - float(highest_price_row["estimated_net_profit"]), 2
    )

    markets_list = results_df.to_dict(orient="records")

    return {
        "data_label": "Simulated demonstration data (NOT live mandi prices)",
        "cost_scaling_note": "Baseline CSV transport, handling, and storage costs are per 100 kg (1 quintal) and scaled linearly with quantity.",
        "farmer_name": farmer_name.strip() if farmer_name else "Not provided",
        "location": location.strip() if location else "Not provided",
        "selling_requirements": selling_requirements.strip() if selling_requirements else "Not specified",
        "crop": crop,
        "quantity_kg": round(float(quantity_kg), 2),
        "transport_mode": transport_mode,
        "market_count": len(markets_list),
        "best_market": best,
        "second_best_market": second_best,
        "worst_market": worst,
        "highest_price_market": highest_price_row,
        "lowest_spoilage_market": lowest_spoilage_row,
        "highest_spoilage_market": highest_spoilage_row,
        "profit_gap_top_two": profit_gap_top_two,
        "profit_gap_vs_worst": profit_gap_vs_worst,
        "highest_price_differs_from_best": price_trap,
        "advantage_over_highest_price_market": price_trap_diff,
        "all_markets": markets_list,
    }
