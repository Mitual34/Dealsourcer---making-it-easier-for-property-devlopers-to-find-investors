import pytest
from unittest.mock import AsyncMock, Mock
from app.services.scorer import compute_scores
from app.services.risk_gates import run_risk_gate_1, run_risk_gate_3


@pytest.mark.asyncio
async def test_compute_scores():
    """Test score computation."""
    deal = Mock()
    deal.location = "London"
    deal.property_type = "Residential"
    deal.deal_size_usd = 50000000

    investor = Mock()
    investor.id = "test-id"
    investor.location = "London"
    investor.enrichment_data = {
        "preferred_sectors": ["Residential"],
        "investment_range_min": 10000000,
        "investment_range_max": 100000000,
        "confidence": 0.9,
    }

    scores = await compute_scores(deal, investor)
    assert "fit" in scores
    assert "capacity" in scores
    assert "warmth" in scores
    assert "total" in scores
    assert 0 <= scores["total"] <= 30


@pytest.mark.asyncio
async def test_risk_gate_1_passes():
    """Test risk gate 1 passes with good data."""
    investor = Mock()
    investor.email = "test@example.com"
    investor.company = "Test Co"
    investor.location = "London"

    enrichment = {"confidence": 0.85}

    passed, details, severity = await run_risk_gate_1(investor, enrichment)
    assert passed is True


@pytest.mark.asyncio
async def test_risk_gate_1_fails_missing_email():
    """Test risk gate 1 fails when email missing."""
    investor = Mock()
    investor.email = None
    investor.company = "Test Co"
    investor.location = "London"

    enrichment = {"confidence": 0.85}

    passed, details, severity = await run_risk_gate_1(investor, enrichment)
    assert passed is False
    assert "email" in details.get("missing_fields", [])