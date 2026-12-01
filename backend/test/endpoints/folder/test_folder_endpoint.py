import pytest
from fastapi.testclient import TestClient

from common.doc_type_enum import DocType
from core.doc.folder_dto import FolderCreate, FolderRead, FolderUpdate
from core.doc.folder_enum import FolderType
from core.doc.source_document_crud import crud_sdoc
from core.doc.source_document_dto import SourceDocumentCreate


def _url(project_id: int, path: str = "") -> str:
    return f"/projects/{project_id}/folders{path}"


def test_create_folder(client: TestClient, test_project):
    payload = FolderCreate(
        name="Test Folder",
        folder_type=FolderType.NORMAL,
        parent_id=None,
    )
    response = client.put(_url(test_project.id), json=payload.model_dump())

    assert response.status_code == 200, response.text
    folder = FolderRead.model_validate(response.json())
    assert folder.name == payload.name
    assert folder.folder_type == payload.folder_type
    assert folder.parent_id == payload.parent_id
    assert folder.project_id == test_project.id


def test_create_folder_if_not_exists(client: TestClient):
    """A project the user is no member of answers 403."""
    non_existing_project_id = 9999999
    payload = FolderCreate(
        name="My Folder",
        folder_type=FolderType.NORMAL,
        parent_id=None,
    )
    response = client.put(_url(non_existing_project_id), json=payload.model_dump())

    assert response.status_code == 403, response.text


def test_create_folder_below_a_folder_of_another_project_is_a_conflict(
    client: TestClient, test_project, foreign_project_with_folder
):
    """A parent folder of another project is rejected by the composite foreign key
    (409)."""
    payload = FolderCreate(
        name="My Folder",
        folder_type=FolderType.NORMAL,
        parent_id=foreign_project_with_folder["folder"].id,
    )
    response = client.put(_url(test_project.id), json=payload.model_dump())

    assert response.status_code == 409, response.text


def test_create_folder_below_a_document_folder_is_rejected(
    client: TestClient, project_with_sdoc
):
    """A new folder's parent must be a NORMAL folder, as for a move: the
    SDOC_FOLDER of the document answers 400 and no folder is created."""
    project = project_with_sdoc["project"]
    sdoc_folder_id = project_with_sdoc["source_document"].folder_id
    payload = FolderCreate(
        name="My Folder", folder_type=FolderType.NORMAL, parent_id=sdoc_folder_id
    )

    response = client.put(_url(project.id), json=payload.model_dump())

    assert response.status_code == 400, response.text
    assert "must be of type NORMAL" in response.text
    response = client.get(_url(project.id))
    folders = [FolderRead.model_validate(f) for f in response.json()]
    assert "My Folder" not in [folder.name for folder in folders]


def test_get_folder_by_id(client: TestClient, project_with_folder):
    folder = project_with_folder["folder"]

    response = client.get(_url(folder.project_id, f"/{folder.id}"))

    assert response.status_code == 200, response.text
    folder_read = FolderRead.model_validate(response.json())
    assert folder_read.id == folder.id
    assert folder_read.name == folder.name
    assert folder_read.folder_type == folder.folder_type
    assert folder_read.parent_id == folder.parent_id
    assert folder_read.project_id == folder.project_id


def test_get_folder_of_another_project_is_not_found(
    client: TestClient, test_project, foreign_project_with_folder
):
    """A folder of another project is not found in the project of the path (404)."""
    foreign = foreign_project_with_folder["folder"]

    response = client.get(_url(test_project.id, f"/{foreign.id}"))

    assert response.status_code == 404, response.text


testdata = [
    pytest.param({"name": "New Folder Name"}, id="change_name"),
    pytest.param({"parent_id": None}, id="move_to_root"),
]


@pytest.mark.parametrize("payload", testdata)
def test_update_folder_parametrized(
    client: TestClient, project_with_folder, payload: dict
):
    folder = project_with_folder["folder"]
    project = project_with_folder["project"]

    response = client.patch(_url(project.id, f"/{folder.id}"), json=payload)

    assert response.status_code == 200, response.text
    updated = FolderRead.model_validate(response.json())
    assert updated.name == payload.get("name", folder.name)
    assert updated.parent_id == payload.get("parent_id", folder.parent_id)
    assert updated.id == folder.id
    assert updated.project_id == project.id


def test_update_folder(client: TestClient, project_with_folder):
    folder = project_with_folder["folder"]

    update = FolderUpdate(
        name="Updated Name",
        parent_id=None,
    )
    response = client.patch(
        _url(folder.project_id, f"/{folder.id}"), json=update.model_dump()
    )

    assert response.status_code == 200, response.text
    updated = FolderRead.model_validate(response.json())
    assert updated.name == update.name
    assert updated.parent_id == update.parent_id


