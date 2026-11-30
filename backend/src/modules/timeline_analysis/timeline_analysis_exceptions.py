from fastapi import status

from common.exception_handler import exception_handler


@exception_handler(status.HTTP_400_BAD_REQUEST)
class TimelineAnalysisConceptTypeError(Exception):
    """Raised when a concept's filter is of another type than its timeline
    analysis."""

    def __init__(self, concept_id: str, analysis_type: str, filter_type: str) -> None:
        super().__init__(
            f"Concept {concept_id} has a {filter_type} filter, but the timeline "
            f"analysis is of type {analysis_type}."
        )


@exception_handler(status.HTTP_400_BAD_REQUEST)
class TimelineAnalysisAggregationMissingError(Exception):
    """Raised when a timeline analysis of annotations has no annotation
    aggregation type."""

    def __init__(self, analysis_type: str) -> None:
        super().__init__(
            f"A timeline analysis of type {analysis_type} needs an "
            "annotation_aggregation_type."
        )
