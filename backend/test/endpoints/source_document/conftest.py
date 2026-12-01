from typing import TypedDict

import pytest

from common.doc_type_enum import DocType
from common.meta_type_enum import MetaType
from common.sdoc_status_enum import SDocStatus
from core.annotation.sentence_annotation_crud import crud_sentence_anno
from core.annotation.sentence_annotation_dto import SentenceAnnotationCreate
from core.annotation.sentence_annotation_orm import SentenceAnnotationORM
from core.annotation.sentence_annotation_service import SentenceAnnotationService
from core.artefacts.thumbnail.thumbnail_file_crud import (
    THUMBNAIL_FILENAME,
    crud_thumbnail_file,
)
from core.artefacts.thumbnail.web_image_file_crud import (
    WEB_IMAGE_FILENAME,
    crud_web_image_file,
)
from core.code.code_crud import crud_code
from core.code.code_dto import CodeCreate
from core.code.code_orm import CodeORM
from core.doc.folder_crud import crud_folder
from core.doc.folder_dto import FolderCreate
from core.doc.folder_enum import FolderType
from core.doc.folder_orm import FolderORM
from core.doc.source_document_crud import crud_sdoc
from core.doc.source_document_data_crud import crud_sdoc_data
from core.doc.source_document_data_dto import SourceDocumentDataCreate
from core.doc.source_document_dto import (
    SourceDocumentCreate,
)
from core.doc.source_document_file_crud import crud_sdoc_file
from core.doc.source_document_orm import SourceDocumentORM
from core.metadata.project_metadata_crud import crud_project_meta
from core.metadata.project_metadata_dto import ProjectMetadataCreate
from core.metadata.project_metadata_orm import ProjectMetadataORM
from core.project.project_crud import crud_project
from core.project.project_dto import ProjectCreate
from core.project.project_orm import ProjectORM
from core.project.project_service import ProjectService
from dats_test_utils import (
    ProjectWithSdoc,
    create_project_with_sdoc,
    create_text_document,
)
from feature_test_utils import create_project_with_features
from pipeline_test_utils import set_step_status


class ProjectWithSdocsInSameFolder(TypedDict):
    project: ProjectORM
    folder: FolderORM
    source_documents: list[SourceDocumentORM]


@pytest.fixture(scope="function")
def project_with_sdocs_in_same_folder(
    db_session, test_project
) -> ProjectWithSdocsInSameFolder:
    """Create a project for the test user with two source documents in the same folder."""

    # Create a folder in the project
    folder = crud_folder.create(
        db=db_session,
        project_id=test_project.id,
        create_dto=FolderCreate(
            name="Test Folder",
            parent_id=None,
            folder_type=FolderType.SDOC_FOLDER,
        ),
    )

    # Create a source document in the folder
    sdoc1 = crud_sdoc.create(
        db=db_session,
        project_id=test_project.id,
        create_dto=SourceDocumentCreate(
            filename="test_document1.txt",
            name="Test Document 1",
            doctype=DocType.text,
            folder_id=folder.id,
        ),
    )

    crud_sdoc_data.create(
        db=db_session,
        project_id=sdoc1.project_id,
        create_dto=SourceDocumentDataCreate(
            id=sdoc1.id,
            content="This is a test document. It has two sentences.",
            raw_html="<p>This is a test document. It has two sentences.</p>",
            html="<p><sent>This is a test document.</sent> <sent>It has two sentences.</sent></p>",
            token_starts=[0, 5, 8, 10, 15, 25, 28, 32, 36],
            token_ends=[4, 7, 9, 14, 23, 27, 31, 35, 45],
            sentence_starts=[0, 25],
            sentence_ends=[24, 46],
            token_time_starts=None,
            token_time_ends=None,
        ),
    )

    # Create another source document in the same folder
    sdoc2 = crud_sdoc.create(
        db=db_session,
        project_id=test_project.id,
        create_dto=SourceDocumentCreate(
            filename="test_document2.txt",
            name="Test Document 2",
            doctype=DocType.text,
            folder_id=folder.id,
        ),
    )

    crud_sdoc_data.create(
        db=db_session,
        project_id=sdoc2.project_id,
        create_dto=SourceDocumentDataCreate(
            id=sdoc2.id,
            content="This is a test document. It has two sentences.",
            raw_html="<p>This is a test document. It has two sentences.</p>",
            html="<p><sent>This is a test document.</sent> <sent>It has two sentences.</sent></p>",
            token_starts=[0, 5, 8, 10, 15, 25, 28, 32, 36],
            token_ends=[4, 7, 9, 14, 23, 27, 31, 35, 45],
            sentence_starts=[0, 25],
            sentence_ends=[24, 46],
            token_time_starts=None,
            token_time_ends=None,
        ),
    )

    # Commit the changes to the database and refresh the objects
    db_session.commit()
    db_session.refresh(test_project)
    db_session.refresh(folder)
    db_session.refresh(sdoc1)
    db_session.refresh(sdoc2)

    return {
        "project": test_project,
        "folder": folder,
        "source_documents": [sdoc1, sdoc2],
    }


