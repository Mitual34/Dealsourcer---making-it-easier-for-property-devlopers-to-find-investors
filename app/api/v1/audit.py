from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.api.deps import get_db, get_current_user, require_admin
from app.models.user import User
from app.models.audit import AuditLog

router = APIRouter()


@router.get("/logs")
async def get_audit_logs(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    entity_type: str | None = Query(None, description="Filter by entity type"),
    entity_id: str | None = Query(None, description="Filter by entity ID"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    """Get audit logs (admin only)."""
    query = select(AuditLog).where(AuditLog.org_id == current_user.org_id)

    if entity_type:
        query = query.where(AuditLog.entity_type == entity_type)
    if entity_id:
        query = query.where(AuditLog.entity_id == entity_id)

    query = query.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit)

    result = await db.execute(query)
    logs = result.scalars().all()

    # Get total count
    count_query = select(func.count()).select_from(AuditLog).where(AuditLog.org_id == current_user.org_id)
    if entity_type:
        count_query = count_query.where(AuditLog.entity_type == entity_type)
    if entity_id:
        count_query = count_query.where(AuditLog.entity_id == entity_id)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    return {
        "logs": [
            {
                "id": log.id,
                "actor_id": log.actor_id,
                "action": log.action,
                "entity_type": log.entity_type,
                "entity_id": log.entity_id,
                "old_state": log.old_state,
                "new_state": log.new_state,
                "created_at": log.created_at,
                "ip_address": log.ip_address,
            }
            for log in logs
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/entity/{entity_id}")
async def get_entity_audit(
    entity_id: str,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get audit trail for a specific entity."""
    result = await db.execute(
        select(AuditLog)
        .where(AuditLog.entity_id == entity_id)
        .where(AuditLog.org_id == current_user.org_id)
        .order_by(AuditLog.created_at.desc())
    )
    logs = result.scalars().all()

    return [
        {
            "action": log.action,
            "actor_id": log.actor_id,
            "old_state": log.old_state,
            "new_state": log.new_state,
            "created_at": log.created_at,
        }
        for log in logs
    ]