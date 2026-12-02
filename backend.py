import os
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional, Tuple

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "property_advisor.db")

PROPERTY_TYPE_MULTIPLIERS: Dict[str, float] = {
    "Detached House": 1.00,
    "Semi-Detached Duplex": 0.78,
    "Terraced Duplex": 0.65,
    "Block of Flats": 0.88,
    "Luxury Apartment": 0.56,
    "Commercial Property": 1.35,
}

# Comprehensive Nigerian States + FCT & Prime Communities calibrated to the UI benchmarks
NIGERIA_MARKET_DATA: Dict[str, Dict] = {
    "FCT Abuja": {
        "state_code": "FC",
        "lat": 9.0765,
        "lon": 7.3986,
        "areas": {
            "Asokoro": {"base_price": 820_000_000, "yoy": 0.182, "cagr": 0.108, "yield": 0.055, "tier": "Prime City Core", "lat": 9.0479, "lon": 7.5155},
            "Maitama": {"base_price": 960_000_000, "yoy": 0.154, "cagr": 0.095, "yield": 0.056, "tier": "Prime City Core", "lat": 9.0882, "lon": 7.4934},
            "Guzape": {"base_price": 680_000_000, "yoy": 0.148, "cagr": 0.102, "yield": 0.058, "tier": "Prime City Core", "lat": 9.0185, "lon": 7.5130},
            "Wuse II": {"base_price": 610_000_000, "yoy": 0.132, "cagr": 0.092, "yield": 0.060, "tier": "Urban Core", "lat": 9.0787, "lon": 7.4795},
            "Jabi": {"base_price": 450_000_000, "yoy": 0.121, "cagr": 0.089, "yield": 0.062, "tier": "Urban Core", "lat": 9.0643, "lon": 7.4239},
            "Gwarinpa": {"base_price": 320_000_000, "yoy": 0.105, "cagr": 0.084, "yield": 0.064, "tier": "Secondary / Suburban", "lat": 9.1099, "lon": 7.4042},
            "Lugbe": {"base_price": 145_000_000, "yoy": 0.092, "cagr": 0.078, "yield": 0.068, "tier": "Emerging", "lat": 8.9868, "lon": 7.3626},
        },
    },
    "Lagos": {
        "state_code": "LA",
        "lat": 6.5244,
        "lon": 3.3792,
        "areas": {
            "Banana Island": {"base_price": 2_721_112_540, "yoy": 0.147, "cagr": 0.104, "yield": 0.051, "tier": "Prime City Core", "lat": 6.4653, "lon": 3.4519},
            "Ikoyi": {"base_price": 1_050_000_000, "yoy": 0.169, "cagr": 0.102, "yield": 0.053, "tier": "Prime City Core", "lat": 6.4549, "lon": 3.4346},
            "Victoria Island": {"base_price": 1_120_540_000, "yoy": 0.139, "cagr": 0.098, "yield": 0.057, "tier": "Prime City Core", "lat": 6.4281, "lon": 3.4219},
            "Lekki Phase 1": {"base_price": 540_000_000, "yoy": 0.134, "cagr": 0.096, "yield": 0.061, "tier": "Urban Core", "lat": 6.4478, "lon": 3.4723},
            "Ikeja GRA": {"base_price": 490_000_000, "yoy": 0.118, "cagr": 0.090, "yield": 0.059, "tier": "Urban Core", "lat": 6.5833, "lon": 3.3500},
            "Ajah": {"base_price": 185_000_000, "yoy": 0.102, "cagr": 0.085, "yield": 0.066, "tier": "Secondary / Suburban", "lat": 6.4698, "lon": 3.5852},
            "Ibeju-Lekki": {"base_price": 120_000_000, "yoy": 0.115, "cagr": 0.091, "yield": 0.064, "tier": "Emerging", "lat": 6.4945, "lon": 3.8021},
        },
    },
    "Rivers": {
        "state_code": "RI",
        "lat": 4.8156,
        "lon": 7.0498,
        "areas": {
            "Old GRA Port Harcourt": {"base_price": 460_000_000, "yoy": 0.114, "cagr": 0.088, "yield": 0.060, "tier": "Urban Core", "lat": 4.7923, "lon": 7.0186},
            "New GRA Phase 2": {"base_price": 380_000_000, "yoy": 0.108, "cagr": 0.085, "yield": 0.062, "tier": "Urban Core", "lat": 4.8242, "lon": 6.9936},
            "Peter Odili Road": {"base_price": 310_000_000, "yoy": 0.119, "cagr": 0.089, "yield": 0.063, "tier": "Secondary / Suburban", "lat": 4.8051, "lon": 7.0422},
        },
    },
    "Oyo": {
        "state_code": "OY",
        "lat": 7.3775,
        "lon": 3.9470,
        "areas": {
            "Bodija Estate": {"base_price": 240_000_000, "yoy": 0.104, "cagr": 0.082, "yield": 0.064, "tier": "Urban Core", "lat": 7.4209, "lon": 3.9142},
            "Jericho GRA": {"base_price": 265_000_000, "yoy": 0.110, "cagr": 0.084, "yield": 0.062, "tier": "Urban Core", "lat": 7.3924, "lon": 3.8732},
            "Oluyole Estate": {"base_price": 175_000_000, "yoy": 0.095, "cagr": 0.079, "yield": 0.066, "tier": "Secondary / Suburban", "lat": 7.3612, "lon": 3.8548},
        },
    },
    "Kano": {
        "state_code": "KN",
        "lat": 12.0022,
        "lon": 8.5920,
        "areas": {
            "Nassarawa GRA": {"base_price": 290_000_000, "yoy": 0.098, "cagr": 0.080, "yield": 0.061, "tier": "Urban Core", "lat": 11.9964, "lon": 8.5453},
            "Bompai": {"base_price": 220_000_000, "yoy": 0.091, "cagr": 0.077, "yield": 0.064, "tier": "Secondary / Suburban", "lat": 12.0061, "lon": 8.5542},
        },
    },
    "Enugu": {
        "state_code": "EN",
        "lat": 6.4584,
        "lon": 7.5464,
        "areas": {
            "Independence Layout": {"base_price": 280_000_000, "yoy": 0.112, "cagr": 0.086, "yield": 0.061, "tier": "Urban Core", "lat": 6.4397, "lon": 7.5342},
            "New Haven": {"base_price": 195_000_000, "yoy": 0.101, "cagr": 0.081, "yield": 0.064, "tier": "Secondary / Suburban", "lat": 6.4590, "lon": 7.5236},
        },
    },
    "Anambra": {
        "state_code": "AN",
        "lat": 6.2209,
        "lon": 7.0670,
        "areas": {
            "Agu Awka GRA": {"base_price": 210_000_000, "yoy": 0.107, "cagr": 0.083, "yield": 0.062, "tier": "Urban Core", "lat": 6.2268, "lon": 7.0881},
            "GRA Onitsha": {"base_price": 235_000_000, "yoy": 0.099, "cagr": 0.080, "yield": 0.063, "tier": "Urban Core", "lat": 6.1610, "lon": 6.7875},
        },
    },
    "Kaduna": {
        "state_code": "KD",
        "lat": 10.5105,
        "lon": 7.4165,
        "areas": {
            "Malali GRA": {"base_price": 225_000_000, "yoy": 0.094, "cagr": 0.078, "yield": 0.062, "tier": "Urban Core", "lat": 10.5482, "lon": 7.4631},
            "Barnawa": {"base_price": 160_000_000, "yoy": 0.089, "cagr": 0.075, "yield": 0.065, "tier": "Secondary / Suburban", "lat": 10.4785, "lon": 7.4321},
        },
    },
    "Ogun": {
        "state_code": "OG",
        "lat": 7.1608,
        "lon": 3.3483,
        "areas": {
            "Ibara GRA Abeokuta": {"base_price": 165_000_000, "yoy": 0.096, "cagr": 0.079, "yield": 0.065, "tier": "Secondary / Suburban", "lat": 7.1369, "lon": 3.3372},
            "Magboro / Mowe Corridor": {"base_price": 115_000_000, "yoy": 0.108, "cagr": 0.084, "yield": 0.069, "tier": "Emerging", "lat": 6.7185, "lon": 3.4218},
        },
    },
    "Delta": {
        "state_code": "DE",
        "lat": 6.2059,
        "lon": 6.6959,
        "areas": {
            "Core Area Asaba": {"base_price": 230_000_000, "yoy": 0.109, "cagr": 0.084, "yield": 0.062, "tier": "Urban Core", "lat": 6.2021, "lon": 6.7124},
            "Okpanam Road": {"base_price": 170_000_000, "yoy": 0.102, "cagr": 0.081, "yield": 0.065, "tier": "Secondary / Suburban", "lat": 6.2240, "lon": 6.6780},
        },
    },
    "Edo": {
        "state_code": "ED",
        "lat": 6.3350,
        "lon": 5.6037,
        "areas": {
            "GRA Benin City": {"base_price": 245_000_000, "yoy": 0.105, "cagr": 0.083, "yield": 0.061, "tier": "Urban Core", "lat": 6.3168, "lon": 5.6145},
        },
    },
    "Nasarawa": {
        "state_code": "NA",
        "lat": 8.8471,
        "lon": 7.8776,
        "areas": {
            "New Karu / Mararaba": {"base_price": 110_000_000, "yoy": 0.104, "cagr": 0.082, "yield": 0.070, "tier": "Emerging", "lat": 9.0155, "lon": 7.6012},
            "Keffi GRA": {"base_price": 95_000_000, "yoy": 0.091, "cagr": 0.076, "yield": 0.071, "tier": "Emerging", "lat": 8.8486, "lon": 7.8735},
        },
    },
}

