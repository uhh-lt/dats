from fastapi import status

from common.exception_handler import exception_handler


@exception_handler(status.HTTP_409_CONFLICT)
class SystemCodeConflictError(Exception):
    """Raised when a system code cannot be created because a code of its name
    exists in the project as a user code or with another parent."""

    def __init__(self, project_id: int, name: str, reason: str) -> None:
        super().__init__(
            f"The system code '{name}' cannot be created in project {project_id}: "
            f"{reason}"
        )


@exception_handler(status.HTTP_400_BAD_REQUEST)
class CodeParentCycleError(Exception):
    """Raised when a code would become its own ancestor: its parent is the code
    itself or one of its descendants."""

    def __init__(self, code_id: int) -> None:
        super().__init__(
            f"Code {code_id} cannot be below itself: its parent is the code or one "
            "of its descendants."
        )
