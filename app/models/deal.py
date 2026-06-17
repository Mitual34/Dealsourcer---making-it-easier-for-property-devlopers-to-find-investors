from sqlalchemy import String, Enum as SQLEnum, ForeignKey, JSON, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base
import enum


class DealPackStatus(str, enum.Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class DealPack(Base):
    __tablename__ = "deal_packs"

    org_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    status: Mapped[DealPackStatus] = mapped_column(SQLEnum(DealPackStatus), default=DealPackStatus.UPLOADED)
    processing_job_id: Mapped[str] = mapped_column(String(255), nullable=True)
    # `metadata` is reserved on the Declarative base, so the attribute is named
    # pack_metadata (DB column kept as "metadata").
    pack_metadata: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
    uploaded_by: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)

    # Relationships
    deals = relationship("Deal", back_populates="pack", cascade="all, delete-orphan")


class Deal(Base):
    __tablename__ = "deals"

    org_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    deal_pack_id: Mapped[str] = mapped_column(ForeignKey("deal_packs.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    property_type: Mapped[str] = mapped_column(String(100), nullable=False)
    deal_size_usd: Mapped[float] = mapped_column(Numeric(15, 2), nullable=False)
    developer: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_data: Mapped[dict] = mapped_column(JSON, default=dict)

    # Relationships
    pack = relationship("DealPack", back_populates="deals")
    lead_profiles = relationship("LeadProfile", back_populates="deal", cascade="all, delete-orphan")