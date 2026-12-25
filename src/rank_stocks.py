"""Step 1: Score all Equity stocks on liquidity. Select the top 100.

Output:
    data/dse_calendar.csv   all DSE trading days
    data/top100.csv         ranking table
    Top100.md               ranking table for reading
    data/top100_raw/        copy of the 100 CSV files (not changed)

Score (0-100), last 252 trading days up to the cutoff date:
    60% traded money (avg close x volume, percentile rank)
    20% days with trades (out of all market days)
    20% days with volume > 0
Filters: 500+ days of history, traded in the last 10 market days,
         no flat-price region of 10+ days in the last 6 months of the window.
"""
import shutil
import sys

import pandas as pd

from config import ADJUSTED_DIR, CALENDAR_FILE, DATA, METADATA, RANK_FILE, RAW_DIR, TOP100_MD
from history import find_floor_regions, test_weeks

WINDOW = 252
MIN_HISTORY = 500
MAX_FLAT_DAYS = 10
FLAT_CHECK_DAYS = 126   # check flat price only in the last 6 months (old floor periods do not count)
TOP_N = 100


def load(ticker):
    df = pd.read_csv(ADJUSTED_DIR / f"{ticker}.csv", parse_dates=["Date"])
    df.columns = [c.lower() for c in df.columns]
    return df.drop_duplicates("date").sort_values("date").reset_index(drop=True)


def build_calendar(data: dict) -> pd.Series:
    """A trading day is a day when 50 or more stocks have data."""
    counts = pd.concat([d["date"] for d in data.values()]).value_counts()
    cal = counts[counts >= 50].index.sort_values()
    pd.DataFrame({"date": cal.date}).to_csv(CALENDAR_FILE, index=False)
    return pd.Series(cal)


def main(cutoff=None):
    DATA.mkdir(exist_ok=True)
    meta = pd.read_csv(METADATA)
    tickers = meta.loc[meta["Instrument_Type"] == "Equity", "Ticker"].tolist()
    data = {t: load(t) for t in tickers if (ADJUSTED_DIR / f"{t}.csv").exists()}
    cal = build_calendar(data)

    # Use only data known before the test weeks (no look-ahead).
    cutoff = pd.Timestamp(cutoff) if cutoff else pd.Timestamp(test_weeks()[0])
    window = cal[cal <= cutoff].tail(WINDOW)
    w_start, last10 = window.iloc[0], window.iloc[-10]
    print(f"Window: {w_start.date()} to {cutoff.date()} ({len(window)} market days)")

    rows, dropped = [], {"history": 0, "inactive": 0, "flat": 0}
    for t, df in data.items():
        df = df[df["date"] <= cutoff]
        w = df[df["date"] >= w_start]
        if len(df) < MIN_HISTORY:
            dropped["history"] += 1; continue
        if w.empty or w["date"].max() < last10:
            dropped["inactive"] += 1; continue
        recent = w[w["date"] >= window.iloc[-FLAT_CHECK_DAYS]]
        flat = max((r["days"] for r in find_floor_regions(recent)), default=0)
        if flat >= MAX_FLAT_DAYS:
            dropped["flat"] += 1; continue
        value = (w["close"] * w["volume"])
        rows.append({
            "ticker": t,
            "avg_value_mbdt": value.sum() / len(window) / 1e6,   # missing days count as 0
            "trade_days_pct": len(w) / len(window) * 100,
            "nonzero_vol_pct": (w["volume"] > 0).mean() * 100,
            "history_days": len(df),
            "max_flat_days": flat,
        })

    r = pd.DataFrame(rows)
    r["score"] = (0.6 * r["avg_value_mbdt"].rank(pct=True) * 100
                  + 0.2 * r["trade_days_pct"]
                  + 0.2 * r["nonzero_vol_pct"])
    r = r.sort_values("score", ascending=False).head(TOP_N).reset_index(drop=True)
    r.insert(0, "rank", r.index + 1)
    r = r.round(2)
    r.to_csv(RANK_FILE, index=False)
    print(f"Equities: {len(data)}, dropped: {dropped}, passed: {len(rows)}, kept top {len(r)}")

    # Markdown
    with open(TOP100_MD, "w") as f:
        f.write("# Top 100 DSE Stocks (Liquidity Score)\n\n")
        f.write(f"- Data: Adjusted. Window: {w_start.date()} to {cutoff.date()} "
                f"({len(window)} market days).\n")
        f.write("- The window stops before the first test week. This prevents look-ahead.\n")
        f.write("- Score (0-100) = 60% traded money rank + 20% days with trades + 20% days with volume.\n")
        f.write(f"- Filters: {MIN_HISTORY}+ days of history, traded in the last 10 days, "
                f"no flat price for {MAX_FLAT_DAYS}+ days in the last 6 months.\n\n")
        f.write("| Rank | Ticker | Score | Avg daily value (M BDT) | Trade days % | "
                "Volume>0 % | History days | Max flat days |\n")
        f.write("|---:|---|---:|---:|---:|---:|---:|---:|\n")
        for x in r.itertuples():
            f.write(f"| {x.rank} | {x.ticker} | {x.score:.1f} | {x.avg_value_mbdt:,.1f} | "
                    f"{x.trade_days_pct:.1f} | {x.nonzero_vol_pct:.1f} | {x.history_days} | "
                    f"{x.max_flat_days} |\n")

    # Copy the CSV files (not changed)
    if RAW_DIR.exists():
        shutil.rmtree(RAW_DIR)
    RAW_DIR.mkdir(parents=True)
    for t in r["ticker"]:
        shutil.copy2(ADJUSTED_DIR / f"{t}.csv", RAW_DIR / f"{t}.csv")
    print(f"Wrote {TOP100_MD.name}, {RANK_FILE.name}, copied {len(r)} files to {RAW_DIR.name}/")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
