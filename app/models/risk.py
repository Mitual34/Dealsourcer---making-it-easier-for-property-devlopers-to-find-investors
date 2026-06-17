from sqlalchemy import String, Enum as SQLEnum, ForeignKey, JSON, Boolean, func
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base
import enum
from datetime import datetime


class GateType(str, enum.Enum):
    DATA_QUALITY = "data_quality"
    COMPLIANCE = "compliance"
    TONE_AUTHENTICITY = "tone_authenticity"


class EntityType(str, enum.Enum):
    LEAD_PROFILE = "lead_profile"
    OUTREACH_DRAFT = "outreach_draft"


class Severity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RiskGateCheck(Base):
    __tablename__ = "risk_gate_checks"

    org_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    gate_type: Mapped[GateType] = mapped_column(SQLEnum(GateType), nullable=False)
    entity_type: Mapped[EntityType] = mapped_column(SQLEnum(EntityType), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, default=False)
    severity: Mapped[Severity] = mapped_column(SQLEnum(Severity), default=Severity.MEDIUM)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    checked_at: Mapped[datetime] = mapped_column(server_default=func.now())