from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.deal import DealPack
from app.models.investor import LeadProfile
from app.models.outreach import OutreachDraft, DraftStatus
from app.models.quarantine import QuarantineItem, QuarantineStatus

router = APIRouter()


@router.get("/stats")
async def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get dashboard statistics for the organization."""
    org_id = current_user.org_id

    # Count deal packs
    packs_result = await db.execute(
        select(func.count()).select_from(DealPack).where(DealPack.org_id == org_id)
    )
    total_packs = packs_result.scalar() or 0

    # Count leads (profiles)
    leads_result = await db.execute(
        select(func.count()).select_from(LeadProfile).where(LeadProfile.org_id == org_id)
    )
    total_leads = leads_result.scalar() or 0

    # Count drafts by status
    drafts_result = await db.execute(
        select(OutreachDraft.status, func.count())
        .where(OutreachDraft.org_id == org_id)
        .group_by(OutreachDraft.status)
    )
    draft_counts = {status: count for status, count in drafts_result.all()}

    # Count quarantine items
    quarantine_result = await db.execute(
        select(func.count()).select_from(QuarantineItem)
        .where(QuarantineItem.org_id == org_id)
        .where(QuarantineItem.status == QuarantineStatus.PENDING_REVIEW)
    )
    pending_quarantine = quarantine_result.scalar() or 0

    # Average lead score
    avg_score_result = await db.execute(
        select(func.avg(LeadProfile.total_score))
        .where(LeadProfile.org_id == org_id)
        .where(LeadProfile.total_score.isnot(None))
    )
    avg_score = avg_score_result.scalar() or 0

    return {
        "total_deal_packs": total_packs,
        "total_leads_scouted": total_leads,
        "drafts": {
            "draft": draft_counts.get(DraftStatus.DRAFT, 0),
            "in_review": draft_counts.get(DraftStatus.IN_REVIEW, 0),
            "approved": draft_counts.get(DraftStatus.APPROVED, 0),
            "rejected": draft_counts.get(DraftStatus.REJECTED, 0),
        },
        "pending_quarantine": pending_quarantine,
        "average_lead_score": round(float(avg_score), 2) if avg_score else 0,
    }


@router.get("/activity")
async def get_recent_activity(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = 10
):
    """Get recent activity (audit logs)."""
    from app.models.audit import AuditLog

    result = await db.execute(
        select(AuditLog)
        .where(AuditLog.org_id == current_user.org_id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
    )
    logs = result.scalars().all()

    return [
        {
            "action": log.action,
            "entity_type": log.entity_type,
            "created_at": log.created_at,
            "actor_id": log.actor_id,
        }
        for log in logs
    ]