import pandas as pd
import io
import boto3
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.models.deal import Deal, DealPack
from app.services.audit import create_audit_log


async def extract_deals_from_pack(pack: DealPack, db: AsyncSession) -> list[Deal]:
    """
    Extract and normalize deals from an uploaded file.
    Supports CSV and Excel formats.
    """
    # Download from S3
    s3 = boto3.client(
        "s3",
        endpoint_url=settings.aws_endpoint_url,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
    )

    response = s3.get_object(Bucket=settings.aws_bucket_name, Key=pack.storage_key)
    content = response["Body"].read()

    # Parse based on file extension
    filename = pack.original_filename.lower()
    if filename.endswith(".csv"):
        df = pd.read_csv(io.BytesIO(content))
    elif filename.endswith((".xlsx", ".xls")):
        df = pd.read_excel(io.BytesIO(content))
    else:
        raise ValueError(f"Unsupported file type: {filename}")

    # Expected columns mapping
    column_mapping = {
        "name": ["name", "project_name", "development_name"],
        "location": ["location", "city", "address", "region"],
        "property_type": ["property_type", "type", "asset_class"],
        "deal_size_usd": ["deal_size", "investment_amount", "value", "amount"],
        "developer": ["developer", "sponsor", "developer_name"],
    }

    # Find actual columns
    actual_columns = {}
    for target, possibilities in column_mapping.items():
        for col in df.columns:
            if col.lower() in possibilities:
                actual_columns[target] = col
                break

    # Validate required columns
    required = ["name", "location", "property_type", "deal_size_usd", "developer"]
    missing = [r for r in required if r not in actual_columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    # Create deals
    deals = []
    for _, row in df.iterrows():
        deal = Deal(
            org_id=pack.org_id,
            deal_pack_id=pack.id,
            name=str(row[actual_columns["name"]]),
            location=str(row[actual_columns["location"]]),
            property_type=str(row[actual_columns["property_type"]]),
            deal_size_usd=float(row[actual_columns["deal_size_usd"]]),
            developer=str(row[actual_columns["developer"]]),
            normalized_data={"original_row": row.to_dict()},
        )
        db.add(deal)
        deals.append(deal)

    await db.flush()

    # Audit log
    await create_audit_log(
        db, pack.org_id, "system",
        "deals_extracted", "deal_pack", str(pack.id),
        None, {"count": len(deals), "columns_found": actual_columns}
    )

    return deals