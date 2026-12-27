"""Bonus 2: forecast night orders for the 28 nights after the data ends.

Only 56 nights of history exist, so the candidates are deliberately simple. Each one is tested on
nights it has not seen (rolling-origin backtest) and the lowest error wins.
"""
import numpy as np
import pandas as pd

HORIZON = 28
ORIGINS = (28, 35, 42)        # train on the first n nights, forecast what follows
ALPHAS = np.arange(0.05, 1.0, 0.05)


def same_weekday_last_week(y, h):
    return np.resize(y[-7:], h)


def mean_last_14(y, h):
    return np.full(h, y[-14:].mean())


def weekday_mean_4_weeks(y, h):
    return np.resize(y[-28:].reshape(4, 7).mean(axis=0), h)


def exponential_smoothing(y, h):
    """Flat forecast. The smoothing weight is the one with the smallest one-step error in training."""
    def run(alpha):
        level, error = y[0], 0.0
        for value in y[1:]:
            error += (value - level) ** 2
            level += alpha * (value - level)
        return error, level

    return np.full(h, min(run(a) for a in ALPHAS)[1])


def linear_trend(y, h):
    slope, start = np.polyfit(np.arange(len(y)), y, 1)
    return start + slope * np.arange(len(y), len(y) + h)


MODELS = {"Same weekday last week": same_weekday_last_week, "Mean of last 14 nights": mean_last_14,
          "Weekday mean, last 4 weeks": weekday_mean_4_weeks,
          "Exponential smoothing": exponential_smoothing, "Linear trend": linear_trend}


def backtest(y):
    rows, ratios = [], {}
    for name, model in MODELS.items():
        actual, predicted = [], []
        for origin in ORIGINS:
            h = min(HORIZON, len(y) - origin)
            actual.append(y[origin:origin + h])
            predicted.append(model(y[:origin], h))
        a, p = np.concatenate(actual), np.concatenate(predicted)
        rows.append({"model": name, "mae": np.abs(a - p).mean(),
                     "wape_pct": 100 * np.abs(a - p).sum() / a.sum(), "bias": (p - a).mean()})
        ratios[name] = a / p
    return pd.DataFrame(rows).sort_values("mae").reset_index(drop=True), ratios


def daily_night_orders(orders):
    night = orders[orders.is_night]
    series = night.groupby(["order_date", "city"], observed=True).size().unstack(fill_value=0)
    dates = pd.date_range(series.index.min(), series.index.max(), freq="D")
    return series.reindex(dates, fill_value=0)


def build(orders, store_nights):
    by_city = daily_night_orders(orders)
    total = by_city.sum(axis=1).to_numpy(float)
    scores, ratios = backtest(total)
    best = scores.model[0]
    model = MODELS[best]

    point = model(total, HORIZON)
    low, high = np.quantile(ratios[best], [0.1, 0.9])          # 80% range from past errors
    dates = pd.date_range(by_city.index[-1] + pd.Timedelta(days=1), periods=HORIZON, freq="D")
    daily = pd.DataFrame({"date": dates, "forecast": point, "low": point * low, "high": point * high})

    # City forecasts are scaled so that they add up to the total
    cities = pd.DataFrame({c: model(by_city[c].to_numpy(float), HORIZON) for c in by_city})
    cities = cities.mul(point / cities.sum(axis=1), axis=0)
    stores = store_nights.groupby("city").store_id.nunique()
    city = pd.DataFrame({"city": cities.columns,
                         "night_orders_28_days": cities.sum().to_numpy(),
                         "night_stores": stores.reindex(cities.columns).to_numpy()})
    city["orders_per_store_night"] = city.night_orders_28_days / city.night_stores / HORIZON
    # Each city earns a different amount per order, so each has its own break-even
    night = orders[orders.is_night]
    earned = (night.contribution + night.store_cost).groupby(night.city, observed=True).mean()
    cost = store_nights.groupby("city").store_cost.mean()
    city["needed_to_break_even"] = (cost / earned).reindex(cities.columns).to_numpy()

    history = pd.DataFrame({"date": by_city.index, "night_orders": total})
    return {"forecast_models": scores, "forecast_daily": daily, "forecast_city": city,
            "forecast_history": history}
