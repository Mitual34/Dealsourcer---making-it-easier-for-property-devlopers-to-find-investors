from sqlalchemy import String, Enum as SQLEnum, ForeignKey, JSON, Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base
from datetime import datetime
import enum


class EnrichmentStatus(str, enum.Enum):
    PENDING = "pending"
    ENRICHED = "enriched"
    FAILED = "failed"


class Investor(Base):
    __tablename__ = "investors"

    org_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    external_sources: Mapped[dict] = mapped_column(JSON, default=dict)
    enrichment_status: Mapped[EnrichmentStatus] = mapped_column(SQLEnum(EnrichmentStatus), default=EnrichmentStatus.PENDING)
    enrichment_data: Mapped[dict] = mapped_column(JSON, default=dict)

    # Relationships
    lead_profiles = relationship("LeadProfile", back_populates="investor", cascade="all, delete-orphan")


class LeadProfile(Base):
    __tablename__ = "lead_profiles"

    org_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    deal_id: Mapped[str] = mapped_column(ForeignKey("deals.id"), nullable=False)
    investor_id: Mapped[str] = mapped_column(ForeignKey("investors.id"), nullable=False)
    fit_score: Mapped[int] = mapped_column(Integer, nullable=True)
    capacity_score: Mapped[int] = mapped_column(Integer, nullable=True)
    warmth_score: Mapped[int] = mapped_column(Integer, nullable=True)
    total_score: Mapped[int] = mapped_column(Integer, nullable=True)
    is_quarantined: Mapped[bool] = mapped_column(Boolean, default=False)
    scoring_run_id: Mapped[str] = mapped_column(ForeignKey("scoring_runs.id"), nullable=True)

    # Relationships
    deal = relationship("Deal", back_populates="lead_profiles")
    investor = relationship("Investor", back_populates="lead_profiles")
    scoring_run = relationship("ScoringRun", back_populates="lead_profiles")
    outreach_draft = relationship("OutreachDraft", back_populates="lead_profile", uselist=False, cascade="all, delete-orphan")


class ScoringRun(Base):
    __tablename__ = "scoring_runs"

    org_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    deal_id: Mapped[str] = mapped_column(ForeignKey("deals.id"), nullable=False)
    algorithm_version: Mapped[str] = mapped_column(String(50), nullable=False)
    completed_at: Mapped[datetime] = mapped_column(nullable=True)

    # Relationships
    lead_profiles = relationship("LeadProfile", back_populates="scoring_run")