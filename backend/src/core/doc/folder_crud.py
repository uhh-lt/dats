from sqlalchemy.orm import Session

from core.doc.folder_dto import FolderCreate, FolderUpdate
from core.doc.folder_enum import FolderType
from core.doc.folder_exceptions import (
    FolderMoveCycleError,
    FolderMoveToNonNormalFolderError,
)
from core.doc.folder_orm import FolderORM
from repos.db.crud_base import BATCH_SIZE
from repos.db.project_crud_base import ProjectCRUDBase


class CRUDFolder(ProjectCRUDBase[FolderORM, FolderCreate, FolderUpdate]):
    ### CREATE OPERATIONS ###

    def create_multi(
        self, db: Session, *, project_id: int, create_dtos: list[FolderCreate]
    ) -> list[FolderORM]:
        # a new folder, like a moved one, may only be placed in a NORMAL folder
        self._read_normal_parents(
            db=db,
            project_id=project_id,
            parent_ids=[
                dto.parent_id for dto in create_dtos if dto.parent_id is not None
            ],
        )
        return super().create_multi(
            db=db, project_id=project_id, create_dtos=create_dtos
        )

    ### READ OPERATIONS ###

    def read_with_children(
        self, db: Session, *, project_id: int, folder_id: int
    ) -> list[FolderORM]:
        """
        Read the folder and all of its descendant folders.

        Args:
            project_id: The project of the folder.
            folder_id: The folder.

        Returns:
            The folder and its descendants; nothing for a folder of another project.
        """
        topq = (
            db.query(self.model.id)
            .filter(self.model.project_id == project_id, self.model.id == folder_id)
            .cte("cte", recursive=True)
        )
        bottomq = db.query(self.model.id).join(
            topq,
            (self.model.project_id == project_id) & (self.model.parent_id == topq.c.id),
        )
        recursive_q = topq.union(bottomq)  # type: ignore
        return (
            db.query(self.model)
            .filter(
                self.model.project_id == project_id,
                self.model.id.in_(db.query(recursive_q.c.id)),
            )
            .all()
        )

    def read_by_project(self, db: Session, *, project_id: int) -> list[FolderORM]:
        return (
            db.query(self.model)
            .filter(self.model.project_id == project_id)
            .order_by(self.model.name, self.model.id)
            .all()
        )

    def read_by_project_and_type(
        self, db: Session, *, project_id: int, folder_type: FolderType
    ) -> list[FolderORM]:
        return (
            db.query(self.model)
            .filter(
                self.model.project_id == project_id,
                self.model.folder_type == folder_type,
            )
            .order_by(self.model.name, self.model.id)
            .all()
        )

    def read_by_name(
        self, db: Session, *, project_id: int, folder_name: str
    ) -> FolderORM | None:
        return (
            db.query(self.model)
            .filter(self.model.name == folder_name, self.model.project_id == project_id)
            .first()
        )

    def read_by_names(
        self,
        db: Session,
        *,
        project_id: int,
        names: list[str],
        folder_type: FolderType | None = None,
    ) -> list[FolderORM]:
        if not names:
            return []

        db_objs: list[FolderORM] = []
        for i in range(0, len(names), BATCH_SIZE):
            batch_names = names[i : i + BATCH_SIZE]
            query = db.query(self.model).filter(
                self.model.project_id == project_id, self.model.name.in_(batch_names)
            )
            if folder_type is not None:
                query = query.filter(self.model.folder_type == folder_type)
            db_objs.extend(query.order_by(self.model.id).all())
        return db_objs

    def read_empty_sdoc_folders(
        self, db: Session, *, project_id: int, folder_ids: list[int]
    ) -> list[FolderORM]:
        """
        Reads the SDOC_FOLDERs among the given folders that contain neither
        SourceDocuments nor subfolders. NORMAL folders are never returned.

        Args:
            db: The database session.
            project_id: The project of the folders.
            folder_ids: The candidate folder IDs; missing IDs are skipped.

        Returns:
            The empty SDOC_FOLDERs.
        """
        if not folder_ids:
            return []

        db_objs: list[FolderORM] = []
        for i in range(0, len(folder_ids), BATCH_SIZE):
            batch_ids = folder_ids[i : i + BATCH_SIZE]
            db_objs.extend(
                db.query(self.model)
                .filter(
                    self.model.project_id == project_id,
                    self.model.id.in_(batch_ids),
                    self.model.folder_type == FolderType.SDOC_FOLDER,
                    ~self.model.source_documents.any(),
                    ~self.model.children.any(),
                )
                .all()
            )
        return db_objs

    ### UPDATE OPERATIONS ###

    def update_multi(
        self,
        db: Session,
        *,
        project_id: int,
        ids: list[int],
        update_dtos: list[FolderUpdate],
    ) -> list[FolderORM]:
        # Guard every move before writing anything
        folders = self.read_by_ids(db=db, project_id=project_id, ids=ids)
        self._assert_valid_moves(
            db=db, project_id=project_id, folders=folders, update_dtos=update_dtos
        )
        return super().update_multi(
            db=db, project_id=project_id, ids=ids, update_dtos=update_dtos
        )

    ### OTHER OPERATIONS ###

    def _assert_valid_moves(
        self,
        db: Session,
        *,
        project_id: int,
        folders: list[FolderORM],
        update_dtos: list[FolderUpdate],
    ) -> None:
        """
        Guard every move (single or bulk) of one update request.

        When parent_id is set to a real folder, the target must be a NORMAL folder.
        A target that does not exist in the project fails at the composite foreign
        key when the update is written. parent_id=None (move to root) needs no
        target check.
        No folder may end up inside itself or one of its descendants. This is
        checked against the folder tree after ALL moves of the request, so moves
        that only together form a cycle are rejected as well.

        Raises:
            FolderMoveToNonNormalFolderError: If a target folder is not NORMAL.
            FolderMoveCycleError: If the moves would create a cycle.
        """
        moves: dict[int, int | None] = {
            folder.id: update_dto.parent_id
            for folder, update_dto in zip(folders, update_dtos)
            if "parent_id" in update_dto.model_fields_set
        }
        if not moves:
            return

        # Target checks
        target_ids = [
            target_id for target_id in moves.values() if target_id is not None
        ]
        targets = self._read_normal_parents(
            db=db, project_id=project_id, parent_ids=target_ids
        )

        # Build the parent map of the tree after the moves: the current parents of
        # all ancestors of the targets (read level by level, in batches), overridden
        # by the requested parents of the moved folders.
        parent_of: dict[int, int | None] = {
            folder.id: folder.parent_id for folder in folders
        }
        parent_of.update({t.id: t.parent_id for t in targets.values()})
        parent_of.update(moves)
        # a target of another project has no ancestors in the project
        parent_of.update(
            {target_id: None for target_id in target_ids if target_id not in targets}
        )
        unknown = {p for p in parent_of.values() if p is not None} - parent_of.keys()
        while unknown:
            for ancestor in self.read_by_ids(
                db=db, project_id=project_id, ids=list(unknown)
            ):
                parent_of[ancestor.id] = ancestor.parent_id
            unknown = {
                p for p in parent_of.values() if p is not None
            } - parent_of.keys()

        # Cycle prevention: walk up the ancestor chain from each moved folder's new
        # parent; if we reach the moved folder, the moves would create a cycle.
        for folder_id, target_id in moves.items():
            if target_id is None:
                continue
            ancestor_id: int | None = target_id
            visited: set[int] = set()
            while ancestor_id is not None and ancestor_id not in visited:
                if ancestor_id == folder_id:
                    raise FolderMoveCycleError(folder_id, target_id)
                visited.add(ancestor_id)
                ancestor_id = parent_of[ancestor_id]

    def _read_normal_parents(
        self, db: Session, *, project_id: int, parent_ids: list[int]
    ) -> dict[int, FolderORM]:
        """
        Read the parent folders of a create or move, which must be NORMAL folders.
        A parent that does not exist in the project is left to the composite
        foreign key when the folder is written.

        Args:
            project_id: The project of the folders.
            parent_ids: The ids of the parent folders.

        Returns:
            The existing parent folders by their id.

        Raises:
            FolderMoveToNonNormalFolderError: If a parent folder is not NORMAL.
        """
        parents = self.read_existing_by_ids(
            db=db, project_id=project_id, ids=parent_ids
        )
        for parent in parents.values():
            if parent.folder_type != FolderType.NORMAL:
                raise FolderMoveToNonNormalFolderError(parent.id)
        return parents


crud_folder = CRUDFolder(FolderORM)
