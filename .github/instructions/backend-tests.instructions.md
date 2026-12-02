---
applyTo: "backend/test/**"
paths:
  - "backend/test/**"
---

# Backend Testing

Backend tests use **pytest** with FastAPI's `TestClient`. Tests are endpoint tests: they call real HTTP endpoints against a real (test) database.

## Running Tests

```bash
just test backend               # all tests
just test backend test/endpoints/search    # one folder
just test backend test/endpoints/memo/test_memo_endpoint.py  # one file
just test backend -k memo_info  # by test name
```

Always run tests via `just test backend` (which wraps `bin/dev/backend-test.sh`): it loads `backend/.env` and sets `PYTHONPATH` before invoking pytest. Extra arguments are forwarded to pytest. Bare `pytest` misses this environment setup.

Tests are configured in [pyproject.toml](backend/pyproject.toml) (`testpaths = ["test"]`, `pythonpath = ["src", "test"]`, so the conftests can import `dats_test_utils`).

### Slow Tests (Markers)

Slow or externally dependent tests carry a pytest marker and are **deselected by default** (`-m "not training and not llm"` in `addopts`):

| Marker     | Use for                                                            |
| ---------- | ------------------------------------------------------------------ |
| `training` | Tests that train classifier models on the GPU                      |
| `llm`      | Tests that call the real LLM provider configured in `backend/.env` |

```bash
just test backend -m training   # only the training tests
just test backend -m llm        # only the LLM tests
just test backend -m ""         # everything
```

A `-m` on the command line replaces the default, so selecting a file that only contains marked tests needs `-m` too. Markers are strict: register a new one in `pyproject.toml` before using it.

Mark every new test that trains a model or calls the LLM provider. CI on pull requests and pushes ([backend_checks.yml](.github/workflows/backend_checks.yml)) runs only the default selection; [nightly_checks.yml](.github/workflows/nightly_checks.yml) runs all tests every night.

## Test Layout

- Tests live under `backend/test/`. Endpoint tests live under `backend/test/endpoints/`.
- **One folder per endpoint module** (e.g. `endpoints/memo/` for `memo_endpoint.py`).
- **One test file per endpoint module**: all routes of `<name>_endpoint.py` are tested in `test_<name>_endpoint.py`, one block per route (see "Test File Organization"). Never split one endpoint module over several test files (`test_<name>_endpoint_<route>.py`). Tests that do not call an endpoint module get their own file named after what they test: import/export round trips in `endpoints/eximport/` (`test_prompt_eximport.py`), e2e job runs in the folder of their module (`classifier/test_classifier_job_e2e.py`).
- **Each folder has its own `conftest.py`** with the fixtures its tests need.

## conftest.py Responsibilities

There are two levels of conftest:

**Root `backend/test/conftest.py`** — global infrastructure, mostly `autouse`:

- Points the app at test databases (env vars for Postgres, Weaviate, ES, Redis, filesystem) and aborts the run unless they are isolated from the developer setup (`dats_test_utils.assert_isolated_from`).
- Boots DATS with the same functions as production ([bootstrap.py](backend/src/bootstrap.py)), never with its own setup code. The fixtures only declare the scopes; their bodies are one function each in [dats_test_utils.py](backend/test/dats_test_utils.py) (`start_dats`, `clean_data_stores`, `create_test_app`), so suites that override a fixture's scope (e.g. `endpoints/search`) reuse the same code.
- Starts a background worker (session scope).
- Drops the Postgres database and the Weaviate collections and recreates the database with the migrations (session scope).
- Truncates all data stores, removes the tenants of the Weaviate collections and seeds them again (system users, Weaviate collections) **on function scope** — every test gets a clean database.
- Hashes each password once per session (`_hash_each_password_once`), so the same password always gets the same hash in the tests.
- Builds the real app (`bootstrap.create_app`) and runs its lifespan once per session (`app_client`).
- Provides `db_session`, `app`, `client`, `test_user`, `test_project`, `project_with_sdoc`.
- Provides `held_jobs` ([job_test_utils.py](backend/test/job_test_utils.py)): the jobs a test starts are held on queues of the test Redis that no background worker listens to, and `held_jobs.run(...)` runs them in-process through the real job handler; never patch `JobService.start_job`, and register the handlers and enrichers of jobs declared in a test as module-level functions (RQ pickles them by reference).

