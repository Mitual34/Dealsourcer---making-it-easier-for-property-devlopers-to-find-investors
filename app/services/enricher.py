import random
from app.models.investor import Investor


async def enrich_investor(investor: Investor) -> dict:
    """
    Enrich investor data from external APIs.
    Mock implementation - replace with real API calls.
    """
    # Simulate API call delay
    import asyncio
    await asyncio.sleep(0.1)

    # Mock enrichment data
    return {
        "confidence": round(random.uniform(0.7, 0.98), 2),
        "linkedin": f"https://linkedin.com/in/{investor.name.lower().replace(' ', '')}",
        "past_deals": random.randint(5, 50),
        "investment_range_min": random.randint(1, 20) * 1_000_000,
        "investment_range_max": random.randint(30, 200) * 1_000_000,
        "preferred_sectors": random.sample(["residential", "commercial", "mixed-use", "industrial"], k=2),
        "verified_email": investor.email,
        "phone": f"+44 {random.randint(7000, 7999)} {random.randint(100000, 999999)}",
        "company_size": random.choice(["small", "medium", "large"]),
        "years_active": random.randint(5, 30),
    }