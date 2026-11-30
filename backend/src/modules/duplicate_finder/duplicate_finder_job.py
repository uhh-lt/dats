import time

import networkx as nx
import torch
from loguru import logger
from pydantic import Field
from sqlalchemy.orm import Session

from common.doc_type_enum import DocType
from core.artefacts.word_frequencies.word_frequency_crud import crud_word_frequency
from modules.duplicate_finder.duplicate_finder_feature import DUPLICATE_FINDER
from repos.db.sql_repo import SQLRepo
from systems.feature_system.feature_service import FeatureService
from systems.job_system.job_dto import Job, JobInputBase, JobOutputBase
from systems.job_system.job_register_decorator import register_job
from systems.job_system.job_system_enum import EndpointGeneration

sqlr = SQLRepo()
BATCH_SIZE = 1024


class DuplicateFinderInput(JobInputBase):
    max_different_words: int = Field(
        ..., description="Number of different words allowed between duplicates"
    )
    tag_id: int | None = Field(
        description="Tag id to filter source documents. If not provided, all source documents are considered.",
    )


class DuplicateFinderOutput(JobOutputBase):
    duplicates: list[list[int]] = Field(
        ..., description="List of found duplicate clusters"
    )


def validate_duplicate_finder_input(db: Session, payload: DuplicateFinderInput) -> None:
    FeatureService().assert_enabled(
        db=db, project_id=payload.project_id, feature=DUPLICATE_FINDER
    )


@register_job(
    job_type="duplicate_finder",
    input_type=DuplicateFinderInput,
    output_type=DuplicateFinderOutput,
    validate_input=validate_duplicate_finder_input,
    generate_endpoints=EndpointGeneration.MINIMAL,
    publish_updates=True,
    device="gpu",
)
def find_duplicates_job(
    payload: DuplicateFinderInput,
    job: Job,
) -> DuplicateFinderOutput:
    # fetch word frequencies from db
    job.update(status_message="Fetching word frequencies from database")
    logger.info("Fetching word frequencies from database")
    t0 = time.time()
    with sqlr.transaction() as db:
        if payload.tag_id is not None:
            wf_orms = crud_word_frequency.read_by_project_and_doctype_and_tag(
                db,
                project_id=payload.project_id,
                doctype=DocType.text,
                tag_id=payload.tag_id,
            )
        else:
            wf_orms = crud_word_frequency.read_by_project_and_doctype(
                db, project_id=payload.project_id, doctype=DocType.text
            )
        # (sdoc_id, word, count), read inside the transaction
        result = [(wf.sdoc_id, wf.word, wf.count) for wf in wf_orms]
    t1 = time.time()
    logger.info(f"query took: {t1 - t0}")

    # Create document vectors
    job.update(status_message="Creating document word vectors")
    t0 = time.time()
    # unique words in project
    words = {word.lower() for _, word, _ in result}
    word2idx = {w: i for i, w in enumerate(words)}
    vocab_size = len(words)

    # process result to map
    sdoc_id2word_id2word_freq = {}
    for sdoc_id, word, count in result:
        word_id2_word_freq = sdoc_id2word_id2word_freq.get(sdoc_id, {})
        word_id2_word_freq[word2idx[word.lower()]] = count
        sdoc_id2word_id2word_freq[sdoc_id] = word_id2_word_freq

    # create document vectors
    idx2sdoc_id = {}
    N = len(sdoc_id2word_id2word_freq)
    document_vectors = torch.zeros(
        (N, vocab_size),
        dtype=torch.float32,
        device=f"cuda:{torch.cuda.current_device()}",
    )
    for idx, sdoc_id in enumerate(sdoc_id2word_id2word_freq.keys()):
        idx2sdoc_id[idx] = sdoc_id
        word_id2_word_freq = sdoc_id2word_id2word_freq[sdoc_id]
        for word_idx, freq in word_id2_word_freq.items():
            document_vectors[idx, word_idx] = freq

    t1 = time.time()
    logger.info(f"document vector creation took: {t1 - t0}")
    logger.info(f"vocab size: {vocab_size}")
    logger.info(f"document_vectors shape: {document_vectors.shape}")

    # compute distances to identify duplicates
    t0 = time.time()
    duplicate_pairs = []
    num_batches = (N + BATCH_SIZE - 1) // BATCH_SIZE
    for i in range(0, N, BATCH_SIZE):
        job.update(
            status_message=f"Finding duplicates! (Batch {i // BATCH_SIZE + 1}/{num_batches})",
        )
        a_batch = document_vectors[i : i + BATCH_SIZE]
        a_indices = list(range(i, min(i + BATCH_SIZE, N)))
        b_batch = document_vectors[: i + BATCH_SIZE]
        b_indices = list(range(0, min(i + BATCH_SIZE, N)))

        dists = torch.cdist(a_batch, b_batch, p=1).cpu().numpy()
        for bi, doc_i in enumerate(a_indices):
            for bj, doc_j in enumerate(b_indices):
                # Avoid self-pairs and duplicate pairs
                if doc_i < doc_j:
                    if dists[bi, bj] <= payload.max_different_words:
                        duplicate_pairs.append([doc_i, doc_j])
    t1 = time.time()
    logger.info(f"finding duplicates took: {t1 - t0}")

    # map back to sdoc_ids
    duplicate_sdoc_id_pairs = [
        (idx2sdoc_id[pair[0]], idx2sdoc_id[pair[1]]) for pair in duplicate_pairs
    ]

    # we now create a graph with sdocs as nodes and edges between duplicates
    # we will use this graph to identify connected components, each subgraph is a group of duplicates
    job.update(status_message="Grouping duplicates...")
    t0 = time.time()
    G = nx.Graph()
    G.add_edges_from(duplicate_sdoc_id_pairs)
    G.to_undirected()
    # each cluster by document id, the clusters by their first document
    subgraph_nodes = sorted(sorted(subgraph) for subgraph in nx.connected_components(G))
    t1 = time.time()
    logger.info(f"graph grouping took: {t1 - t0}")

    # Free memory
    del document_vectors
    torch.cuda.empty_cache()

    job.update(status_message="Finished finding duplicates!")
    return DuplicateFinderOutput(duplicates=subgraph_nodes)
