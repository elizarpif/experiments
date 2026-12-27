class DomainError(Exception):
    """Base class for domain errors; the API layer maps them to HTTP."""


class ValidationError(DomainError):
    pass


class AuthenticationError(DomainError):
    pass


class NotFoundError(DomainError):
    pass


class ConflictError(DomainError):
    pass


class ExternalServiceUnavailable(DomainError):
    pass


class ExternalServiceError(DomainError):
    pass


class ExternalServiceBadGateway(DomainError):
    """An upstream service rejected or failed the request (HTTP 502)."""
