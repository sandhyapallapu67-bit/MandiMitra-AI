"""
MandiMitra AI - Location-Aware Market Discovery Service
-------------------------------------------------------
Handles:
  - Approximate district reference centroids (clearly labelled, NOT live GPS)
  - Haversine great-circle distance calculation in Python
  - Nearby market catalog mapped cleanly to `market_data.csv` simulated rates
  - Visible price reference date & data source metadata
  - Optional live market API status check (`DATA_GOV_API_KEY`)
  - Google Maps directions URL generation
  - Net-profit-based ranking reusing `profit.py` (never highest price alone!)
"""

from __future__ import annotations

import math
import os
from datetime import date
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote_plus

import pandas as pd

from profit import DataValidationError, calculate_market_profits

PRICE_REFERENCE_DATE = date.today().isoformat()
SIMULATED_SOURCE_LABEL = "Simulated Demonstration Catalog (market_data.csv) — NOT live AGMARKNET/e-NAM API"

# Approximate district/town reference coordinates for fallback matching (NOT live GPS)
DISTRICT_COORDS: Dict[str, Tuple[float, float]] = {
    "guntur": (16.3067, 80.4365),
    "tenali": (16.2428, 80.6400),
    "mangalagiri": (16.4307, 80.5681),
    "ponnur": (16.0688, 80.5516),
    "vijayawada": (16.5062, 80.6480),
    "visakhapatnam": (17.6868, 83.2185),
    "kurnool": (15.8281, 78.0373),
    "hyderabad": (17.3850, 78.4867),
    "warangal": (17.9689, 79.5941),
    "khammam": (17.2473, 80.1514),
    "nalgonda": (17.0575, 79.2684),
    "karimnagar": (18.4386, 79.1288),
    "bengaluru": (12.9716, 77.5946),
    "chennai": (13.0827, 80.2707),
    "pune": (18.5204, 73.8567),
    "nagpur": (21.1458, 79.0882),
    "delhi": (28.6139, 77.2090),
    "indore": (22.7196, 75.8577),
}

INDIAN_STATES: List[str] = [
    "Andhra Pradesh",
    "Telangana",
    "Karnataka",
    "Tamil Nadu",
    "Maharashtra",
    "Madhya Pradesh",
    "Uttar Pradesh",
    "Punjab",
    "Haryana",
    "Gujarat",
    "Rajasthan",
    "West Bengal",
    "Kerala",
    "Odisha",
    "Bihar",
    "Other",
]

# Simulated reference coordinates for every market in market_data.csv (demo catalog around AP/Telangana hub)
# Relative offsets are deterministic so distance ordering works meaningfully for any farmer location.
MARKET_OFFSETS: Dict[str, Tuple[float, float]] = {
    "Local Rythu Bazaar": (0.04, 0.03),
    "Village Grain Yard": (0.03, -0.02),
    "Local Farmers Market": (0.05, 0.02),
    "Town Vegetable Yard": (0.04, -0.03),
    "Local Procurement Center": (0.03, 0.04),
    "Local Spice Yard": (0.06, -0.02),
    "Local Ginning Yard": (0.05, 0.04),
    "District Wholesale Mandi": (0.14, 0.11),
    "Taluka APMC Mandi": (0.11, -0.09),
    "District Onion Yard": (0.12, 0.09),
    "District Produce Mandi": (0.13, -0.08),
    "District Grain Mandi": (0.10, 0.11),
    "Regional Dry-Chilli Mandi": (0.16, 0.12),
    "Taluka Cotton Market": (0.12, -0.10),
    "Regional Cold-Chain Hub": (0.18, -0.06),
    "Cooperative Grading Center": (0.17, 0.08),
    "Cold Storage Auction Hub": (0.20, 0.11),
    "Regional Flour Mill Yard": (0.19, -0.12),
    "Quality Grading Spice Hub": (0.21, -0.07),
    "Regional Textile Hub": (0.25, 0.15),
    "Metro Terminal Market": (0.36, 0.28),
    "City Rice Exchange": (0.32, 0.24),
    "Export Collection Point": (0.44, 0.30),
    "State Mega Mandi": (0.39, -0.26),
    "Metro Wholesale Hub": (0.35, 0.26),
    "Metro Commodity Exchange": (0.41, 0.25),
    "Interstate Spice Terminal": (0.46, 0.27),
    "Metro Spinning Mill Depot": (0.42, -0.29),
}


def is_live_market_api_configured() -> bool:
    """Check if an external live market API key (e.g., data.gov.in AGMARKNET) is set."""
    return bool(os.getenv("DATA_GOV_API_KEY", "").strip() or os.getenv("MARKET_API_URL", "").strip())


