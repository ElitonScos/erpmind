"""Domain-level errors, mapped to HTTP responses at the API boundary."""


class DomainError(Exception):
    """Base class for business-rule violations."""


class NotFoundError(DomainError):
    pass


class InsufficientStockError(DomainError):
    pass


class InvalidTransitionError(DomainError):
    pass