def test_update_folder_of_another_project_is_not_found(
    client: TestClient, test_project, foreign_project_with_folder
):
    foreign = foreign_project_with_folder["folder"]
    update = FolderUpdate(
        name="Updated Name",
        parent_id=None,
    )
    response = client.patch(
        _url(test_project.id, f"/{foreign.id}"), json=update.model_dump()
    )

    assert response.status_code == 404, response.text


def test_move_folder_into_a_folder_of_another_project_is_a_conflict(
    client: TestClient, project_with_folder, foreign_project_with_folder
):
    """A target folder of another project is rejected by the composite foreign key
    (409), also in the bulk update."""
    folder = project_with_folder["folder"]
    foreign = foreign_project_with_folder["folder"]

    response = client.patch(
        _url(folder.project_id, f"/{folder.id}"), json={"parent_id": foreign.id}
    )
    bulk_response = client.patch(
        _url(folder.project_id, "/bulk"),
        json=[{"folder_id": folder.id, "parent_id": foreign.id}],
    )

    assert response.status_code == 409, response.text
    assert bulk_response.status_code == 409, bulk_response.text


def test_delete_folder(client: TestClient, project_with_folder):
    folder = project_with_folder["folder"]

    response = client.delete(_url(folder.project_id, f"/{folder.id}"))

    assert response.status_code == 200, response.text
    deleted = FolderRead.model_validate(response.json())
    assert deleted.id == folder.id
    assert deleted.name == folder.name


def test_delete_folder_deletes_sdocs_of_all_subfolders(
    client: TestClient, db_session, project_with_nested_folders
):
    """Deleting a folder deletes the documents of the folder and all subfolders
    through the SourceDocumentService (files, Elasticsearch, Weaviate)."""
    project = project_with_nested_folders["project"]
    sdoc_ids = []
    for folder_key in ("parent", "grandchild"):
        sdoc = crud_sdoc.create(
            db=db_session,
            project_id=project.id,
            create_dto=SourceDocumentCreate(
                filename=f"{folder_key}.txt",
                name=folder_key,
                doctype=DocType.text,
                folder_id=project_with_nested_folders[folder_key].id,
            ),
        )
        sdoc_ids.append(sdoc.id)
    db_session.commit()

    parent_id = project_with_nested_folders["parent"].id
    grandchild_id = project_with_nested_folders["grandchild"].id

    response = client.delete(_url(project.id, f"/{parent_id}"))

    assert response.status_code == 200, response.text
    for sdoc_id in sdoc_ids:
        assert (
            client.get(f"/projects/{project.id}/source-documents/{sdoc_id}").status_code
            == 404
        )
    assert client.get(_url(project.id, f"/{grandchild_id}")).status_code == 404


def test_delete_sdoc_folder(client: TestClient, db_session, test_project):
    """Deleting an SDOC_FOLDER deletes its document and the folder itself."""
    sdoc = crud_sdoc.create(
        db=db_session,
        project_id=test_project.id,
        create_dto=SourceDocumentCreate(
            filename="sdoc_folder_document.txt",
            name="SDOC Folder Document",
            doctype=DocType.text,
        ),
    )
    db_session.commit()
    folder_id = sdoc.folder_id

    response = client.delete(_url(test_project.id, f"/{folder_id}"))

    assert response.status_code == 200, response.text
    deleted = FolderRead.model_validate(response.json())
    assert deleted.id == folder_id
    assert deleted.folder_type == FolderType.SDOC_FOLDER
    assert (
        client.get(
            f"/projects/{test_project.id}/source-documents/{sdoc.id}"
        ).status_code
        == 404
    )
    assert client.get(_url(test_project.id, f"/{folder_id}")).status_code == 404


def test_delete_folder_of_another_project_is_not_found(
    client: TestClient, test_project, foreign_project_with_folder
):
    foreign = foreign_project_with_folder["folder"]

    resp = client.delete(_url(test_project.id, f"/{foreign.id}"))

    assert resp.status_code == 404, resp.text


def test_get_folders_by_project_and_type(
    client: TestClient, project_with_multiple_folders
):
    project = project_with_multiple_folders["project"]
    folders = project_with_multiple_folders["folders"]

    response = client.get(
        _url(project.id), params={"folder_type": FolderType.NORMAL.value}
    )

    assert response.status_code == 200, response.text
    folder_list = [FolderRead.model_validate(f) for f in response.json()]
    assert len(folder_list) == len(folders)
    assert set(f.id for f in folder_list) == set(f.id for f in folders)
    assert all(f.folder_type == FolderType.NORMAL for f in folder_list)


def test_get_folders_by_project_and_type_if_not_exists(client: TestClient):
    non_existing_project_id = 999999
    resp = client.get(
        _url(non_existing_project_id), params={"folder_type": FolderType.NORMAL.value}
    )

    assert resp.status_code == 403, resp.text


