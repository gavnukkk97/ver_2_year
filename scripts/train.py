#!/usr/bin/env python3
"""Generate synthetic data and train the marketing split model."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.model import MarketingSplitModel, DEFAULT_MODEL_PATH
from app.synthetic import save_synthetic_csv

DATA_PATH = ROOT / "data" / "synthetic.csv"


def main() -> None:
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

    print("Generating synthetic data...")
    df = save_synthetic_csv(str(DATA_PATH), n_weeks=52, seed=42)
    print(f"  Saved {len(df)} rows -> {DATA_PATH}")

    print("Training model...")
    model = MarketingSplitModel()
    model.fit(df)
    model.save(DEFAULT_MODEL_PATH)
    print(f"  Model saved -> {DEFAULT_MODEL_PATH}")
    print(f"  Channels: {model.channels_}")

    result = model.predict_split(df)
    print("\nExample split for next period:")
    print(f"  Period: {result['next_period']}")
    print(f"  Total budget: {result['total_budget']:,.0f}")
    for row in result["split"]:
        print(
            f"    {row['channel']:12} {row['share']*100:5.1f}%  "
            f"{row['budget']:>12,.0f}  (audience ~ {row['expected_audience']:,.0f})"
        )


if __name__ == "__main__":
    main()
