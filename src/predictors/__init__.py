"""Predictors. Every predictor has the same interface:

    class MyPredictor:
        name = "my-predictor"
        params = {...}                      # optional: settings to save with the results

        def predict(self, history, future_dates) -> pd.DataFrame:
            history:      past candles, oldest first. The last row is "today".
                          Columns: date, open, high, low, close, volume, amount
            future_dates: pd.Series of the trading days to predict.
            Return:       one row per future date, with columns `date` and `close`.
                          Other columns are optional (open, high, ...).
                          For many paths: add a `sample` column (rows = samples x days).
                          The paper trader uses the average close of the samples.

To add a predictor: write a new file in this folder, then add one line to get().
"""


def get(name: str):
    if name == "flat":
        from .baselines import Flat
        return Flat()
    if name == "always-up":
        from .baselines import AlwaysUp
        return AlwaysUp()
    if name.startswith("kronos-"):                  # kronos-mini, kronos-small, kronos-base
        from .kronos import KronosForecaster
        return KronosForecaster(size=name.split("-", 1)[1])
    raise ValueError(f"Unknown predictor: {name}")
