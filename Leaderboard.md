# Paper Trading Leaderboard

- Test set: top 10 stocks x 52 weeks (2025-01-09 to 2026-01-15). Tests with a floor in the history are skipped.
- Each test: 400 past candles -> predict 5 days.
- Buy at today's close if predicted return > 0.80% (break-even). Sell at the close of day 5.
- Fee 0.4% on each buy and sell. No slippage.
- `flat` = price stays the same (never buys). `always-up` = buys every test.

## All weeks

| predictor | tests | direction_acc_% | mape_% | trades | win_rate_% | avg_trade_ret_% | total_ret_% |
|---|---|---|---|---|---|---|---|
| kronos-small | 293 | 52.22 | 5.25 | 64 | 48.44 | 0.46 | 29.73 |
| kronos-base | 293 | 50.17 | 7.87 | 186 | 41.94 | -0.59 | -109.05 |
| always-up | 293 | 43.34 | 10.58 | 293 | 38.91 | -0.79 | -231.03 |
| flat | 293 | 56.66 | 3.13 | 0 | nan | nan | 0.0 |

## First half

| predictor | tests | direction_acc_% | mape_% | trades | win_rate_% | avg_trade_ret_% | total_ret_% |
|---|---|---|---|---|---|---|---|
| kronos-small | 104 | 51.92 | 6.03 | 22 | 54.55 | 1.06 | 23.42 |
| always-up | 104 | 46.15 | 9.95 | 104 | 44.23 | 0.17 | 17.56 |
| kronos-base | 104 | 46.15 | 8.51 | 81 | 44.44 | 0.16 | 13.25 |
| flat | 104 | 53.85 | 2.97 | 0 | nan | nan | 0.0 |

## Last half

| predictor | tests | direction_acc_% | mape_% | trades | win_rate_% | avg_trade_ret_% | total_ret_% |
|---|---|---|---|---|---|---|---|
| kronos-small | 189 | 52.38 | 4.83 | 42 | 45.24 | 0.15 | 6.31 |
| kronos-base | 189 | 52.38 | 7.53 | 105 | 40.0 | -1.16 | -122.3 |
| always-up | 189 | 41.8 | 10.92 | 189 | 35.98 | -1.32 | -248.59 |
| flat | 189 | 58.2 | 3.21 | 0 | nan | nan | 0.0 |

Total return = sum of trade returns. Trades can overlap, so this is not one account.
