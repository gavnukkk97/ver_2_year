"""Generate sample user base CSV for A/B recommendations demo."""

from __future__ import annotations

import numpy as np
import pandas as pd


def generate_sample_users(n: int = 500, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    ref = pd.Timestamp("2025-05-01")
    rows = []
    for i in range(n):
        segment_roll = rng.random()
        if segment_roll < 0.22:
            days_ago = int(rng.integers(91, 365))
            freq = float(rng.integers(1, 8))
            check = float(rng.uniform(500, 4000))
        elif segment_roll < 0.38:
            days_ago = int(rng.integers(31, 90))
            freq = float(rng.integers(2, 12))
            check = float(rng.uniform(800, 6000))
        elif segment_roll < 0.62:
            days_ago = int(rng.integers(0, 30))
            freq = float(rng.integers(8, 40))
            check = float(rng.uniform(3000, 15000))
        elif segment_roll < 0.78:
            days_ago = int(rng.integers(0, 45))
            freq = float(rng.integers(10, 50))
            check = float(rng.uniform(400, 2500))
        else:
            days_ago = int(rng.integers(0, 60))
            freq = float(rng.integers(1, 5))
            check = float(rng.uniform(600, 5000))
        rows.append(
            {
                "user_id": f"u_{i + 1:05d}",
                "last_purchase_date": (ref - pd.Timedelta(days=days_ago)).strftime("%Y-%m-%d"),
                "avg_check": round(check, 2),
                "frequency": freq,
            }
        )
    return pd.DataFrame(rows)
