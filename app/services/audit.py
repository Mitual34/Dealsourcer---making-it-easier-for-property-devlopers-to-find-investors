from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit import AuditLog


async def create_audit_log(
    db: AsyncSession,
    org_id: str,
    actor_id: str | None,
    action: str,
    entity_type: str,
    entity_id: str,
    old_state: dict | None,
    new_state: dict | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AuditLog:
    """Create an audit log entry."""
    log = AuditLog(
        org_id=org_id,
        actor_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        old_state=old_state,
        new_state=new_state,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(log)
    await db.commit()
    await db.refresh(log)
    return log