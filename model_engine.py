from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "nigeria_price_model.pkl"

REGION_MAP = {
    "North Central": 1,
    "North East": 2,
    "North West": 3,
    "South East": 4,
    "South South": 5,
    "South West": 6,
}

FEATURE_COLS = [
    "state_idx",
    "region_code",
    "tier_idx",
    "prop_idx",
    "base_price",
    "base_cagr",
    "gross_yield",
    "price_now",
    "horizon_years",
]


def _normalize_state_name(raw_state: str, known_states: list) -> str:
    s = (raw_state or "").strip().lower()
    if not s:
        return ""
    if "abuja" in s or "fct" in s:
        return "FCT Abuja"
    for st in known_states:
        if st.lower() == s or st.lower() in s:
            return st
    return ""


def build_training_frame(
    locations: list,
    tiers: dict,
    prop_mults: dict,
    overrides: dict,
    max_csv_rows_per_state: int = 80,
) -> pd.DataFrame:
    rows = []
    tier_list = list(tiers.keys())
    prop_list = list(prop_mults.keys())
    known_states = [item[0] for item in locations]

    for idx, (st_name, reg, b_price, b_cagr, b_yield, _, _, _, _) in enumerate(locations):
        reg_code = REGION_MAP.get(reg, 1)
        for t_idx, t_name in enumerate(tier_list):
            t_info = tiers[t_name]
            for p_idx, p_name in enumerate(prop_list):
                p_mult = prop_mults[p_name]
                ov_key = f"{st_name.lower()}::"
                ref_price = overrides[ov_key]["base_price"] if ov_key in overrides else b_price
                ref_cagr = overrides[ov_key]["base_cagr"] if ov_key in overrides else (b_cagr + t_info["cagr_bonus"])
                price_now = max(2_000_000.0, round(ref_price * t_info["price_mult"] * p_mult, -5))

                for horizon in [1, 2, 3, 5, 8, 10, 15, 20, 25]:
                    wave = 0.015 * np.sin((horizon * 2.0 * np.pi) / 5.0)
                    rate = max(-0.045, min(0.16, ref_cagr + wave))
                    future_price = max(1_000_000.0, price_now * ((1.0 + rate) ** horizon))
                    rows.append(
                        {
                            "state_name": st_name,
                            "state_idx": idx,
                            "region_code": reg_code,
                            "tier_idx": t_idx,
                            "prop_idx": p_idx,
                            "base_price": float(ref_price),
                            "base_cagr": float(ref_cagr),
                            "gross_yield": float(b_yield),
                            "price_now": float(price_now),
                            "horizon_years": int(horizon),
                            "target_price": float(future_price),
                        }
                    )

    csv_path = BASE_DIR / "nigeria_houses_data.csv"
    if csv_path.exists():
        try:
            raw_df = pd.read_csv(csv_path, nrows=6000)
            price_col = next((c for c in raw_df.columns if "price" in c.lower()), None)
            state_col = next((c for c in raw_df.columns if "state" in c.lower()), None)
            if price_col and state_col:
                state_meta_map = {item[0]: (i, item[1], item[3], item[4]) for i, item in enumerate(locations)}
                per_state_counts = {}
                for _, r in raw_df[[state_col, price_col]].dropna().iterrows():
                    norm_st = _normalize_state_name(str(r[state_col]), known_states)
                    if not norm_st or norm_st not in state_meta_map:
                        continue
                    count = per_state_counts.get(norm_st, 0)
                    if count >= max_csv_rows_per_state:
                        continue
                    try:
                        p_val = float(str(r[price_col]).replace(",", "").replace("₦", "").replace("N", "").strip())
                    except Exception:
                        continue
                    if 1_500_000 <= p_val <= 5_000_000_000:
                        s_idx, s_reg, s_cagr, s_yield = state_meta_map[norm_st]
                        per_state_counts[norm_st] = count + 1
                        for horizon in [1, 5, 10]:
                            wave = 0.015 * np.sin((horizon * 2.0 * np.pi) / 5.0)
                            rate = max(-0.045, min(0.16, s_cagr + wave))
                            rows.append(
                                {
                                    "state_name": norm_st,
                                    "state_idx": s_idx,
                                    "region_code": REGION_MAP.get(s_reg, 1),
                                    "tier_idx": 1,
                                    "prop_idx": 0,
                                    "base_price": p_val,
                                    "base_cagr": float(s_cagr),
                                    "gross_yield": float(s_yield),
                                    "price_now": p_val,
                                    "horizon_years": int(horizon),
                                    "target_price": max(1_000_000.0, p_val * ((1.0 + rate) ** horizon)),
                                }
                            )
        except Exception:
            pass

    return pd.DataFrame(rows)


def train_and_save_model(
    locations: list,
    tiers: dict,
    prop_mults: dict,
    overrides: dict,
    n_estimators: int = 160,
) -> dict:
    df = build_training_frame(locations, tiers, prop_mults, overrides)
    X = df[FEATURE_COLS]
    y = df["target_price"]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    model = RandomForestRegressor(n_estimators=int(n_estimators), random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    r2 = float(r2_score(y_test, preds))
    mae = float(mean_absolute_error(y_test, preds))
    states_covered = int(df["state_name"].nunique()) if "state_name" in df.columns else len(locations)

    joblib.dump(model, MODEL_PATH)
    return {
        "rows_used": int(len(df)),
        "states_covered": states_covered,
        "r2_score": r2,
        "mae_naira": mae,
        "model_path": str(MODEL_PATH),
    }


def predict_with_ml_model(
    locations: list,
    tiers: dict,
    prop_mults: dict,
    state_name: str,
    tier_name: str,
    prop_name: str,
    base_price: float,
    base_cagr: float,
    gross_yield: float,
    price_now: float,
    horizon_years: int,
    overrides: dict,
) -> float:
    if not MODEL_PATH.exists():
        train_and_save_model(locations, tiers, prop_mults, overrides)

    model = joblib.load(MODEL_PATH)
    state_idx = next((i for i, item in enumerate(locations) if item[0] == state_name), 0)
    reg_name = locations[state_idx][1] if locations else "North Central"
    tier_idx = list(tiers.keys()).index(tier_name) if tier_name in tiers else 0
    prop_idx = list(prop_mults.keys()).index(prop_name) if prop_name in prop_mults else 0

    row = pd.DataFrame(
        [
            {
                "state_idx": state_idx,
                "region_code": REGION_MAP.get(reg_name, 1),
                "tier_idx": tier_idx,
                "prop_idx": prop_idx,
                "base_price": float(base_price),
                "base_cagr": float(base_cagr),
                "gross_yield": float(gross_yield),
                "price_now": float(price_now),
                "horizon_years": int(max(1, horizon_years)),
            }
        ]
    )
    return float(model.predict(row)[0])