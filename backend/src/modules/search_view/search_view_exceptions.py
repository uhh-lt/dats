from fastapi import status

from common.exception_handler import exception_handler


@exception_handler(status.HTTP_400_BAD_REQUEST)
class InvalidSearchViewOrderError(Exception):
    pass


@exception_handler(status.HTTP_400_BAD_REQUEST)
class InvalidSearchViewError(Exception):
    """Raised when a patch leaves a search view in a state its validators reject
    (e.g. a board layout without a grouping)."""

    def __init__(self, reason: str) -> None:
        super().__init__(f"The updated search view is invalid: {reason}")
