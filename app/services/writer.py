import random
from app.models.investor import LeadProfile


async def generate_outreach_draft(lead_profile: LeadProfile) -> dict:
    """
    Generate a personalized outreach draft using LLM.
    Mock implementation - replace with actual LLM call.
    """
    # Load deal and investor data
    deal = lead_profile.deal
    investor = lead_profile.investor

    # Templates
    subjects = [
        f"Investment opportunity in {deal.location}",
        f"New development project: {deal.name}",
        f"Property investment - {deal.location}",
        f"{deal.property_type} opportunity in {deal.location}",
    ]

    # Generate personalized body
    body = f"""Dear {investor.name},

I hope this message finds you well.

We're excited to share an investment opportunity in {deal.location} - a {deal.property_type} development project valued at ${deal.deal_size_usd:,.0f}.

Given your track record with {investor.enrichment_data.get('past_deals', 'similar')} past investments, we believe this aligns with your portfolio strategy.

Would you be available for a brief call next week to discuss further?

Best regards,
DealSourcer Team
"""

    # Add personalization if enrichment data exists
    if investor.enrichment_data.get("preferred_sectors"):
        sectors = ", ".join(investor.enrichment_data["preferred_sectors"])
        body += f"\n\nP.S. We noticed your interest in {sectors} - this project fits that profile."

    # Tone metadata (for risk gate 3)
    tone_metadata = {
        "confidence": round(random.uniform(0.75, 0.95), 2),
        "personalization_score": round(random.uniform(0.6, 0.9), 2),
        "word_count": len(body.split()),
        "has_company_name": investor.company in body,
        "has_investor_name": investor.name in body,
    }

    return {
        "subject": random.choice(subjects),
        "body": body,
        "tone_metadata": tone_metadata,
    }