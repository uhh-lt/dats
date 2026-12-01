from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, delete, or_, update
from sqlalchemy.orm import Session, joinedload

from config import conf
from core.auth.auth_exceptions import (
    UnusableRefreshTokenError,
    credentials_exception,
)
from core.auth.refresh_token_dto import RefreshTokenCreate
from core.auth.refresh_token_orm import RefreshTokenORM
from repos.db.crud_base import SQLCRUDBase, UpdateNotAllowed


class CRUDRefreshToken(
    SQLCRUDBase[RefreshTokenORM, RefreshTokenCreate, UpdateNotAllowed]
):
    ### CREATE OPERATIONS ###
    # Inherited from SQLCRUDBase

    ### READ OPERATIONS ###

    def read(self, db: Session, *, id: int) -> RefreshTokenORM:
        raise Exception("Use read_and_verify instead")

    def read_and_verify(self, db: Session, *, token_str: str) -> RefreshTokenORM:
        token = (
            db.query(self.model)
            .options(joinedload(self.model.user))
            .filter(self.model.token == token_str)
            .first()
        )
        if token is None:
            raise credentials_exception

        is_expired = datetime.now(UTC) > token.expires_at
        # Allow an extra time window of 10 seconds after revoking
        # in case the frontend has multiple requests trying to refresh at once
        is_revoked = token.revoked_at is not None and datetime.now(
            UTC
        ) > token.revoked_at + timedelta(seconds=10)

        if is_expired or is_revoked:
            # the caller revokes all tokens of the user (`revoke_by_user`) in a
            # transaction of its own, as the error rolls back the current one
            raise UnusableRefreshTokenError(user_id=token.user_id)

        return token

    ### DELETE OPERATIONS ###

    def delete_old_refresh_tokens(self, db: Session, *, user_id: int) -> None:
        remove_tokens_older_than = datetime.now(UTC) - timedelta(
            seconds=conf.auth.jwt.refresh_ttl * 3
        )
        query = delete(RefreshTokenORM).filter(
            and_(
                or_(
                    RefreshTokenORM.revoked_at < remove_tokens_older_than,
                    RefreshTokenORM.expires_at < remove_tokens_older_than,
                ),
                RefreshTokenORM.user_id == user_id,
            )
        )
        db.execute(query)

        db.flush()

    ### OTHER OPERATIONS ###

    def revoke(self, db: Session, *, token: RefreshTokenORM) -> RefreshTokenORM:
        token.revoked_at = datetime.now(UTC)
        db.add(token)
        db.flush()
        db.refresh(token)
        return token

    def revoke_by_user(self, db: Session, *, user_id: int) -> None:
        """
        Revoke all refresh tokens of the user that are not revoked yet; a revoked
        token keeps its revocation time, so its grace period does not restart.

        Args:
            user_id: The user whose refresh tokens are revoked.
        """
        db.execute(
            update(RefreshTokenORM)
            .where(
                RefreshTokenORM.user_id == user_id,
                RefreshTokenORM.revoked_at.is_(None),
            )
            .values(revoked_at=datetime.now(UTC))
        )
        db.flush()


crud_refresh_token = CRUDRefreshToken(RefreshTokenORM)
