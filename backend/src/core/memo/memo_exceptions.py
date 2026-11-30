from fastapi import status

from common.exception_handler import exception_handler


@exception_handler(status.HTTP_400_BAD_REQUEST)
class MemoSuggestionNotSupportedError(Exception):
    """Raised when a memo is suggested for an object the LLM cannot summarize
    (a span group, an audio or a video document)."""

    def __init__(self, what: str) -> None:
        super().__init__(f"Memo suggestions are not supported for {what}.")
