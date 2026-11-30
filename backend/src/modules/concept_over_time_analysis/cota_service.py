from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from common.doc_type_enum import DocType
from common.meta_type_enum import MetaType
from common.singleton_meta import SingletonMeta
from core.metadata.project_metadata_crud import crud_project_meta
from core.metadata.project_metadata_dto import ProjectMetadataRead
from modules.concept_over_time_analysis.cota_crud import crud_cota
from modules.concept_over_time_analysis.cota_dto import (
    ConceptOverTimeAnalysisCreateIntern,
    ConceptOverTimeAnalysisRead,
    ConceptOverTimeAnalysisUpdate,
    ConceptOverTimeAnalysisUpdateIntern,
    COTARefinementHyperparameters,
    COTARefinementJobInput,
    COTASentence,
    COTASentenceID,
    COTATimelineSettings,
)
from modules.concept_over_time_analysis.cota_exceptions import (
    COTAConceptNotFoundError,
    COTASentenceNotFoundError,
)
from systems.job_system.job_service import JobService


class COTAService(metaclass=SingletonMeta):
    def __new__(cls, *args, **kwargs):
        cls.js = JobService()
        return super(COTAService, cls).__new__(cls)

    def create(
        self,
        *,
        db: Session,
        project_id: int,
        cota_create: ConceptOverTimeAnalysisCreateIntern,
    ) -> ConceptOverTimeAnalysisRead:
        db_obj = crud_cota.create(db=db, project_id=project_id, create_dto=cota_create)

        # initialize the date metadata if possible
        project_metadata = [
            ProjectMetadataRead.model_validate(pm)
            for pm in crud_project_meta.read_by_project(db=db, project_id=project_id)
        ]
        project_metadata = [
            pm
            for pm in project_metadata
            if pm.metatype == MetaType.DATE and pm.doctype == DocType.text
        ]
        if len(project_metadata) > 0:
            db_obj = self.update(
                db=db,
                project_id=project_id,
                cota_id=db_obj.id,
                cota_update=ConceptOverTimeAnalysisUpdate(
                    timeline_settings=COTATimelineSettings(
                        date_metadata_id=project_metadata[0].id
                    )
                ),
            )

        return ConceptOverTimeAnalysisRead.model_validate(db_obj)

    def update(
        self,
        *,
        db: Session,
        project_id: int,
        cota_id: int,
        cota_update: ConceptOverTimeAnalysisUpdate,
    ) -> ConceptOverTimeAnalysisRead:

        update_data = cota_update.model_dump(
            exclude={
                "concepts",
                "training_settings",
                "timeline_settings",
            },
            exclude_none=True,
        )

        if cota_update.concepts is not None:
            update_data["concepts"] = jsonable_encoder(cota_update.concepts)

        if cota_update.training_settings is not None:
            update_data["training_settings"] = jsonable_encoder(
                cota_update.training_settings
            )

        if cota_update.timeline_settings is not None:
            # a JSON column has no foreign key: the date metadata must be one of
            # the project (raises NoSuchElementError)
            date_metadata_id = cota_update.timeline_settings.date_metadata_id
            if date_metadata_id is not None:
                crud_project_meta.read(
                    db=db, project_id=project_id, id=date_metadata_id
                )
            update_data["timeline_settings"] = jsonable_encoder(
                cota_update.timeline_settings
            )

        # build the update DTO only now: it rejects being created without any field
        update_dto_as_in_db = ConceptOverTimeAnalysisUpdateIntern(**update_data)

        # update the cota in db
        db_obj = crud_cota.update(
            db=db, project_id=project_id, id=cota_id, update_dto=update_dto_as_in_db
        )

        # return the results
        return ConceptOverTimeAnalysisRead.model_validate(db_obj)

    def reset(
        self,
        *,
        db: Session,
        project_id: int,
        cota_id: int,
    ) -> ConceptOverTimeAnalysisRead:
        # reset the search space & refinement job
        db_obj = crud_cota.update(
            db=db,
            project_id=project_id,
            id=cota_id,
            update_dto=ConceptOverTimeAnalysisUpdateIntern(
                search_space=[],
                last_refinement_job_id=None,
            ),
        )
        # return the results
        return ConceptOverTimeAnalysisRead.model_validate(db_obj)

    def annotate_sentences(
        self,
        *,
        db: Session,
        project_id: int,
        cota_id: int,
        cota_sentence_ids: list[COTASentenceID],
        concept_id: str | None = None,
    ) -> ConceptOverTimeAnalysisRead:  # noqa: F821
        db_obj = crud_cota.read(db=db, project_id=project_id, id=cota_id)
        cota = ConceptOverTimeAnalysisRead.model_validate(db_obj)
        # the concept is an id in the JSON of the COTA: read it there (None removes
        # the annotation)
        if concept_id is not None and concept_id not in {c.id for c in cota.concepts}:
            raise COTAConceptNotFoundError(cota_id=cota_id, concept_id=concept_id)

        # create map
        cota_sentence_id2_cota_sentence: dict[str, COTASentence] = dict()
        for cota_sentence in cota.search_space:
            cota_sentence_id2_cota_sentence[
                f"{cota_sentence.sdoc_id}_{cota_sentence.sentence_id}"
            ] = cota_sentence

        # find the cota sentences and annotate them
        for cota_sentence_id in cota_sentence_ids:
            idx = f"{cota_sentence_id.sdoc_id}_{cota_sentence_id.sentence_id}"
            if idx not in cota_sentence_id2_cota_sentence:
                raise COTASentenceNotFoundError(
                    cota_id, cota_sentence_id.sdoc_id, cota_sentence_id.sentence_id
                )
            cota_sentence_id2_cota_sentence[idx].concept_annotation = concept_id

        search_space = jsonable_encoder(list(cota_sentence_id2_cota_sentence.values()))

        # update the cota in db
        db_obj = crud_cota.update(
            db=db,
            project_id=project_id,
            id=cota_id,
            update_dto=ConceptOverTimeAnalysisUpdateIntern(
                search_space=search_space,
            ),
        )

        # return the results
        return ConceptOverTimeAnalysisRead.model_validate(db_obj)

    def remove_sentences(
        self,
        *,
        db: Session,
        project_id: int,
        cota_id: int,
        cota_sentence_ids: list[COTASentenceID],
    ) -> ConceptOverTimeAnalysisRead:
        db_obj = crud_cota.read(db=db, project_id=project_id, id=cota_id)
        cota = ConceptOverTimeAnalysisRead.model_validate(db_obj)

        # create map
        cota_sentence_id2_cota_sentence: dict[str, COTASentence] = dict()
        for cota_sentence in cota.search_space:
            cota_sentence_id2_cota_sentence[
                f"{cota_sentence.sdoc_id}_{cota_sentence.sentence_id}"
            ] = cota_sentence

        # find the cota sentences and delete them
        for cota_sentence_id in cota_sentence_ids:
            idx = f"{cota_sentence_id.sdoc_id}_{cota_sentence_id.sentence_id}"
            if idx not in cota_sentence_id2_cota_sentence:
                raise COTASentenceNotFoundError(
                    cota_id, cota_sentence_id.sdoc_id, cota_sentence_id.sentence_id
                )
            del cota_sentence_id2_cota_sentence[idx]

        search_space = jsonable_encoder(list(cota_sentence_id2_cota_sentence.values()))

        # update the cota in db
        db_obj = crud_cota.update(
            db=db,
            project_id=project_id,
            id=cota_id,
            update_dto=ConceptOverTimeAnalysisUpdateIntern(
                search_space=search_space,
            ),
        )

        # return the results
        return ConceptOverTimeAnalysisRead.model_validate(db_obj)

    def start_refinement_job(
        self,
        *,
        db: Session,
        project_id: int,
        cota_id: int,
        hyperparams: COTARefinementHyperparameters,
    ) -> ConceptOverTimeAnalysisRead:
        # make sure the cota exists in the project
        crud_cota.read(db=db, project_id=project_id, id=cota_id)

        # start the refinement job
        job = self.js.start_job(
            job_type="cota_refinement",
            payload=COTARefinementJobInput(
                project_id=project_id, cota_id=cota_id, hyperparams=hyperparams
            ),
        )

        # update last refinement job id
        db_obj = crud_cota.update(
            db=db,
            project_id=project_id,
            id=cota_id,
            update_dto=ConceptOverTimeAnalysisUpdateIntern(
                last_refinement_job_id=job.get_id(),
            ),
        )
        return ConceptOverTimeAnalysisRead.model_validate(db_obj)
