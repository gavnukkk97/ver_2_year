"""User segmentation and A/B test recommendations for CRM communications."""

from __future__ import annotations

from datetime import datetime

import pandas as pd

USER_COLUMNS = {"user_id", "last_purchase_date", "avg_check", "frequency"}


def _validate_users(df: pd.DataFrame) -> pd.DataFrame:
    cols = {c.lower().strip() for c in df.columns}
    missing = USER_COLUMNS - cols
    if missing:
        raise ValueError(
            f"В CSV отсутствуют колонки: {', '.join(sorted(missing))}. "
            "Нужны: user_id, last_purchase_date, avg_check, frequency"
        )
    out = df.copy()
    out.columns = [c.lower().strip() for c in out.columns]
    out["last_purchase_date"] = pd.to_datetime(out["last_purchase_date"], errors="coerce")
    out["avg_check"] = pd.to_numeric(out["avg_check"], errors="coerce")
    out["frequency"] = pd.to_numeric(out["frequency"], errors="coerce")
    out = out.dropna(subset=["user_id", "last_purchase_date", "avg_check", "frequency"])
    if out.empty:
        raise ValueError("Нет валидных строк пользователей")
    return out


def recommend_ab_tests(df: pd.DataFrame, reference_date: datetime | None = None) -> dict:
    users = _validate_users(df)
    ref = reference_date or datetime.now()
    users["days_since"] = (ref - users["last_purchase_date"]).dt.days

    freq_median = users["frequency"].median()
    check_median = users["avg_check"].median()

    def segment(row: pd.Series) -> str:
        if row["days_since"] > 90:
            return "dormant"
        if row["days_since"] > 30:
            return "at_risk"
        if row["frequency"] >= freq_median and row["avg_check"] >= check_median:
            return "loyal"
        if row["frequency"] >= freq_median and row["avg_check"] < check_median:
            return "frequent_low_check"
        return "new_or_occasional"

    users["segment"] = users.apply(segment, axis=1)
    counts = users["segment"].value_counts().to_dict()
    total = len(users)

    recommendations = []

    dormant_n = counts.get("dormant", 0)
    if dormant_n > 0:
        recommendations.append(
            {
                "segment": "dormant",
                "segment_label": "Спящие (>90 дней без покупки)",
                "users_count": dormant_n,
                "share": round(dormant_n / total, 3),
                "test_name": "Реактивация: контент vs лёгкий промо",
                "variant_a": "Персональное письмо / push без скидки — «мы скучали» + новинки",
                "variant_b": "Промокод 5–7% с ограничением по сроку (не более 10% корзины)",
                "rationale": (
                    "Спящим нужна мягкая реактивация; большие скидки сжиют маржу. "
                    "Сравните uplift конверсии при минимальном промо."
                ),
                "avoid": "Не давать скидку 15%+ — высокий риск каннибализации маржи.",
            }
        )

    loyal_n = counts.get("loyal", 0)
    if loyal_n > 0:
        recommendations.append(
            {
                "segment": "loyal",
                "segment_label": "Лояльные (частые, высокий чек)",
                "users_count": loyal_n,
                "share": round(loyal_n / total, 3),
                "test_name": "Удержание без промо: апселл vs благодарность",
                "variant_a": "Ранний доступ к новинкам / бесплатная доставка без % скидки",
                "variant_b": "Программа лояльности — бонусы за следующую покупку (не скидка на вход)",
                "rationale": (
                    "Сегмент с высокой вероятностью покупки без промо — "
                    "тестируйте ценность, а не скидку."
                ),
                "avoid": "Не отправлять агрессивные промокоды — они купят и так.",
            }
        )

    at_risk_n = counts.get("at_risk", 0)
    if at_risk_n > 0:
        recommendations.append(
            {
                "segment": "at_risk",
                "segment_label": "Под угрозой оттока (30–90 дней)",
                "users_count": at_risk_n,
                "share": round(at_risk_n / total, 3),
                "test_name": "Win-back: напоминание vs персональная подборка",
                "variant_a": "Напоминание о прошлых покупках + подборка «вам может понравиться»",
                "variant_b": "Бесплатная доставка или подарок к заказу (без % скидки на всё)",
                "rationale": (
                    "До оттока в «спящих» — дешевле удержать контентом, "
                    "чем реактивировать скидкой."
                ),
                "avoid": "Не дублировать те же промо, что получали лояльные.",
            }
        )

    freq_low_n = counts.get("frequent_low_check", 0)
    if freq_low_n > 0:
        recommendations.append(
            {
                "segment": "frequent_low_check",
                "segment_label": "Частые, низкий чек",
                "users_count": freq_low_n,
                "share": round(freq_low_n / total, 3),
                "test_name": "Рост AOV: минимальная сумма vs бандл",
                "variant_a": "Скидка при заказе от X ₽ (порог чуть выше текущего среднего чека)",
                "variant_b": "Комплект / бандл со скидкой только на набор",
                "rationale": (
                    "Чувствительны к цене, но уже покупают — "
                    "тест на рост среднего чека, а не на удержание."
                ),
                "avoid": "Не раздавать универсальные 20% промокоды.",
            }
        )

    new_n = counts.get("new_or_occasional", 0)
    if new_n > 0 and len(recommendations) < 4:
        recommendations.append(
            {
                "segment": "new_or_occasional",
                "segment_label": "Новые / редкие покупатели",
                "users_count": new_n,
                "share": round(new_n / total, 3),
                "test_name": "Онбординг: welcome vs education",
                "variant_a": "Welcome-серия с гайдом по ассортименту",
                "variant_b": "Welcome-бонус 5% только на первый заказ после письма",
                "rationale": "Сегмент ещё не «заслужил» большие скидки — тестируйте вовлечение.",
                "avoid": "Не включать в кампании реактивации спящих.",
            }
        )

    insights = []
    dormant_share = dormant_n / total if total else 0
    if dormant_share > 0.25:
        insights.append(
            f"{dormant_share * 100:.0f}% базы не покупали >90 дней — "
            "приоритет на реактивацию, но с контролем размера скидки."
        )
    loyal_share = loyal_n / total if total else 0
    if loyal_share > 0.2:
        insights.append(
            f"{loyal_share * 100:.0f}% — лояльные клиенты; "
            "исключите их из массовых промо-рассылок."
        )
    promo_risk = users[
        (users["frequency"] >= freq_median) & (users["days_since"] <= 30)
    ]
    if len(promo_risk) > total * 0.15:
        insights.append(
            f"~{len(promo_risk)} активных частых покупателей — "
            "держите в holdout-группе без промо при любых акциях."
        )

    return {
        "total_users": total,
        "segment_counts": {k: int(v) for k, v in counts.items()},
        "insights": insights[:3],
        "recommendations": recommendations[:4],
    }