# Remaining Nigerian states to ensure full 36 States + FCT coverage
ADDITIONAL_STATES: List[Tuple[str, float, float, int]] = [
    ("Abia", 5.5320, 7.4860, 155_000_000),
    ("Adamawa", 9.2035, 12.4954, 135_000_000),
    ("Akwa Ibom", 5.0377, 7.9128, 220_000_000),
    ("Bauchi", 10.3158, 9.8442, 125_000_000),
    ("Bayelsa", 4.9267, 6.2676, 180_000_000),
    ("Benue", 7.7322, 8.5391, 130_000_000),
    ("Borno", 11.8333, 13.1500, 140_000_000),
    ("Cross River", 4.9517, 8.3220, 190_000_000),
    ("Ebonyi", 6.3249, 8.1137, 135_000_000),
    ("Ekiti", 7.6211, 5.2214, 125_000_000),
    ("Gombe", 10.2897, 11.1673, 120_000_000),
    ("Imo", 5.4836, 7.0333, 195_000_000),
    ("Jigawa", 11.7562, 9.3389, 105_000_000),
    ("Katsina", 12.9908, 7.6006, 125_000_000),
    ("Kebbi", 12.4539, 4.1975, 110_000_000),
    ("Kogi", 7.8023, 6.7333, 125_000_000),
    ("Kwara", 8.4966, 4.5421, 165_000_000),
    ("Niger", 9.6139, 6.5569, 135_000_000),
    ("Ondo", 7.2571, 5.2058, 155_000_000),
    ("Osun", 7.7827, 4.5418, 140_000_000),
    ("Plateau", 9.8965, 8.8583, 185_000_000),
    ("Sokoto", 13.0059, 5.2476, 130_000_000),
    ("Taraba", 8.8937, 11.3596, 115_000_000),
    ("Yobe", 11.7469, 11.9608, 105_000_000),
    ("Zamfara", 12.1704, 6.6642, 110_000_000),
]

