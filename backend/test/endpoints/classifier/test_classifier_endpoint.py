import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter, ValidationError

from composite_keys_test_utils import TwoTenants
from config import conf
from modules.classifier.classifier_dto import (
    ClassifierDatasetStatistics,
    ClassifierDatasetStatisticsRequest,
    ClassifierInfo,
    ClassifierJobInput,
    ClassifierRead,
    ClassifierTrainingParams,
    ClassifierUpdate,
)
from modules.classifier.classifier_enum import (
    ClassifierAveraging,
    ClassifierModel,
    ClassifierSignalStrength,
    ClassifierTask,
)

CLASSIFIER_LIST_ADAPTER = TypeAdapter(list[ClassifierRead])

# ---------------------------------------------------------------------------
# CLASSIFIER INFO
# ---------------------------------------------------------------------------


def test_get_classifier_info(client: TestClient, test_project):
    """Classifier info exposes every frontend setting from server configuration."""
    response = client.get(f"/projects/{test_project.id}/classifiers/info")
    assert response.status_code == 200, response.text
    info = ClassifierInfo.model_validate(response.json())
    expected_transformer = [m.value for m in conf.classifier.transformer_models]
    expected_embedding = [m.value for m in conf.classifier.embedding_models]
    assert [model.value for model in info.transformer_models] == expected_transformer
    assert [model.value for model in info.embedding_models] == expected_embedding
    assert info.weak_signal_threshold == conf.classifier.weak_signal_threshold
    assert info.strong_signal_threshold == conf.classifier.strong_signal_threshold
    assert info.training_params.model_dump(mode="json") == (
        conf.classifier.training_params.model_dump(mode="json")
    )


# ---------------------------------------------------------------------------
# LIST / RENAME / DELETE
# ---------------------------------------------------------------------------


def test_list_classifiers_empty(client: TestClient, test_project):
    """Listing classifiers of a fresh project returns an empty list."""
    response = client.get(f"/projects/{test_project.id}/classifiers")
    assert response.status_code == 200, response.text
    classifiers = CLASSIFIER_LIST_ADAPTER.validate_python(response.json())
    assert classifiers == []


def test_list_classifiers(client: TestClient, test_project, persisted_classifier):
    """Listing classifiers returns the persisted classifier with matching id and name."""
    response = client.get(f"/projects/{test_project.id}/classifiers")
    assert response.status_code == 200, response.text
    classifiers = CLASSIFIER_LIST_ADAPTER.validate_python(response.json())
    assert len(classifiers) == 1
    assert classifiers[0].id == persisted_classifier["classifier_id"]
    assert classifiers[0].name == "Test Classifier"


def test_rename_classifier(client: TestClient, test_project, persisted_classifier):
    """PATCH …/classifiers/{id} renames the classifier and returns the new name."""
    clf_id = persisted_classifier["classifier_id"]
    request = ClassifierUpdate(name="Renamed")
    response = client.patch(
        f"/projects/{test_project.id}/classifiers/{clf_id}",
        json=request.model_dump(mode="json"),
    )
    assert response.status_code == 200, response.text
    classifier = ClassifierRead.model_validate(response.json())
    assert classifier.name == "Renamed"


def test_delete_classifier_removes_dir_and_db_row(
    client: TestClient, test_project, persisted_classifier
):
    """DELETE …/classifiers/{id} removes both the on-disk model directory and the
    classifier's database row (it no longer appears in the project listing)."""
    clf_id = persisted_classifier["classifier_id"]
    model_dir = persisted_classifier["model_dir"]
    assert model_dir.exists()

    response = client.delete(f"/projects/{test_project.id}/classifiers/{clf_id}")
    assert response.status_code == 200, response.text
    deleted_classifier = ClassifierRead.model_validate(response.json())
    assert deleted_classifier.id == clf_id
    assert not model_dir.exists()

    response = client.get(f"/projects/{test_project.id}/classifiers")
    assert response.status_code == 200, response.text
    classifiers = CLASSIFIER_LIST_ADAPTER.validate_python(response.json())
    assert classifiers == []


