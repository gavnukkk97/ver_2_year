"""Synthetic competitor market analytics by business segment."""

from __future__ import annotations

SEGMENTS: dict[str, dict] = {
    "fintech": {
        "label": "Финтех",
        "market_note": "Высокий CAC, сильная конкуренция в performance-каналах",
        "competitors": [
            {"name": "Т-Банк", "traffic_m": 42, "marketing_m": 18, "context": 35, "social": 40, "influencers": 15, "other": 10},
            {"name": "Сбер", "traffic_m": 95, "marketing_m": 45, "context": 30, "social": 35, "influencers": 10, "other": 25},
            {"name": "Альфа", "traffic_m": 38, "marketing_m": 16, "context": 40, "social": 35, "influencers": 12, "other": 13},
            {"name": "Точка", "traffic_m": 8, "marketing_m": 3.2, "context": 45, "social": 30, "influencers": 8, "other": 17},
        ],
    },
    "delivery": {
        "label": "Доставка еды",
        "market_note": "Пик спроса в праздники, агрессивные промо в social",
        "competitors": [
            {"name": "Яндекс Еда", "traffic_m": 28, "marketing_m": 12, "context": 25, "social": 50, "influencers": 18, "other": 7},
            {"name": "Самокат", "traffic_m": 15, "marketing_m": 6.5, "context": 20, "social": 45, "influencers": 22, "other": 13},
            {"name": "Додо", "traffic_m": 12, "marketing_m": 4.8, "context": 30, "social": 42, "influencers": 20, "other": 8},
            {"name": "ВкусВилл", "traffic_m": 9, "marketing_m": 2.1, "context": 15, "social": 38, "influencers": 12, "other": 35},
        ],
    },
    "construction": {
        "label": "Стройка / ремонт",
        "market_note": "Длинный цикл сделки, выше доля контекста и SEO",
        "competitors": [
            {"name": "Петрович", "traffic_m": 6.5, "marketing_m": 1.8, "context": 45, "social": 20, "influencers": 5, "other": 30},
            {"name": "Леруа", "traffic_m": 14, "marketing_m": 3.5, "context": 40, "social": 25, "influencers": 8, "other": 27},
            {"name": "OBI", "traffic_m": 5.2, "marketing_m": 1.2, "context": 42, "social": 28, "influencers": 6, "other": 24},
            {"name": "Сатурн", "traffic_m": 3.8, "marketing_m": 0.9, "context": 48, "social": 18, "influencers": 4, "other": 30},
        ],
    },
    "ecommerce": {
        "label": "E-commerce",
        "market_note": "Сезонные распродажи, высокая доля контекста и ретаргета",
        "competitors": [
            {"name": "Wildberries", "traffic_m": 120, "marketing_m": 28, "context": 38, "social": 42, "influencers": 15, "other": 5},
            {"name": "Ozon", "traffic_m": 85, "marketing_m": 22, "context": 40, "social": 38, "influencers": 17, "other": 5},
            {"name": "Lamoda", "traffic_m": 18, "marketing_m": 5.5, "context": 35, "social": 45, "influencers": 12, "other": 8},
            {"name": "М.Видео", "traffic_m": 11, "marketing_m": 3.8, "context": 42, "social": 35, "influencers": 8, "other": 15},
        ],
    },
    "edtech": {
        "label": "EdTech",
        "market_note": "Сильные воронки в social и у блогеров, высокий LTV",
        "competitors": [
            {"name": "Skillbox", "traffic_m": 4.2, "marketing_m": 2.8, "context": 30, "social": 35, "influencers": 28, "other": 7},
            {"name": "Нетология", "traffic_m": 3.5, "marketing_m": 2.2, "context": 28, "social": 38, "influencers": 25, "other": 9},
            {"name": "Яндекс Практикум", "traffic_m": 5.8, "marketing_m": 3.5, "context": 35, "social": 40, "influencers": 18, "other": 7},
            {"name": "Skyeng", "traffic_m": 6.1, "marketing_m": 3.1, "context": 32, "social": 42, "influencers": 20, "other": 6},
        ],
    },
}


def list_segments() -> list[dict]:
    return [{"id": k, "label": v["label"]} for k, v in SEGMENTS.items()]


def get_competitor_analytics(segment_id: str) -> dict:
    if segment_id not in SEGMENTS:
        raise ValueError(f"Неизвестный сегмент: {segment_id}")
    seg = SEGMENTS[segment_id]
    competitors = []
    for c in seg["competitors"]:
        competitors.append(
            {
                "name": c["name"],
                "traffic_m": c["traffic_m"],
                "marketing_spend_m": c["marketing_m"],
                "channel_mix": {
                    "context": c["context"],
                    "social": c["social"],
                    "influencers": c["influencers"],
                    "other": c["other"],
                },
            }
        )
    avg_spend = sum(c["marketing_m"] for c in seg["competitors"]) / len(seg["competitors"])
    avg_traffic = sum(c["traffic_m"] for c in seg["competitors"]) / len(seg["competitors"])
    return {
        "segment_id": segment_id,
        "segment_label": seg["label"],
        "market_note": seg["market_note"],
        "market_avg_traffic_m": round(avg_traffic, 1),
        "market_avg_marketing_m": round(avg_spend, 1),
        "competitors": competitors,
    }
