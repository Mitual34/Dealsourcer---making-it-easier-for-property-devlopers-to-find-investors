from sqlalchemy import String, Enum as SQLEnum, ForeignKey, JSON, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base
import enum
from datetime import datetime


class DraftStatus(str, enum.Enum):
    DRAFT = "draft"
    RISK_GATE_FAILED = "risk_gate_failed"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class CreatedBy(str, enum.Enum):
    SYSTEM = "system"
    HUMAN = "human"


class OutreachDraft(Base):
    __tablename__ = "outreach_drafts"

    org_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    lead_profile_id: Mapped[str] = mapped_column(ForeignKey("lead_profiles.id"), unique=True, nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    tone_metadata: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[DraftStatus] = mapped_column(SQLEnum(DraftStatus), default=DraftStatus.DRAFT)
    created_by: Mapped[CreatedBy] = mapped_column(SQLEnum(CreatedBy), default=CreatedBy.SYSTEM)
    approved_by: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=True)

    # Relationships
    lead_profile = relationship("LeadProfile", back_populates="outreach_draft")
    approved_by_user = relationship("User", foreign_keys=[approved_by])
    review_queue_item = relationship("ReviewQueueItem", back_populates="draft", uselist=False, cascade="all, delete-orphan")


class ReviewQueueItem(Base):
    __tablename__ = "review_queue_items"

    org_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    outreach_draft_id: Mapped[str] = mapped_column(ForeignKey("outreach_drafts.id"), unique=True, nullable=False)
    assigned_to: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=True)
    review_status: Mapped[str] = mapped_column(String(50), default="pending")
    reviewer_notes: Mapped[str] = mapped_column(Text, default="")
    reviewed_at: Mapped[datetime] = mapped_column(nullable=True)

    # Relationships
    draft = relationship("OutreachDraft", back_populates="review_queue_item")
    assigned_user = relationship("User", foreign_keys=[assigned_to])