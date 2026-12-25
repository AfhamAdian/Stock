"""Benchmark: paper trade predictors on the same test set and compare them.

Test set: top N_STOCKS stocks x last N_TEST_WEEKS weeks ("today" = last trading day of each week).
Tests with a floor in the history are skipped.

Usage: python src/bench.py flat always-up kronos-small kronos-base

Output for each predictor: results/<predictor>/
    config.csv       all settings
    trades.csv       one row per test (also skipped ones, with status)
    predictions.csv  everything the predictor returned (every path)
    metrics.csv      all weeks, first half, last half
Then Leaderboard.md compares all predictors in results/.
"""
import sys
import time
from datetime import datetime

import pandas as pd

from config import (BROKER_FEE, LEADERBOARD_MD, LOOKBACK, N_STOCKS, PRED_LEN, RANK_FILE,
                    RESULTS_DIR)
from history import test_weeks
from papertrade import BREAK_EVEN, paper_trade
from predictors import get


def test_set():
    tickers = pd.read_csv(RANK_FILE)["ticker"].head(N_STOCKS)
    return [(t, d) for t in tickers for d in test_weeks()]


def metrics(t: pd.DataFrame) -> dict:
    ok = t[t["status"] == "ok"]
    buys = ok[ok["buy"].astype(bool)]
    return {
        "tests": len(ok),
        "direction_acc_%": ok["correct"].astype(bool).mean() * 100,
        "mape_%": ok["mape"].mean() * 100,
        "trades": len(buys),
        "win_rate_%": (buys["net_ret"] > 0).mean() * 100 if len(buys) else float("nan"),
        "avg_trade_ret_%": buys["net_ret"].mean() * 100 if len(buys) else float("nan"),
        "total_ret_%": buys["net_ret"].sum() * 100,
    }


def run(name):
    predictor = get(name)
    out = RESULTS_DIR / name
    out.mkdir(parents=True, exist_ok=True)
    start, t0 = datetime.now(), time.time()

    trades, preds = [], []
    for ticker, day in test_set():
        trade, pred = paper_trade(predictor, ticker, day)
        trades.append(trade)
        if pred is not None:
            pred.insert(0, "ticker", ticker); pred.insert(1, "day", day.date())
            preds.append(pred)
    t = pd.DataFrame(trades)
    half = test_weeks()[len(test_weeks()) // 2 - 1].date()
    t["period"] = (t["day"] > half).map({False: "first half", True: "last half"})

    t.to_csv(out / "trades.csv", index=False)
    pd.concat(preds).to_csv(out / "predictions.csv", index=False)
    rows = [{"period": "all weeks", **metrics(t)}] + \
           [{"period": k, **metrics(g)} for k, g in t.groupby("period")]
    m = pd.DataFrame(rows).round(2)
    m.insert(0, "predictor", name)
    m.to_csv(out / "metrics.csv", index=False)

    config = {"predictor": name, "horizon": PRED_LEN, "lookback": LOOKBACK,
              "broker_fee_each_side": BROKER_FEE, "min_ret": round(BREAK_EVEN, 5),
              "stocks": N_STOCKS, "weeks": len(test_weeks()),
              "first_day": test_weeks()[0].date(), "last_day": test_weeks()[-1].date(),
              "skipped": int((t["status"] != "ok").sum()),
              "start": start.isoformat(timespec="seconds"), "seconds": round(time.time() - t0, 1),
              **getattr(predictor, "params", {})}
    pd.DataFrame(config.items(), columns=["key", "value"]).to_csv(out / "config.csv", index=False)
    print(f"{name}: {len(t)} tests, {config['skipped']} skipped, {config['seconds']} s")


def leaderboard():
    m = pd.concat(pd.read_csv(f) for f in sorted(RESULTS_DIR.glob("*/metrics.csv")))
    cfg = pd.read_csv(next(RESULTS_DIR.glob("*/config.csv"))).set_index("key")["value"]
    with open(LEADERBOARD_MD, "w") as f:
        f.write("# Paper Trading Leaderboard\n\n")
        f.write(f"- Test set: top {cfg['stocks']} stocks x {cfg['weeks']} weeks "
                f"({cfg['first_day']} to {cfg['last_day']}). Tests with a floor in the history are skipped.\n")
        f.write(f"- Each test: {cfg['lookback']} past candles -> predict {cfg['horizon']} days.\n")
        f.write(f"- Buy at today's close if predicted return > {float(cfg['min_ret']):.2%} (break-even). "
                f"Sell at the close of day {cfg['horizon']}.\n")
        f.write(f"- Fee {float(cfg['broker_fee_each_side']):.1%} on each buy and sell. No slippage.\n")
        f.write("- `flat` = price stays the same (never buys). `always-up` = buys every test.\n\n")
        for period, g in m.groupby("period", sort=False):
            g = g.drop(columns="period").sort_values("avg_trade_ret_%", ascending=False)
            f.write(f"## {period.capitalize()}\n\n")
            f.write("| " + " | ".join(g.columns) + " |\n|" + "---|" * len(g.columns) + "\n")
            for r in g.itertuples(index=False):
                f.write("| " + " | ".join(str(v) for v in r) + " |\n")
            f.write("\n")
        f.write("Total return = sum of trade returns. Trades can overlap, so this is not one account.\n")
    print(f"Wrote {LEADERBOARD_MD}")


if __name__ == "__main__":
    for name in sys.argv[1:]:
        run(name)
    leaderboard()
