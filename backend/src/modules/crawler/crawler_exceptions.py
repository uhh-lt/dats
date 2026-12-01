from fastapi import status

from common.exception_handler import exception_handler


@exception_handler(status.HTTP_400_BAD_REQUEST)
class NoDataToCrawlError(Exception):
    def __init__(self, what_msg: str):
        super().__init__(what_msg)


@exception_handler(status.HTTP_422_UNPROCESSABLE_ENTITY)
class CrawlerURLNotAllowedError(Exception):
    """Raised when a crawler job gets a URL the server must not fetch (another
    scheme than http(s), or a host that is not public)."""

    def __init__(self, url: str, reason: str) -> None:
        super().__init__(f"The URL {url} cannot be crawled: {reason}.")


class CrawlerScriptFailedError(Exception):
    """Raised when the crawler script fails or writes no archive of the crawled
    pages."""

    def __init__(self, returncode: int) -> None:
        super().__init__(
            f"The crawler failed (exit code {returncode}) and crawled no pages."
        )