def resolve_reference_coordinates(
    village: str = "",
    district: str = "",
    state: str = "",
    explicit_lat: Optional[float] = None,
    explicit_lon: Optional[float] = None,
) -> Tuple[float, float, str]:
    """
    Resolve farmer coordinates:
      1. Use explicit GPS/user-provided lat/lon if valid.
      2. Else lookup approximate centroid by village/district name.
      3. Else fall back to Guntur reference centroid (clearly flagged as demo reference).
    """
    if explicit_lat is not None and explicit_lon is not None:
        try:
            lat, lon = float(explicit_lat), float(explicit_lon)
            if -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
                return lat, lon, "gps_or_user"
        except (TypeError, ValueError):
            pass

    for candidate in (village, district):
        key = str(candidate or "").strip().lower()
        if key in DISTRICT_COORDS:
            lat, lon = DISTRICT_COORDS[key]
            return lat, lon, "district_reference"
        for known, coords in DISTRICT_COORDS.items():
            if known in key and key:
                return coords[0], coords[1], "district_reference"

    # Safe fallback demonstration hub
    return 16.3067, 80.4365, "default_demo_reference"


def calculate_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle Haversine distance in kilometers."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return round(2.0 * r * math.asin(math.sqrt(min(1.0, a))), 1)


def build_directions_url(
    origin_lat: Optional[float],
    origin_lon: Optional[float],
    dest_lat: float,
    dest_lon: float,
    market_name: str,
) -> str:
    """Build a safe Google Maps directions link (no API key needed)."""
    dest = quote_plus(f"{dest_lat:.5f},{dest_lon:.5f}")
    if origin_lat is not None and origin_lon is not None:
        origin = quote_plus(f"{origin_lat:.5f},{origin_lon:.5f}")
        return f"https://www.google.com/maps/dir/?api=1&origin={origin}&destination={dest}&travelmode=driving"
    return f"https://www.google.com/maps/search/?api=1&query={quote_plus(market_name)}"


def discover_nearby_markets(
    market_df: pd.DataFrame,
    crop: str,
    quantity_kg: float,
    farmer_lat: float,
    farmer_lon: float,
    coord_source: str = "district_reference",
    transport_mode: str = "Market Baseline (Simulated)",
    custom_transport_value: Optional[float] = None,
    sort_by: str = "net_profit",
) -> pd.DataFrame:
    """
    Combine Python profit calculations (`profit.py`) with geographic distance,
    available crop categories, price source/date labels, and directions links.
    """
    profit_df = calculate_market_profits(
        df=market_df,
        crop=crop,
        quantity_kg=quantity_kg,
        transport_mode=transport_mode,
        custom_transport_value=custom_transport_value,
    )

    if profit_df.empty:
        raise DataValidationError(f"No markets found for crop '{crop}'.")

    # Map every market to all crop categories available in dataset
    crop_cats_by_market = (
        market_df.groupby("market")["crop"].apply(lambda s: ", ".join(sorted(set(s)))).to_dict()
    )

    # Anchor market reference coordinates around farmer's region centroid so distances are meaningful locally
    anchor_lat, anchor_lon = farmer_lat, farmer_lon
    if coord_source == "gps_or_user":
        # Snap simulated catalog around the nearest major hub offset to avoid 0km drift
        anchor_lat, anchor_lon = round(farmer_lat, 2), round(farmer_lon, 2)

    records: List[Dict[str, Any]] = []
    for idx, row in profit_df.iterrows():
        mname = str(row["market"])
        dlat, dlon = MARKET_OFFSETS.get(mname, (0.08 + idx * 0.05, 0.06 + idx * 0.04))
        mlat = round(anchor_lat + dlat, 5)
        mlon = round(anchor_lon + dlon, 5)
        dist_km = calculate_distance_km(farmer_lat, farmer_lon, mlat, mlon)

        # Relevance score blends net profit rank with proximity (transparent heuristic)
        records.append(
            {
                **row.to_dict(),
                "distance_km": dist_km,
                "latitude": mlat,
                "longitude": mlon,
                "available_crops": crop_cats_by_market.get(mname, str(row["crop"])),
                "price_source": SIMULATED_SOURCE_LABEL,
                "price_date": PRICE_REFERENCE_DATE,
                "is_verified_live": False,
                "directions_url": build_directions_url(farmer_lat, farmer_lon, mlat, mlon, mname),
            }
        )

    out_df = pd.DataFrame(records)
    if sort_by == "distance":
        out_df = out_df.sort_values(by=["distance_km", "estimated_net_profit"], ascending=[True, False]).reset_index(drop=True)
    else:
        out_df = out_df.sort_values(by=["estimated_net_profit", "distance_km"], ascending=[False, True]).reset_index(drop=True)

    return out_df
