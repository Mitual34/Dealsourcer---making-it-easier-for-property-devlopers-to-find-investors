from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.risk import RiskGateCheck, GateType

router = APIRouter()


@router.get("/checks/{entity_id}")
async def get_risk_checks(
    entity_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all risk gate checks for an entity."""
    result = await db.execute(
        select(RiskGateCheck)
        .where(RiskGateCheck.entity_id == entity_id)
        .where(RiskGateCheck.org_id == current_user.org_id)
        .order_by(RiskGateCheck.checked_at.desc())
    )
    checks = result.scalars().all()
    return [
        {
            "id": c.id,
            "gate_type": c.gate_type,
            "passed": c.passed,
            "severity": c.severity,
            "details": c.details,
            "checked_at": c.checked_at,
        }
        for c in checks
    ]


@router.get("/gates")
async def list_gate_types():
    """List available risk gate types."""
    return {
        "gates": [
            {"name": "data_quality", "description": "Checks data completeness and confidence"},
            {"name": "compliance", "description": "Checks sanctions, blocked domains, compliance rules"},
            {"name": "tone_authenticity", "description": "Checks if message sounds human and appropriate"},
        ]
    }