# --- move cycle prevention ------------------------------------------------------
# Invalid moves raise dedicated folder exceptions registered as HTTP 400.
def test_move_folder_into_itself_fails(client: TestClient, project_with_nested_folders):
    """Moving a folder under itself must be rejected (direct self-cycle)."""
    parent = project_with_nested_folders["parent"]

    response = client.patch(
        _url(parent.project_id, f"/{parent.id}"), json={"parent_id": parent.id}
    )

    assert response.status_code == 400, response.text


def test_move_folder_into_descendant_fails(
    client: TestClient, project_with_nested_folders
):
    """Moving a folder under its own grandchild must be rejected (indirect cycle)."""
    parent = project_with_nested_folders["parent"]
    grandchild = project_with_nested_folders["grandchild"]

    response = client.patch(
        _url(parent.project_id, f"/{parent.id}"), json={"parent_id": grandchild.id}
    )

    assert response.status_code == 400, response.text


def test_move_folder_to_valid_parent_succeeds(
    client: TestClient, project_with_nested_folders
):
    """A non-cyclic move (grandchild up to the root-level parent) still works."""
    parent = project_with_nested_folders["parent"]
    grandchild = project_with_nested_folders["grandchild"]

    response = client.patch(
        _url(grandchild.project_id, f"/{grandchild.id}"), json={"parent_id": parent.id}
    )

    assert response.status_code == 200, response.text
    assert FolderRead.model_validate(response.json()).parent_id == parent.id


# --- bulk update ----------------------------------------------------------------
def test_update_folders_bulk_keeps_input_order(
    client: TestClient, project_with_multiple_folders
):
    """The response lists the folders in the order of the request."""
    folders = project_with_multiple_folders["folders"]
    order = [folders[2], folders[0], folders[1]]

    response = client.patch(
        _url(project_with_multiple_folders["project"].id, "/bulk"),
        json=[
            {"folder_id": folder.id, "name": f"Renamed {folder.id}"} for folder in order
        ],
    )

    assert response.status_code == 200, response.text
    results = [FolderRead.model_validate(item) for item in response.json()]
    assert [r.id for r in results] == [folder.id for folder in order]
    assert [r.name for r in results] == [f"Renamed {folder.id}" for folder in order]


def test_update_folders_bulk_rejects_cycle(
    client: TestClient, project_with_nested_folders
):
    """The bulk path guards moves like the single update and changes nothing."""
    parent = project_with_nested_folders["parent"]
    child = project_with_nested_folders["child"]
    grandchild = project_with_nested_folders["grandchild"]

    response = client.patch(
        _url(project_with_nested_folders["project"].id, "/bulk"),
        json=[
            {"folder_id": child.id, "name": "Renamed Child"},
            {"folder_id": parent.id, "parent_id": grandchild.id},
        ],
    )

    assert response.status_code == 400, response.text
    assert FolderRead.model_validate(
        client.get(_url(child.project_id, f"/{child.id}")).json()
    ).name == ("Child")


def test_update_folders_bulk_rejects_cycle_across_moves(
    client: TestClient, project_with_multiple_folders
):
    """Moves that only together form a cycle are rejected and change nothing."""
    a, b, _ = project_with_multiple_folders["folders"]

    response = client.patch(
        _url(project_with_multiple_folders["project"].id, "/bulk"),
        json=[
            {"folder_id": a.id, "parent_id": b.id},
            {"folder_id": b.id, "parent_id": a.id},
        ],
    )

    assert response.status_code == 400, response.text
    for folder in (a, b):
        current = FolderRead.model_validate(
            client.get(_url(folder.project_id, f"/{folder.id}")).json()
        )
        assert current.parent_id is None


def test_update_folders_bulk_validates_against_tree_after_moves(
    client: TestClient, project_with_nested_folders
):
    """Moves are validated against the tree after all moves: moving the parent
    under its grandchild is valid when the grandchild moves to the root first."""
    parent = project_with_nested_folders["parent"]
    child = project_with_nested_folders["child"]
    grandchild = project_with_nested_folders["grandchild"]

    response = client.patch(
        _url(project_with_nested_folders["project"].id, "/bulk"),
        json=[
            {"folder_id": parent.id, "parent_id": grandchild.id},
            {"folder_id": grandchild.id, "parent_id": None},
        ],
    )

    assert response.status_code == 200, response.text
    results = {
        r.id: r.parent_id
        for r in (FolderRead.model_validate(item) for item in response.json())
    }
    assert results == {parent.id: grandchild.id, grandchild.id: None}
    current = FolderRead.model_validate(
        client.get(_url(child.project_id, f"/{child.id}")).json()
    )
    assert current.parent_id == parent.id
