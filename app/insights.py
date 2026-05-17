"""Retro analytics insights from uploaded marketing history."""

from __future__ import annotations

import pandas as pd

from app.model import aggregate_weekly, validate_and_prepare


def generate_insights(df: pd.DataFrame, max_items: int = 4) -> list[str]:
    prepared = validate_and_prepare(df)
    weekly = aggregate_weekly(prepared)
    insights: list[str] = []

    by_channel = (
        prepared.groupby("channel", as_index=False)
        .agg(audience=("audience", "sum"), spend=("spend", "sum"))
    )
    by_channel["cpa"] = by_channel["spend"] / by_channel["audience"]
    best = by_channel.loc[by_channel["cpa"].idxmin()]
    worst = by_channel.loc[by_channel["cpa"].idxmax()]
    if best["channel"] != worst["channel"]:
        insights.append(
            f"Самый эффективный канал по CPA — «{best['channel']}» "
            f"({best['cpa']:,.0f} ₽ за единицу аудитории); "
            f"самый дорогой — «{worst['channel']}» ({worst['cpa']:,.0f} ₽)."
        )

    channel_share = by_channel.set_index("channel")["spend"] / by_channel["spend"].sum()
    top_ch = channel_share.idxmax()
    top_share = channel_share.max()
    if top_share > 0.45:
        insights.append(
            f"Высокая концентрация бюджета: {top_share * 100:.0f}% уходит в «{top_ch}» — "
            "есть риск зависимости от одного канала."
        )

    periods = sorted(weekly["period"].unique())
    if len(periods) >= 8:
        mid = len(periods) // 2
        first_half = weekly[weekly["period"].isin(periods[:mid])]["spend"].sum()
        second_half = weekly[weekly["period"].isin(periods[mid:])]["spend"].sum()
        change = (second_half - first_half) / max(first_half, 1) * 100
        if abs(change) >= 10:
            direction = "вырос" if change > 0 else "снизился"
            insights.append(
                f"Общий маркетинговый бюджет {direction} на {abs(change):.0f}% "
                "во второй половине периода — стоит сверить с сезонностью и целями."
            )

        recent = weekly[weekly["period"].isin(periods[-4:])]
        prev = weekly[weekly["period"].isin(periods[-8:-4])]
        if len(prev) > 0:
            recent_roi = recent["audience"].sum() / max(recent["spend"].sum(), 1)
            prev_roi = prev["audience"].sum() / max(prev["spend"].sum(), 1)
            roi_change = (recent_roi - prev_roi) / max(prev_roi, 1e-9) * 100
            if roi_change <= -12:
                insights.append(
                    f"Эффективность последних 4 недель упала на {abs(roi_change):.0f}% "
                    "к предыдущим 4 — проверьте креативы и ставки по каналам."
                )
            elif roi_change >= 12:
                insights.append(
                    f"Эффективность последних 4 недель выросла на {roi_change:.0f}% — "
                    "можно аккуратно масштабировать лучшие каналы."
                )

    weekly_sorted = weekly.sort_values("period")
    for ch in by_channel["channel"]:
        ch_data = weekly_sorted[weekly_sorted["channel"] == ch]
        if len(ch_data) < 6:
            continue
        last3 = ch_data.tail(3)["spend"].sum()
        prev3 = ch_data.iloc[-6:-3]["spend"].sum()
        if prev3 > 0 and last3 > prev3 * 1.35:
            insights.append(
                f"Канал «{ch}» — резкий рост бюджета (+{(last3 / prev3 - 1) * 100:.0f}% "
                "за последние 3 недели vs предыдущие 3); проверьте отдачу."
            )
            break

    if len(periods) < 8:
        insights.insert(
            0,
            "Мало исторических периодов (<8 недель) — выводы предварительные, "
            "накопите ещё 1–2 месяца данных.",
        )

    return insights[:max_items]
