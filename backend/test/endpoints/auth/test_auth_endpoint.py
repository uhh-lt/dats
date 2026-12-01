from datetime import datetime

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from config import conf
from core.auth.refresh_token_orm import RefreshTokenORM
from core.auth.security import decode_jwt
from core.user.user_dto import UserAuthorizationHeaderData
from core.user.user_orm import UserORM
from virtual_user_test_utils import VirtualUserProject

from .conftest import TEST_USER_PASSWORD, RefreshTokens


def _revoked_at(db_session: Session, token: str) -> datetime | None:
    """The revocation time of the refresh token as stored now."""
    return db_session.execute(
        select(RefreshTokenORM.revoked_at).where(RefreshTokenORM.token == token)
    ).scalar_one()


def _revoked_at_of_user(db_session: Session, user: UserORM) -> list[datetime | None]:
    """The revocation times of all refresh tokens of the user as stored now."""
    return list(
        db_session.execute(
            select(RefreshTokenORM.revoked_at).where(RefreshTokenORM.user_id == user.id)
        ).scalars()
    )


# ===========================================================================
# LOGIN (POST /authentication/login) TESTS
# ===========================================================================

# --- A. human users ----------------------------------------------------------


def test_login_with_the_right_password_returns_the_tokens(
    client: TestClient, test_user: UserORM
):
    """The email and password of a user log in: the response carries an access
    token of the user and a refresh token, and the access token is set as the
    session cookie."""
    response = client.post(
        "/authentication/login",
        data={"username": test_user.email, "password": TEST_USER_PASSWORD},
    )

    assert response.status_code == 200, response.text
    tokens = UserAuthorizationHeaderData.model_validate(response.json())
    assert tokens.token_type == "bearer"
    assert tokens.refresh_token
    assert decode_jwt(token=tokens.access_token)["sub"] == test_user.email
    assert response.cookies.get("Authorization") == tokens.access_token


@pytest.mark.parametrize(
    "username,password",
    [
        # the password of another account or a typo
        pytest.param("testuser@dats.org", "WrongPassword123", id="wrong-password"),
        # no user has this email
        pytest.param("nobody@dats.org", TEST_USER_PASSWORD, id="unknown-email"),
    ],
)
def test_login_with_wrong_credentials_is_rejected(
    client: TestClient, test_user: UserORM, username: str, password: str
):
    """A wrong password or an unknown email gives no tokens (403)."""
    response = client.post(
        "/authentication/login", data={"username": username, "password": password}
    )

    assert response.status_code == 403, response.text
    assert "access_token" not in response.text


# --- B. virtual users --------------------------------------------------------


@pytest.mark.parametrize(
    "password_key",
    [
        # even the stored password (no valid hash) does not log in
        pytest.param("stored", id="stored-password"),
        pytest.param("other", id="other-password"),
    ],
)
def test_login_as_virtual_user_is_rejected(
    client: TestClient, virtual_user_project: VirtualUserProject, password_key: str
):
    """Virtual users can never log in, whatever the password."""
    run1 = virtual_user_project["run1"]
    password = run1.password if password_key == "stored" else "anything"

    response = client.post(
        "/authentication/login", data={"username": run1.email, "password": password}
    )

    assert response.status_code == 403, response.text
    assert "access_token" not in response.text


# ===========================================================================
# REGISTER (PUT /authentication/register) TESTS
# ===========================================================================


def test_register_with_an_existing_email_is_a_conflict(
    client: TestClient, test_user: UserORM
):
    """The email of a user is unique, so registering it again is a conflict (409)."""
    response = client.put(
        "/authentication/register",
        json={
            "email": test_user.email,
            "first_name": "Second",
            "last_name": "Account",
            "password": "a-long-enough-password",
        },
    )

    assert response.status_code == 409, response.text


# ===========================================================================
# CONTENT (GET /authentication/check-content-access) TESTS
# ===========================================================================

# --- A. virtual users ---------------------------------------------------------


