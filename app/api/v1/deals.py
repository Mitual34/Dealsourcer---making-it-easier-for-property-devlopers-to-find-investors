from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.api.deps import get_db, get_current_user
from app.models.user import User
from app.models.deal import DealPack, DealPackStatus, Deal
from app.workers.pipeline_tasks import process_deal_pack
from app.schemas.deal import DealPackUploadResponse, DealPackOut, DealOut
import uuid
import boto3
from app.core.config import settings
from app.services.audit import create_audit_log

router = APIRouter()


@router.post("/packs/upload", response_model=DealPackUploadResponse)
async def upload_deal_pack(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Upload a deal pack file (CSV/Excel)."""
    # Generate unique storage key
    ext = file.filename.split(".")[-1]
    storage_key = f"{current_user.org_id}/{uuid.uuid4()}.{ext}"

    # Upload to S3/MinIO
    s3 = boto3.client(
        "s3",
        endpoint_url=settings.aws_endpoint_url,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
    )
    content = await file.read()
    s3.put_object(Bucket=settings.aws_bucket_name, Key=storage_key, Body=content)

    # Create database record
    pack = DealPack(
        org_id=current_user.org_id,
        original_filename=file.filename,
        storage_key=storage_key,
        status=DealPackStatus.UPLOADED,
        uploaded_by=current_user.id,
        pack_metadata={"size": len(content), "mime": file.content_type}
    )
    db.add(pack)
    await db.commit()
    await db.refresh(pack)

    # Trigger async processing
    task = process_deal_pack.delay(str(pack.id))
    pack.processing_job_id = task.id
    pack.status = DealPackStatus.PROCESSING
    await db.commit()

    # Audit log
    await create_audit_log(
        db, current_user.org_id, str(current_user.id),
        "deal_pack_uploaded", "deal_pack", str(pack.id),
        None, {"filename": file.filename, "size": len(content)}
    )

    return DealPackUploadResponse(pack_id=pack.id, job_id=task.id, status=pack.status.value)


@router.get("/packs", response_model=list[DealPackOut])
async def list_deal_packs(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List all deal packs for the organization."""
    result = await db.execute(
        select(DealPack)
        .where(DealPack.org_id == current_user.org_id)
        .where(DealPack.deleted_at.is_(None))
        .order_by(DealPack.created_at.desc())
    )
    packs = result.scalars().all()
    return [DealPackOut.model_validate(p) for p in packs]


@router.get("/packs/{pack_id}/deals", response_model=list[DealOut])
async def get_deals_in_pack(
    pack_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all deals in a pack."""
    result = await db.execute(
        select(Deal)
        .where(Deal.deal_pack_id == pack_id)
        .where(Deal.org_id == current_user.org_id)
    )
    deals = result.scalars().all()
    return [DealOut.model_validate(d) for d in deals]


@router.get("/{deal_id}", response_model=DealOut)
async def get_deal(
    deal_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific deal."""
    result = await db.execute(
        select(Deal).where(Deal.id == deal_id).where(Deal.org_id == current_user.org_id)
    )
    deal = result.scalar_one_or_none()
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")
    return DealOut.model_validate(deal)