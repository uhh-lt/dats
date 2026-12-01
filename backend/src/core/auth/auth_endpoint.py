import json
import re
from datetime import UTC, datetime, timedelta
from typing import Annotated
from urllib.parse import unquote, urlsplit

import jwt
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Header,
    HTTPException,
    Request,
    Response,
)
from fastapi.concurrency import run_in_threadpool
from fastapi.encoders import jsonable_encoder
from fastapi.responses import HTMLResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from common.dependencies import (
    DBSession,
    get_current_user,
    get_current_user_from_cookie,
    reusable_oauth2_scheme,
)
from config import conf
from core.auth.auth_exceptions import (
    NoSessionTokenError,
    UnusableRefreshTokenError,
    credentials_exception,
)
from core.auth.auth_service import AuthService
from core.auth.authz_user import AuthzUser
from core.auth.oauth_service import OAuthService
from core.auth.refresh_token_crud import crud_refresh_token
from core.auth.refresh_token_dto import RefreshAccessTokenData, RefreshTokenCreate
from core.auth.refresh_token_orm import RefreshTokenORM
from core.auth.security import decode_jwt, generate_jwt, generate_refresh_token
from core.user.user_crud import crud_user
from core.user.user_dto import (
    UserAuthorizationHeaderData,
    UserCreate,
    UserLogin,
    UserRead,
)
from core.user.user_orm import UserORM
from repos.db.sql_repo import SQLRepo
from repos.mail_repo import MailRepo

CONTENT_PATH = re.compile(r"/content/projects/([0-9]+)/")
AUTHORIZATION = "Authorization"

oauth_service = OAuthService()

router = APIRouter(prefix="/authentication", tags=["authentication"])


# --- create operations


@router.put(
    "/register",
    response_model=UserRead,
    summary="Registers a new User and returns it with the generated ID.",
)
def register(
    *,
    db: DBSession,
    user: UserCreate,
    background_tasks: BackgroundTasks,
) -> UserRead:
    # an existing email violates the unique constraint (409)
    db_user = crud_user.create(db=db, create_dto=user)
    background_tasks.add_task(
        MailRepo().send_welcome_mail,
        email=db_user.email,
        first_name=db_user.first_name,
        last_name=db_user.last_name,
    )
    return UserRead.model_validate(db_user)


# --- read operations


@router.get(
    "/check-content-access",
    response_model=None,
    summary="Returns success if the user can access the content",
)
def check_content_access(
    request: Request,
    db: DBSession,
    user: UserORM = Depends(get_current_user_from_cookie),
    x_original_uri: Annotated[str | None, Header()] = None,
) -> None:
    # returns None on purpose
    authz = AuthzUser(request=request, db=db, user=user)
    project_id = _content_project_id(x_original_uri)
    if project_id is None:
        authz.deny_access(f"Content path {x_original_uri} is no project file")
    authz.assert_in_project(project_id)


@router.get(
    "/oidc/login",
    response_model=None,
    summary="Redirects to the login page of the OIDC provider",
)
async def oidc_login(request: Request, provider: str, redirect_uri: str) -> Response:
    try:
        return await oauth_service.login(
            request=request, provider=provider, redirect_uri=redirect_uri
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/oidc/callback",
    response_model=None,
    summary="Logs the user in after the OIDC provider redirected back",
)
async def oidc_callback(
    request: Request,
    provider: str,
    response: Response,
    db: DBSession,
):
    try:
        user = await oauth_service.authenticate_oidc(
            db=db, request=request, provider=provider
        )
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))

    (access_token, access_token_expires) = generate_jwt(user)

    refresh_token = await run_in_threadpool(
        crud_refresh_token.create, db, create_dto=_new_refresh_token(user_id=user.id)
    )

    auth_data = UserAuthorizationHeaderData(
        access_token=access_token,
        access_token_expires=access_token_expires,
        token_type="bearer",
        refresh_token=refresh_token.token,
        refresh_token_expires=refresh_token.expires_at,
    )

    # Properly encode the data as JSON
    json_str = json.dumps(jsonable_encoder({"token": auth_data.model_dump()}))

    # Return HTML with proper content type that closes the window and sends the token to the parent
    html_content = f"""
        <html>
            <head>
                <script>
                    try {{
                        const data = {json_str};
                        window.opener.postMessage(data, "*");
                    }} catch (e) {{
                        console.error("Failed to process authentication data:", e);
                    }}
                </script>
            </head>
            <body>
                <p>Login successful! This window should close automatically...</p>
            </body>
        </html>
    """
    return HTMLResponse(content=html_content, media_type="text/html")


# --- other operations


