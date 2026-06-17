from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String, DateTime, func
from uuid import uuid4
from datetime import datetime


class Base(DeclarativeBase):
    """Base model with common fields."""
    __abstract__ = True

    # String UUIDs keep every foreign key (org_id, *_id) on one consistent type
    # so create_all() yields a valid schema on both Postgres and SQLite.
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)