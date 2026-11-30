from fastapi import status

from common.common_exceptions import NotFoundError
from common.exception_handler import exception_handler


class NoSuchObjectInElasticSearchError(NotFoundError):
    def __init__(self, index_name: str, id: int):
        super().__init__(
            (f"There exists no Object with ID={id} in Index {index_name} ")
        )


@exception_handler(status.HTTP_400_BAD_REQUEST)
class ElasticSearchWindowError(Exception):
    """Raised when a page of a full-text search reaches beyond the hits
    Elasticsearch pages through (its result window)."""

    def __init__(self, window: int) -> None:
        super().__init__(
            f"A full-text search pages through the first {window} hits only; "
            "narrow the search or choose an earlier page."
        )
