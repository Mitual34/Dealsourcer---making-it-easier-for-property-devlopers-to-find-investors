from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional


class QuarantineItemOut(BaseModel):
    id: UUID
    item_type: str
    item_id: str
    reason: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class QuarantineActionRequest(BaseModel):
    action: str  # "approve" or "reject"
    notes: Optional[str] = None