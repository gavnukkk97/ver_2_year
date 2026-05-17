from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class ChannelSplit(BaseModel):
    channel: str
    budget: float
    share: float = Field(ge=0, le=1)
    expected_audience: Optional[float] = None


class PredictResponse(BaseModel):
    next_period: str
    total_budget: float
    split: list[ChannelSplit]
    method: str
    warning: Optional[str] = None
    insights: list[str] = []


class SegmentInfo(BaseModel):
    id: str
    label: str


class CompetitorChannelMix(BaseModel):
    context: float
    social: float
    influencers: float
    other: float


class CompetitorRow(BaseModel):
    name: str
    traffic_m: float
    marketing_spend_m: float
    channel_mix: CompetitorChannelMix


class CompetitorAnalyticsResponse(BaseModel):
    segment_id: str
    segment_label: str
    market_note: str
    market_avg_traffic_m: float
    market_avg_marketing_m: float
    competitors: list[CompetitorRow]


class AbTestRecommendation(BaseModel):
    segment: str
    segment_label: str
    users_count: int
    share: float
    test_name: str
    variant_a: str
    variant_b: str
    rationale: str
    avoid: str


class AbRecommendationsResponse(BaseModel):
    total_users: int
    segment_counts: dict[str, int]
    insights: list[str]
    recommendations: list[AbTestRecommendation]
