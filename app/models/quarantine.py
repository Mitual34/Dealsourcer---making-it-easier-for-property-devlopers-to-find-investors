from sqlalchemy import String, Enum as SQLEnum, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base
import enum
from datetime import datetime


class QuarantineItemType(str, enum.Enum):
    LEAD = "lead"
    OUTREACH_DRAFT = "outreach_draft"


class QuarantineStatus(str, enum.Enum):
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    DELETED = "deleted"


class QuarantineItem(Base):
    __tablename__ = "quarantine_items"

    org_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    item_type: Mapped[QuarantineItemType] = mapped_column(SQLEnum(QuarantineItemType), nullable=False)
    item_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    risk_gate_id: Mapped[str] = mapped_column(ForeignKey("risk_gate_checks.id"), nullable=True)
    status: Mapped[QuarantineStatus] = mapped_column(SQLEnum(QuarantineStatus), default=QuarantineStatus.PENDING_REVIEW)
    resolved_by: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=True)
    resolved_at: Mapped[datetime] = mapped_column(nullable=True)

    # Relationships
    resolved_by_user = relationship("User", foreign_keys=[resolved_by])