class ProjectWithMixedDoctypesInSameFolder(TypedDict):
    """This fixture sets up the following project (the test project):

    - Folder "Mixed Folder" (SDOC_FOLDER, no parent) with four documents, one per
      document type, whose filenames sort against the document type order:
      - "a_video.mp4" (video)
      - "b_audio.mp3" (audio)
      - "c_image.png" (image)
      - "d_text.txt" (text)

    The documents have no data or files. `by_doctype` maps each document type to
    its document.
    """

    project: ProjectORM
    folder: FolderORM
    by_doctype: dict[DocType, SourceDocumentORM]


@pytest.fixture(scope="function")
def project_with_mixed_doctypes_in_same_folder(
    db_session, test_project
) -> ProjectWithMixedDoctypesInSameFolder:
    folder = crud_folder.create(
        db=db_session,
        project_id=test_project.id,
        create_dto=FolderCreate(
            name="Mixed Folder", parent_id=None, folder_type=FolderType.SDOC_FOLDER
        ),
    )
    filenames = {
        DocType.video: "a_video.mp4",
        DocType.audio: "b_audio.mp3",
        DocType.image: "c_image.png",
        DocType.text: "d_text.txt",
    }
    by_doctype = {
        doctype: crud_sdoc.create(
            db=db_session,
            project_id=test_project.id,
            create_dto=SourceDocumentCreate(
                filename=filename, name=filename, doctype=doctype, folder_id=folder.id
            ),
        )
        for doctype, filename in filenames.items()
    }
    db_session.commit()
    return {"project": test_project, "folder": folder, "by_doctype": by_doctype}


class ProjectWithSentenceAnnotation(TypedDict):
    project: ProjectORM
    source_document: SourceDocumentORM
    code: CodeORM
    sentence_annotation: SentenceAnnotationORM


@pytest.fixture(scope="function")
def project_with_sentence_annotation(
    db_session, project_with_sdoc, test_user
) -> ProjectWithSentenceAnnotation:
    """Create a project for the test user with a source document, code, and sentence annotation."""

    project = project_with_sdoc["project"]
    sdoc = project_with_sdoc["source_document"]

    # Create a code in the project
    code = crud_code.create(
        db=db_session,
        project_id=project.id,
        create_dto=CodeCreate(
            name="Test Code",
            color="Red",
            description="Test code for sentence annotation",
            parent_id=None,
            enabled=True,
            is_system=False,
        ),
    )

    # Create a sentence annotation
    sentence_annotation = crud_sentence_anno.read(
        db=db_session,
        project_id=project.id,
        id=SentenceAnnotationService()
        .create(
            db=db_session,
            project_id=project.id,
            user_id=test_user.id,
            create_dto=SentenceAnnotationCreate(
                sentence_id_start=0,
                sentence_id_end=1,
                code_id=code.id,
                sdoc_id=sdoc.id,
            ),
        )
        .id,
    )

    # Commit the changes to the database and refresh the objects
    db_session.commit()
    db_session.refresh(project)
    db_session.refresh(sdoc)
    db_session.refresh(code)
    db_session.refresh(sentence_annotation)

    return {
        "project": project,
        "source_document": sdoc,
        "code": code,
        "sentence_annotation": sentence_annotation,
    }


class ProjectWithImage(TypedDict):
    project: ProjectORM
    image: SourceDocumentORM


