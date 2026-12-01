from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "property_advisor.db"

DEFAULT_SETTINGS = {
    "app_name": "WEST REALTY",
    "app_sub": "PROPERTY INTELLIGENCE",
    "operator_name": "Market Moderator",
    "operator_role": "Property Intelligence Lead",
    "default_target_year": 2030,
    "reachability_ceiling": 10_000_000_000.0,
    "market_regime": "Expansion Cycle (Rising Demand & Cost Pressure)",
    "cycle_volatility": 0.018,
}


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    cols = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                location TEXT NOT NULL,
                tier TEXT NOT NULL,
                property_type TEXT NOT NULL,
                current_price REAL NOT NULL,
                target_year INTEGER NOT NULL,
                projected_base REAL NOT NULL,
                direction TEXT NOT NULL,
                timing_signal TEXT NOT NULL DEFAULT 'EVALUATE'
            )
            """
        )
        _ensure_column(conn, "saved_analyses", "timing_signal", "TEXT NOT NULL DEFAULT 'EVALUATE'")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS moderator_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recorded_at TEXT NOT NULL,
                snapshot_key TEXT NOT NULL,
                location TEXT NOT NULL,
                tier TEXT NOT NULL,
                property_type TEXT NOT NULL,
                target_year INTEGER NOT NULL,
                auto_price REAL NOT NULL,
                projected_price REAL NOT NULL,
                direction TEXT NOT NULL,
                market_change TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS market_overrides (
                location_key TEXT PRIMARY KEY,
                state_name TEXT NOT NULL,
                area_name TEXT NOT NULL,
                base_price REAL NOT NULL,
                base_cagr REAL NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS app_settings (
                setting_key TEXT PRIMARY KEY,
                setting_value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS model_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trained_at TEXT NOT NULL,
                model_name TEXT NOT NULL,
                rows_used INTEGER NOT NULL,
                r2_score REAL NOT NULL,
                mae_naira REAL NOT NULL,
                notes TEXT NOT NULL
            )
            """
        )
        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        for key, val in DEFAULT_SETTINGS.items():
            conn.execute(
                """
                INSERT OR IGNORE INTO app_settings (setting_key, setting_value, updated_at)
                VALUES (?, ?, ?)
                """,
                (key, json.dumps(val), now_iso),
            )
        conn.commit()


def fetch_app_settings() -> dict:
    init_db()
    settings = dict(DEFAULT_SETTINGS)
    with get_connection() as conn:
        rows = conn.execute("SELECT setting_key, setting_value FROM app_settings").fetchall()
    for row in rows:
        try:
            settings[row["setting_key"]] = json.loads(row["setting_value"])
        except Exception:
            settings[row["setting_key"]] = row["setting_value"]
    return settings


def save_app_settings(updates: dict) -> None:
    init_db()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with get_connection() as conn:
        for key, val in updates.items():
            conn.execute(
                """
                INSERT INTO app_settings (setting_key, setting_value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(setting_key) DO UPDATE SET
                    setting_value = excluded.setting_value,
                    updated_at = excluded.updated_at
                """,
                (key, json.dumps(val), now_iso),
            )
        conn.commit()


def save_analysis_record(record: dict) -> None:
    init_db()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO saved_analyses (
                created_at, location, tier, property_type,
                current_price, target_year, projected_base, direction, timing_signal
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                now_iso,
                record["Location"],
                record["Tier"],
                record["Property Type"],
                float(record["Current Price (Auto)"]),
                int(record["Target Year"]),
                float(record["Projected Base"]),
                record["Direction"],
                record.get("Timing Signal", "EVALUATE"),
            ),
        )
        conn.commit()


def fetch_saved_analyses() -> pd.DataFrame:
    init_db()
    with get_connection() as conn:
        return pd.read_sql_query(
            """
            SELECT
                created_at AS "Saved At",
                location AS "Location",
                tier AS "Tier",
                property_type AS "Property Type",
                current_price AS "Current Price (Auto)",
                target_year AS "Target Year",
                projected_base AS "Projected Base",
                direction AS "Direction",
                timing_signal AS "Timing Signal"
            FROM saved_analyses
            ORDER BY id DESC
            """,
            conn,
        )