@router.post(
    "/login",
    response_model=UserAuthorizationHeaderData,
    summary=(
        "Returns the JWT access token for the provided user login data if the login was successful. "
        "This is usually only called from an OAuth2 client!"
    ),
)
def login(
    *,
    db: DBSession,
    user_login_form_data: OAuth2PasswordRequestForm = Depends(),
    response: Response,
) -> UserAuthorizationHeaderData:
    user_login = UserLogin(
        username=user_login_form_data.username,
        password=user_login_form_data.password,
    )
    user = AuthService().authenticate(db=db, user_login=user_login)
    if not user:
        raise credentials_exception

    (access_token, access_token_expires) = generate_jwt(user)
    refresh_token = crud_refresh_token.create(
        db, create_dto=_new_refresh_token(user_id=user.id)
    )

    response.set_cookie(
        AUTHORIZATION,
        access_token,
        expires=access_token_expires,
        secure=True,
        httponly=True,
        samesite="strict",
    )

    return UserAuthorizationHeaderData(
        access_token=access_token,
        access_token_expires=access_token_expires,
        token_type="bearer",
        refresh_token=refresh_token.token,
        refresh_token_expires=refresh_token.expires_at,
    )


@router.post(
    "/logout",
    response_model=None,
    summary="Revokes the refresh token associated with the given session.",
)
def logout(
    *,
    db: DBSession,
    dto: RefreshAccessTokenData,
    response: Response,
) -> None:
    token = _read_usable_refresh_token(db, token_str=dto.refresh_token)
    crud_refresh_token.revoke(db, token=token)
    response.delete_cookie(AUTHORIZATION, secure=True, httponly=True, samesite="strict")


@router.post(
    "/refresh-access",
    response_model=UserAuthorizationHeaderData,
    summary="Uses the given refresh token to obtain a new access token.",
)
def refresh_access(
    *,
    db: DBSession,
    dto: RefreshAccessTokenData,
    response: Response,
) -> UserAuthorizationHeaderData:
    token = _read_usable_refresh_token(db, token_str=dto.refresh_token)
    crud_refresh_token.revoke(db, token=token)
    # Remove very old refresh tokens to prevent our database from filling up
    crud_refresh_token.delete_old_refresh_tokens(db, user_id=token.user_id)

    (access_token, access_token_expires) = generate_jwt(token.user)
    new_token = crud_refresh_token.create(
        db, create_dto=_new_refresh_token(user_id=token.user.id)
    )

    response.set_cookie(
        AUTHORIZATION,
        access_token,
        expires=access_token_expires,
        secure=True,
        httponly=True,
        samesite="strict",
    )

    return UserAuthorizationHeaderData(
        access_token=access_token,
        access_token_expires=access_token_expires,
        refresh_token=new_token.token,
        token_type="bearer",
        refresh_token_expires=new_token.expires_at,
    )


@router.post(
    "/sync-session",
    response_model=None,
    summary="Sets the access token of the request as the session cookie",
)
def sync_session(
    response: Response,
    current_user: UserORM = Depends(get_current_user),
    token: str = Depends(reusable_oauth2_scheme),
) -> None:
    try:
        payload = decode_jwt(token=token)
    except jwt.PyJWTError:
        # an API key authenticates the request but is no access token
        raise NoSessionTokenError(reason="it is no access token")
    expire: str | None = payload.get("exp")
    if expire is None:
        raise NoSessionTokenError(reason="the access token has no expiry")

    response.set_cookie(
        AUTHORIZATION,
        token,
        expires=expire,
        secure=True,
        httponly=True,
        samesite="strict",
    )


def _read_usable_refresh_token(db: Session, *, token_str: str) -> RefreshTokenORM:
    """The refresh token if it is usable. A client never sends an expired or
    revoked token, so it may be stolen: all refresh tokens of its user are revoked
    in a transaction of their own, as the error rolls back the request's."""
    try:
        return crud_refresh_token.read_and_verify(db, token_str=token_str)
    except UnusableRefreshTokenError as error:
        with SQLRepo().transaction() as revoke_db:
            crud_refresh_token.revoke_by_user(revoke_db, user_id=error.user_id)
        raise credentials_exception from error


def _new_refresh_token(*, user_id: int) -> RefreshTokenCreate:
    """A new random refresh token of the user, valid for the configured TTL."""
    return RefreshTokenCreate(
        token=generate_refresh_token(),
        expires_at=datetime.now(UTC) + timedelta(seconds=conf.auth.jwt.refresh_ttl),
        user_id=user_id,
    )


def _content_project_id(original_uri: str | None) -> int | None:
    """The id of the project whose file nginx serves for the raw request URI,
    or None if it serves no project file. nginx serves the percent-decoded path
    with its dot segments resolved, so a path with dot segments is no project
    file: its first project id need not be the served one."""
    if original_uri is None:
        return None
    path = unquote(urlsplit(original_uri, allow_fragments=False).path)
    if any(segment in (".", "..") for segment in path.split("/")):
        return None
    match = CONTENT_PATH.match(path)
    if match is None:
        return None
    return int(match.group(1))
