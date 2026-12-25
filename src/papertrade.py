"""Paper trade one stock on one day, with any predictor.

Rule, on `day` after the market closes:
    1. Give the predictor the last `lookback` candles (up to and including `day`).
    2. Get the predicted close for the next `horizon` trading days.
    3. If the predicted return on the last day > min_ret: BUY at today's close.
    4. SELL at the close of the last day.
Fee: 0.4% on the buy and 0.4% on the sell. No slippage.
min_ret default = break-even after fees (about 0.8%).

Usage: python src/papertrade.py kronos-small BRACBANK 2025-12-31
"""
import sys

import pandas as pd

from config import BROKER_FEE, LOOKBACK, PRED_LEN
from history import get_history, load_clean, next_trading_days

FEE = BROKER_FEE
BREAK_EVEN = (1 + FEE) / (1 - FEE) - 1


def paper_trade(predictor, ticker, day, horizon=PRED_LEN, lookback=LOOKBACK,
                min_ret=BREAK_EVEN, skip_floor=True):
    """Return (trade, prediction). trade is a dict; prediction is the predictor's table (or None)."""
    day = pd.Timestamp(day)
    trade = {"ticker": ticker, "day": day.date(), "status": "ok"}

    history = get_history(ticker, day, lookback, alert=False)
    future = next_trading_days(day, horizon)
    floors = history.attrs["floor_regions"]
    trade["floor_in_history"] = bool(floors)
    if history.empty or history["date"].iloc[-1] != day:
        trade["status"] = "no data on day"
    elif len(history) < lookback:
        trade["status"] = "short history"
    elif skip_floor and floors:
        trade["status"] = "floor in history"
    elif len(future) < horizon:
        trade["status"] = "no future days"
    if trade["status"] != "ok":
        return trade, None

    pred = predictor.predict(history, future)
    pred_close = pred.groupby("date")["close"].mean().reindex(future.values)   # average of samples
    real_close = load_clean(ticker).set_index("date")["close"].reindex(future.values)
    today_close = history["close"].iloc[-1]
    exit_close = real_close.iloc[-1]

    pred_ret = pred_close.iloc[-1] / today_close - 1
    buy = bool(pred_ret > min_ret)
    real_ret = exit_close / today_close - 1
    net_ret = (exit_close * (1 - FEE)) / (today_close * (1 + FEE)) - 1 if buy else 0.0

    trade.update({
        "today_close": today_close,
        "exit_date": future.iloc[-1].date(),
        "pred_close": pred_close.iloc[-1],
        "exit_close": exit_close,
        "pred_ret": pred_ret,
        "real_ret": real_ret,
        "correct": (pred_ret > 0) == (real_ret > 0),
        "buy": buy,
        "net_ret": net_ret,
        "mape": ((pred_close - real_close).abs() / real_close).mean(),
    })
    if "sample" in pred:
        last = pred[pred["date"] == future.iloc[-1]]
        trade["samples"] = len(last)
        trade["paths_up"] = int((last["close"] > today_close).sum())
    if pd.isna(exit_close):
        trade["status"] = "no price on exit day"
    return trade, pred


if __name__ == "__main__":
    from predictors import get
    name, ticker, day = sys.argv[1:4]
    trade, pred = paper_trade(get(name), ticker, day)
    if pred is not None:
        print(pred.to_string(index=False), "\n")
    for k, v in trade.items():
        print(f"{k:>16}: {v}")