def clear_saved_analyses_db() -> None:
    init_db()
    with get_connection() as conn:
        conn.execute("DELETE FROM saved_analyses")
        conn.commit()


def log_moderator_change_if_new(entry: dict) -> bool:
    init_db()
    with get_connection() as conn:
        last_row = conn.execute(
            "SELECT snapshot_key, projected_price FROM moderator_logs ORDER BY id DESC LIMIT 1"
        ).fetchone()

        if last_row and last_row["snapshot_key"] == entry["snapshot_key"]:
            return False

        if last_row and float(last_row["projected_price"]) > 0:
            prev_price = float(last_row["projected_price"])
            shift_pct = ((float(entry["projected_price"]) - prev_price) / prev_price) * 100.0
            if shift_pct > 0.5:
                market_change = f"SHIFT UP ({shift_pct:+.1f}%)"
            elif shift_pct < -0.5:
                market_change = f"SHIFT DOWN ({shift_pct:+.1f}%)"
            else:
                market_change = "STEADY (0.0%)"
        else:
            market_change = f"ACTIVE ({entry['direction']})"

        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        conn.execute(
            """
            INSERT INTO moderator_logs (
                recorded_at, snapshot_key, location, tier, property_type,
                target_year, auto_price, projected_price, direction, market_change
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                now_iso,
                entry["snapshot_key"],
                entry["location"],
                entry["tier"],
                entry["property_type"],
                int(entry["target_year"]),
                float(entry["auto_price"]),
                float(entry["projected_price"]),
                entry["direction"],
                market_change,
            ),
        )
        conn.commit()
        return True


def fetch_moderator_logs(limit: int = 50) -> pd.DataFrame:
    init_db()
    with get_connection() as conn:
        return pd.read_sql_query(
            """
            SELECT
                recorded_at AS "Timestamp",
                location AS "Location",
                tier AS "Tier",
                property_type AS "Property",
                target_year AS "Target Year",
                auto_price AS "Auto Price Today",
                projected_price AS "Projected Value",
                direction AS "Direction",
                market_change AS "Market Change"
            FROM moderator_logs
            ORDER BY id DESC
            LIMIT ?
            """,
            conn,
            params=(int(limit),),
        )


def upsert_market_override(state_name: str, area_name: str, base_price: float, base_cagr: float) -> None:
    init_db()
    key = f"{state_name.strip().lower()}::{area_name.strip().lower()}"
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO market_overrides (location_key, state_name, area_name, base_price, base_cagr, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(location_key) DO UPDATE SET
                base_price = excluded.base_price,
                base_cagr = excluded.base_cagr,
                updated_at = excluded.updated_at
            """,
            (key, state_name.strip(), area_name.strip(), float(base_price), float(base_cagr), now_iso),
        )
        conn.commit()


def fetch_market_overrides() -> dict:
    init_db()
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT location_key, state_name, area_name, base_price, base_cagr, updated_at FROM market_overrides"
        ).fetchall()
    return {
        row["location_key"]: {
            "state_name": row["state_name"],
            "area_name": row["area_name"],
            "base_price": float(row["base_price"]),
            "base_cagr": float(row["base_cagr"]),
            "updated_at": row["updated_at"],
        }
        for row in rows
    }


def record_model_run(model_name: str, rows_used: int, r2_score: float, mae_naira: float, notes: str) -> None:
    init_db()
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO model_runs (trained_at, model_name, rows_used, r2_score, mae_naira, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (now_iso, model_name, int(rows_used), float(r2_score), float(mae_naira), notes),
        )
        conn.commit()


def fetch_model_runs(limit: int = 10) -> pd.DataFrame:
    init_db()
    with get_connection() as conn:
        return pd.read_sql_query(
            """
            SELECT
                trained_at AS "Trained At",
                model_name AS "Model",
                rows_used AS "Rows",
                ROUND(r2_score, 3) AS "R2 Score",
                ROUND(mae_naira, 0) AS "MAE (Naira)",
                notes AS "Details"
            FROM model_runs
            ORDER BY id DESC
            LIMIT ?
            """,
            conn,
            params=(int(limit),),
        )