@pytest.mark.parametrize(
    "key_name,expected_status",
    [
        # a human user's key authenticates
        pytest.param("user_api_key", 200, id="human-key"),
        # a virtual user's key is rejected, even if it exists
        pytest.param("run1_api_key", 403, id="virtual-user-key"),
    ],
)
def test_content_auth_rejects_virtual_user_api_key(
    client: TestClient,
    virtual_user_project: VirtualUserProject,
    key_name: str,
    expected_status: int,
):
    """`/authentication/check-content-access` authenticates by the cookie with the real token
    resolution (the test clients' header auth only replaces the bearer
    dependency), which rejects every token of a virtual user."""
    api_key: str = virtual_user_project[key_name]  # type: ignore[literal-required]
    project_id = virtual_user_project["project"].id
    client.cookies.set("Authorization", api_key)

    response = client.get(
        "/authentication/check-content-access",
        headers={"X-Original-URI": f"/content/projects/{project_id}/sdocs/1/a.txt"},
    )

    assert response.status_code == expected_status, response.text


# --- B. content paths --------------------------------------------------------
# nginx asks `/authentication/check-content-access` with the raw request URI
# (`X-Original-URI`) before it serves a file below `/content/`. Only the files
# of the user's own projects are served; every other path is denied with 403
# (nginx `auth_request` treats any status but 2xx, 401 and 403 as an error).


@pytest.mark.parametrize(
    "uri_template,expected_status",
    [
        # a file of the user's own project
        pytest.param("/content/projects/{own}/sdocs/1/a.txt", 200, id="own-project"),
        # a query string is no part of the served path
        pytest.param(
            "/content/projects/{own}/exports/1/a.csv?x=../{other}", 200, id="query"
        ),
        # a file of a project the user is no member of
        pytest.param(
            "/content/projects/{other}/sdocs/1/a.txt", 403, id="outsider-project"
        ),
        # files outside `projects/` are never served
        pytest.param("/content/temporary_files/1/a.zip", 403, id="temporary-file"),
        pytest.param("/content/logs/a.log", 403, id="non-project-path"),
        pytest.param("/content/projects/", 403, id="no-project-id"),
        pytest.param("/somewhere/else", 403, id="not-content"),
        # the project id is no number
        pytest.param("/content/projects/abc/sdocs/1/a.txt", 403, id="malformed-id"),
        pytest.param("/content/projects/{own}", 403, id="no-file"),
        # nginx resolves dot segments, so the checked project would not be the
        # served one
        pytest.param(
            "/content/projects/{own}/../{other}/sdocs/1/a.txt", 403, id="traversal"
        ),
        pytest.param(
            "/content/projects/{own}/%2e%2e/{other}/sdocs/1/a.txt",
            403,
            id="encoded-traversal",
        ),
        pytest.param("/content/projects/{own}/./sdocs/1/a.txt", 403, id="dot-segment"),
    ],
)
def test_content_auth_serves_only_own_project_files(
    client: TestClient,
    virtual_user_project: VirtualUserProject,
    uri_template: str,
    expected_status: int,
):
    """`/authentication/check-content-access` allows exactly the paths below
    `/content/projects/<id>/` of a project of the user."""
    uri = uri_template.format(
        own=virtual_user_project["project"].id,
        other=virtual_user_project["outsider_project"].id,
    )
    client.cookies.set("Authorization", virtual_user_project["user_api_key"])

    response = client.get(
        "/authentication/check-content-access", headers={"X-Original-URI": uri}
    )

    assert response.status_code == expected_status, response.text


def test_content_auth_denies_request_without_original_uri(
    client: TestClient, virtual_user_project: VirtualUserProject
):
    """Without the `X-Original-URI` header nginx sets, nothing is allowed."""
    client.cookies.set("Authorization", virtual_user_project["user_api_key"])

    response = client.get("/authentication/check-content-access")

    assert response.status_code == 403, response.text


# ===========================================================================
# LOGOUT (POST /authentication/logout) TESTS
# ===========================================================================


def test_logout_revokes_the_refresh_token_and_deletes_the_cookie(
    client: TestClient, db_session: Session, refresh_tokens: RefreshTokens
):
    """Logging out revokes the given refresh token, keeps the other tokens of the
    user and deletes the session cookie (the test client keeps a secure cookie
    over http, so the test reads the `Set-Cookie` header)."""
    response = client.post(
        "/authentication/logout", json={"refresh_token": refresh_tokens["active"]}
    )

    assert response.status_code == 200, response.text
    assert _revoked_at(db_session, refresh_tokens["active"]) is not None
    assert _revoked_at(db_session, refresh_tokens["second_active"]) is None
    set_cookie = response.headers["set-cookie"]
    assert set_cookie.startswith("Authorization=")
    assert "Max-Age=0" in set_cookie


