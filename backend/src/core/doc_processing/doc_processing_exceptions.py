from fastapi import status

from common.exception_handler import exception_handler


class LanguageNotSupportedError(Exception):
    def __init__(self, detected_language: str) -> None:
        super().__init__(
            f"The detected language '{detected_language}' is not supported by DATS!"
        )


@exception_handler(status.HTTP_400_BAD_REQUEST)
class UnsupportedMimeTypeError(Exception):
    def __init__(self, mime_type: str | None) -> None:
        if mime_type is None:
            super().__init__("Could not determine MIME type of uploaded file!")
        else:
            super().__init__(f"Document with MIME type {mime_type} not supported!")


@exception_handler(status.HTTP_400_BAD_REQUEST)
class NoFilesProcessedError(Exception):
    def __init__(self) -> None:
        super().__init__("No files were processed or no job was started.")


@exception_handler(status.HTTP_400_BAD_REQUEST)
class StepNotPlannedError(Exception):
    """Raised when the step of a feature is recomputed for documents it is not
    planned for: Recompute plans only the missing core steps; enabling or
    completing the feature plans its steps."""

    def __init__(self, step: str, sdoc_ids: list[int]) -> None:
        super().__init__(
            f"Step '{step}' is not planned for the documents {sdoc_ids}. It belongs "
            "to a feature: enable or complete the feature that needs it to compute it."
        )


@exception_handler(status.HTTP_409_CONFLICT)
class SourceDocumentFilenameExistsError(Exception):
    def __init__(self, filename: str) -> None:
        super().__init__(
            f"Cannot upload the file '{filename}': the project has a document "
            "with this filename!"
        )


@exception_handler(status.HTTP_400_BAD_REQUEST)
class ErroneousArchiveError(Exception):
    def __init__(self, archive_name: str, msg: str | None = None) -> None:
        super().__init__(
            f"Error with Archive {archive_name}{': ' + msg if msg else ''}"
        )


class NoValidDocumentInArchiveError(Exception):
    def __init__(self, archive_name: str) -> None:
        super().__init__(
            f"Archive extraction failed! No valid document found in {archive_name}."
        )


@exception_handler(status.HTTP_400_BAD_REQUEST)
class UploadWithoutFilenameError(Exception):
    def __init__(self) -> None:
        super().__init__("Uploaded file has no filename!")


@exception_handler(status.HTTP_400_BAD_REQUEST)
class UnknownSortColumnError(Exception):
    """Raised when a sort names neither a step nor a column of the document."""

    def __init__(self, column: str) -> None:
        super().__init__(f"Cannot sort by {column}: it is no step and no column.")


@exception_handler(status.HTTP_400_BAD_REQUEST)
class SourceDocumentSelectionError(Exception):
    """Raised when a retry or recompute gets no documents or documents of several
    doctypes."""

    def __init__(self, reason: str) -> None:
        super().__init__(f"Invalid document selection: {reason}")


@exception_handler(status.HTTP_422_UNPROCESSABLE_ENTITY)
class InvalidProcessingSettingsError(Exception):
    """Raised when the settings form field of an upload is no valid
    ProcessingSettings JSON (a malformed request, 422)."""

    def __init__(self, reason: str) -> None:
        super().__init__(f"Invalid settings: {reason}")


@exception_handler(status.HTTP_400_BAD_REQUEST)
class StepNotForDoctypeError(Exception):
    """Raised when a processing step is recomputed for documents of a doctype
    the step does not process."""

    def __init__(self, processing_step: str, doctype: str) -> None:
        super().__init__(
            f"Processing step '{processing_step}' is not valid for doctype '{doctype}'"
        )