def test_list_classifiers_holds_the_classifiers_of_the_path_project(
    client: TestClient, tenants: TwoTenants
):
    """Each project lists only its own "Classifier <p>"."""
    for rows in (tenants["own"], tenants["foreign"]):
        response = client.get(f"/projects/{rows['project'].id}/classifiers")
        assert response.status_code == 200, response.text
        classifiers = CLASSIFIER_LIST_ADAPTER.validate_python(response.json())
        assert [c.id for c in classifiers] == [rows["classifier"].id]


@pytest.mark.parametrize(
    "method",
    [
        # rename
        pytest.param("PATCH", id="update"),
        # delete
        pytest.param("DELETE", id="delete"),
    ],
)
def test_classifier_of_another_project_is_not_found(
    client: TestClient, tenants: TwoTenants, method: str
):
    """A classifier of another project of the user answers 404 and stays
    listed in its own project under its name."""
    own, foreign = tenants["own"], tenants["foreign"]
    clf = foreign["classifier"]

    response = client.request(
        method,
        f"/projects/{own['project'].id}/classifiers/{clf.id}",
        json={"name": "Renamed"} if method == "PATCH" else None,
    )

    assert response.status_code == 404, response.text
    response = client.get(f"/projects/{foreign['project'].id}/classifiers")
    assert [c["name"] for c in response.json()] == [clf.name]


# ---------------------------------------------------------------------------
# JOB INPUT VALIDATION
# ---------------------------------------------------------------------------


def test_start_job_invalid_task_type(client: TestClient, test_project):
    """Starting a job with an unknown task_type in task_parameters is rejected with 422."""
    payload = {
        "task_type": "training",
        "model_type": "span",
        "task_parameters": {"task_type": "bogus"},
    }
    response = client.post(f"/projects/{test_project.id}/jobs/classifier", json=payload)
    assert response.status_code == 422, response.text


def test_start_job_missing_params(client: TestClient, test_project):
    """Starting a training job without the required task parameters is rejected with 422."""
    payload = {
        "task_type": "training",
        "model_type": "span",
        "task_parameters": {"task_type": "training"},
    }
    response = client.post(f"/projects/{test_project.id}/jobs/classifier", json=payload)
    assert response.status_code == 422, response.text


def test_start_job_nonexistent_project(client: TestClient):
    """Starting a job for a nonexistent project is rejected with 403 or 404."""
    training_params = ClassifierTrainingParams(
        task_type=ClassifierTask.TRAINING,
        classifier_name="x",
        base_name="x",
        lora_enabled=False,
        lora_rank=16,
        lora_alpha=32,
        lora_dropout=0.05,
        freeze_base_model=True,
        class_ids=[1],
        user_ids=[1],
        tag_ids=[],
        merge_children_into_parent=False,
        epochs=2,
        batch_size=4,
        early_stopping=False,
        early_stopping_patience=3,
        train_test_split=0.2,
        base_learning_rate=0.00001,
        head_learning_rate=0.0001,
        warmup_fraction=0.1,
        weight_decay=0.01,
        dropout=0.1,
        chunk_size=1024,
        precision="bf16-mixed",
        averaging=ClassifierAveraging.MICRO,
    )
    request = ClassifierJobInput(
        project_id=999999,
        task_type=ClassifierTask.TRAINING,
        model_type=ClassifierModel.SPAN,
        task_parameters=training_params,
    )
    response = client.post(
        "/projects/999999/jobs/classifier",
        json=request.model_dump(mode="json", exclude={"project_id"}),
    )
    assert response.status_code in (403, 404), response.text


