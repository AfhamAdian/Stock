"""Step 2: Clean the 100 copied CSV files.

Steps for each file:
    1. Lowercase column names. Parse dates.
    2. Remove rows with empty values.
    3. Remove duplicate dates. Sort by date.
    4. Remove rows with price <= 0 or volume < 0.
    5. Remove rows that are not DSE trading days (see data/dse_calendar.csv).
       Note: DSE opened on some Saturdays (2016, May 2025). These rows stay.
    6. Fix High/Low: high = max(open, high, low, close), low = min(...).
    7. Add amount = close x volume.

Output: data/top100_clean/<TICKER>.csv, data/preprocess_report.csv
"""
import pandas as pd

from config import CLEAN_DIR, DATA, RAW_DIR
from history import PRICE_COLS, load_calendar

CAL = set(load_calendar())


def clean(path):
    df = pd.read_csv(path)
    df.columns = [c.lower() for c in df.columns]
    df["date"] = pd.to_datetime(df["date"])
    rep = {"ticker": path.stem, "rows_in": len(df)}

    n = len(df); df = df.dropna();                           rep["empty"] = n - len(df)
    n = len(df); df = df.drop_duplicates("date", keep="last"); rep["duplicate"] = n - len(df)
    df = df.sort_values("date")
    p = ["open", "high", "low", "close"]
    n = len(df); df = df[(df[p] > 0).all(axis=1) & (df["volume"] >= 0)]; rep["bad_value"] = n - len(df)
    n = len(df); df = df[df["date"].isin(CAL)];                          rep["not_trading_day"] = n - len(df)

    hi, lo = df[p].max(axis=1), df[p].min(axis=1)
    rep["fixed_high_low"] = int(((df["high"] != hi) | (df["low"] != lo)).sum())
    df["high"], df["low"] = hi, lo

    df["amount"] = df["close"] * df["volume"]
    rep["rows_out"] = len(df)
    return df[["date"] + PRICE_COLS], rep


def main():
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    reports = []
    for path in sorted(RAW_DIR.glob("*.csv")):
        df, rep = clean(path)
        df.to_csv(CLEAN_DIR / path.name, index=False, date_format="%Y-%m-%d")
        reports.append(rep)
    r = pd.DataFrame(reports)
    r.to_csv(DATA / "preprocess_report.csv", index=False)
    print(f"Cleaned {len(r)} files. Removed/fixed rows in total:")
    print(r[["empty", "duplicate", "bad_value", "not_trading_day", "fixed_high_low"]].sum().to_string())


if __name__ == "__main__":
    main()
