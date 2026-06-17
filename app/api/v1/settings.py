from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.api.deps import get_db, get_current_user, require_admin
from app.models.user import User
from app.models.settings import Settings as SettingsModel
from pydantic import BaseModel
from typing import Dict, Any

router = APIRouter()


class RiskConfigUpdate(BaseModel):
    data_quality: Dict[str, Any] | None = None
    compliance: Dict[str, Any] | None = None
    tone: Dict[str, Any] | None = None


class TemplatesUpdate(BaseModel):
    templates: Dict[str, Any]


@router.get("/")
async def get_settings(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get organization settings."""
    result = await db.execute(
        select(SettingsModel).where(SettingsModel.org_id == current_user.org_id)
    )
    settings = result.scalar_one_or_none()

    if not settings:
        # Create default settings
        settings = SettingsModel(org_id=current_user.org_id)
        db.add(settings)
        await db.commit()
        await db.refresh(settings)

    return {
        "risk_config": settings.risk_config,
        "outreach_templates": settings.outreach_templates,
        "scoring_weights": settings.scoring_weights,
    }


@router.put("/risk")
async def update_risk_config(
    config: RiskConfigUpdate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Update risk gate configuration."""
    result = await db.execute(
        select(SettingsModel).where(SettingsModel.org_id == current_user.org_id)
    )
    settings = result.scalar_one_or_none()

    if not settings:
        settings = SettingsModel(org_id=current_user.org_id)
        db.add(settings)

    if config.data_quality:
        settings.risk_config["data_quality"] = config.data_quality
    if config.compliance:
        settings.risk_config["compliance"] = config.compliance
    if config.tone:
        settings.risk_config["tone"] = config.tone

    await db.commit()
    return {"status": "updated", "risk_config": settings.risk_config}


@router.put("/templates")
async def update_templates(
    data: TemplatesUpdate,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Update outreach templates."""
    result = await db.execute(
        select(SettingsModel).where(SettingsModel.org_id == current_user.org_id)
    )
    settings = result.scalar_one_or_none()

    if not settings:
        settings = SettingsModel(org_id=current_user.org_id)
        db.add(settings)

    settings.outreach_templates = data.templates
    await db.commit()
    return {"status": "updated", "templates": settings.outreach_templates}