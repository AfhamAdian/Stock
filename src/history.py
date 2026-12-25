"""Reusable functions: market calendar, history cut, floor check, Kronos time mapping.

Main function:
    get_history(ticker, as_of, n_candles=400)
        -> the last n_candles daily candles up to and including as_of.
"""
from functools import lru_cache

import pandas as pd

from config import CALENDAR_FILE, CLEAN_DIR, FLOOR_MIN_DAYS, LOOKBACK, N_TEST_WEEKS, PRED_LEN

PRICE_COLS = ["open", "high", "low", "close", "volume", "amount"]

# Approximate DSE floor-price periods (for information only; detection uses the data).
KNOWN_FLOOR_PERIODS = [
    ("2020-03-19", "2021-04-07"),
    ("2022-07-28", "2024-01-21"),
]

# BD trades Sun-Thu, China trades Mon-Fri. Move each date +1 day:
# Sun->Mon, Mon->Tue, Tue->Wed, Wed->Thu, Thu->Fri.
KRONOS_SHIFT = pd.Timedelta(days=1)


# ---------- Calendar ----------

def load_calendar() -> pd.Series:
    """All DSE trading days (sorted)."""
    return pd.to_datetime(pd.read_csv(CALENDAR_FILE)["date"])


def next_trading_days(as_of, n: int = PRED_LEN) -> pd.Series:
    """The next n DSE trading days after as_of (from the real calendar)."""
    cal = load_calendar()
    return cal[cal > pd.Timestamp(as_of)].head(n).reset_index(drop=True)


def future_bd_days(as_of, n: int = PRED_LEN) -> pd.Series:
    """The next n Sun-Thu days after as_of. Use for live prediction (holidays are unknown)."""
    days = pd.date_range(pd.Timestamp(as_of) + pd.Timedelta(days=1), periods=n * 3, freq="D")
    days = days[days.day_of_week.isin([6, 0, 1, 2, 3])]  # Sun, Mon, Tue, Wed, Thu
    return pd.Series(days[:n])


def test_weeks(n_weeks: int = N_TEST_WEEKS, pred_len: int = PRED_LEN) -> list:
    """'Today' dates for testing: the last trading day of each DSE week (Sun-Thu).
    Only weeks with pred_len real trading days after them are used."""
    cal = load_calendar()
    week = (cal + pd.Timedelta(days=1)).dt.to_period("W-SAT")  # week from Sun to Sat
    last_days = cal.groupby(week).max()
    usable = [d for d in last_days if (cal > d).sum() >= pred_len]
    return usable[-n_weeks:]


# ---------- Kronos time ----------

def to_kronos_time(dates) -> pd.Series:
    """Map BD dates to the timestamps that Kronos sees (Sun->Mon ... Thu->Fri)."""
    return pd.Series(pd.to_datetime(dates)).reset_index(drop=True) + KRONOS_SHIFT


def add_time_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Add the Kronos timestamp and the weekday names (BD and Kronos)."""
    out = df.copy()
    out["kronos_timestamp"] = to_kronos_time(out["date"]).values
    out["bd_weekday"] = out["date"].dt.day_name()
    out["kronos_weekday"] = out["kronos_timestamp"].dt.day_name()
    return out


# ---------- Floor check ----------

def find_floor_regions(df: pd.DataFrame, min_days: int = FLOOR_MIN_DAYS) -> list:
    """Find regions where the close stays the same for min_days or more trading days in a row.
    Returns a list of dicts: start, end, days, price."""
    same = df["close"].diff().eq(0)
    group = (~same).cumsum()          # a new group starts when the price changes
    regions = []
    for _, g in df.groupby(group):
        if len(g) >= min_days:
            regions.append({
                "start": g["date"].iloc[0].date(),
                "end": g["date"].iloc[-1].date(),
                "days": len(g),
                "price": float(g["close"].iloc[0]),
                # Floor = the price could not go lower: low == close on most days.
                "type": "floor" if (g["low"] >= g["close"] * 0.999).mean() >= 0.8 else "flat",
            })
    return regions


def floor_alert(ticker: str, regions: list) -> None:
    for r in regions:
        tag = "!! FLOOR ALERT" if r["type"] == "floor" else "!  flat price (not floor)"
        print(f"  {tag} {ticker}: {r['start']} to {r['end']} ({r['days']} days at {r['price']:.2f})")


def regions_text(regions: list) -> str:
    return "; ".join(f"{r['start']}..{r['end']} ({r['days']}d)" for r in regions)


# ---------- History ----------

@lru_cache(maxsize=None)
def _read_clean(ticker: str) -> pd.DataFrame:
    df = pd.read_csv(CLEAN_DIR / f"{ticker}.csv", parse_dates=["date"])
    return df.sort_values("date").reset_index(drop=True)


def load_clean(ticker: str) -> pd.DataFrame:
    return _read_clean(ticker).copy()


def get_history(ticker: str, as_of, n_candles: int = LOOKBACK,
                check_floor: bool = True, alert: bool = True) -> pd.DataFrame:
    """Return the last n_candles candles of ticker, up to and including as_of.
    It never returns data after as_of.
    Floor regions:      result.attrs["floor_regions"]
    Other flat regions: result.attrs["flat_regions"]"""
    df = load_clean(ticker)
    df = df[df["date"] <= pd.Timestamp(as_of)].tail(n_candles).reset_index(drop=True)

    if len(df) < n_candles:
        print(f"  ! {ticker}: only {len(df)} candles before {pd.Timestamp(as_of).date()} "
              f"(asked for {n_candles})")

    regions = find_floor_regions(df) if check_floor else []
    if regions and alert:
        floor_alert(ticker, regions)
    df.attrs["floor_regions"] = [r for r in regions if r["type"] == "floor"]
    df.attrs["flat_regions"] = [r for r in regions if r["type"] == "flat"]
    return df


if __name__ == "__main__":
    # Example: python src/history.py GP 2025-12-31 400
    import sys
    t, d = sys.argv[1], sys.argv[2]
    n = int(sys.argv[3]) if len(sys.argv) > 3 else LOOKBACK
    h = add_time_columns(get_history(t, d, n))
    print(h.head(3).to_string(), "\n...\n", h.tail(3).to_string())
