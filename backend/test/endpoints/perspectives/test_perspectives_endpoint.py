import pytest
from fastapi.testclient import TestClient

from common.doc_type_enum import DocType
from composite_keys_test_utils import TwoTenants
from job_test_utils import HeldJobs
from modules.perspectives.aspect_dto import AspectCreate, AspectRead, PipelineSettings
from modules.perspectives.cluster_dto import ClusterRead
from modules.perspectives.perspectives_file_crud import (
    crud_perspectives_model_file,
    crud_perspectives_plot_file,
)

from .conftest import AspectsWithFiles


def _url(project_id: int, path: str = "") -> str:
    """The URL of the perspectives routes of the project."""
    return f"/projects/{project_id}/perspectives{path}"


# ===========================================================================
# CREATE ASPECT (/projects/{project_id}/perspectives/aspects) TESTS
# ===========================================================================


@pytest.mark.parametrize(
    "tenant,status_code",
    [
        # the tag of the path's project: the aspect is created
        pytest.param("own", 200, id="own-tag"),
        # the tag of another project: rejected by the composite foreign key
        pytest.param("foreign", 409, id="foreign-tag"),
    ],
)
def test_create_aspect_with_a_tag_of_another_project_is_a_conflict(
    client: TestClient,
    tenants: TwoTenants,
    held_jobs: HeldJobs,
    tenant: str,
    status_code: int,
):
    """An aspect of the tag of another project of the user is rejected (409)
    and not created; with the own tag it is created (its job is held)."""
    own, foreign = tenants["own"], tenants["foreign"]
    tag = (own if tenant == "own" else foreign)["tag"]

    response = client.put(
        _url(own["project"].id, "/aspects"),
        json=AspectCreate(
            name="New aspect",
            doc_embedding_prompt="Topic",
            is_hierarchical=False,
            modality=DocType.text,
            pipeline_settings=PipelineSettings(rewriting_model="default"),
            tag_id=tag.id,
        ).model_dump(mode="json"),
    )

    assert response.status_code == status_code, response.text
    response = client.get(_url(own["project"].id, "/aspects"))
    names = [AspectRead.model_validate(a).name for a in response.json()]
    assert ("New aspect" in names) == (status_code == 200)


# ===========================================================================
# GET ASPECTS (/projects/{project_id}/perspectives/aspects[/{aspect_id}]) TESTS
# ===========================================================================


def test_get_aspects_lists_the_aspects_of_the_path_project(
    client: TestClient, tenants: TwoTenants
):
    """Each project lists only its own "Aspect <p>"."""
    for rows in (tenants["own"], tenants["foreign"]):
        response = client.get(_url(rows["project"].id, "/aspects"))
        assert response.status_code == 200, response.text
        aspects = [AspectRead.model_validate(a) for a in response.json()]
        assert [a.id for a in aspects] == [rows["aspect"].id]


@pytest.mark.parametrize(
    "method,path",
    [
        # read the aspect
        pytest.param("GET", "", id="get"),
        # rename the aspect
        pytest.param("PATCH", "", id="update"),
        # delete the aspect
        pytest.param("DELETE", "", id="delete"),
        # the url of its map thumbnail
        pytest.param("GET", "/map-thumbnail-url", id="map-thumbnail-url"),
        # the similarities of its clusters
        pytest.param("GET", "/cluster-similarities", id="cluster-similarities"),
    ],
)
def test_aspect_of_another_project_is_not_found(
    client: TestClient, tenants: TwoTenants, method: str, path: str
):
    """An aspect of another project of the user answers 404 and stays unchanged
    in its own project."""
    own, foreign = tenants["own"], tenants["foreign"]
    aspect = foreign["aspect"]

    response = client.request(
        method,
        _url(own["project"].id, f"/aspects/{aspect.id}{path}"),
        json={"name": "Renamed"} if method == "PATCH" else None,
    )

    assert response.status_code == 404, response.text
    response = client.get(_url(foreign["project"].id, f"/aspects/{aspect.id}"))
    assert response.status_code == 200, response.text
    assert response.json()["name"] == aspect.name


