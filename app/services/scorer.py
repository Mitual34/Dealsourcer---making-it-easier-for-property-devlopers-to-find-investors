import random
import math
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.deal import Deal
from app.models.investor import Investor


async def compute_scores(deal: Deal, investor: Investor) -> dict:
    """
    Compute fit, capacity, and warmth scores for a lead.
    Returns scores from 0-10 each, plus total.
    """
    # Fit score: based on property type match and location
    fit_score = _calculate_fit_score(deal, investor)

    # Capacity score: based on investor's past deals and investment range
    capacity_score = _calculate_capacity_score(investor, deal.deal_size_usd)

    # Warmth score: based on engagement signals
    warmth_score = _calculate_warmth_score(investor)

    # Total score (weighted average, max 30)
    total_score = fit_score + capacity_score + warmth_score

    return {
        "fit": fit_score,
        "capacity": capacity_score,
        "warmth": warmth_score,
        "total": total_score,
    }


def _calculate_fit_score(deal: Deal, investor: Investor) -> int:
    """Calculate fit score (0-10)."""
    score = 5  # base

    # Location match
    if deal.location.lower() == investor.location.lower():
        score += 3
    elif deal.location.split(",")[0].strip().lower() == investor.location.split(",")[0].strip().lower():
        score += 1

    # Property type preferences from enrichment data
    preferred = investor.enrichment_data.get("preferred_sectors", [])
    if deal.property_type.lower() in [p.lower() for p in preferred]:
        score += 2

    return min(10, max(0, score))


def _calculate_capacity_score(investor: Investor, deal_size: float) -> int:
    """Calculate capacity score (0-10)."""
    enrichment = investor.enrichment_data
    min_range = enrichment.get("investment_range_min", 0)
    max_range = enrichment.get("investment_range_max", 0)

    if max_range == 0:
        return 5  # unknown

    # Check if deal size fits within investor's range
    if min_range <= deal_size <= max_range:
        return 10
    elif deal_size < min_range:
        # Deal too small - discount
        ratio = deal_size / min_range
        return int(5 * ratio) if ratio < 1 else 5
    else:
        # Deal too large - check if they've done similar
        past_deals = enrichment.get("past_deals", 0)
        if past_deals > 20:
            return 7  # experienced, might stretch
        else:
            return 3


def _calculate_warmth_score(investor: Investor) -> int:
    """Calculate warmth score based on engagement signals (0-10)."""
    # Mock: random but deterministic based on investor ID
    seed = hash(investor.id) % 100
    # Higher score if enrichment confidence is high
    confidence = investor.enrichment_data.get("confidence", 0.5)
    base_score = int(confidence * 10)

    # Add some randomness
    score = base_score + (seed % 3) - 1
    return min(10, max(0, score))