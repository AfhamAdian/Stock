# Kronos Pipeline (Step 1: 10 Stocks)

## 1. Inputs to Kronos

| Input | What it is | Our value |
|---|---|---|
| `df` | Past daily data: `open`, `high`, `low`, `close`, `volume`, `amount` | From the Adjusted data folder |
| `amount` | Traded money per day | Calculate: `close × volume` |
| `x_timestamp` | Dates of the past data | The `Date` column |
| `y_timestamp` | Dates to predict | The next 5 trading days |
| `lookback` | Number of past days to give | 400 (maximum is 512) |
| `pred_len` | Number of days to predict | 5 |
| `T`, `top_p`, `sample_count` | Settings for randomness | 1.0, 0.9, 5 |

## 2. Pipeline

1. **Load** the CSV files from `Company Separated Adjusted Data`.
2. **Remove** indexes (`00DS...`), bonds (`TB...`) and mutual funds.
3. **Select** 10 stocks. Use the highest average `close × volume` for the last 60 days.
4. **Select** test dates. Use one date each week for the last year.
5. **For each stock and test date:**
   1. Give Kronos the 400 days before the test date. Do not give data after the test date.
   2. Get the prediction for the next 5 days.
   3. Get the real data for the same 5 days.
6. **Save** all results in one table.

## 3. Output

Kronos gives a table for the next 5 days. The table has `open`, `high`, `low`, `close`, `volume`, `amount`.

We use only the predicted `close` on day 5.

## 4. Money Rule (Buy Only)

- If predicted day-5 close > today close: **buy** today. **Sell** on day 5.
- If not: do nothing.
- Subtract the trading cost. Use 0.5% for each buy and sell together.

## 5. How to Measure

| Metric | Meaning | Good if |
|---|---|---|
| Direction accuracy | Percent of correct up/down predictions | More than 55% |
| MAPE | Average error of the predicted close, in percent | Less than the naive error* |
| Win rate | Percent of trades that made money | More than 50% |
| Total return | Money made by all trades, after cost | More than buy-and-hold |

\* **Naive error:** the error if you predict "price stays the same as today".

## 6. Result

- **Good:** All four metrics pass. Then go to 100 stocks.
- **Bad:** Kronos does not beat "price stays the same" or buy-and-hold. Then stop or change the settings.

## 7. How to Run

See `PROJECT.md`. It has the folder layout, the commands, and the test rules.

(Old 16-week example, before the change to 52 weeks:)

Today	Kronos input	Test (real 5 days)
2025-09-30	2024-01-17 → 2025-09-30	2025-10-05 → 2025-10-09
2025-11-13	2024-03-03 → 2025-11-13	2025-11-16 → 2025-11-20
2026-01-15	2024-05-12 → 2026-01-15	2026-01-18 → 2026-01-22