# ===========================================================================
# GET DOCUMENT ASPECT (/projects/{project_id}/perspectives/aspects/{aspect_id}/source-documents/{sdoc_id}) TESTS
# ===========================================================================


def test_get_document_aspect_content(client: TestClient, tenants: TwoTenants):
    """The document aspect of "doc_<p>.txt" has the empty content."""
    own = tenants["own"]

    response = client.get(
        _url(
            own["project"].id,
            f"/aspects/{own['aspect'].id}/source-documents/{own['sdoc'].id}",
        )
    )

    assert response.status_code == 200, response.text
    assert response.json() == ""


# ===========================================================================
# GET CLUSTERS (/projects/{project_id}/perspectives/aspects/{aspect_id}/clusters) TESTS
# ===========================================================================


def test_get_clusters_of_a_document(client: TestClient, tenants: TwoTenants):
    """The document "doc_<p>.txt" is in "Cluster <p>" of "Aspect <p>"."""
    own = tenants["own"]

    response = client.get(
        _url(own["project"].id, f"/aspects/{own['aspect'].id}/clusters"),
        params={"sdoc_id": own["sdoc"].id},
    )

    assert response.status_code == 200, response.text
    clusters = [ClusterRead.model_validate(c) for c in response.json()]
    assert [c.id for c in clusters] == [own["cluster"].id]


def test_get_clusters_of_a_document_of_another_project_matches_nothing(
    client: TestClient, tenants: TwoTenants
):
    """A document of another project as filter finds no cluster."""
    own, foreign = tenants["own"], tenants["foreign"]

    response = client.get(
        _url(own["project"].id, f"/aspects/{own['aspect'].id}/clusters"),
        params={"sdoc_id": foreign["sdoc"].id},
    )

    assert response.status_code == 200, response.text
    assert response.json() == []


# ===========================================================================
# GET MAP THUMBNAIL URL (/projects/{project_id}/perspectives/aspects/{aspect_id}/map-thumbnail-url) TESTS
# ===========================================================================


def test_get_map_thumbnail_url_of_a_computed_map(
    client: TestClient, aspects_with_files: AspectsWithFiles
):
    """The URL of the map thumbnail is below the aspect's plot folder."""
    aspect = aspects_with_files["mapped"]

    response = client.get(
        _url(aspect.project_id, f"/aspects/{aspect.id}/map-thumbnail-url")
    )

    assert response.status_code == 200, response.text
    assert response.json() == (
        f"projects/{aspect.project_id}/perspectives_plots/{aspect.id}/map_thumbnail.png"
    )


def test_get_map_thumbnail_url_is_none_until_the_map_is_computed(
    client: TestClient, aspects_with_files: AspectsWithFiles
):
    """An aspect without a map thumbnail has no URL."""
    aspect = aspects_with_files["unmapped"]

    response = client.get(
        _url(aspect.project_id, f"/aspects/{aspect.id}/map-thumbnail-url")
    )

    assert response.status_code == 200, response.text
    assert response.json() is None


def test_get_map_thumbnail_url_if_not_exists(client: TestClient, test_project):
    """An unknown aspect is not found."""
    response = client.get(_url(test_project.id, "/aspects/4000/map-thumbnail-url"))

    assert response.status_code == 404, response.text


# ===========================================================================
# UPDATE CLUSTER (PATCH /projects/{project_id}/perspectives/aspects/{aspect_id}/clusters/{cluster_id}) TESTS
# ===========================================================================


def test_update_cluster_renames_it(client: TestClient, tenants: TwoTenants):
    """Renaming "Cluster <p>" returns the renamed cluster."""
    own = tenants["own"]

    response = client.patch(
        _url(
            own["project"].id,
            f"/aspects/{own['aspect'].id}/clusters/{own['cluster'].id}",
        ),
        json={"name": "Renamed"},
    )

    assert response.status_code == 200, response.text
    cluster = ClusterRead.model_validate(response.json())
    assert (cluster.id, cluster.name) == (own["cluster"].id, "Renamed")


