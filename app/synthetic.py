"""Generate synthetic marketing history with adstock-like carryover and saturation."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

CHANNELS = ["context", "social", "influencers", "seo"]
AUDIENCE_SCALE = 100  # приводим к реалистичным объёмам (тыс. пользователей)

CHANNEL_PARAMS = {
    "context": {"base_roi": 0.12, "saturation": 0.55, "adstock": 0.25},
    "social": {"base_roi": 0.09, "saturation": 0.45, "adstock": 0.35},
    "influencers": {"base_roi": 0.07, "saturation": 0.40, "adstock": 0.15},
    "seo": {"base_roi": 0.05, "saturation": 0.30, "adstock": 0.50},
}


def _saturated_response(spend: float, base_roi: float, saturation: float) -> float:
    """Diminishing returns: audience ~ spend^saturation * base_roi."""
    return base_roi * (max(spend, 1.0) ** saturation)


def generate_synthetic_history(
    n_weeks: int = 52,
    seed: int = 42,
    start_date: str = "2024-01-01",
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    periods = pd.date_range(start=start_date, periods=n_weeks, freq="W-MON")
    rows: list[dict] = []

    base_budgets = {
        "context": 180_000,
        "social": 120_000,
        "influencers": 80_000,
        "seo": 50_000,
    }
    carryover: dict[str, float] = {ch: 0.0 for ch in CHANNELS}

    for i, period in enumerate(periods):
        season = 1.0 + 0.15 * np.sin(2 * np.pi * i / 52)
        for channel in CHANNELS:
            params = CHANNEL_PARAMS[channel]
            spend = base_budgets[channel] * season * rng.uniform(0.85, 1.15)
            carryover[channel] = (
                params["adstock"] * carryover[channel]
                + (1 - params["adstock"]) * spend
            )
            effective_spend = carryover[channel]
            audience = _saturated_response(
                effective_spend, params["base_roi"], params["saturation"]
            )
            audience *= rng.lognormal(0, 0.08) * AUDIENCE_SCALE
            rows.append(
                {
                    "date": period.date().isoformat(),
                    "channel": channel,
                    "audience": round(float(audience), 2),
                    "spend": round(float(spend), 2),
                }
            )

    return pd.DataFrame(rows)


def save_synthetic_csv(path: str, **kwargs) -> pd.DataFrame:
    df = generate_synthetic_history(**kwargs)
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    return df
