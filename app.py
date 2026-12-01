import hashlib
import math
import re
import pandas as pd
import pydeck as pdk
import streamlit as st

from backend import (
    clear_saved_analyses_db,
    fetch_app_settings,
    fetch_market_overrides,
    fetch_model_runs,
    fetch_moderator_logs,
    fetch_saved_analyses,
    init_db,
    log_moderator_change_if_new,
    record_model_run,
    save_analysis_record,
    save_app_settings,
    upsert_market_override,
)
from model_engine import predict_with_ml_model, train_and_save_model

st.set_page_config(
    page_title="West Realty | Nigeria Property Valuation & Forecast Advisor",
    layout="wide",
)

init_db()
app_settings = fetch_app_settings()

st.markdown(
    """
    <style>
        .stApp {
            background-color: #f4f6f9;
            color: #10243e;
        }
        [data-testid="stSidebar"] {
            background-color: #0d2238;
            border-right: 1px solid #091828;
        }
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] .stMarkdown,
        [data-testid="stSidebar"] .stRadio div[role="radiogroup"] label {
            color: #e6eef8 !important;
        }
        [data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] > div,
        [data-testid="stSidebar"] input {
            background-color: #ffffff !important;
            color: #10243e !important;
        }
        .brand-box {
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid rgba(255, 255, 255, 0.14);
            border-radius: 10px;
            padding: 12px 14px;
            margin-bottom: 14px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .brand-badge {
            background-color: #f59e0b;
            color: #0d2238;
            font-weight: 800;
            font-size: 1.05rem;
            width: 34px;
            height: 34px;
            border-radius: 7px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }
        .brand-title {
            font-size: 0.95rem;
            font-weight: 800;
            color: #ffffff;
            line-height: 1.15;
        }
        .brand-sub {
            font-size: 0.66rem;
            letter-spacing: 0.08em;
            color: #9bb3cf;
            font-weight: 700;
            margin-top: 3px;
        }
        .top-header-bar {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 14px 20px;
            margin-bottom: 14px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .top-title {
            font-size: 1.35rem;
            font-weight: 700;
            color: #0f172a;
            margin: 0;
        }
        .top-sub {
            font-size: 0.85rem;
            color: #64748b;
            margin: 2px 0 0 0;
        }
        .status-pill {
            background-color: #ecfdf5;
            color: #047857;
            border: 1px solid #a7f3d0;
            border-radius: 999px;
            padding: 5px 12px;
            font-size: 0.78rem;
            font-weight: 700;
        }
        .welcome-box {
            margin-bottom: 14px;
        }
        .welcome-box h2 {
            margin: 0;
            font-size: 1.85rem;
            font-weight: 800;
            color: #0f172a;
        }
        .welcome-box p {
            margin: 2px 0 0 0;
            font-size: 0.95rem;
            color: #64748b;
        }
        .card-panel {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 16px 18px;
            margin-bottom: 14px;
        }
        .card-panel h4 {
            margin: 0 0 8px 0;
            color: #0f172a;
            font-size: 1.05rem;
            font-weight: 700;
        }
        .kpi-card {
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            border-top: 3px solid #16a34a;
            border-radius: 10px;
            padding: 14px 16px;
            margin-bottom: 12px;
        }
        .kpi-label {
            font-size: 0.74rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #64748b;
            margin-bottom: 4px;
        }
        .kpi-value {
            font-size: 1.32rem;
            font-weight: 800;
            color: #0f172a;
        }
        .kpi-sub {
            font-size: 0.8rem;
            font-weight: 600;
            color: #15803d;
            margin-top: 4px;
        }
        .kpi-sub-muted {
            font-size: 0.8rem;
            color: #64748b;
            margin-top: 4px;
        }
        .signal-rise {
            background-color: #e6f6ec;
            border: 1px solid #86efac;
            color: #14532d;
            border-radius: 10px;
            padding: 12px 16px;
            font-weight: 600;
            margin-bottom: 12px;
        }
        .signal-drop {
            background-color: #fef2f2;
            border: 1px solid #fca5a5;
            color: #7f1d1d;
            border-radius: 10px;
            padding: 12px 16px;
            font-weight: 600;
            margin-bottom: 12px;
        }
        .signal-steady {
            background-color: #f0fdf4;
            border: 1px solid #bbf7d0;
            color: #166534;
            border-radius: 10px;
            padding: 12px 16px;
            font-weight: 600;
            margin-bottom: 12px;
        }
        .timing-buy {
            background-color: #e9f8ef;
            border: 1px solid #4ade80;
            border-left: 5px solid #15803d;
            border-radius: 10px;
            padding: 13px 16px;
            margin-bottom: 14px;
            color: #0f3d24;
        }
        .timing-wait {
            background-color: #fffbeb;
            border: 1px solid #fcd34d;
            border-left: 5px solid #d97706;
            border-radius: 10px;
            padding: 13px 16px;
            margin-bottom: 14px;
            color: #5c3706;
        }
        .timing-caution {
            background-color: #fef2f2;
            border: 1px solid #fca5a5;
            border-left: 5px solid #dc2626;
            border-radius: 10px;
            padding: 13px 16px;
            margin-bottom: 14px;
            color: #6b1616;
        }
        .rank-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 8px 4px;
            border-bottom: 1px solid #f1f5f9;
            font-size: 0.88rem;
        }
        .rank-row:last-child {
            border-bottom: none;
        }
        div.stButton > button {
            background-color: #16a34a;
            color: #ffffff;
            border: none;
            border-radius: 8px;
            font-weight: 600;
        }
        div.stButton > button:hover {
            background-color: #15803d;
            color: #ffffff;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# (State/FCT, Region, Mid-City Reference Price, Base CAGR, Base Gross Yield, Coverage, Lat, Lon, Market Note)
NIGERIA_LOCATIONS = [
    ("FCT Abuja", "North Central", 180_000_000, 0.042, 0.055, "High", 9.0765, 7.3986, "prime urban demand and infrastructure expansion"),
    ("Lagos", "South West", 220_000_000, 0.045, 0.062, "High", 6.5244, 3.3792, "prime land scarcity and strong urban demand"),
    ("Rivers", "South South", 85_000_000, 0.025, 0.058, "Medium", 4.8156, 7.0498, "commercial activity with moderate growth"),
    ("Oyo", "South West", 55_000_000, 0.028, 0.056, "Medium", 8.2151, 3.5643, "steady urban expansion and residential demand"),
    ("Ogun", "South West", 48_000_000, 0.032, 0.054, "Medium", 6.9789, 3.4389, "urban spillover and road development"),
    ("Enugu", "South East", 65_000_000, 0.026, 0.055, "Medium", 6.5244, 7.5086, "steady city demand and commercial growth"),
    ("Anambra", "South East", 68_000_000, 0.027, 0.055, "Medium", 6.2183, 6.9532, "active commercial trade and urban demand"),
    ("Kano", "North West", 60_000_000, 0.022, 0.057, "Medium", 12.0022, 8.5920, "regional commercial hub with gradual growth"),
    ("Kaduna", "North West", 48_000_000, 0.010, 0.056, "Medium", 10.5105, 7.4165, "mixed market momentum and security sensitivity"),
    ("Edo", "South South", 55_000_000, 0.024, 0.056, "Medium", 6.6077, 5.9723, "steady urban development and residential demand"),
    ("Delta", "South South", 58_000_000, 0.020, 0.057, "Medium", 5.5273, 6.1784, "moderate commercial and residential activity"),
    ("Akwa Ibom", "South South", 52_000_000, 0.023, 0.056, "Medium", 4.9409, 7.8412, "infrastructure growth and steady demand"),
    ("Cross River", "South South", 42_000_000, 0.016, 0.055, "Baseline", 5.8672, 8.5205, "gradual growth and tourism/commercial baseline"),
    ("Abia", "South East", 46_000_000, 0.018, 0.056, "Baseline", 5.4541, 7.5153, "commercial activity with gradual appreciation"),
    ("Imo", "South East", 50_000_000, 0.020, 0.056, "Baseline", 5.5720, 7.0588, "steady urban demand in city centers"),
    ("Ebonyi", "South East", 32_000_000, 0.014, 0.055, "Baseline", 6.1997, 8.0349, "gradual expansion in developing corridors"),
    ("Ondo", "South West", 38_000_000, 0.016, 0.055, "Baseline", 7.0210, 5.0567, "moderate local demand and gradual growth"),
    ("Osun", "South West", 35_000_000, 0.015, 0.054, "Baseline", 7.5484, 4.4978, "steady town demand with moderate growth"),
    ("Ekiti", "South West", 30_000_000, 0.013, 0.054, "Baseline", 7.7369, 5.2738, "gradual appreciation in core town areas"),
    ("Kwara", "North Central", 40_000_000, 0.018, 0.055, "Baseline", 8.8368, 4.6688, "steady residential demand and moderate growth"),
    ("Plateau", "North Central", 42_000_000, 0.010, 0.055, "Baseline", 9.0583, 9.6826, "mixed conditions and cautious growth"),
    ("Niger", "North Central", 38_000_000, 0.018, 0.055, "Baseline", 9.9326, 5.6511, "regional spillover and gradual growth"),
    ("Kogi", "North Central", 28_000_000, -0.004, 0.055, "Baseline", 7.7950, 6.6869, "slow market demand and price drop pressure"),
    ("Benue", "North Central", 30_000_000, -0.005, 0.055, "Baseline", 7.3506, 8.7773, "weak market momentum and price drop pressure"),
    ("Nasarawa", "North Central", 45_000_000, 0.028, 0.055, "Medium", 8.4388, 8.2383, "urban spillover and road development"),
    ("Bauchi", "North East", 28_000_000, 0.008, 0.056, "Baseline", 10.6371, 10.0807, "slow to moderate growth in core town"),
    ("Borno", "North East", 25_000_000, -0.010, 0.056, "Baseline", 11.8311, 13.1510, "insecurity and sluggish market demand"),
    ("Gombe", "North East", 27_000_000, 0.009, 0.055, "Baseline", 10.2791, 11.1731, "gradual town growth with low turnover"),
    ("Taraba", "North East", 24_000_000, -0.005, 0.055, "Baseline", 8.0141, 10.7376, "slow market demand and price drop pressure"),
    ("Adamawa", "North East", 26_000_000, -0.004, 0.055, "Baseline", 9.3265, 12.3984, "sluggish demand and downward pressure"),
    ("Yobe", "North East", 22_000_000, -0.012, 0.056, "Baseline", 12.1233, 11.5066, "weak demand and price drop pressure"),
    ("Sokoto", "North West", 30_000_000, 0.006, 0.056, "Baseline", 13.0611, 5.3152, "slow growth and limited high-value demand"),
    ("Zamfara", "North West", 22_000_000, -0.015, 0.056, "Baseline", 12.0079, 6.4191, "insecurity and price drop pressure"),
    ("Kebbi", "North West", 24_000_000, 0.004, 0.056, "Baseline", 11.4168, 4.1075, "gradual baseline growth with slow turnover"),
    ("Jigawa", "North West", 23_000_000, 0.005, 0.056, "Baseline", 12.5631, 9.3800, "slow baseline appreciation"),
    ("Katsina", "North West", 30_000_000, 0.007, 0.056, "Baseline", 12.5631, 7.6207, "slow to moderate market activity"),
    ("Bayelsa", "South South", 36_000_000, 0.010, 0.056, "Baseline", 4.7630, 6.0289, "moderate baseline growth with terrain constraints"),
]

COMMUNITY_TIERS = {
    "Prime City Core": {"price_mult": 2.40, "cagr_bonus": 0.008, "desc": "Highest prices, strong prime demand"},
    "Urban Core": {"price_mult": 1.35, "cagr_bonus": 0.003, "desc": "High activity, steady urban growth"},
    "Secondary / Suburban": {"price_mult": 1.00, "cagr_bonus": 0.000, "desc": "Moderate prices, progressive growth"},
    "Emerging": {"price_mult": 0.42, "cagr_bonus": 0.004, "desc": "Lower entry prices, expansion potential"},
}

KNOWN_AREAS = {
    "asokoro": ("FCT Abuja", 820_000_000, 0.048, 9.0479, 7.5155, "Prime City Core"),
    "maitama": ("FCT Abuja", 950_000_000, 0.048, 9.0882, 7.4934, "Prime City Core"),
    "wuse 2": ("FCT Abuja", 650_000_000, 0.045, 9.0787, 7.4793, "Prime City Core"),
    "wuse": ("FCT Abuja", 520_000_000, 0.044, 9.0765, 7.4700, "Urban Core"),
    "guzape": ("FCT Abuja", 580_000_000, 0.047, 9.0160, 7.5140, "Prime City Core"),
    "gwarinpa": ("FCT Abuja", 210_000_000, 0.042, 9.1099, 7.4042, "Urban Core"),
    "lugbe": ("FCT Abuja", 75_000_000, 0.043, 8.9868, 7.3626, "Emerging"),
    "kubwa": ("FCT Abuja", 85_000_000, 0.041, 9.1538, 7.3220, "Secondary / Suburban"),
    "banana island": ("Lagos", 2_500_000_000, 0.052, 6.4650, 3.4510, "Prime City Core"),
    "ikoyi": ("Lagos", 1_200_000_000, 0.050, 6.4549, 3.4346, "Prime City Core"),
    "victoria island": ("Lagos", 950_000_000, 0.048, 6.4281, 3.4219, "Prime City Core"),
    "lekki": ("Lagos", 340_000_000, 0.046, 6.4698, 3.5852, "Urban Core"),
    "ikeja": ("Lagos", 360_000_000, 0.044, 6.6018, 3.3515, "Urban Core"),
    "epe": ("Lagos", 45_000_000, 0.046, 6.5841, 3.9834, "Emerging"),
    "old gra": ("Rivers", 230_000_000, 0.030, 4.7890, 7.0120, "Prime City Core"),
    "gra phase 2": ("Rivers", 210_000_000, 0.030, 4.8242, 7.0036, "Prime City Core"),
    "bodija": ("Oyo", 140_000_000, 0.032, 7.4200, 3.9100, "Urban Core"),
    "independence layout": ("Enugu", 150_000_000, 0.030, 6.4402, 7.5250, "Urban Core"),
}

PROPERTY_MULTIPLIERS = {
    "Detached House": 1.25,
    "Standard Residential Plot (500-600 sqm)": 1.00,
    "4-Bedroom Semi-Detached Duplex": 1.15,
    "5-Bedroom Fully Detached Duplex": 1.55,
    "3-Bedroom Detached Bungalow": 0.85,
}

MARKET_REGIMES = {
    "Expansion Cycle (Rising Demand & Cost Pressure)": {"drift_bonus": 0.012},
    "Consolidation / Steady Market (Sideways / Stabilizing)": {"drift_bonus": 0.000},
    "Correction / Pullback Cycle (Cooling / Drop Pressure)": {"drift_bonus": -0.018},
}

POSITIVE_TERMS = {
    "high": 0.014, "rise": 0.014, "rising": 0.014, "appreciate": 0.016,
    "appreciation": 0.016, "grow": 0.013, "growth": 0.013, "boom": 0.020,
    "demand": 0.012, "infrastructure": 0.015, "road": 0.010, "roads": 0.010,
    "development": 0.012, "commercial": 0.012, "expansion": 0.012,
    "urban": 0.010, "prime": 0.014, "scarcity": 0.012, "increase": 0.013,
}

NEGATIVE_TERMS = {
    "drop": -0.026, "dropping": -0.026, "fall": -0.022, "falling": -0.022,
    "crash": -0.035, "decline": -0.020, "declining": -0.020, "low": -0.016,
    "down": -0.018, "decrease": -0.018, "flood": -0.025, "flooding": -0.025,
    "insecurity": -0.028, "unsafe": -0.025, "stagnant": -0.015, "slump": -0.022,
}


def format_naira(amount: float) -> str:
    return f"N{amount:,.0f}"


def resolve_location_profile(place_name: str, state_name: str, tier_name: str, property_type: str, overrides: dict) -> dict:
    clean_place = (place_name or "").strip().lower()
    state_meta = next(item for item in NIGERIA_LOCATIONS if item[0] == state_name)
    tier_meta = COMMUNITY_TIERS[tier_name]
    prop_mult = PROPERTY_MULTIPLIERS.get(property_type, 1.0)
    override_key = f"{state_name.strip().lower()}::{clean_place}"

    matched = None
    for key, val in KNOWN_AREAS.items():
        if key in clean_place and val[0] == state_name:
            matched = val
            break

    base_lat, base_lon = float(state_meta[6]), float(state_meta[7])
    if clean_place:
        digest = hashlib.md5(f"{state_name}::{clean_place}".encode("utf-8")).hexdigest()
        calc_lat = round(base_lat + (((int(digest[:8], 16) / 0xFFFFFFFF) - 0.5) * 0.22), 5)
        calc_lon = round(base_lon + (((int(digest[8:16], 16) / 0xFFFFFFFF) - 0.5) * 0.22), 5)
    else:
        calc_lat, calc_lon = base_lat, base_lon

    if override_key in overrides:
        ov = overrides[override_key]
        auto_price = round(ov["base_price"] * prop_mult, -5)
        effective_cagr = ov["base_cagr"]
        resolved_tier = matched[5] if matched else tier_name
        lat, lon = (matched[3], matched[4]) if matched else (calc_lat, calc_lon)
    elif matched:
        _, area_price, area_cagr, lat, lon, resolved_tier = matched
        auto_price = round(area_price * prop_mult, -5)
        effective_cagr = area_cagr
    else:
        auto_price = round(state_meta[2] * tier_meta["price_mult"] * prop_mult, -5)
        effective_cagr = state_meta[3] + tier_meta["cagr_bonus"]
        resolved_tier = tier_name
        lat, lon = calc_lat, calc_lon

    return {
        "automatic_price": float(max(2_000_000, auto_price)),
        "effective_cagr": effective_cagr,
        "tier": resolved_tier,
        "region": state_meta[1],
        "gross_yield": state_meta[4],
        "coverage": state_meta[5],
        "lat": lat,
        "lon": lon,
        "market_note": state_meta[8],
    }


def compute_cycle_forecast(
    market_text: str,
    automatic_price: float,
    base_cagr: float,
    target_year: int,
    regime_name: str,
    cycle_volatility: float,
    ml_target_price: float,
    current_year: int = 2026,
    realistic_ceiling: float = 10_000_000_000.0,
) -> dict:
    years = max(1, int(target_year) - int(current_year))
    tokens = re.findall(r"[a-z0-9]+", (market_text or "").strip().lower())
    delta = 0.0
    for tok in tokens:
        if tok in POSITIVE_TERMS:
            delta += POSITIVE_TERMS[tok]
        elif tok in NEGATIVE_TERMS:
            delta += NEGATIVE_TERMS[tok]
    delta = max(-0.080, min(0.060, delta))

    regime_bonus = MARKET_REGIMES.get(
        regime_name,
        MARKET_REGIMES["Expansion Cycle (Rising Demand & Cost Pressure)"],
    )["drift_bonus"]
    effective_drift = max(-0.045, min(0.14, base_cagr + delta + regime_bonus))

    series_rows = []
    b_val = float(automatic_price)
    c_val = float(automatic_price)
    o_val = float(automatic_price)
    phases = []

    for yr in range(int(current_year), int(target_year) + 1):
        dt = yr - int(current_year)
        if dt == 0:
            phase = "Current Baseline"
        else:
            wave = math.sin((dt * 2.0 * math.pi) / 5.0)
            if wave > 0.35:
                phase = "Upward Wave"
            elif wave < -0.35:
                phase = "Pullback / Cool Wave"
            else:
                phase = "Steady Consolidation"

            step_wave = cycle_volatility * math.sin((dt * 2.0 * math.pi) / 5.0)
            b_step = max(-0.06, min(0.18, effective_drift + step_wave))
            c_step = max(-0.07, min(0.15, b_step - 0.012))
            o_step = max(-0.04, min(0.20, b_step + 0.012))

            b_val = max(1_000_000.0, b_val * (1.0 + b_step))
            c_val = max(1_000_000.0, c_val * (1.0 + c_step))
            o_val = max(1_000_000.0, o_val * (1.0 + o_step))

        phases.append(phase)
        series_rows.append(
            {
                "Year": yr,
                "Conservative": round(c_val, 0),
                "Base Estimate": round(b_val, 0),
                "Optimistic": round(o_val, 0),
            }
        )

    blended_target = (0.65 * b_val) + (0.35 * float(ml_target_price))
    pct_change = ((blended_target - automatic_price) / automatic_price) * 100.0 if automatic_price else 0.0
    exceeds_cap = blended_target >= realistic_ceiling
    current_phase = phases[-1] if phases else "Current Baseline"

    if blended_target > automatic_price * 1.015:
        verdict = "HIGH"
        direction_text = f"HIGH (Upward Trend — {current_phase})"
        signal_cls = "signal-rise"
    elif blended_target < automatic_price * 0.985:
        verdict = "DROP"
        direction_text = f"DROP (Downward Pressure — {current_phase})"
        signal_cls = "signal-drop"
    else:
        verdict = "STEADY"
        direction_text = f"STEADY ({current_phase})"
        signal_cls = "signal-steady"

    return {
        "years": years,
        "verdict": verdict,
        "direction_text": direction_text,
        "signal_cls": signal_cls,
        "current_phase": current_phase,
        "base_rate": effective_drift,
        "conservative_price": c_val,
        "base_price": blended_target,
        "ml_only_price": float(ml_target_price),
        "optimistic_price": max(o_val, blended_target * 1.08),
        "pct_change": pct_change,
        "exceeds_cap": exceeds_cap,
        "series_df": pd.DataFrame(series_rows).set_index("Year"),
    }


def compute_buy_timing_signal(place_label: str, state_name: str, target_year: int, auto_price: float, forecast: dict) -> dict:
    verdict = forecast["verdict"]
    phase = forecast["current_phase"]
    pct_change = forecast["pct_change"]
    gap = forecast["base_price"] - auto_price

    if forecast["exceeds_cap"]:
        return {
            "action": "CAUTIOUS / STRETCH CHECK",
            "cls": "timing-caution",
            "reason": (
                f"Projected {target_year} price ({format_naira(forecast['base_price'])}) crosses the reachability ceiling "
                f"for {place_label}, {state_name}. Double-check realistic entry price and budget limits."
            ),
        }
    if verdict == "DROP" or "Pullback" in phase:
        return {
            "action": "WAIT / NEGOTIATE ENTRY",
            "cls": "timing-wait",
            "reason": (
                f"{place_label}, {state_name} shows {verdict} / {phase} ({pct_change:+.1f}% by {target_year}). "
                f"Waiting or negotiating below {format_naira(auto_price)} can help before the next rise."
            ),
        }
    if verdict == "STEADY" or "Steady" in phase:
        return {
            "action": "BUY NOW / ACCUMULATE WINDOW",
            "cls": "timing-buy",
            "reason": (
                f"{place_label}, {state_name} is in a calmer {phase} ({verdict}, {pct_change:+.1f}% by {target_year}). "
                f"Entering near {format_naira(auto_price)} positions ahead of ~{format_naira(max(0.0, gap))} projected upside."
            ),
        }
    return {
        "action": "BUY NOW / EARLY ENTRY AHEAD OF SURGE",
        "cls": "timing-buy",
        "reason": (
            f"{place_label}, {state_name} trends {verdict} ({phase}, {pct_change:+.1f}% by {target_year}). "
            f"Buying near {format_naira(auto_price)} avoids an estimated {format_naira(max(0.0, gap))} rise over {forecast['years']} years."
        ),
    }


def render_map(place_label: str, state_name: str, profile: dict, forecast: dict, auto_price: float, height: int = 350):
    state_bubbles = [
        {
            "place": st_name,
            "state": st_name,
            "tier": reg,
            "lat": s_lat,
            "lon": s_lon,
            "verdict": "HIGH" if b_cagr > 0.005 else ("DROP" if b_cagr < -0.005 else "STEADY"),
            "auto_price": format_naira(b_price),
            "projected_price": format_naira(b_price * ((1 + b_cagr) ** forecast["years"])),
        }
        for st_name, reg, b_price, b_cagr, _, _, s_lat, s_lon, _ in NIGERIA_LOCATIONS
    ]
    pin_df = pd.DataFrame(
        [
            {
                "place": place_label,
                "state": state_name,
                "tier": profile["tier"],
                "lat": profile["lat"],
                "lon": profile["lon"],
                "verdict": forecast["verdict"],
                "auto_price": format_naira(auto_price),
                "projected_price": format_naira(forecast["base_price"]),
            }
        ]
    )
    layers = [
        pdk.Layer(
            "ScatterplotLayer",
            data=pd.DataFrame(state_bubbles),
            get_position="[lon, lat]",
            get_color="[22, 163, 74, 52]",
            get_radius=45000,
            radius_min_pixels=10,
            radius_max_pixels=26,
            pickable=True,
        ),
        pdk.Layer(
            "ScatterplotLayer",
            data=pin_df,
            get_position="[lon, lat]",
            get_color="[220, 38, 38, 70]",
            get_radius=42000,
            radius_min_pixels=26,
            radius_max_pixels=68,
            pickable=False,
        ),
        pdk.Layer(
            "ScatterplotLayer",
            data=pin_df,
            get_position="[lon, lat]",
            get_color="[220, 38, 38, 245]",
            get_radius=22000,
            radius_min_pixels=15,
            radius_max_pixels=38,
            stroked=True,
            get_line_color="[255, 255, 255, 255]",
            line_width_min_pixels=2,
            pickable=True,
            auto_highlight=True,
        ),
        pdk.Layer(
            "ScatterplotLayer",
            data=pin_df,
            get_position="[lon, lat]",
            get_color=[255, 0, 45, 255] if forecast["exceeds_cap"] else [153, 27, 27, 255],
            get_radius=9000,
            radius_min_pixels=6,
            radius_max_pixels=15,
            stroked=True,
            get_line_color="[255, 255, 255, 255]",
            line_width_min_pixels=1.5,
            pickable=False,
        ),
    ]
    deck = pdk.Deck(
        layers=layers,
        initial_view_state=pdk.ViewState(latitude=profile["lat"], longitude=profile["lon"], zoom=6.2, pitch=0),
        map_style="light",
        tooltip={
            "html": (
                "<b>Location:</b> {place} ({tier})<br/>"
                "<b>State:</b> {state}<br/>"
                "<b>Current Price (Auto):</b> {auto_price}<br/>"
                "<b>Direction:</b> {verdict}<br/>"
                "<b>Projected:</b> {projected_price}"
            ),
            "style": {"backgroundColor": "#ffffff", "color": "#10243e"},
        },
    )
    st.pydeck_chart(deck, width="stretch", height=height)


all_states = [s[0] for s in NIGERIA_LOCATIONS]
tier_names = list(COMMUNITY_TIERS.keys())
prop_names = list(PROPERTY_MULTIPLIERS.keys())
regime_names = list(MARKET_REGIMES.keys())

if "state_choice" not in st.session_state:
    st.session_state["state_choice"] = "FCT Abuja"
if "area_choice" not in st.session_state:
    st.session_state["area_choice"] = "Asokoro"
if "prop_choice" not in st.session_state:
    st.session_state["prop_choice"] = prop_names[0]
if "tier_choice" not in st.session_state:
    st.session_state["tier_choice"] = tier_names[0]
if "year_choice" not in st.session_state:
    st.session_state["year_choice"] = int(app_settings.get("default_target_year", 2030))
if "regime_choice" not in st.session_state:
    saved_regime = app_settings.get("market_regime", regime_names[0])
    st.session_state["regime_choice"] = saved_regime if saved_regime in regime_names else regime_names[0]

with st.sidebar:
    st.markdown(
        f"""
        <div class="brand-box">
            <div class="brand-badge">W</div>
            <div>
                <div class="brand-title">{app_settings.get('app_name', 'WEST REALTY')}</div>
                <div class="brand-sub">{app_settings.get('app_sub', 'PROPERTY INTELLIGENCE')}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    nav_section = st.radio(
        "Navigation",
        [
            "Dashboard",
            "Estimate Price",
            "Forecast Value",
            "Market Insights",
            "Location Map",
            "Compare Locations",
            "Saved Analysis",
            "Train & Settings",
        ],
        index=0,
    )

overrides = fetch_market_overrides()
profile = resolve_location_profile(
    st.session_state["area_choice"],
    st.session_state["state_choice"],
    st.session_state["tier_choice"],
    st.session_state["prop_choice"],
    overrides,
)
auto_price = profile["automatic_price"]
place_label = st.session_state["area_choice"].strip() if st.session_state["area_choice"].strip() else st.session_state["state_choice"]
ceiling_val = float(app_settings.get("reachability_ceiling", 10_000_000_000.0))
volatility_val = float(app_settings.get("cycle_volatility", 0.018))

ml_pred = predict_with_ml_model(
    locations=NIGERIA_LOCATIONS,
    tiers=COMMUNITY_TIERS,
    prop_mults=PROPERTY_MULTIPLIERS,
    state_name=st.session_state["state_choice"],
    tier_name=profile["tier"],
    prop_name=st.session_state["prop_choice"],
    base_price=auto_price,
    base_cagr=profile["effective_cagr"],
    gross_yield=profile["gross_yield"],
    price_now=auto_price,
    horizon_years=max(1, int(st.session_state["year_choice"]) - 2026),
    overrides=overrides,
)

forecast = compute_cycle_forecast(
    market_text=profile["market_note"],
    automatic_price=auto_price,
    base_cagr=profile["effective_cagr"],
    target_year=int(st.session_state["year_choice"]),
    regime_name=st.session_state["regime_choice"],
    cycle_volatility=volatility_val,
    ml_target_price=ml_pred,
    realistic_ceiling=ceiling_val,
)
timing_signal = compute_buy_timing_signal(
    place_label=place_label,
    state_name=st.session_state["state_choice"],
    target_year=int(st.session_state["year_choice"]),
    auto_price=auto_price,
    forecast=forecast,
)

snapshot_key = (
    f"{place_label}|{st.session_state['state_choice']}|{profile['tier']}|{st.session_state['prop_choice']}|"
    f"{st.session_state['regime_choice']}|{int(st.session_state['year_choice'])}|"
    f"{round(auto_price, 0)}|{round(forecast['base_price'], 0)}|{forecast['verdict']}|{timing_signal['action']}"
)
log_moderator_change_if_new(
    {
        "snapshot_key": snapshot_key,
        "location": f"{place_label}, {st.session_state['state_choice']}",
        "tier": profile["tier"],
        "property_type": st.session_state["prop_choice"],
        "target_year": int(st.session_state["year_choice"]),
        "auto_price": auto_price,
        "projected_price": forecast["base_price"],
        "direction": forecast["verdict"],
    }
)

st.markdown(
    """
    <div class="top-header-bar">
        <div>
            <div class="top-title">Nigeria Property Valuation &amp; Forecast Advisor</div>
            <div class="top-sub">Data-driven property intelligence across Nigeria</div>
        </div>
        <div class="status-pill">Backend + ML Active</div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    f"""
    <div class="welcome-box">
        <h2>Welcome back</h2>
        <p>Here's a snapshot of Nigeria's property market for {place_label}, {st.session_state['state_choice']}.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    f"""
    <div class="{forecast['signal_cls']}">
        {int(st.session_state['year_choice'])} Forecast Direction: {forecast['direction_text']} —
        Today: {format_naira(auto_price)} to {format_naira(forecast['base_price'])} ({forecast['pct_change']:+.1f}%).
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    f"""
    <div class="{timing_signal['cls']}">
        <div style="font-weight:800; font-size:0.96rem; margin-bottom:3px;">Buyer Timing Signal: {timing_signal['action']}</div>
        <div style="font-size:0.86rem;">{timing_signal['reason']}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if forecast["exceeds_cap"]:
    st.markdown(
        f"""
        <div class="signal-drop">
            Reachability Alert: {format_naira(forecast['base_price'])} exceeds the {format_naira(ceiling_val)} cap by {int(st.session_state['year_choice'])}.
        </div>
        """,
        unsafe_allow_html=True,
    )

if nav_section == "Dashboard":
    trend_col, year_col = st.columns([5, 1])
    with trend_col:
        st.markdown("#### Nigeria Property Price Trend")
        st.caption("National & location market cycle trajectory")
    with year_col:
        st.number_input("Target Year", min_value=2027, max_value=2100, step=1, key="year_choice")

    st.markdown('<div class="card-panel">', unsafe_allow_html=True)
    st.line_chart(forecast["series_df"], height=250)
    st.markdown("</div>", unsafe_allow_html=True)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Automatic Price Today</div><div class="kpi-value">{format_naira(auto_price)}</div><div class="kpi-sub">{profile["tier"]}</div></div>',
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Projected {int(st.session_state["year_choice"])}</div><div class="kpi-value">{format_naira(forecast["base_price"])}</div><div class="kpi-sub">{forecast["verdict"]} ({forecast["pct_change"]:+.1f}%)</div></div>',
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Cycle Phase</div><div class="kpi-value">{forecast["current_phase"]}</div><div class="kpi-sub-muted">{forecast["base_rate"]*100:+.1f}% drift</div></div>',
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Est. Gross Yield</div><div class="kpi-value">{profile["gross_yield"]*100:.1f}%</div><div class="kpi-sub-muted">{profile["coverage"]} coverage</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown('<div class="card-panel"><h4>Top Growth Locations (YoY)</h4>', unsafe_allow_html=True)
    top_locs = sorted(NIGERIA_LOCATIONS, key=lambda x: x[3], reverse=True)[:5]
    for st_name, reg, b_price, b_cagr, *_ in top_locs:
        st.markdown(
            f'<div class="rank-row"><span><b>{st_name}</b> ({reg}) — {format_naira(b_price)}</span><span style="color:#15803d; font-weight:700;">{b_cagr*100:+.1f}%/yr</span></div>',
            unsafe_allow_html=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="card-panel"><h4>Quick Property Estimate</h4>', unsafe_allow_html=True)
    q1, q2, q3, q4, q5 = st.columns(5)
    with q1:
        st.selectbox("State / FCT", all_states, key="state_choice")
    with q2:
        st.text_input("Area / Community", key="area_choice")
    with q3:
        st.selectbox("Property Type", prop_names, key="prop_choice")
    with q4:
        st.selectbox("Market Tier", tier_names, key="tier_choice")
    with q5:
        st.selectbox("Market Cycle", regime_names, key="regime_choice")

    b_col1, b_col2 = st.columns([1, 3])
    with b_col1:
        if st.button("Save Analysis to Backend", width="stretch"):
            save_analysis_record(
                {
                    "Location": f"{place_label}, {st.session_state['state_choice']}",
                    "Tier": profile["tier"],
                    "Property Type": st.session_state["prop_choice"],
                    "Current Price (Auto)": auto_price,
                    "Target Year": int(st.session_state["year_choice"]),
                    "Projected Base": round(forecast["base_price"], -5),
                    "Direction": forecast["verdict"],
                    "Timing Signal": timing_signal["action"],
                }
            )
            st.success("Saved to SQLite backend.")
    with b_col2:
        st.caption(f"ML Model Target ({int(st.session_state['year_choice'])}): {format_naira(forecast['ml_only_price'])} | Blended Forecast: {format_naira(forecast['base_price'])}")
    st.markdown("</div>", unsafe_allow_html=True)

elif nav_section == "Estimate Price":
    st.markdown('<div class="card-panel"><h4>Estimate Price — Automatic Valuation</h4>', unsafe_allow_html=True)
    e1, e2, e3 = st.columns(3)
    with e1:
        st.selectbox("State / FCT", all_states, key="state_choice")
    with e2:
        st.text_input("Area / Community", key="area_choice")
    with e3:
        st.selectbox("Property Type", prop_names, key="prop_choice")
    st.markdown(
        f'<div class="kpi-card"><div class="kpi-label">Automatic Current Value</div><div class="kpi-value">{format_naira(auto_price)}</div><div class="kpi-sub">{place_label}, {st.session_state["state_choice"]} — {profile["tier"]}</div></div>',
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)

elif nav_section == "Forecast Value":
    st.markdown(f'<div class="card-panel"><h4>Forecast Value — {place_label}, {st.session_state["state_choice"]}</h4>', unsafe_allow_html=True)
    f1, f2 = st.columns(2)
    with f1:
        st.selectbox("Market Cycle", regime_names, key="regime_choice")
    with f2:
        st.number_input("Target Year", min_value=2027, max_value=2100, step=1, key="year_choice")
    st.line_chart(forecast["series_df"], height=280)
    st.caption(f"Conservative: {format_naira(forecast['conservative_price'])} | Base + ML: {format_naira(forecast['base_price'])} | Optimistic: {format_naira(forecast['optimistic_price'])}")
    st.markdown("</div>", unsafe_allow_html=True)

elif nav_section == "Market Insights":
    st.markdown('<div class="card-panel"><h4>Market Insights &amp; Moderator Change Log (Backend)</h4>', unsafe_allow_html=True)
    mod_df = fetch_moderator_logs(limit=30)
    st.dataframe(mod_df, width="stretch", hide_index=True)
    st.markdown("</div>", unsafe_allow_html=True)

elif nav_section == "Location Map":
    st.markdown(f'<div class="card-panel"><h4>Location Map — {place_label}, {st.session_state["state_choice"]}</h4>', unsafe_allow_html=True)
    render_map(place_label, st.session_state["state_choice"], profile, forecast, auto_price, height=380)
    st.markdown("</div>", unsafe_allow_html=True)

elif nav_section == "Compare Locations":
    st.markdown('<div class="card-panel"><h4>Compare All 36 States &amp; FCT</h4>', unsafe_allow_html=True)
    rows = []
    for st_name, reg, b_price, b_cagr, b_yield, _, _, _, note in NIGERIA_LOCATIONS:
        p_now = round(b_price * COMMUNITY_TIERS[st.session_state["tier_choice"]]["price_mult"] * PROPERTY_MULTIPLIERS[st.session_state["prop_choice"]], -5)
        ml_r = predict_with_ml_model(
            NIGERIA_LOCATIONS,
            COMMUNITY_TIERS,
            PROPERTY_MULTIPLIERS,
            st_name,
            st.session_state["tier_choice"],
            st.session_state["prop_choice"],
            float(p_now),
            float(b_cagr),
            float(b_yield),
            float(p_now),
            max(1, int(st.session_state["year_choice"]) - 2026),
            overrides,
        )
        fc_r = compute_cycle_forecast(
            note,
            float(p_now),
            float(b_cagr),
            int(st.session_state["year_choice"]),
            st.session_state["regime_choice"],
            volatility_val,
            ml_r,
            realistic_ceiling=ceiling_val,
        )
        tm_r = compute_buy_timing_signal(st_name, st_name, int(st.session_state["year_choice"]), float(p_now), fc_r)
        rows.append(
            {
                "Location": st_name,
                "Region": reg,
                "Current Price": p_now,
                f"Projected {int(st.session_state['year_choice'])}": round(fc_r["base_price"], -5),
                "Growth (%)": round(fc_r["pct_change"], 1),
                "Direction": fc_r["verdict"],
                "Timing Signal": tm_r["action"],
            }
        )
    comp_df = pd.DataFrame(rows)
    st.dataframe(comp_df, width="stretch", hide_index=True)
    st.download_button(
        "Export Comparison CSV",
        data=comp_df.to_csv(index=False).encode("utf-8"),
        file_name=f"west_realty_compare_{int(st.session_state['year_choice'])}.csv",
        mime="text/csv",
    )
    st.markdown("</div>", unsafe_allow_html=True)

elif nav_section == "Saved Analysis":
    st.markdown('<div class="card-panel"><h4>Saved Analysis (SQLite Backend)</h4>', unsafe_allow_html=True)
    saved_df = fetch_saved_analyses()
    if not saved_df.empty:
        st.dataframe(saved_df, width="stretch", hide_index=True)
        if st.button("Clear Saved Analyses"):
            clear_saved_analyses_db()
            st.rerun()
    else:
        st.info("No saved analyses yet. Save one from Dashboard to persist it in SQLite.")
    st.markdown("</div>", unsafe_allow_html=True)

elif nav_section == "Train & Settings":
    st.markdown('<div class="card-panel"><h4>Train / Retrain Nationwide Model</h4>', unsafe_allow_html=True)
    trees = st.slider("Random Forest Trees", min_value=50, max_value=300, value=160, step=10)
    if st.button("Train / Retrain Model Now"):
        metrics = train_and_save_model(
            NIGERIA_LOCATIONS,
            COMMUNITY_TIERS,
            PROPERTY_MULTIPLIERS,
            overrides,
            n_estimators=trees,
        )
        record_model_run(
            model_name=f"Nationwide RF ({trees} trees)",
            rows_used=metrics["rows_used"],
            r2_score=metrics["r2_score"],
            mae_naira=metrics["mae_naira"],
            notes=f"{metrics['states_covered']} locations (36 states + FCT) + {len(overrides)} overrides",
        )
        st.success(
            f"Retrained across {metrics['states_covered']} locations ({metrics['rows_used']} rows) | "
            f"R2: {metrics['r2_score']:.3f} | MAE: {format_naira(metrics['mae_naira'])}"
        )
    runs_df = fetch_model_runs()
    if not runs_df.empty:
        st.dataframe(runs_df, width="stretch", hide_index=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="card-panel"><h4>Operator Profile &amp; App Settings</h4>', unsafe_allow_html=True)
    with st.form("settings_form"):
        op_n = st.text_input("Operator Name", value=str(app_settings.get("operator_name", "Market Moderator")))
        op_r = st.text_input("Operator Role", value=str(app_settings.get("operator_role", "Property Intelligence Lead")))
        if st.form_submit_button("Save Settings"):
            save_app_settings({"operator_name": op_n.strip() or "Market Moderator", "operator_role": op_r.strip() or "Property Intelligence Lead"})
            st.success("Saved settings to SQLite backend.")
            st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="card-panel"><h4>Location Baseline Override (Backend)</h4>', unsafe_allow_html=True)
    with st.form("override_form"):
        ov_s = st.selectbox("State", all_states, index=all_states.index(st.session_state["state_choice"]))
        ov_a = st.text_input("Area", value=place_label)
        ov_p = st.number_input("Base Price (Naira)", min_value=1_000_000.0, value=float(auto_price), step=5_000_000.0)
        ov_c = st.number_input("Annual Growth Rate (%)", min_value=-10.0, max_value=25.0, value=round(profile["effective_cagr"] * 100, 2), step=0.25)
        if st.form_submit_button("Save Location Override"):
            upsert_market_override(ov_s, ov_a, ov_p, ov_c / 100.0)
            st.success("Updated location baseline in SQLite backend.")
            st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)