@pytest.mark.parametrize(
    "token_name",
    [
        # revoked after its grace period
        pytest.param("revoked_long_ago", id="revoked"),
        pytest.param("expired", id="expired"),
    ],
)
def test_logout_with_an_unusable_token_is_rejected(
    client: TestClient, refresh_tokens: RefreshTokens, token_name: str
):
    """A refresh token that is revoked or expired cannot log out (403)."""
    response = client.post(
        "/authentication/logout",
        json={"refresh_token": refresh_tokens[token_name]},  # type: ignore[literal-required]
    )

    assert response.status_code == 403, response.text


# ===========================================================================
# REFRESH ACCESS (POST /authentication/refresh-access) TESTS
# ===========================================================================


@pytest.mark.parametrize(
    "token_name",
    [
        # a token that was never revoked
        pytest.param("active", id="active"),
        # a token revoked within the last 10 seconds, e.g. by a parallel refresh
        pytest.param("just_revoked", id="within-grace-period"),
    ],
)
def test_refresh_access_returns_new_tokens_and_revokes_the_used_one(
    client: TestClient,
    db_session: Session,
    test_user: UserORM,
    refresh_tokens: RefreshTokens,
    token_name: str,
):
    """A usable refresh token gives a new access token of its user and a new
    refresh token, and the used token is revoked."""
    used_token: str = refresh_tokens[token_name]  # type: ignore[literal-required]

    response = client.post(
        "/authentication/refresh-access", json={"refresh_token": used_token}
    )

    assert response.status_code == 200, response.text
    tokens = UserAuthorizationHeaderData.model_validate(response.json())
    assert decode_jwt(token=tokens.access_token)["sub"] == test_user.email
    assert tokens.refresh_token not in refresh_tokens.values()
    assert _revoked_at(db_session, tokens.refresh_token) is None
    assert _revoked_at(db_session, used_token) is not None
    assert response.cookies.get("Authorization") == tokens.access_token


@pytest.mark.parametrize(
    "token_name",
    [
        # revoked after its grace period: a token the client already replaced
        pytest.param("revoked_long_ago", id="revoked"),
        pytest.param("expired", id="expired"),
    ],
)
def test_refresh_access_with_an_unusable_token_revokes_all_tokens_of_the_user(
    client: TestClient,
    db_session: Session,
    test_user: UserORM,
    refresh_tokens: RefreshTokens,
    token_name: str,
):
    """A revoked or expired refresh token gives no tokens (403); a client never
    uses one, so the attempt may come from a stolen token and revokes all refresh
    tokens of the user. The revocation keeps the time of a revoked token, so a
    second attempt right after is rejected too."""
    token: str = refresh_tokens[token_name]  # type: ignore[literal-required]

    response = client.post(
        "/authentication/refresh-access", json={"refresh_token": token}
    )

    assert response.status_code == 403, response.text
    assert None not in _revoked_at_of_user(db_session, test_user)
    retry = client.post("/authentication/refresh-access", json={"refresh_token": token})
    assert retry.status_code == 403, retry.text


def test_refresh_access_with_an_unknown_token_is_rejected(
    client: TestClient, db_session: Session, refresh_tokens: RefreshTokens
):
    """A token that was never issued gives no tokens (403) and revokes nothing."""
    response = client.post(
        "/authentication/refresh-access", json={"refresh_token": "never-issued"}
    )

    assert response.status_code == 403, response.text
    assert _revoked_at(db_session, refresh_tokens["active"]) is None


# ===========================================================================
# SYNC SESSION (POST /authentication/sync-session) TESTS
# ===========================================================================


def test_sync_session_with_an_api_key_is_forbidden(
    client: TestClient, virtual_user_project: VirtualUserProject
) -> None:
    """An API key authenticates a request but is no access token, so it cannot
    become a session cookie: 403, not 500."""
    response = client.post(
        "/authentication/sync-session",
        headers={"Authorization": f"Bearer {virtual_user_project['user_api_key']}"},
    )

    assert response.status_code == 403, response.text
    assert "no access token" in response.text


def test_sync_session_with_a_token_without_expiry_is_forbidden(
    client: TestClient, test_user: UserORM
) -> None:
    """An access token without an expiry cannot become a session cookie: 403
    like every token that cannot be validated, not 500."""
    token = jwt.encode(
        {"sub": test_user.email, "type": "access_token"},
        conf.auth.jwt.secret,
        algorithm=conf.auth.jwt.algo,
    )

    response = client.post(
        "/authentication/sync-session", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403, response.text
    assert "no expiry" in response.text
