from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.investor import LeadProfile, ScoringRun

router = APIRouter()


@router.get("/results/{deal_id}")
async def get_scoring_results(
    deal_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get scoring results for a deal."""
    result = await db.execute(
        select(LeadProfile)
        .where(LeadProfile.deal_id == deal_id)
        .where(LeadProfile.org_id == current_user.org_id)
        .order_by(LeadProfile.total_score.desc())
    )
    leads = result.scalars().all()

    # Load investor data for each lead
    output = []
    for lead in leads:
        await db.refresh(lead, attribute_names=["investor"])
        output.append({
            "lead_id": lead.id,
            "investor_name": lead.investor.name,
            "investor_company": lead.investor.company,
            "fit_score": lead.fit_score,
            "capacity_score": lead.capacity_score,
            "warmth_score": lead.warmth_score,
            "total_score": lead.total_score,
        })

    return {"deal_id": deal_id, "leads": output, "count": len(output)}


@router.get("/runs/{deal_id}")
async def get_scoring_runs(
    deal_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all scoring runs for a deal."""
    result = await db.execute(
        select(ScoringRun)
        .where(ScoringRun.deal_id == deal_id)
        .where(ScoringRun.org_id == current_user.org_id)
        .order_by(ScoringRun.created_at.desc())
    )
    runs = result.scalars().all()
    return [
        {
            "id": r.id,
            "algorithm_version": r.algorithm_version,
            "completed_at": r.completed_at,
            "created_at": r.created_at,
        }
        for r in runs
    ]