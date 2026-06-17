import asyncio
from celery import Task
from app.workers.celery_app import celery_app
from app.db.session import AsyncSessionLocal
from sqlalchemy import select
from app.models.deal import DealPack, DealPackStatus, Deal
from app.models.investor import Investor, LeadProfile, ScoringRun
from app.models.risk import RiskGateCheck, GateType, EntityType, Severity
from app.models.outreach import OutreachDraft, DraftStatus, CreatedBy, ReviewQueueItem
from app.models.quarantine import QuarantineItem, QuarantineItemType, QuarantineStatus
from app.models.settings import Settings
from app.services.deal_processor import extract_deals_from_pack
from app.services.scout import scout_investors_for_deal as scout_investors_service
from app.services.enricher import enrich_investor
from app.services.scorer import compute_scores
from app.services.risk_gates import run_risk_gate_1, run_risk_gate_2, run_risk_gate_3
from app.services.writer import generate_outreach_draft
from app.services.audit import create_audit_log
from datetime import datetime


def run_async(coro):
    """Run an async coroutine from a sync Celery task."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, max_retries=3, name="process_deal_pack")
def process_deal_pack(self, pack_id: str):
    """Main pipeline: process uploaded deal pack."""

    async def _process():
        async with AsyncSessionLocal() as db:
            # Get pack
            pack = await db.get(DealPack, pack_id)
            if not pack:
                raise ValueError(f"Deal pack {pack_id} not found")

            try:
                # Extract deals from file
                deals = await extract_deals_from_pack(pack, db)

                # For each deal, scout investors
                for deal in deals:
                    scout_investors_for_deal.delay(str(deal.id))

                # Update pack status
                pack.status = DealPackStatus.COMPLETED
                await db.commit()

                # Audit log
                await create_audit_log(
                    db, pack.org_id, "system",
                    "deal_pack_processed", "deal_pack", pack_id,
                    None, {"deals_count": len(deals)}
                )

                return {"pack_id": pack_id, "deals_processed": len(deals), "status": "completed"}

            except Exception as e:
                pack.status = DealPackStatus.FAILED
                await db.commit()
                raise self.retry(exc=e, countdown=60)

    return run_async(_process())


@celery_app.task(name="scout_investors_for_deal")
def scout_investors_for_deal(deal_id: str):
    """Scout investors for a specific deal."""

    async def _scout():
        async with AsyncSessionLocal() as db:
            # Get deal
            deal = await db.get(Deal, deal_id)
            if not deal:
                raise ValueError(f"Deal {deal_id} not found")

            # Get organization settings
            settings_result = await db.execute(
                select(Settings).where(Settings.org_id == deal.org_id)
            )
            org_settings = settings_result.scalar_one_or_none()

            # Scout investors (service fn, aliased to avoid shadowing this task)
            investors = await scout_investors_service(deal, db)

            # Create lead profiles and start enrichment for each
            for investor in investors:
                profile = LeadProfile(
                    org_id=deal.org_id,
                    deal_id=deal.id,
                    investor_id=investor.id,
                )
                db.add(profile)
                await db.flush()

                # Start enrichment + scoring chain
                enrich_and_score_lead.delay(str(profile.id))

            await db.commit()

            # Audit log
            await create_audit_log(
                db, deal.org_id, "system",
                "investors_scouted", "deal", deal_id,
                None, {"count": len(investors)}
            )

            return {"deal_id": deal_id, "investors_found": len(investors)}

    return run_async(_scout())


@celery_app.task(name="enrich_and_score_lead")
def enrich_and_score_lead(lead_profile_id: str):
    """Enrich investor, run risk gates 1 & 2, compute scores."""

    async def _enrich():
        async with AsyncSessionLocal() as db:
            # Get profile with relationships
            profile = await db.get(LeadProfile, lead_profile_id)
            if not profile:
                raise ValueError(f"Lead profile {lead_profile_id} not found")

            await db.refresh(profile, attribute_names=["deal", "investor"])

            deal = profile.deal
            investor = profile.investor

            # Get settings
            settings_result = await db.execute(
                select(Settings).where(Settings.org_id == profile.org_id)
            )
            org_settings = settings_result.scalar_one_or_none()

            # Enrich investor
            enrichment = await enrich_investor(investor)
            investor.enrichment_data = enrichment
            investor.enrichment_status = "enriched"

            # RISK GATE 1: Data Quality
            rg1_passed, details1, severity1 = await run_risk_gate_1(investor, enrichment)
            gate1 = RiskGateCheck(
                org_id=profile.org_id,
                gate_type=GateType.DATA_QUALITY,
                entity_type=EntityType.LEAD_PROFILE,
                entity_id=lead_profile_id,
                passed=rg1_passed,
                severity=severity1,
                details=details1,
            )
            db.add(gate1)

            if not rg1_passed:
                # Quarantine the lead
                quarantine = QuarantineItem(
                    org_id=profile.org_id,
                    item_type=QuarantineItemType.LEAD,
                    item_id=lead_profile_id,
                    reason=f"Risk Gate 1 failed: {details1.get('reason')}",
                    risk_gate_id=gate1.id,
                    status=QuarantineStatus.PENDING_REVIEW,
                )
                db.add(quarantine)
                await db.commit()

                await create_audit_log(
                    db, profile.org_id, "system",
                    "lead_quarantined", "lead_profile", lead_profile_id,
                    None, {"gate": "data_quality", "reason": details1.get("reason")}
                )
                return {"lead_profile_id": lead_profile_id, "status": "quarantined", "gate": "data_quality"}

            # Compute scores
            scores = await compute_scores(deal, investor)
            profile.fit_score = scores["fit"]
            profile.capacity_score = scores["capacity"]
            profile.warmth_score = scores["warmth"]
            profile.total_score = scores["total"]

            # Create scoring run
            scoring_run = ScoringRun(
                org_id=profile.org_id,
                deal_id=deal.id,
                algorithm_version="1.0",
                completed_at=datetime.utcnow(),
            )
            db.add(scoring_run)
            await db.flush()
            profile.scoring_run_id = scoring_run.id

            # RISK GATE 2: Compliance
            rg2_passed, details2, severity2 = await run_risk_gate_2(profile, investor, org_settings)
            gate2 = RiskGateCheck(
                org_id=profile.org_id,
                gate_type=GateType.COMPLIANCE,
                entity_type=EntityType.LEAD_PROFILE,
                entity_id=lead_profile_id,
                passed=rg2_passed,
                severity=severity2,
                details=details2,
            )
            db.add(gate2)

            if not rg2_passed:
                quarantine = QuarantineItem(
                    org_id=profile.org_id,
                    item_type=QuarantineItemType.LEAD,
                    item_id=lead_profile_id,
                    reason=f"Risk Gate 2 failed: {details2.get('reason')}",
                    risk_gate_id=gate2.id,
                    status=QuarantineStatus.PENDING_REVIEW,
                )
                db.add(quarantine)
                await db.commit()

                await create_audit_log(
                    db, profile.org_id, "system",
                    "lead_quarantined", "lead_profile", lead_profile_id,
                    None, {"gate": "compliance", "reason": details2.get("reason")}
                )
                return {"lead_profile_id": lead_profile_id, "status": "quarantined", "gate": "compliance"}

            await db.commit()

            # Proceed to write draft
            write_outreach_draft.delay(lead_profile_id)

            return {"lead_profile_id": lead_profile_id, "status": "scored", "scores": scores}

    return run_async(_enrich())


@celery_app.task(name="write_outreach_draft")
def write_outreach_draft(lead_profile_id: str):
    """Generate outreach draft and run risk gate 3."""

    async def _write():
        async with AsyncSessionLocal() as db:
            # Get profile with relationships
            profile = await db.get(LeadProfile, lead_profile_id)
            if not profile:
                raise ValueError(f"Lead profile {lead_profile_id} not found")

            await db.refresh(profile, attribute_names=["deal", "investor"])

            # Get settings
            settings_result = await db.execute(
                select(Settings).where(Settings.org_id == profile.org_id)
            )
            org_settings = settings_result.scalar_one_or_none()

            # Generate draft
            draft_data = await generate_outreach_draft(profile)

            draft = OutreachDraft(
                org_id=profile.org_id,
                lead_profile_id=lead_profile_id,
                subject=draft_data["subject"],
                body=draft_data["body"],
                tone_metadata=draft_data["tone_metadata"],
                status=DraftStatus.DRAFT,
                created_by=CreatedBy.SYSTEM,
            )
            db.add(draft)
            await db.flush()

            # RISK GATE 3: Tone Authenticity
            rg3_passed, details3, severity3 = await run_risk_gate_3(draft, org_settings)
            gate3 = RiskGateCheck(
                org_id=profile.org_id,
                gate_type=GateType.TONE_AUTHENTICITY,
                entity_type=EntityType.OUTREACH_DRAFT,
                entity_id=draft.id,
                passed=rg3_passed,
                severity=severity3,
                details=details3,
            )
            db.add(gate3)

            if not rg3_passed:
                draft.status = DraftStatus.RISK_GATE_FAILED
                quarantine = QuarantineItem(
                    org_id=profile.org_id,
                    item_type=QuarantineItemType.OUTREACH_DRAFT,
                    item_id=draft.id,
                    reason=f"Risk Gate 3 failed: {details3.get('reason')}",
                    risk_gate_id=gate3.id,
                    status=QuarantineStatus.PENDING_REVIEW,
                )
                db.add(quarantine)
                await db.commit()

                await create_audit_log(
                    db, profile.org_id, "system",
                    "draft_quarantined", "outreach_draft", draft.id,
                    None, {"gate": "tone_authenticity", "reason": details3.get("reason")}
                )
                return {"lead_profile_id": lead_profile_id, "status": "quarantined", "gate": "tone_authenticity"}

            # Passed: move to human review
            draft.status = DraftStatus.IN_REVIEW
            review_item = ReviewQueueItem(
                org_id=profile.org_id,
                outreach_draft_id=draft.id,
                review_status="pending",
            )
            db.add(review_item)
            await db.commit()

            await create_audit_log(
                db, profile.org_id, "system",
                "draft_created", "outreach_draft", draft.id,
                None, {"status": "in_review", "lead_profile_id": lead_profile_id}
            )

            return {"lead_profile_id": lead_profile_id, "status": "in_review", "draft_id": str(draft.id)}

    return run_async(_write())