for _st_name, _lat, _lon, _price in ADDITIONAL_STATES:
    if _st_name not in NIGERIA_MARKET_DATA:
        NIGERIA_MARKET_DATA[_st_name] = {
            "state_code": _st_name[:2].upper(),
            "lat": _lat,
            "lon": _lon,
            "areas": {
                f"{_st_name} Capital GRA": {
                    "base_price": _price,
                    "yoy": 0.088,
                    "cagr": 0.075,
                    "yield": 0.064,
                    "tier": "Emerging" if _price < 150_000_000 else "Secondary / Suburban",
                    "lat": _lat,
                    "lon": _lon,
                }
            },
        }


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS saved_analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            analysis_type TEXT NOT NULL,
            state TEXT NOT NULL,
            area TEXT NOT NULL,
            property_type TEXT NOT NULL,
            current_price REAL NOT NULL,
            projected_price REAL,
            total_growth REAL,
            target_year INTEGER,
            rental_yield REAL,
            market_tier TEXT,
            date_saved TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS market_overrides (
            state TEXT NOT NULL,
            area TEXT NOT NULL,
            base_price REAL NOT NULL,
            cagr REAL NOT NULL,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (state, area)
        )
        """
    )
    conn.commit()

    # Seed initial sample records only if table is empty so Saved Analysis is immediately functional
    cur.execute("SELECT COUNT(*) FROM saved_analyses")
    if cur.fetchone()[0] == 0:
        seed_rows = [
            ("Forecast", "FCT Abuja", "Asokoro", "Detached House", 820_000_000, 3_446_438_220, 320.3, 2040, 5.5, "Prime City Core", "02 Dec 2026"),
            ("Valuation", "Lagos", "Ikoyi", "Detached House", 1_050_000_000, None, None, None, 5.3, "Prime City Core", "01 Dec 2026"),
            ("Forecast", "FCT Abuja", "Maitama", "Detached House", 960_000_000, 3_321_456_780, 245.0, 2040, 5.6, "Prime City Core", "29 Nov 2026"),
            ("Valuation", "Lagos", "Banana Island", "Detached House", 2_721_112_540, None, None, None, 5.1, "Prime City Core", "28 Nov 2026"),
            ("Forecast", "Lagos", "Victoria Island", "Detached House", 1_120_540_000, 3_001_896_400, 168.1, 2035, 5.7, "Prime City Core", "27 Nov 2026"),
        ]
        cur.executemany(
            """
            INSERT INTO saved_analyses (
                analysis_type, state, area, property_type, current_price,
                projected_price, total_growth, target_year, rental_yield,
                market_tier, date_saved
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            seed_rows,
        )
        conn.commit()
    conn.close()


