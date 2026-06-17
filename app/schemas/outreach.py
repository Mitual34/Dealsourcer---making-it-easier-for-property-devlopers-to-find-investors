from pydantic import BaseModel
from uuid import UUID
from typing import Optional


class DraftApproveRequest(BaseModel):
    reviewer_notes: Optional[str] = None
    approve: bool = True


class DraftOut(BaseModel):
    id: UUID
    subject: str
    body: str
    status: str
    tone_metadata: dict

    class Config:
        from_attributes = True