@pytest.fixture(scope="function")
def project_with_image(db_session, test_project) -> ProjectWithImage:
    """
    This fixture sets up `test_project` with the image document "photo.png"
    (`image`, no document data) and its files, as the upload and the thumbnail
    step store them: the uploaded file "photo.png" (b"png"), the web image
    `image.webp` (b"webp") and the thumbnail `thumbnail.webp` (b"thumbnail").
    """
    image = crud_sdoc.create(
        db=db_session,
        project_id=test_project.id,
        create_dto=SourceDocumentCreate(
            filename="photo.png",
            name="photo.png",
            doctype=DocType.image,
        ),
    )
    db_session.commit()
    crud_sdoc_file.write(
        project_id=test_project.id, id=image.id, name="photo.png", data=b"png"
    )
    crud_web_image_file.write(
        project_id=test_project.id, id=image.id, name=WEB_IMAGE_FILENAME, data=b"webp"
    )
    crud_thumbnail_file.write(
        project_id=test_project.id,
        id=image.id,
        name=THUMBNAIL_FILENAME,
        data=b"thumbnail",
    )
    return {"project": test_project, "image": image}


@pytest.fixture(scope="function")
def foreign_project_with_sdoc(db_session, test_user) -> ProjectWithSdoc:
    """
    This fixture sets up a second project "Foreign Project" of `test_user` (so
    the user is a member of both) with the text document "test_document.txt"
    ("Test Document", in its own SDOC_FOLDER), its data and its file, like
    `project_with_sdoc`. Its ids belong to another project than `test_project`.
    """
    project_read = ProjectService().create_project(
        db=db_session,
        create_dto=ProjectCreate(title="Foreign Project", description="foreign"),
        creating_user_id=test_user.id,
    )
    db_session.commit()
    project = crud_project.read(db=db_session, id=project_read.id)
    return create_project_with_sdoc(db_session, project)


@pytest.fixture(scope="function")
def project_with_unfinished_sdoc(db_session, test_project) -> ProjectWithSdoc:
    """
    This fixture sets up `project_with_sdoc` (the text document
    "test_document.txt" with its data in `test_project`) whose step
    "html_extraction" is still processing, so the document is not finished.
    """
    project_with_sdoc = create_project_with_sdoc(db_session, test_project)
    set_step_status(
        db_session,
        project_with_sdoc["source_document"].id,
        {"html_extraction": SDocStatus.processing},
    )
    db_session.commit()
    return project_with_sdoc


class ProjectWithDateMetadata(TypedDict):
    project: ProjectORM
    date_metadata: ProjectMetadataORM


@pytest.fixture(scope="function")
def project_with_date_metadata(
    db_session, project_with_sdoc
) -> ProjectWithDateMetadata:
    """
    This fixture sets up the following project:

    - project: the project of `project_with_sdoc`, with its text document and
      an image document "image.png"
    - date_metadata: the date metadata key "published" for text documents

    Non-obvious: creating a date key gives every existing document of its
    doctype today's date, so the text document has a date; the image document
    has no value for a key of the text doctype.
    """
    project = project_with_sdoc["project"]
    create_text_document(
        db_session,
        project=project,
        filename="image.png",
        name="image.png",
        sentences=["An image caption."],
        doctype=DocType.image,
    )
    date_metadata = crud_project_meta.create(
        db=db_session,
        project_id=project.id,
        create_dto=ProjectMetadataCreate(
            key="published",
            description="Test date metadata",
            metatype=MetaType.DATE,
            doctype=DocType.text,
        ),
    )
    db_session.commit()

    return {"project": project, "date_metadata": date_metadata}


@pytest.fixture(scope="function")
def foreign_date_metadata(db_session, test_user) -> ProjectMetadataORM:
    """
    This fixture sets up the project "Foreign Project" of the test user with the
    text document "foreign.txt" and returns its date metadata key "published"
    for text documents.

    Non-obvious: creating the date key gives the document today's date.
    """
    project = create_project_with_features(
        db_session, test_user, title="Foreign Project", features=[]
    )
    create_text_document(
        db_session,
        project=project,
        filename="foreign.txt",
        name="foreign.txt",
        sentences=["A foreign document."],
    )
    date_metadata = crud_project_meta.create(
        db=db_session,
        project_id=project.id,
        create_dto=ProjectMetadataCreate(
            key="published",
            description="Foreign date metadata",
            metatype=MetaType.DATE,
            doctype=DocType.text,
        ),
    )
    db_session.commit()
    return date_metadata