def get_states() -> List[str]:
    ordered_priority = ["FCT Abuja", "Lagos", "Rivers", "Oyo", "Kano", "Enugu", "Anambra", "Kaduna", "Ogun", "Delta", "Edo", "Nasarawa"]
    others = sorted([s for s in NIGERIA_MARKET_DATA.keys() if s not in ordered_priority])
    return ordered_priority + others


def get_areas_for_state(state: str) -> List[str]:
    state_obj = NIGERIA_MARKET_DATA.get(state, NIGERIA_MARKET_DATA["FCT Abuja"])
    return list(state_obj["areas"].keys())


def get_override(state: str, area: str) -> Optional[Tuple[float, float]]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT base_price, cagr FROM market_overrides WHERE state = ? AND area = ?", (state, area))
    row = cur.fetchone()
    conn.close()
    if row:
        return float(row["base_price"]), float(row["cagr"])
    return None


def upsert_market_override(state: str, area: str, base_price: float, cagr: float) -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO market_overrides (state, area, base_price, cagr, updated_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(state, area) DO UPDATE SET
            base_price = excluded.base_price,
            cagr = excluded.cagr,
            updated_at = excluded.updated_at
        """,
        (state, area, float(base_price), float(cagr), datetime.now().strftime("%Y-%m-%d %H:%M")),
    )
    conn.commit()
    conn.close()


def get_location_metrics(state: str, area: str, property_type: str = "Detached House") -> Dict:
    state_obj = NIGERIA_MARKET_DATA.get(state, NIGERIA_MARKET_DATA["FCT Abuja"])
    areas = state_obj["areas"]
    area_key = area if area in areas else next(iter(areas.keys()))
    info = areas[area_key].copy()

    override = get_override(state, area_key)
    base_price = override[0] if override else info["base_price"]
    cagr = override[1] if override else info["cagr"]

    multiplier = PROPERTY_TYPE_MULTIPLIERS.get(property_type, 1.0)
    estimated_price = round(base_price * multiplier)

    return {
        "state": state,
        "area": area_key,
        "property_type": property_type,
        "estimated_price": estimated_price,
        "yoy": info["yoy"],
        "cagr": cagr,
        "rental_yield": info["yield"],
        "market_tier": info["tier"],
        "confidence": "High" if state in ["FCT Abuja", "Lagos", "Rivers", "Oyo", "Enugu", "Kano"] else "Moderate-High",
        "lat": info["lat"],
        "lon": info["lon"],
    }


def get_top_growth_locations() -> List[Dict]:
    items = [
        {"rank": 1, "label": "Asokoro (FCT)", "state": "FCT Abuja", "area": "Asokoro", "price": 820_000_000, "yoy": 18.2},
        {"rank": 2, "label": "Ikoyi (Lagos)", "state": "Lagos", "area": "Ikoyi", "price": 1_050_000_000, "yoy": 16.9},
        {"rank": 3, "label": "Maitama (FCT)", "state": "FCT Abuja", "area": "Maitama", "price": 960_000_000, "yoy": 15.4},
        {"rank": 4, "label": "Banana Island (Lagos)", "state": "Lagos", "area": "Banana Island", "price": 2_721_112_540, "yoy": 14.7},
        {"rank": 5, "label": "Victoria Island (Lagos)", "state": "Lagos", "area": "Victoria Island", "price": 1_120_540_000, "yoy": 13.9},
    ]
    return items


def save_analysis(
    analysis_type: str,
    state: str,
    area: str,
    property_type: str,
    current_price: float,
    projected_price: Optional[float] = None,
    total_growth: Optional[float] = None,
    target_year: Optional[int] = None,
    rental_yield: float = 5.5,
    market_tier: str = "Prime City Core",
) -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO saved_analyses (
            analysis_type, state, area, property_type, current_price,
            projected_price, total_growth, target_year, rental_yield,
            market_tier, date_saved
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            analysis_type,
            state,
            area,
            property_type,
            float(current_price),
            float(projected_price) if projected_price is not None else None,
            float(total_growth) if total_growth is not None else None,
            int(target_year) if target_year is not None else None,
            float(rental_yield),
            market_tier,
            datetime.now().strftime("%d %b %Y"),
        ),
    )
    conn.commit()
    conn.close()


def fetch_saved_analyses() -> List[Dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM saved_analyses ORDER BY id DESC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def delete_saved_analysis(record_id: int) -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM saved_analyses WHERE id = ?", (int(record_id),))
    conn.commit()
    conn.close()