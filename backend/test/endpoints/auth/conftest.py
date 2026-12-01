from datetime import UTC, datetime, timedelta
from typing import TypedDict

import pytest
from sqlalchemy.orm import Session

from config import conf
from core.auth.refresh_token_crud import crud_refresh_token
from core.auth.refresh_token_dto import RefreshTokenCreate
from core.project.project_orm import ProjectORM
from core.user.user_orm import UserORM
from virtual_user_test_utils import VirtualUserProject, create_virtual_user_project

# the password of `test_user` (`dats_test_utils.create_test_user`)
TEST_USER_PASSWORD = "MyTestPassword123"


class RefreshTokens(TypedDict):
    """This fixture gives the test user (`test_user`) five refresh tokens; each
    entry is the token string:

    - `active`: valid for the configured TTL, never revoked.
    - `second_active`: valid for the configured TTL, never revoked.
    - `just_revoked`: valid for the configured TTL, revoked right now.
    - `revoked_long_ago`: valid for the configured TTL, revoked 11 seconds ago.
    - `expired`: expired one second ago, never revoked.

    Non-obvious derived behavior:

    - A revoked token stays usable for 10 seconds after its revocation (a client
      may refresh with several requests at once), so `just_revoked` still works
      and `revoked_long_ago` does not.
    - Using a token after its grace period or after it expired revokes all
      refresh tokens of its user.
    """

    active: str
    second_active: str
    just_revoked: str
    revoked_long_ago: str
    expired: str


@pytest.fixture(scope="function")
def virtual_user_project(
    db_session, test_user: UserORM, test_project: ProjectORM
) -> VirtualUserProject:
    """The projects described in `VirtualUserProject`."""
    return create_virtual_user_project(db_session, test_user, test_project)


@pytest.fixture(scope="function")
def refresh_tokens(db_session: Session, test_user: UserORM) -> RefreshTokens:
    """The refresh tokens described in `RefreshTokens`."""
    now = datetime.now(UTC)
    valid_until = now + timedelta(seconds=conf.auth.jwt.refresh_ttl)
    # token string, expiry and revocation time per entry of `RefreshTokens`
    rows: dict[str, tuple[str, datetime, datetime | None]] = {
        "active": ("active-refresh-token", valid_until, None),
        "second_active": ("second-active-refresh-token", valid_until, None),
        "just_revoked": ("just-revoked-refresh-token", valid_until, now),
        "revoked_long_ago": (
            "revoked-long-ago-refresh-token",
            valid_until,
            now - timedelta(seconds=11),
        ),
        "expired": ("expired-refresh-token", now - timedelta(seconds=1), None),
    }
    for token, expires_at, revoked_at in rows.values():
        db_token = crud_refresh_token.create(
            db_session,
            create_dto=RefreshTokenCreate(
                token=token, expires_at=expires_at, user_id=test_user.id
            ),
        )
        db_token.revoked_at = revoked_at
    db_session.commit()
    return RefreshTokens(
        active=rows["active"][0],
        second_active=rows["second_active"][0],
        just_revoked=rows["just_revoked"][0],
        revoked_long_ago=rows["revoked_long_ago"][0],
        expired=rows["expired"][0],
    )
