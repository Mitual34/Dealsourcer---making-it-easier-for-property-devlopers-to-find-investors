from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional, Dict


class DealPackUploadResponse(BaseModel):
    pack_id: UUID
    job_id: str
    status: str


class DealPackOut(BaseModel):
    id: UUID
    original_filename: str
    status: str
    created_at: datetime
    pack_metadata: Dict

    class Config:
        from_attributes = True


class DealOut(BaseModel):
    id: UUID
    name: str
    location: str
    property_type: str
    deal_size_usd: float
    developer: str

    class Config:
        from_attributes = True