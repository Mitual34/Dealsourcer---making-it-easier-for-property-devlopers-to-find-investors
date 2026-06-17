from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.api.deps import get_db, get_current_user, require_admin
from app.models.user import User
from app.models.quarantine import QuarantineItem, QuarantineStatus, QuarantineItemType
from app.models.investor import LeadProfile
from app.models.outreach import OutreachDraft, DraftStatus
from app.schemas.quarantine import QuarantineItemOut, QuarantineActionRequest
from app.services.audit import create_audit_log
from datetime import datetime

router = APIRouter()


@router.get("/", response_model=list[QuarantineItemOut])
async def list_quarantine(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """List all items in quarantine."""
    result = await db.execute(
        select(QuarantineItem)
        .where(QuarantineItem.org_id == current_user.org_id)
        .where(QuarantineItem.status == QuarantineStatus.PENDING_REVIEW)
        .order_by(QuarantineItem.created_at.desc())
    )
    items = result.scalars().all()
    return [QuarantineItemOut.model_validate(i) for i in items]


@router.post("/{item_id}/resolve")
async def resolve_quarantine_item(
    item_id: str,
    req: QuarantineActionRequest,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Approve or reject a quarantined item."""
    # Get quarantine item
    result = await db.execute(
        select(QuarantineItem).where(QuarantineItem.id == item_id)
    )
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Quarantine item not found")

    if req.action == "approve":
        item.status = QuarantineStatus.APPROVED

        # Restore the original entity based on type
        if item.item_type == QuarantineItemType.LEAD:
            # Lead approved - mark for re-processing
            lead = await db.get(LeadProfile, item.item_id)
            if lead:
                lead.is_quarantined = False
        elif item.item_type == QuarantineItemType.OUTREACH_DRAFT:
            # Draft approved - move to review queue
            draft = await db.get(OutreachDraft, item.item_id)
            if draft:
                draft.status = DraftStatus.IN_REVIEW

    elif req.action == "reject":
        item.status = QuarantineStatus.REJECTED

        # Optionally soft-delete the entity
        if item.item_type == QuarantineItemType.LEAD:
            lead = await db.get(LeadProfile, item.item_id)
            if lead:
                lead.deleted_at = datetime.utcnow()
        elif item.item_type == QuarantineItemType.OUTREACH_DRAFT:
            draft = await db.get(OutreachDraft, item.item_id)
            if draft:
                draft.deleted_at = datetime.utcnow()
    else:
        raise HTTPException(status_code=400, detail="Invalid action. Use 'approve' or 'reject'")

    item.resolved_by = current_user.id
    item.resolved_at = datetime.utcnow()

    await db.commit()

    # Audit log
    await create_audit_log(
        db, item.org_id, str(current_user.id),
        f"quarantine_{req.action}",
        item.item_type, item.item_id,
        {"old_status": item.status.value},
        {"action": req.action, "notes": req.notes}
    )

    return {"status": "success", "action": req.action, "item_id": item_id}