Clients authenticate by a test header instead of a JWT. For a client acting as another user, use `dats_test_utils.create_user_client(app_client, user)`; never open another `TestClient(app)` context, it would run a second lifespan.

**Folder `conftest.py`** (e.g. `endpoints/search/conftest.py`) — test data:

- Builds a **deterministic test project** (users, documents, codes, annotations, memos, ...) with fixed names and contents, so every test has a known expected result.
- Returns the created objects (e.g. as a `TypedDict`) so tests can read ids and attributes.
- A project fixture **may be shared** by many tests in the folder. If a test needs a special setup, define **another project fixture** in the same conftest — even one fixture per test is fine.
- A project that several folders need is built by one function in a `backend/test/<feature>_test_utils.py` module (like [provenance_test_utils.py](backend/test/provenance_test_utils.py)), and each folder's conftest declares its own fixture from it.
- The `TypedDict` (or fixture) docstring must contain a **complete description of the project**: every object in it (project, users, codes, tags, folders, documents, annotations, memos, ...) with its fixed names/values, which user authored it, and how objects are linked (e.g. "Document A is linked to tag a", "Document B is in folder X"). Structure it as a readable inventory ("This fixture sets up the following project: ..."), followed by a short list of **non-obvious derived behavior** (things a test cannot see from the setup code alone, e.g. NULL columns that match no operator). A reader must be able to predict every expected test result from the docstring alone, without reading the fixture body.

**Never do project setup inside a test function.** All data setup belongs in conftest fixtures.

## Writing a Test

**Workflow — read fixtures, not internals:**

1. Read the folder's `conftest.py` (and the root `backend/test/conftest.py`) to learn the fixture data. The fixture docstrings document the contents and any non-obvious derived behavior.
2. Write tests asserting **from the fixture objects** (`search_project["code_alpha"].id`, `search_project["user"].email`, ...), not from values reverse-engineered out of service/ORM/CRUD code.
3. For behavior that is not obvious from the fixture, state your best hypothesis in the assertion and **let the test run confirm or correct it**. Only read implementation code when a test actually fails in a surprising way — then investigate only what failed.
4. When you discover a non-obvious derived behavior of the fixture (e.g. a join that nulls out a column), document it in the fixture's docstring in conftest so it is never re-derived.

Each test function:

1. Has a **speaking name** that states exactly what is tested, e.g. `test_memo_search_title_column_supports_string_filter_operators`.
2. Has a **short docstring**: what is tested, plus any non-obvious detail. Longer rationale belongs here, not in comments.
3. **Tests one endpoint at a time** and lives in the test file of that endpoint module, also when it tests a feature that spans several endpoints (the annotation provenance tests live in the span, sentence, bbox, code, virtual user and search test files).
4. Follows this shape:
   - Extract what you need from the fixture (ids, dates, ...).
   - Build the request, **using the real DTOs** where possible (e.g. `QueryRequest[MemoColumns](...)`).
   - Send the request via `client`.
   - Parse the response, **into the response DTO** where possible (e.g. `Page[MemoRead].model_validate(response.json())`).
   - Assert. Assertions **may call other endpoints** to confirm the endpoint under test did the right thing.
5. Asserts status codes with the response body for context: `assert response.status_code == 200, response.text`.

Use `@pytest.mark.parametrize` for operator/column matrices. Give **every `pytest.param` a short comment** explaining the case, and a speaking `id`:

```python
@pytest.mark.parametrize(
    "operator,value,expected_titles",
    [
        # No memo is favorited -> EQUALS False matches all, True matches none.
        pytest.param(BooleanOperator.EQUALS, False, ALL_MEMOS, id="equals-false"),
        pytest.param(BooleanOperator.EQUALS, True, set(), id="equals-true"),
    ],
)
```

## Features, Artefacts and Steps

