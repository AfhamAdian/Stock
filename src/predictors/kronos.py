"""Kronos predictor (pretrained, no training).

BD trades Sun-Thu, Kronos learned on Mon-Fri. So each date moves +1 day
before it goes to Kronos (Sun->Mon ... Thu->Fri). Kronos makes its time
features (weekday, day, month) from these timestamps.
"""
import sys

import pandas as pd
import torch

from config import KRONOS_CODE, MODELS_DIR

sys.path.insert(0, str(KRONOS_CODE))
from model import Kronos, KronosPredictor, KronosTokenizer  # noqa: E402

COLS = ["open", "high", "low", "close", "volume", "amount"]
SHIFT = pd.Timedelta(days=1)
TOKENIZER = {"mini": "Kronos-Tokenizer-2k", "small": "Kronos-Tokenizer-base", "base": "Kronos-Tokenizer-base"}
MAX_CONTEXT = {"mini": 2048, "small": 512, "base": 512}


class KronosForecaster:
    def __init__(self, size="small", samples=5, T=1.0, top_p=0.9, seed=42):
        self.name = f"kronos-{size}"
        self.params = {"model": f"Kronos-{size}", "tokenizer": TOKENIZER[size], "samples": samples,
                       "T": T, "top_p": top_p, "seed": seed, "seed_rule": "seed + today's date number",
                       "timestamp_rule": "BD date + 1 day"}
        self.samples, self.T, self.top_p, self.seed = samples, T, top_p, seed
        tokenizer = KronosTokenizer.from_pretrained(MODELS_DIR / TOKENIZER[size]).eval()
        model = Kronos.from_pretrained(MODELS_DIR / f"Kronos-{size}").eval()
        device = "cuda:0" if torch.cuda.is_available() else "cpu"
        self.model = KronosPredictor(model, tokenizer, device=device, max_context=MAX_CONTEXT[size])

    def predict(self, history, future_dates):
        today = history["date"].iloc[-1]
        torch.manual_seed(self.seed + today.toordinal())           # same input -> same paths
        x_ts = (history["date"] + SHIFT).reset_index(drop=True)
        y_ts = (pd.Series(future_dates) + SHIFT).reset_index(drop=True)
        x = history[COLS].reset_index(drop=True)

        # The same input `samples` times -> one separate path per copy.
        paths = self.model.predict_batch([x] * self.samples, [x_ts] * self.samples,
                                         [y_ts] * self.samples, pred_len=len(y_ts), T=self.T,
                                         top_k=0, top_p=self.top_p, sample_count=1, verbose=False)
        rows = []
        for s, p in enumerate(paths, start=1):
            p = p.reset_index(drop=True)
            p.insert(0, "sample", s)
            p.insert(1, "date", pd.Series(future_dates).values)
            rows.append(p)
        return pd.concat(rows, ignore_index=True)
