from sqlalchemy import String, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base


class Settings(Base):
    __tablename__ = "settings"

    org_id: Mapped[str] = mapped_column(String(36), unique=True, index=True, nullable=False)
    risk_config: Mapped[dict] = mapped_column(JSON, default={
        "data_quality": {"min_confidence": 0.75, "required_fields": ["email", "company", "location"]},
        "compliance": {"blocked_domains": [], "sanctioned_regions": [], "blocked_keywords": []},
        "tone": {"min_human_like_confidence": 0.8, "min_personalization_score": 0.6, "blocked_phrases": ["guaranteed", "risk-free"]}
    })
    outreach_templates: Mapped[dict] = mapped_column(JSON, default={
        "default": {
            "subject": "Investment opportunity in {deal.location}",
            "body": "Dear {investor.name},\n\nWe have an exciting development opportunity in {deal.location} that matches your investment profile.\n\nBest regards,\nThe Team"
        }
    })
    integration_keys: Mapped[dict] = mapped_column(JSON, default={})
    scoring_weights: Mapped[dict] = mapped_column(JSON, default={
        "fit": 0.4,
        "capacity": 0.35,
        "warmth": 0.25
    })