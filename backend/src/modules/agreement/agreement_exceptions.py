from common.common_exceptions import NotFoundError


class AgreementAnnotatorsNotInProjectError(NotFoundError):
    """Raised when an agreement evaluation references annotators outside the
    project (404, as every id the route reads that is not in the project)."""

    def __init__(self, project_id: int, user_ids: list[int]) -> None:
        super().__init__(
            f"The annotators {user_ids} are no members of project {project_id}!"
        )