def test_training_params_reject_lora_without_frozen_base_model():
    """LoRA training cannot be configured with a trainable base model."""
    with pytest.raises(
        ValidationError,
        match="LoRA requires freeze_base_model to be enabled",
    ):
        ClassifierTrainingParams(
            task_type=ClassifierTask.TRAINING,
            classifier_name="invalid-lora",
            base_name="base-model",
            lora_enabled=True,
            lora_rank=16,
            lora_alpha=32,
            lora_dropout=0.05,
            freeze_base_model=False,
            class_ids=[1],
            user_ids=[1],
            tag_ids=[1],
            merge_children_into_parent=False,
            epochs=2,
            batch_size=4,
            early_stopping=False,
            early_stopping_patience=3,
            train_test_split=0.2,
            base_learning_rate=0.00001,
            head_learning_rate=0.0001,
            warmup_fraction=0.1,
            weight_decay=0.01,
            dropout=0.1,
            chunk_size=1024,
            precision="bf16-mixed",
            averaging=ClassifierAveraging.MICRO,
        )


# ---------------------------------------------------------------------------
# DATASET STATISTICS
# ---------------------------------------------------------------------------


def _request_dataset_statistics(
    client: TestClient,
    project_id: int,
    model: ClassifierModel,
    class_ids: list[int],
    base_model_name: str,
    *,
    tag_ids: list[int] | None = None,
    user_ids: list[int] | None = None,
    merge_children_into_parent: bool = False,
) -> ClassifierDatasetStatistics:
    """Request statistics for one typed classifier dataset configuration.

    Asserts the request succeeds; tag, annotator, and merge-children selections
    can be supplied as keyword arguments.
    """
    request = ClassifierDatasetStatisticsRequest(
        model=model,
        base_model_name=base_model_name,
        tag_ids=tag_ids or [],
        user_ids=user_ids or [],
        class_ids=class_ids,
        merge_children_into_parent=merge_children_into_parent,
    )
    response = client.post(
        f"/projects/{project_id}/classifiers/dataset-statistics",
        json=request.model_dump(mode="json"),
    )
    assert response.status_code == 200, response.text
    return ClassifierDatasetStatistics.model_validate(response.json())


def _assert_signal_statistics(data: ClassifierDatasetStatistics) -> None:
    signal_percentage = data.signal_percentage
    if signal_percentage < conf.classifier.weak_signal_threshold:
        expected_signal_strength = ClassifierSignalStrength.WEAK
    elif signal_percentage <= conf.classifier.strong_signal_threshold:
        expected_signal_strength = ClassifierSignalStrength.OK
    else:
        expected_signal_strength = ClassifierSignalStrength.STRONG

    assert data.signal_strength == expected_signal_strength
    assert data.weak_signal_threshold == conf.classifier.weak_signal_threshold
    assert data.strong_signal_threshold == conf.classifier.strong_signal_threshold


def _assert_dataset_statistics(
    data: ClassifierDatasetStatistics,
    *,
    total_units: int,
    labeled_units: int,
    signal_percentage: float,
    expected_classes: dict[int, tuple[int, int, float]],
) -> None:
    assert data.total_units == total_units
    assert data.labeled_units == labeled_units
    assert data.signal_percentage == signal_percentage
    _assert_signal_statistics(data)
    assert data.problematic_sdocs == []
    assert data.unannotated_sdocs == []

    assert len(data.classes) == len(expected_classes)
    classes = {
        class_statistics.class_id: class_statistics for class_statistics in data.classes
    }
    assert set(classes) == set(expected_classes)
    for class_id, (
        num_examples,
        num_units,
        unit_percentage,
    ) in expected_classes.items():
        assert classes[class_id].num_examples == num_examples
        assert classes[class_id].num_units == num_units
        assert classes[class_id].unit_percentage == unit_percentage