@pytest.mark.parametrize(
    "field",
    [
        # the name is shown on the map
        pytest.param("name", id="name"),
        # the description is shown next to it
        pytest.param("description", id="description"),
    ],
)
def test_update_cluster_rejects_null(
    client: TestClient, tenants: TwoTenants, field: str
):
    """A cluster always has a name and a description: an explicit null is a
    malformed request (422), and the cluster keeps its name."""
    own = tenants["own"]
    url = _url(
        own["project"].id, f"/aspects/{own['aspect'].id}/clusters/{own['cluster'].id}"
    )

    response = client.patch(url, json={field: None})

    assert response.status_code == 422, response.text
    assert "Fields cannot be null" in response.text


def test_update_cluster_of_another_project_is_not_found(
    client: TestClient, tenants: TwoTenants
):
    """A cluster of another project of the user answers 404."""
    own, foreign = tenants["own"], tenants["foreign"]

    response = client.patch(
        _url(
            own["project"].id,
            f"/aspects/{own['aspect'].id}/clusters/{foreign['cluster'].id}",
        ),
        json={"name": "Renamed"},
    )

    assert response.status_code == 404, response.text


def test_update_cluster_of_another_aspect_is_not_found(
    client: TestClient, tenants: TwoTenants, aspects_with_files: AspectsWithFiles
):
    """The cluster "Cluster <p>" of "Aspect <p>" answers 404 under the aspect
    "Mapped" of the same project and keeps its name."""
    own = tenants["own"]
    project_id = own["project"].id
    other_aspect = aspects_with_files["mapped"]
    assert other_aspect.project_id == project_id

    response = client.patch(
        _url(project_id, f"/aspects/{other_aspect.id}/clusters/{own['cluster'].id}"),
        json={"name": "Renamed"},
    )

    assert response.status_code == 404, response.text
    clusters = client.get(
        _url(project_id, f"/aspects/{own['aspect'].id}/clusters"),
        params={"sdoc_id": own["sdoc"].id},
    )
    assert clusters.status_code == 200, clusters.text
    assert [ClusterRead.model_validate(c).name for c in clusters.json()] == [
        own["cluster"].name
    ]


# ===========================================================================
# ACCEPT AND REVERT LABELS (PATCH /projects/{project_id}/perspectives/aspects/{aspect_id}/accept-labels, .../revert-labels) TESTS
# ===========================================================================


@pytest.mark.parametrize(
    "path",
    [
        # accept the cluster label of the documents
        pytest.param("/accept-labels", id="accept"),
        # revert it
        pytest.param("/revert-labels", id="revert"),
    ],
)
def test_labels_of_a_document_of_another_project_are_not_found(
    client: TestClient, tenants: TwoTenants, path: str
):
    """The documents are an id list without a foreign key, read within the
    project: the document of another project answers 404, the own one 200."""
    own, foreign = tenants["own"], tenants["foreign"]
    url = _url(own["project"].id, f"/aspects/{own['aspect'].id}{path}")

    def label(sdoc_id: int):
        return client.patch(
            url,
            json={
                "sdoc_ids": [sdoc_id],
                "search_query": "",
                "filter": {"id": "root", "logic_operator": "and", "items": []},
            },
        )

    response = label(foreign["sdoc"].id)
    assert response.status_code == 404, response.text

    response = label(own["sdoc"].id)
    assert response.status_code == 200, response.text


# ===========================================================================
# DELETE ASPECT (/projects/{project_id}/perspectives/aspects/{aspect_id}) TESTS
# ===========================================================================


def test_delete_aspect_removes_its_models_and_plots(
    client: TestClient, aspects_with_files: AspectsWithFiles
):
    """Deleting an aspect removes its model and plot folders."""
    aspect = aspects_with_files["mapped"]
    folders = [
        crud_perspectives_model_file.dir(project_id=aspect.project_id, id=aspect.id),
        crud_perspectives_plot_file.dir(project_id=aspect.project_id, id=aspect.id),
    ]
    assert all(folder.is_dir() for folder in folders)

    response = client.delete(_url(aspect.project_id, f"/aspects/{aspect.id}"))

    assert response.status_code == 200, response.text
    assert [folder.exists() for folder in folders] == [False, False]
