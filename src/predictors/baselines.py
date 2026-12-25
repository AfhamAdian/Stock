"""Simple baselines. A real predictor must beat these."""
import pandas as pd


class Flat:
    """Price stays the same as today. It never buys. Its error is the 'naive' error."""
    name = "flat"

    def predict(self, history, future_dates):
        return pd.DataFrame({"date": future_dates, "close": history["close"].iloc[-1]})


class AlwaysUp:
    """Predicts +10% every time, so it always buys. This is the market baseline."""
    name = "always-up"

    def predict(self, history, future_dates):
        return pd.DataFrame({"date": future_dates, "close": history["close"].iloc[-1] * 1.10})
