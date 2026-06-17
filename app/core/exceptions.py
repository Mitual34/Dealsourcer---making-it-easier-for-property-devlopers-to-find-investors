class DealSourcerError(Exception):
    """Base exception for DealSourcer."""
    pass


class QuarantineError(DealSourcerError):
    """Raised when an item is quarantined."""
    pass


class RiskGateFailedError(DealSourcerError):
    """Raised when a risk gate fails."""
    pass


class NotFoundError(DealSourcerError):
    """Raised when an entity is not found."""
    pass