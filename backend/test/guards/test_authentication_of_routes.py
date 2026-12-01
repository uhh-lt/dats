"""Every route requires a logged-in user, except the known public routes. The test
client replaces `get_current_user`, so no request would notice a route without it;
this test reads the dependencies of each route instead."""

from collections.abc import Callable, Iterator
from typing import Any

from fastapi import FastAPI
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute, iter_route_contexts

from common.dependencies import get_current_user, get_current_user_from_cookie

# the dependencies that resolve the logged-in user
AUTHENTICATIONS: set[Callable[..., Any]] = {
    get_current_user,
    get_current_user_from_cookie,
}

# the API routes a client calls without a logged-in user, by "<METHOD> <path>";
# the routes that are no API routes (the API documentation, the websocket, which
# authenticates in its handler, and the MCP mount) are pinned by
# ROUTES_OUTSIDE_PROJECTS of test_project_isolation_of_routes.py
PUBLIC_ROUTES = {
    # logging in, out and registering
    "POST /authentication/login",
    "POST /authentication/logout",
    "POST /authentication/refresh-access",
    "PUT /authentication/register",
    "GET /authentication/oidc/login",
    "GET /authentication/oidc/callback",
    # the server
    "GET /",
    "GET /heartbeat",
    "GET /info",
}


# ===========================================================================
# ALL API ROUTES: AUTHENTICATION
# ===========================================================================


def _calls(dependant: Dependant) -> Iterator[Callable[..., Any] | None]:
    """The callables of all dependencies of the dependant, also the nested ones."""
    for dependency in dependant.dependencies:
        yield dependency.call
        yield from _calls(dependency)


def test_every_route_requires_a_logged_in_user(app: FastAPI) -> None:
    """Every API route depends on `get_current_user` (or its cookie variant), also
    through its router or another dependency such as `AuthzUser`, except the
    PUBLIC_ROUTES; a public route that gains the dependency must leave the list."""
    unauthenticated = {
        f"{method} {context.path}"
        for context in iter_route_contexts(app.routes)
        if isinstance(context.original_route, APIRoute)
        and AUTHENTICATIONS.isdisjoint(_calls(context.dependant))
        for method in sorted(context.methods or ())
    }
    assert unauthenticated == PUBLIC_ROUTES
