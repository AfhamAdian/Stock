# Project Summary — DSE Stock Prediction + Paper Trading

## Goal

Predict Dhaka Stock Exchange (DSE) stocks and check whether the predictions make money.
First predictor: **Kronos** (pretrained time-series model). The paper-trading benchmark
works with **any** predictor, so other models can be tested the same way.

## Pipeline

1. **Rank** all equities by liquidity. Select the top 100. → `Top100.md`
2. **Clean** the 100 CSV files.
3. **Paper trade** each predictor on the same test set. → `results/`, `Leaderboard.md`

## Folders

```
Stock/
  PROJECT.md              this file
  Pipeline.md             first plan (inputs, metrics)
  Top100.md               top 100 stocks with score
  Leaderboard.md          benchmark results, all predictors
  Readme.md               goal, status, setup on a new computer
  setup.sh                downloads .venv, external/ and models/
  requirements.txt        Python package versions
  Agents.md               reply style: ASD-STE100, simple, beginner friendly
  Dhaka Stock Exchange End-of-Day Financial Dataset/   raw data (do not change)
  data/
    dse_calendar.csv      all DSE trading days
    top100.csv            ranking table
    top100_raw/           100 copied CSV files (not changed)
    top100_clean/         100 cleaned CSV files: date, open, high, low, close, volume, amount
  src/
    config.py             all paths and settings
    history.py            data access: get_history(), calendar, test weeks, floor check
    rank_stocks.py        step 1
    preprocess.py         step 2
    papertrade.py         paper trade 1 stock on 1 day (any predictor)
    bench.py              run predictors on the test set, write results + Leaderboard.md
    predictors/
      __init__.py         predictor interface + get(name)
      baselines.py        flat, always-up
      kronos.py           kronos-mini / kronos-small / kronos-base
  results/<predictor>/    config.csv, trades.csv, predictions.csv (every path), metrics.csv
  external/Kronos/        git clone of github.com/shiyu-coder/Kronos
  models/                 Kronos-small, Kronos-base, Kronos-Tokenizer-base (from Hugging Face)
  .venv/                  Python (uv): pandas, numpy, torch, einops, huggingface_hub, safetensors
```

## Data

- Adjusted daily candles. The data ends on **2026-01-22**.
- DSE trades **Sun–Thu**. It also traded on some Saturdays (2016, May 2025). These rows are kept.
- `amount = close × volume`.
- **Floor price:** DSE had floor prices (about Mar 2020 – Apr 2021 and Jul 2022 – early 2024).
  A floor region = the same close for 5+ days and Low = Close on 80%+ of those days.
  A flat close where the price went lower is only a "flat" note, not a floor.

## Top 100 Ranking

- Window: the 252 trading days before the first test week (no look-ahead).
- Score = 60% traded-money rank + 20% days with trades + 20% days with volume.
- Filters: 500+ days of history, traded in the last 10 days, no flat price for 10+ days in the last 6 months.

## Test (Benchmark)

- **Stocks:** top 10 from `data/top100.csv`.
- **Days:** the last trading day of each week, for 52 weeks (2025-01-09 to 2026-01-15).
- **Input:** the 400 candles up to and including that day (`get_history`). The lookback must be 400 or more.
- **Skip:** a test is skipped if its 400 candles have a floor region (219 of 520). 293 tests are used.
- **Predict:** the next 5 trading days.
- **Trade rule:** buy at today's close if the predicted day-5 return > 0.80% (break-even after fees).
  Sell at the close of day 5.
- **Fee:** 0.4% on each buy and each sell. No slippage.
- **Metrics:** direction accuracy, MAPE, number of trades, win rate, average trade return, total return.
  Results are also split into the first half and the last half of the weeks.
  Choose settings on the first half. Confirm on the last half.
- **Baselines:** `flat` (price stays the same, never buys) and `always-up` (buys every test).

## Kronos Settings

- Models: Kronos-small (24.7M) and Kronos-base (102.3M), context 512. Inference only, no training.
- 5 paths per test (`samples=5`). The prediction = the average close of the paths.
- T = 1.0, top_p = 0.9, seed = 42 + date number (the same run gives the same result).
- Day mapping in `predictors/kronos.py`: BD date + 1 day (Sun→Mon … Thu→Fri).

## Commands

```bash
.venv/bin/python src/rank_stocks.py                     # step 1
.venv/bin/python src/preprocess.py                      # step 2
.venv/bin/python src/bench.py flat always-up kronos-small kronos-base   # benchmark
.venv/bin/python src/papertrade.py kronos-small BRACBANK 2025-12-30     # one trade
```

```python
import sys; sys.path.insert(0, "src")
from history import get_history
x = get_history("BRACBANK", "2025-12-30", n_candles=400)   # floor info: x.attrs["floor_regions"]
```

## Add a New Predictor

1. Make `src/predictors/my_model.py` with a class that has `name` and
   `predict(history, future_dates) -> DataFrame[date, close]` (add a `sample` column for many paths).
2. Add one line to `get()` in `src/predictors/__init__.py`.
3. Run `.venv/bin/python src/bench.py my-model`. It is added to `Leaderboard.md`.

## Results So Far (all weeks, 293 tests)

| Predictor | Direction | MAPE | Trades | Win rate | Avg trade |
|---|---|---|---|---|---|
| kronos-small | 52.2% | 5.3% | 64 | 48.4% | +0.46% |
| kronos-base | 50.2% | 7.9% | 186 | 41.9% | −0.59% |
| always-up | 43.3% | — | 293 | 38.9% | −0.79% |
| flat | 56.7% | 3.1% | 0 | — | — |

- Kronos is worse than `flat` on direction and price error.
- Kronos-small is positive per trade, but with 64 trades the uncertainty (±0.65%) is larger than the result.
- The market went down in about 57% of the test weeks.

## Ideas Not Done Yet

- Buy only when all 5 paths go up (use `paths_up` in `trades.csv`).
- Test without the day mapping.
- Fine-tune Kronos on DSE data (`external/Kronos/finetune_csv/`).
- More stocks (top 100) for more tests.
