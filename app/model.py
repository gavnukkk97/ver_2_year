"""Lightweight marketing mix model: log-log regression per channel + budget optimizer."""

from __future__ import annotations

import pickle
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

REQUIRED_COLUMNS = {"date", "channel", "audience", "spend"}
DEFAULT_MODEL_PATH = Path(__file__).resolve().parent.parent / "models" / "model.pkl"


def validate_and_prepare(df: pd.DataFrame) -> pd.DataFrame:
    missing = REQUIRED_COLUMNS - set(df.columns.str.lower())
    if missing:
        raise ValueError(f"В CSV отсутствуют колонки: {', '.join(sorted(missing))}")

    out = df.copy()
    out.columns = [c.lower().strip() for c in out.columns]
    out["date"] = pd.to_datetime(out["date"], errors="coerce")
    if out["date"].isna().any():
        raise ValueError("Колонка date содержит некорректные значения")
    out["channel"] = out["channel"].astype(str).str.strip().str.lower()
    out["audience"] = pd.to_numeric(out["audience"], errors="coerce")
    out["spend"] = pd.to_numeric(out["spend"], errors="coerce")
    if out[["audience", "spend"]].isna().any().any():
        raise ValueError("audience и spend должны быть числами")
    out = out[(out["spend"] > 0) & (out["audience"] > 0)]
    if out.empty:
        raise ValueError("Нет строк с положительными spend и audience")
    return out


def aggregate_weekly(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["period"] = df["date"].dt.to_period("W").dt.start_time
    return (
        df.groupby(["period", "channel"], as_index=False)
        .agg(audience=("audience", "sum"), spend=("spend", "sum"))
    )


class MarketingSplitModel:
    """Fits log(audience) ~ log(spend) + channel dummies; optimizes next-period split."""

    def __init__(
        self,
        min_share: float = 0.05,
        max_share: float = 0.55,
        recent_weeks: int = 12,
    ):
        self.min_share = min_share
        self.max_share = max_share
        self.recent_weeks = recent_weeks
        self.channels_: list[str] = []
        self.coef_: dict[str, float] = {}
        self.intercept_: float = 0.0
        self.global_elasticity_: float = 0.5
        self._ridge: Ridge | None = None

    def fit(self, df: pd.DataFrame) -> "MarketingSplitModel":
        prepared = validate_and_prepare(df)
        weekly = aggregate_weekly(prepared)
        self.channels_ = sorted(weekly["channel"].unique().tolist())

        log_spend = np.log1p(weekly["spend"].values)
        log_audience = np.log1p(weekly["audience"].values)
        channel_idx = {ch: i for i, ch in enumerate(self.channels_)}
        n = len(weekly)
        n_ch = len(self.channels_)
        X = np.zeros((n, n_ch + 1))
        X[:, 0] = log_spend
        for i, ch in enumerate(weekly["channel"]):
            if ch in channel_idx:
                X[i, 1 + channel_idx[ch]] = 1.0

        self._ridge = Ridge(alpha=1.0)
        self._ridge.fit(X, log_audience)
        self.global_elasticity_ = float(max(0.15, min(0.95, self._ridge.coef_[0])))
        self.intercept_ = float(self._ridge.intercept_)
        self.coef_ = {
            ch: float(self._ridge.coef_[1 + channel_idx[ch]]) for ch in self.channels_
        }
        return self

    def _recent_total_budget(self, df: pd.DataFrame) -> float:
        prepared = validate_and_prepare(df)
        weekly = aggregate_weekly(prepared)
        last_periods = sorted(weekly["period"].unique())[-self.recent_weeks :]
        recent = weekly[weekly["period"].isin(last_periods)]
        return float(recent["spend"].sum() / max(len(last_periods), 1))

    def _marginal_score(self, channel: str, budget: float) -> float:
        """Expected log-audience derivative proxy for channel at given budget."""
        elasticity = self.global_elasticity_
        bonus = self.coef_.get(channel, 0.0)
        return (budget ** (elasticity - 1)) * np.exp(bonus) if budget > 0 else 0.0

    def predict_split(
        self,
        df: pd.DataFrame,
        total_budget: float | None = None,
    ) -> dict:
        prepared = validate_and_prepare(df)
        if not self.channels_:
            self.fit(df)

        channels = sorted(prepared["channel"].unique().tolist())
        for ch in channels:
            if ch not in self.coef_:
                self.fit(prepared)
                break

        if total_budget is None:
            weekly = aggregate_weekly(prepared)
            last = weekly[weekly["period"] == weekly["period"].max()]
            total_budget = float(last["spend"].sum())
            if total_budget <= 0:
                total_budget = self._recent_total_budget(prepared)

        n = len(channels)
        min_s, max_s = self.min_share, self.max_share
        scores = np.array(
            [max(self._marginal_score(ch, total_budget / n), 1e-9) for ch in channels]
        )
        weights = scores / scores.sum()

        # Project onto feasible simplex with box constraints
        shares = self._optimize_shares(weights, min_s, max_s)
        splits = []
        for ch, share in zip(channels, shares):
            budget = total_budget * share
            expected = np.expm1(
                self.intercept_
                + self.global_elasticity_ * np.log1p(budget)
                + self.coef_.get(ch, 0.0)
            )
            splits.append(
                {
                    "channel": ch,
                    "budget": round(budget, 2),
                    "share": round(float(share), 4),
                    "expected_audience": round(float(expected), 2),
                }
            )

        weekly = aggregate_weekly(prepared)
        last_period = weekly["period"].max()
        next_period = (last_period + pd.Timedelta(weeks=1)).strftime("%Y-%m-%d")

        warning = None
        if len(weekly["period"].unique()) < 8:
            warning = "Мало исторических периодов (<8 недель) — результат ориентировочный"

        return {
            "next_period": next_period,
            "total_budget": round(total_budget, 2),
            "split": splits,
            "method": "log-log ridge + marginal ROI split",
            "warning": warning,
        }

    @staticmethod
    def _optimize_shares(
        weights: np.ndarray, min_s: float, max_s: float, iterations: int = 500
    ) -> np.ndarray:
        n = len(weights)
        shares = np.clip(weights, min_s, max_s)
        for _ in range(iterations):
            shares = shares / shares.sum()
            shares = np.clip(shares, min_s, max_s)
        diff = 1.0 - shares.sum()
        if abs(diff) > 1e-6:
            idx = np.argmax(shares)
            shares[idx] += diff
        return shares

    def save(self, path: Path | str = DEFAULT_MODEL_PATH) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump(self, f)

    @classmethod
    def load(cls, path: Path | str = DEFAULT_MODEL_PATH) -> "MarketingSplitModel":
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Модель не найдена: {path}. Запустите scripts/train.py")
        with open(path, "rb") as f:
            return pickle.load(f)
