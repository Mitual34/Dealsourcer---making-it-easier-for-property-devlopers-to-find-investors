import random
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.deal import Deal
from app.models.investor import Investor


async def scout_investors_for_deal(deal: Deal, db: AsyncSession) -> list[Investor]:
    """
    Scout potential investors for a given deal.
    Mock implementation - replace with real investor database API.
    """
    # Mock investor data based on deal location
    mock_investors = [
        {
            "name": "James Whitfield",
            "company": "Whitfield Capital",
            "email": "james@whitfieldcapital.com",
            "location": deal.location,
        },
        {
            "name": "Sarah Chen",
            "company": "Chen Family Office",
            "email": "sarah@chenfo.com",
            "location": deal.location.split(",")[0] if "," in deal.location else deal.location,
        },
        {
            "name": "Michael Okafor",
            "company": "Okafor Investments",
            "email": "michael@okaforinvestments.com",
            "location": "London",
        },
        {
            "name": "Emma Rodriguez",
            "company": "Rodriguez Real Estate",
            "email": "emma@rodriguezre.com",
            "location": "Manchester",
        },
        {
            "name": "David Kim",
            "company": "Kim Asset Management",
            "email": "david@kimasset.com",
            "location": "Birmingham",
        },
    ]

    # Filter by location relevance
    relevant = []
    for inv_data in mock_investors:
        # Simple location matching
        if inv_data["location"].lower() in deal.location.lower() or deal.location.lower() in inv_data["location"].lower():
            relevant.append(inv_data)
        elif random.random() < 0.3:  # 30% chance for nearby locations
            relevant.append(inv_data)

    # Create investor records
    investors = []
    for inv_data in relevant[:10]:  # Max 10 investors per deal
        investor = Investor(
            org_id=deal.org_id,
            name=inv_data["name"],
            company=inv_data["company"],
            email=inv_data["email"],
            location=inv_data["location"],
            external_sources={"source": "mock_investor_db"},
            enrichment_status="pending",
        )
        db.add(investor)
        investors.append(investor)

    await db.flush()
    return investors