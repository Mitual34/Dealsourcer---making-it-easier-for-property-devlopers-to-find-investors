from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.investor import Investor, LeadProfile
from pydantic import BaseModel
from uuid import UUID

router = APIRouter()


class InvestorOut(BaseModel):
    id: UUID
    name: str
    company: str
    email: str
    location: str
    enrichment_status: str

    class Config:
        from_attributes = True


@router.get("/", response_model=list[InvestorOut])
async def list_investors(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List all investors for the organization."""
    result = await db.execute(
        select(Investor).where(Investor.org_id == current_user.org_id)
    )
    investors = result.scalars().all()
    return [InvestorOut.model_validate(i) for i in investors]


@router.get("/lead/{lead_profile_id}")
async def get_lead_details(
    lead_profile_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get detailed lead profile with scores."""
    result = await db.execute(
        select(LeadProfile)
        .where(LeadProfile.id == lead_profile_id)
        .where(LeadProfile.org_id == current_user.org_id)
    )
    lead = result.scalar_one_or_none()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    # Load relationships
    await db.refresh(lead, attribute_names=["deal", "investor"])

    return {
        "id": lead.id,
        "fit_score": lead.fit_score,
        "capacity_score": lead.capacity_score,
        "warmth_score": lead.warmth_score,
        "total_score": lead.total_score,
        "deal": {
            "id": lead.deal.id,
            "name": lead.deal.name,
            "location": lead.deal.location,
            "deal_size_usd": lead.deal.deal_size_usd,
        },
        "investor": {
            "id": lead.investor.id,
            "name": lead.investor.name,
            "company": lead.investor.company,
            "email": lead.investor.email,
            "enrichment_data": lead.investor.enrichment_data,
        }
    }