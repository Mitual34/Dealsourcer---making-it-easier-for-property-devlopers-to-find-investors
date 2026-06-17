from sqlalchemy import String, Enum as SQLEnum, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base
import enum


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    REVIEWER = "reviewer"
    VIEWER = "viewer"


class User(Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    org_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    role: Mapped[UserRole] = mapped_column(SQLEnum(UserRole), default=UserRole.VIEWER)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # NOTE: reverse relationships are intentionally one-directional on the child
    # models (e.g. OutreachDraft.approved_by_user). audit_logs is omitted because
    # AuditLog.actor_id may be the literal "system", which has no users row.