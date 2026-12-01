from fastapi import status

from common.exception_handler import exception_handler


@exception_handler(status.HTTP_400_BAD_REQUEST)
class TagParentCycleError(Exception):
    """Raised when a tag would become its own ancestor: its parent is the tag
    itself or one of its descendants."""

    def __init__(self, tag_id: int) -> None:
        super().__init__(
            f"Tag {tag_id} cannot be below itself: its parent is the tag or one of "
            "its descendants."
        )
