from app.models.risk import Severity
from app.models.investor import Investor, LeadProfile
from app.models.outreach import OutreachDraft
from app.models.settings import Settings


async def run_risk_gate_1(investor: Investor, enrichment: dict) -> tuple[bool, dict, Severity]:
    """
    Risk Gate 1: Data Quality.
    Checks for missing required fields and low confidence.
    """
    missing = []

    # Check required fields
    if not investor.email:
        missing.append("email")
    if not investor.company:
        missing.append("company")
    if not investor.location:
        missing.append("location")

    # Check confidence
    confidence = enrichment.get("confidence", 0)
    if confidence < 0.75:
        missing.append(f"low_confidence ({confidence:.2f})")

    if missing:
        return False, {
            "reason": f"Data quality check failed",
            "missing_fields": missing,
            "confidence": confidence
        }, Severity.HIGH

    return True, {"message": "Data quality passed", "confidence": confidence}, Severity.LOW


async def run_risk_gate_2(
    lead_profile: LeadProfile,
    investor: Investor,
    settings: Settings | None = None
) -> tuple[bool, dict, Severity]:
    """
    Risk Gate 2: Compliance.
    Checks sanctions, blocked domains, restricted keywords.
    """
    # Default blocked domains if no settings
    blocked_domains = ["competitor.com", "blacklist.com", "sanctioned.org"]
    if settings and settings.risk_config.get("compliance", {}).get("blocked_domains"):
        blocked_domains = settings.risk_config["compliance"]["blocked_domains"]

    # Check email domain
    if "@" in investor.email:
        domain = investor.email.split("@")[1].lower()
        if domain in blocked_domains:
            return False, {
                "reason": f"Blocked domain: {domain}",
                "domain": domain
            }, Severity.CRITICAL

    # Check location against sanctioned regions
    sanctioned_regions = settings.risk_config.get("compliance", {}).get("sanctioned_regions", [])
    if sanctioned_regions and investor.location in sanctioned_regions:
        return False, {
            "reason": f"Sanctioned region: {investor.location}"
        }, Severity.CRITICAL

    # Check for suspicious patterns in enrichment data
    enrichment = investor.enrichment_data
    if enrichment.get("is_sanctioned", False):
        return False, {"reason": "Entity is on sanctions list"}, Severity.CRITICAL

    return True, {"message": "Compliance check passed"}, Severity.LOW


async def run_risk_gate_3(
    draft: OutreachDraft,
    settings: Settings | None = None
) -> tuple[bool, dict, Severity]:
    """
    Risk Gate 3: Tone Authenticity.
    Checks if message sounds human and doesn't contain red flags.
    """
    # Default blocked phrases
    blocked_phrases = ["guaranteed", "risk-free", "no risk", "sure thing"]
    if settings and settings.risk_config.get("tone", {}).get("blocked_phrases"):
        blocked_phrases = settings.risk_config["tone"]["blocked_phrases"]

    body_lower = draft.body.lower()
    found_phrases = [phrase for phrase in blocked_phrases if phrase in body_lower]

    if found_phrases:
        return False, {
            "reason": f"Contains blocked phrases: {found_phrases}",
            "found_phrases": found_phrases
        }, Severity.HIGH

    # Check personalization score (mock)
    personalization_score = draft.tone_metadata.get("personalization_score", 0.5)
    min_personalization = settings.risk_config.get("tone", {}).get("min_personalization_score", 0.6) if settings else 0.6

    if personalization_score < min_personalization:
        return False, {
            "reason": f"Personalization score too low: {personalization_score:.2f} < {min_personalization}",
            "personalization_score": personalization_score
        }, Severity.MEDIUM

    # Check human-like confidence
    human_like_confidence = draft.tone_metadata.get("confidence", 0.7)
    min_confidence = settings.risk_config.get("tone", {}).get("min_human_like_confidence", 0.8) if settings else 0.8

    if human_like_confidence < min_confidence:
        return False, {
            "reason": f"Message sounds robotic (confidence: {human_like_confidence:.2f})",
            "confidence": human_like_confidence
        }, Severity.MEDIUM

    return True, {
        "message": "Tone check passed",
        "personalization_score": personalization_score,
        "confidence": human_like_confidence
    }, Severity.LOW