- Name a feature with `feature_named("<name>")` (`feature_test_utils.py`) and an artefact with `artefact_named("<name>")` (`pipeline_test_utils.py`); never import a feature or artefact object from its module.
- Name pipeline steps by their text (`"named_entity_recognition"`) and set or read their status with `set_step_status` and `read_step_status` (`pipeline_test_utils.py`).
- Create a project with features with `create_project_with_features` (`feature_test_utils.py`), never by writing `enabled_features` yourself, unless the test is about a stored name.
- Never list or count all registered features, artefacts or steps literally; derive them from the registries (`feature_registry.names()`, `artefact_registry.artefacts()`), so a new one needs no edit of a central test.
- Test what a feature requires next to its module's endpoint tests, not in a central list.

## Test Coverage

Aim to cover the full input space of an endpoint, not just the happy path:

- **Happy path**: the normal request succeeds and returns the expected data.
- **All input variants**: every column, every operator of each column's family, every enum value, and meaningful combinations (e.g. AND/OR logic, filter + search query, group_by + filter). Use `parametrize` to keep this compact.
- **Boundary conditions**: empty results, pagination across pages, single vs. multiple matches.
- **Invalid input**: wrong-typed values, malformed values, operator/column mismatches, missing or contradictory parameters. Assert the expected error status (400/422/500/...) and match on the error message.
- **Edge cases**: nonexistent ids or keys, deprecated values, empty fixtures states (e.g. no favorites).
- **Other projects**: every module tests, with a two-project fixture (`composite_keys_test_utils.create_two_tenants`) and the own id as control, that an id of another project is rejected with 409 where a foreign key holds it, with 404 where the route reads it (an id list, a JSON field, a parent id in the path), and matches nothing in a query filter.

Because the fixture data is deterministic, every one of these cases has a known expected result — assert exact results, not just status codes.

## Two Projects

The guard tests, which check a rule over all routes, CRUD reads or tables, live in `backend/test/guards/` (see its README).

- `another project` / `foreign` name the second project of a two-project fixture, whose rows the user can also reach (the user is a member of both), `outsider` names a user who is no member of the project, and the two-project fixture is called `tenants` (built with `composite_keys_test_utils.create_two_tenants`).
- A new path parameter goes into `PATH_IDS` of [test_project_isolation_of_routes.py](backend/test/guards/test_project_isolation_of_routes.py), a route with a path id and a body into `BODIES`, a route with a path id and a required query parameter into `QUERIES`, and a route outside `/projects/{project_id}` into `ROUTES_OUTSIDE_PROJECTS`.
- A route that needs no logged-in user goes into `PUBLIC_ROUTES` of [test_authentication_of_routes.py](backend/test/guards/test_authentication_of_routes.py).
- A route that cannot answer 2xx with own ids goes into `OWN_ID_EXCEPTIONS` with its status and the reason.
- Every POST read and every GET with a required query parameter goes into `ARGUMENTS` of [test_same_ids_in_two_projects_routes.py](backend/test/guards/test_same_ids_in_two_projects_routes.py).
- A new job type with generated endpoints gets a valid input in `JOB_INPUTS` of [guards/conftest.py](backend/test/guards/conftest.py).
- A new project-owned table gets a row in `TenantRows` ([composite_keys_test_utils.py](backend/test/composite_keys_test_utils.py)), and a new parameter name of a CRUD read gets a value in `PARAMETERS` of the CRUD twin test ([test_same_ids_in_two_projects_crud.py](backend/test/guards/test_same_ids_in_two_projects_crud.py)).

## Test File Organization

Organize each test file with comment blocks, from coarse to fine:

1. **One big block per route**:

```python
# ===========================================================================
# SEARCH MEMO (/search/memos) TESTS
# ===========================================================================
```

2. **One small block per semantic section** within a route (when there is more than one), with a short comment explaining the section:

```python
# --- B. invalid filter input (HTTP 400 contracts) ----------------------------------
# Two kinds of malformed filter input, both surfaced as HTTP 400: ...
```

3. **Per-test detail goes in the test's docstring**, not in standalone comments.

Shared helpers (e.g. `_post_memo_query`) go directly after the block header of their route, before the sections. Shared constants (expected titles, mappings) go at the top of the file after imports.

**Reference**: [test_search_endpoint.py](backend/test/endpoints/search/test_search_endpoint.py) for the organization of one route's tests, [test_agreement_endpoint.py](backend/test/endpoints/agreement/test_agreement_endpoint.py) for one file with all routes of its endpoint module.