def test_dataset_statistics_of_an_unknown_base_model_is_rejected(
    client: TestClient, span_statistics_dataset, test_user
):
    """A span model's statistics load the tokenizer of the base model; a name
    that is no model is a client error (400), not a 500."""
    codes = span_statistics_dataset["codes"]
    request = ClassifierDatasetStatisticsRequest(
        model=ClassifierModel.SPAN,
        base_model_name="no-such-org/no-such-model",
        tag_ids=[],
        user_ids=[test_user.id],
        class_ids=[c.id for c in codes.values()],
        merge_children_into_parent=False,
    )
    response = client.post(
        f"/projects/{span_statistics_dataset['project'].id}/classifiers/dataset-statistics",
        json=request.model_dump(mode="json"),
    )
    assert response.status_code == 400, response.text
    assert "no-such-org/no-such-model" in response.text


def test_dataset_statistics_span(
    client: TestClient, span_statistics_dataset, test_user
):
    """Span statistics over a compact fixture report exact unit counts, a valid
    signal strength, and exactly the requested code ids."""
    base_model = conf.classifier.transformer_models[0].value
    codes = span_statistics_dataset["codes"]
    tags = span_statistics_dataset["tags"]
    data = _request_dataset_statistics(
        client,
        span_statistics_dataset["project"].id,
        ClassifierModel.SPAN,
        [c.id for c in codes.values()],
        base_model,
        tag_ids=[tags["train"].id, tags["eval"].id, tags["test"].id],
        user_ids=[test_user.id],
    )
    _assert_dataset_statistics(
        data,
        total_units=40,
        labeled_units=10,
        signal_percentage=0.25,
        expected_classes={
            codes["PER"].id: (1, 1, 0.025),
            codes["ORG"].id: (1, 2, 0.05),
            codes["LOC"].id: (1, 3, 0.075),
            codes["MISC"].id: (1, 4, 0.1),
        },
    )


def test_dataset_statistics_span_reports_excluded_documents(
    client: TestClient, span_statistics_dataset, test_user
):
    """Span statistics list tagged documents excluded by the selected class filter."""
    base_model = conf.classifier.transformer_models[0].value
    codes = span_statistics_dataset["codes"]
    tags = span_statistics_dataset["tags"]
    data = _request_dataset_statistics(
        client,
        span_statistics_dataset["project"].id,
        ClassifierModel.SPAN,
        [codes["PER"].id],
        base_model,
        tag_ids=[tags["train"].id, tags["eval"].id, tags["test"].id],
        user_ids=[test_user.id],
    )
    assert data.total_units == 10
    assert data.labeled_units == 1
    assert len(data.unannotated_sdocs) == 3


def test_dataset_statistics_document(client: TestClient, document_statistics_dataset):
    """Document statistics over a compact fixture count every imported document
    as labeled and return exactly the requested tag ids."""
    base_model = conf.classifier.transformer_models[0].value
    tags = document_statistics_dataset["tags"]
    subset_tags = document_statistics_dataset["subset_tags"]
    data = _request_dataset_statistics(
        client,
        document_statistics_dataset["project"].id,
        ClassifierModel.DOCUMENT,
        [t.id for t in tags.values()],
        base_model,
        tag_ids=[
            subset_tags["train"].id,
            subset_tags["eval"].id,
            subset_tags["test"].id,
        ],
    )
    _assert_dataset_statistics(
        data,
        total_units=len(tags),
        labeled_units=len(tags),
        signal_percentage=1.0,
        expected_classes={tag.id: (1, 1, 1 / len(tags)) for tag in tags.values()},
    )


def test_dataset_statistics_document_reports_documents_without_selected_class_tags(
    client: TestClient, document_statistics_dataset
):
    """Selecting one class reports the other 19 documents as retained 'O' examples."""
    base_model = conf.classifier.transformer_models[0].value
    tags = document_statistics_dataset["tags"]
    subset_tags = document_statistics_dataset["subset_tags"]
    selected_category, selected_tag = next(iter(tags.items()))
    data = _request_dataset_statistics(
        client,
        document_statistics_dataset["project"].id,
        ClassifierModel.DOCUMENT,
        [selected_tag.id],
        base_model,
        tag_ids=[
            subset_tags["train"].id,
            subset_tags["eval"].id,
            subset_tags["test"].id,
        ],
    )
    assert data.total_units == len(tags)
    assert data.labeled_units == 1
    assert len(data.unannotated_sdocs) == len(tags) - 1
    selected_sdoc_id = document_statistics_dataset["category2sdoc_ids"][
        selected_category
    ][0]
    assert selected_sdoc_id not in data.unannotated_sdocs


