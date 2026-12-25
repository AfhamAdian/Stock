# Stock

## Goal

I will predict stock things with the Kronos model.

1. Take the most promising 100 stocks.
2. Give their history to Kronos.
3. Predict.
4. Match the prediction with real data.
5. Find if it made money.

For the first step, I take 10 stocks (by liquidity) and predict them.

## Status (2026-12-25)

| Step | Status |
|---|---|
| Select the top 100 stocks | Done. See `Top100.md` |
| Clean the data of the 100 stocks | Done. See `data/top100_clean/` |
| Benchmark on the top 10 stocks, 52 weeks | Done. See `Leaderboard.md` and `results/` |
| Test on 100 stocks | Not done |

**Result:** Kronos does not beat the "price stays the same" baseline on direction or price error.
Kronos-small made +0.46% per trade, but 64 trades are too few to trust this.

For the details and the next ideas, see `PROJECT.md`.

## Setup on a New Computer

You need `git` and [`uv`](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/AfhamAdian/Stock.git
cd Stock
./setup.sh
```

The repository contains the data, the code and the results.
`setup.sh` downloads the parts that are not in the repository: the Python packages, the Kronos code and the Kronos models.

To run the commands, see `PROJECT.md`.
