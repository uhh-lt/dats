from fastapi import HTTPException, status

from common.exception_handler import exception_handler

credentials_exception = HTTPException(
    status_code=status.HTTP_403_FORBIDDEN,
    detail="Could not validate credentials",
    headers={"WWW-Authenticate": "Bearer"},
)


@exception_handler(status.HTTP_403_FORBIDDEN)
class ForbiddenError(Exception):
    def __init__(self):
        super().__init__("User is not authorized")


@exception_handler(status.HTTP_403_FORBIDDEN)
class NoSessionTokenError(Exception):
    """Raised when the bearer token of a session sync is no access token with an
    expiry (an API key, or a token without expiry), so no session can follow it."""

    def __init__(self, reason: str) -> None:
        super().__init__(f"The bearer token cannot become a session: {reason}")


@exception_handler(status.HTTP_403_FORBIDDEN)
class UnusableRefreshTokenError(Exception):
    """Raised when a refresh token is expired or revoked after its grace period.
    A client never sends such a token, so it may be stolen and the caller revokes
    all refresh tokens of `user_id`."""

    def __init__(self, user_id: int) -> None:
        super().__init__("Could not validate credentials")
        self.user_id = user_id


@exception_handler(status.HTTP_400_BAD_REQUEST)
class InvalidError(Exception):
    def __init__(self, note=None):
        note_description = f": {note}" if note is not None else ""
        super().__init__(f"Invalid Request{note_description}")


class OIDCNotEnabledError(Exception):
    def __init__(self) -> None:
        super().__init__("OIDC authentication is not enabled")


class OIDCProviderNotFoundError(Exception):
    def __init__(self, provider: str) -> None:
        super().__init__(f"OIDC provider '{provider}' does not exist")


class OIDCAuthenticationError(Exception):
    def __init__(self) -> None:
        super().__init__("Authentication failed")
