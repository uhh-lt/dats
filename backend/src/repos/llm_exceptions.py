from fastapi import status

from common.common_exceptions import NotFoundError
from common.exception_handler import exception_handler


class LLMChatSessionNotFoundError(NotFoundError):
    """Raised for a chat session of another project or user, as if it did not
    exist."""

    def __init__(self, session_id: str) -> None:
        super().__init__(f"Chat session {session_id} does not exist.")


@exception_handler(status.HTTP_400_BAD_REQUEST)
class UnknownLLMModelError(Exception):
    """Raised when a request names an LLM the provider does not serve."""

    def __init__(self, model: str, available_models: list[str]) -> None:
        super().__init__(
            f"Model '{model}' is not available. Available models: "
            f"{sorted(available_models)}"
        )