def test_dataset_statistics_with_a_class_of_another_project_is_not_found(
    client: TestClient, tenants: TwoTenants
):
    """A class (tag) of another project of the user answers 404."""
    own, foreign = tenants["own"], tenants["foreign"]
    request = ClassifierDatasetStatisticsRequest(
        model=ClassifierModel.DOCUMENT,
        base_model_name=conf.classifier.transformer_models[0].value,
        tag_ids=[own["tag"].id],
        user_ids=[],
        class_ids=[foreign["tag"].id],
        merge_children_into_parent=False,
    )

    response = client.post(
        f"/projects/{own['project'].id}/classifiers/dataset-statistics",
        json=request.model_dump(mode="json"),
    )

    assert response.status_code == 404, response.text


@pytest.mark.parametrize(
    "tenant,total_units",
    [
        # "doc_<p>.txt" of the own project has "Tag <p>"
        pytest.param("own", 1, id="own-tag"),
        # the tag of another project selects no document of this project
        pytest.param("foreign", 0, id="foreign-tag"),
    ],
)
def test_dataset_statistics_selected_by_a_tag_of_another_project_are_empty(
    client: TestClient, tenants: TwoTenants, tenant: str, total_units: int
):
    """The document tag that selects the dataset's documents matches within the
    path's project only."""
    own, foreign = tenants["own"], tenants["foreign"]
    data = _request_dataset_statistics(
        client,
        own["project"].id,
        ClassifierModel.DOCUMENT,
        [own["tag"].id],
        conf.classifier.transformer_models[0].value,
        tag_ids=[(own if tenant == "own" else foreign)["tag"].id],
    )

    assert data.total_units == total_units


def test_dataset_statistics_sentence(
    client: TestClient, sentence_statistics_dataset, test_user
):
    """Sentence statistics over a compact fixture report exact unit counts
    and exactly the requested code ids."""
    base_model = conf.classifier.embedding_models[0].value
    codes = sentence_statistics_dataset["codes"]
    tags = sentence_statistics_dataset["tags"]
    data = _request_dataset_statistics(
        client,
        sentence_statistics_dataset["project"].id,
        ClassifierModel.SENTENCE,
        [c.id for c in codes.values()],
        base_model,
        tag_ids=[tags["train"].id, tags["eval"].id, tags["test"].id],
        user_ids=[test_user.id],
    )
    _assert_dataset_statistics(
        data,
        total_units=10,
        labeled_units=10,
        signal_percentage=1.0,
        expected_classes={code.id: (1, 2, 0.2) for code in codes.values()},
    )


def test_dataset_statistics_sentence_reports_excluded_documents(
    client: TestClient, sentence_statistics_dataset, test_user
):
    """Sentence statistics list tagged documents excluded by the selected class filter."""
    base_model = conf.classifier.embedding_models[0].value
    codes = sentence_statistics_dataset["codes"]
    tags = sentence_statistics_dataset["tags"]
    data = _request_dataset_statistics(
        client,
        sentence_statistics_dataset["project"].id,
        ClassifierModel.SENTENCE,
        [codes["background"].id],
        base_model,
        tag_ids=[tags["train"].id, tags["eval"].id, tags["test"].id],
        user_ids=[test_user.id],
    )
    assert data.total_units == 2
    assert data.labeled_units == 2
    assert len(data.unannotated_sdocs) == len(codes) - 1
