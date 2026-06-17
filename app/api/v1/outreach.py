from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.api.deps import get_db, get_current_user, require_reviewer_or_admin
from app.models.user import User
from app.models.investor import LeadProfile
from app.models.outreach import OutreachDraft, ReviewQueueItem, DraftStatus
from app.schemas.outreach import DraftOut, DraftApproveRequest
from app.services.audit import create_audit_log
from datetime import datetime

router = APIRouter()


@router.get("/review-queue")
async def get_review_queue(
    current_user: User = Depends(require_reviewer_or_admin),
    db: AsyncSession = Depends(get_db)
):
    """Get all drafts pending human review."""
    result = await db.execute(
        select(OutreachDraft, ReviewQueueItem)
        .join(ReviewQueueItem, OutreachDraft.id == ReviewQueueItem.outreach_draft_id)
        .where(OutreachDraft.org_id == current_user.org_id)
        .where(ReviewQueueItem.review_status == "pending")
        .options(selectinload(OutreachDraft.lead_profile).selectinload(LeadProfile.investor))
    )
    items = result.all()

    output = []
    for draft, queue_item in items:
        lead = draft.lead_profile
        investor = lead.investor if lead else None
        output.append({
            "draft_id": draft.id,
            "subject": draft.subject,
            "body": draft.body,
            "investor_name": investor.name if investor else "Unknown",
            "total_score": lead.total_score if lead else None,
            "queue_item_id": queue_item.id,
        })

    return {"queue": output, "count": len(output)}


@router.post("/review/{draft_id}/approve", response_model=DraftOut)
async def approve_draft(
    draft_id: str,
    req: DraftApproveRequest,
    current_user: User = Depends(require_reviewer_or_admin),
    db: AsyncSession = Depends(get_db)
):
    """Approve or reject a draft."""
    # Get draft
    result = await db.execute(select(OutreachDraft).where(OutreachDraft.id == draft_id))
    draft = result.scalar_one_or_none()
    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")

    # Get queue item
    queue_result = await db.execute(
        select(ReviewQueueItem).where(ReviewQueueItem.outreach_draft_id == draft_id)
    )
    queue_item = queue_result.scalar_one_or_none()

    if req.approve:
        draft.status = DraftStatus.APPROVED
        draft.approved_by = current_user.id
        if queue_item:
            queue_item.review_status = "approved"
            queue_item.reviewer_notes = req.reviewer_notes or ""
            queue_item.reviewed_at = datetime.utcnow()
            queue_item.assigned_to = current_user.id
    else:
        draft.status = DraftStatus.REJECTED
        if queue_item:
            queue_item.review_status = "rejected"
            queue_item.reviewer_notes = req.reviewer_notes or "No reason provided"
            queue_item.reviewed_at = datetime.utcnow()
            queue_item.assigned_to = current_user.id

    await db.commit()

    # Audit log
    await create_audit_log(
        db, draft.org_id, str(current_user.id),
        f"draft_{'approved' if req.approve else 'rejected'}",
        "outreach_draft", draft_id,
        {"status": draft.status.value},
        {"reviewer_notes": req.reviewer_notes}
    )

    return DraftOut.model_validate(draft)


@router.get("/drafts/{deal_id}")
async def get_drafts_for_deal(
    deal_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all outreach drafts for a deal."""
    result = await db.execute(
        select(OutreachDraft, LeadProfile)
        .join(LeadProfile, OutreachDraft.lead_profile_id == LeadProfile.id)
        .where(LeadProfile.deal_id == deal_id)
        .where(LeadProfile.org_id == current_user.org_id)
        .options(selectinload(LeadProfile.investor))
    )
    items = result.all()

    return [
        {
            "draft_id": draft.id,
            "subject": draft.subject,
            "status": draft.status,
            "investor_name": profile.investor.name if profile.investor else "Unknown",
        }
        for draft, profile in items
    ]
