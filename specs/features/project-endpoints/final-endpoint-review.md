# Final endpoint review: every endpoint against every rule

Status: check of commit `0499e6658` (branch of #984 plus the fixes of the fourth review), 2026-11-27. Nothing was changed: no code, no instruction, no rule.

## State after the fixes

The owner decided every entry; the commits sit on top of #984. The tables below are the state of the check and stay as they were.

| Entry     | Outcome                                                                                                                                                                                                                                                          |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| N1        | kept exception: all `/authentication` routes follow the login standards and the proxy and keep their status codes (`81c1ae71b`)                                                                                                                                  |
| N2        | fixed in `6c309ef16`: agreement annotators and prompt selections 404, register 409, upload settings 422, MIME type 400; the two OIDC routes fall under the `/authentication` exception                                                                           |
| N3        | fixed in `684ec2f76`: every listed input answers 400, 403 or 422                                                                                                                                                                                                 |
| N4        | fixed in `4b56105ef`: `InvalidFilterValueError` for ID values, 400 for a page beyond the Elasticsearch window                                                                                                                                                    |
| N5        | fixed in `ad0fec6e5`: the asserts became two 400 exceptions, checked before anything is stored                                                                                                                                                                   |
| N6        | fixed in `a86f3cd81`: `top_k` and `n` at least 0, `frac` between 0 and 1                                                                                                                                                                                         |
| N7        | fixed in `2259a9cb2`: `CodeParentCycleError` (400) for a parent that is the code or a descendant                                                                                                                                                                 |
| N8        | fixed in `71fa10f29` (COTA `concept_id`, `accept-labels`/`revert-labels`); the whiteboard content is a kept exception (`81c1ae71b`); the bulk tag unlink waits for #987                                                                                          |
| N9 to N18 | fixed in `dc562beaf`: every list of an answer has a complete order                                                                                                                                                                                               |
| N19       | fixed in `8f6613070`: `get_heartbeat`, `create`, `delete_by_id`, `compute_agreements`; the API key list keeps `get_api_keys`, as the rule names no standard for a list outside a project                                                                         |
| Q1        | kept exception: `/heartbeat` starts with a singular noun outside `/info` (`81c1ae71b`)                                                                                                                                                                           |
| Q2        | reading B, fixed in `3e1a170ba`: `GET /authentication/check-content-access`, handler `check_content_access`, nginx config and upgrade guide in the same commit                                                                                                   |
| Q3        | no change (reading A); the case stays in #987                                                                                                                                                                                                                    |
| Q4        | no change (reading A)                                                                                                                                                                                                                                            |
| Q5        | reading A: the 409 row says "or a state does not allow the request" (`81c1ae71b`)                                                                                                                                                                                |
| Q6        | the annotation creates have the bounds of their updates (`603350287`); an empty span range stays the service's 400; the other cases (sentence ids against the document, bulk copies of a deleted source, annotation scaling `top_k`, span group links) no change |
| Q7        | only the last case, fixed in `2cd7c881d`: a job gone from Redis no longer blocks a new perspectives job; the other cases no change (reading A)                                                                                                                   |
| Q8        | no change (reading A)                                                                                                                                                                                                                                            |
| Q9        | no change (reading A)                                                                                                                                                                                                                                            |

This review goes the other way round from `review-4.md`. That review took each rule and looked for routes that break it. This one takes each endpoint and checks it against every rule of `rest-endpoint-rules.md`. Every cell of the tables in section 4 is decided: by a script, or by reading the handler and what it calls.

## 1. The rules (checklist)

One line per rule, in the order of `rest-endpoint-rules.md`. The column names of the tables are the numbers on the left.

| Col | Rule                                                                                                                                                                                                                        | Decided by       |
| --- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------- |
| 1   | **Method**: `GET` reads, `PUT` creates, `PATCH` changes stored state, `DELETE` deletes, `POST` computes and stores nothing, or starts a job.                                                                                | reading          |
| 2.1 | **Start**: a plural kebab-case noun; the thing itself if it carries the module's name, else the module namespace plus the thing.                                                                                            | script + list    |
| 2.2 | **Item**: one thing is `/{<entity>_id}`; a child with exactly one owner is nested one level below it; a thing that refers to several others stays flat and is filtered in the query.                                        | script + reading |
| 2.3 | **End**: nothing for plain create, read, update, delete; a noun for data, plural for several results (a list, a page, a map with one result per key), singular for one thing; a verb for an action.                         | reading          |
| 2.4 | **Bulk**: `/bulk` with the method of the single route and a list body.                                                                                                                                                      | reading          |
| 2.5 | **Links**: a link lives under the thing that groups; the other side reads it with a filter; a link offers only the operations that have a caller.                                                                           | reading          |
| 3.1 | **GET input**: everything in the query (filters, sorting, paging); a filter may be required; no `/by-…` paths.                                                                                                              | script           |
| 3.2 | **Everything else**: one body DTO, no query parameters; a read that needs a body is a `POST`.                                                                                                                               | script           |
| 3.3 | **Acting user**: the logged-in user; `user_id` only as a filter, or in the body where a virtual user may act.                                                                                                               | reading          |
| 3.4 | **Files**: form fields next to the files.                                                                                                                                                                                   | script           |
| 4a  | **Output**: always 200 with a body.                                                                                                                                                                                         | script + reading |
| 4b  | **Errors by cause**: 400 a broken domain rule, 403 not a member or the feature disabled, 404 an id in the path or one the route reads not in this project, 409 a foreign key or unique constraint, 422 a malformed request. | reading          |
| 4c  | **Order**: lists in a defined order.                                                                                                                                                                                        | reading          |
| 5.1 | **Jobs**: a job type is started and read under `/jobs/<job-type>`; an action (a verb on one item or below a namespace) may also start a job.                                                                                | reading          |
| 5.2 | **me**: everything personal below `/users/me`; no route takes another user's id outside a project.                                                                                                                          | reading          |
| 6.1 | **Handler name**: standard names for the main thing of a file; a child keeps its entity; otherwise named like the path.                                                                                                     | reading          |
| 6.2 | **Path parameters**: `{<entity>_id}` in snake_case, the same name in every route.                                                                                                                                           | script           |
| 6.3 | **Tag**: the first path segment in camelCase, set by the router; one router per endpoint file, whose routes share their first segment.                                                                                      | script           |

### Declared exceptions and accepted readings

A cell marked `EXC` names one of these. Nothing else is accepted.

Kept exceptions (section "Kept exceptions" of the rules file):

- `tagrec`: the tag recommendation routes (#976) and their two endpoint files.
- `projects-router`: `project_endpoint.py` has two routers (`PUT /projects` outside every project).
- `root`: `GET /` (hidden from the schema) sits on the router of `info_endpoint.py`, which has no prefix.
- `login`: `POST /authentication/login` keeps the OAuth2 form.
- `session`: `POST /authentication/logout` and `/refresh-access` are session actions next to the login.
- `oidc-callback`: the OIDC callback keeps its path.
- `members-email`: `PUT /members` takes the email of the invited user in its body.

Readings of the "Unclear" list of `review-4.md` that the owner accepted:

- `job-action`: an action that starts a job outside `/jobs` (now written in rule 5.1).
- `export-verb`: the three exports write a temporary file and answer its URL; a computation with a verb end.
- `required-filter`: a required `GET` filter or parameter (now written in rule 3.1).
- `feature-name`: `{feature}` is a name, not an `{<entity>_id}`.

### How the cells were read

These readings decide many cells. They follow the rule text; where the text leaves room, the reading is named here.

- **1**: a route with two effects is judged by its main stored effect (for example `PATCH …/accept-labels` changes rows and answers a computed map). The second effect is in the evidence.
- **2.2**: `n/a` for a route without a thing of its own (a computation below a namespace, a route outside projects without ids).
- **4a**: the case column of rule 4 says "no empty answers". So a body that is not the changed thing meets the rule. These routes are issue #987 and are listed in section 2.3.
- **4b**: a client error that ends in 500 is a `NO`. The raises of the handler, its service and its CRUD were read. For an id list in a body, the instruction's "Body ids" bullet applies: an id that no foreign key holds is read within the project and answers 404.
- **4c**: "defined" means that the code sets the order and leaves no ties to the database (the docs page: "ending with the row's key"), or that the list keeps the order of the request. This covers lists inside answer objects too.
- **5.2**: applies to the routes outside `/projects/{project_id}`. A project route is `n/a`.
- **6.1**: where no standard name fits (`/users/me` has no id), a verb plus the path noun is "named like the path".

### Where the instruction and the docs page say more

The rules file wins. None of these contradicts it. They add detail, and the check used them where they make a rule concrete:

- A nested child of another parent answers 404 (instruction "Item", docs 2.2). Used for 2.2.
- A sub-path of the collection is declared before `/{<entity>_id}` (instruction "End", docs 2.3). Checked by script: no literal route is declared after a `/{…}` route that would match it.
- A bulk route answers in the order of its request; an action on many is `/bulk/<others>/<verb>` (instruction "Bulk", docs 2.4). Used for 2.4.
- A link offers only operations "from these eight" (instruction "Link operations"). Used for 2.5.
- The body DTO lives in the module's `*_dto.py`; a bare list is allowed only on a bulk route (instruction "Everything else", docs 3.2). The bare list is checked by script; the DTO location is not (it is `lint/check_endpoints.py`).
- `POST /jobs/import` is a second file example (docs 3.4).
- An id of another project answers 404 in the path, 409 as a reference in a write body, and matches nothing as a filter; endpoint code raises domain exceptions, never `ValueError`, `Exception` or `assert`; a list ends with the row's key (instruction "Project Routes", "Output", docs 4). Used for 4b and 4c.
- The standard names also include `create_bulk`, `delete_bulk` and `count`; the abbreviation `sdoc_metadata`; the tags `mcp` (second tag) and `projects` (instruction "Names in the Code", docs 6). Used for 6.1 to 6.3.
- `/heartbeat` is listed among the starts outside projects, and `heartbeat_endpoint.py` is the instruction's example of a route outside projects. The rules file does not name it. See [Q1](#q1).
- "Return the mutated object" (instruction, "Mutation & Sync") is no REST rule. It is the subject of #987 and was not used for 4a.

## 2. Result

### 2.1 Counts

261 endpoints in `frontend/src/openapi.json`, 18 rules each: 4,698 cells, none left out.

| Rule | ok   | n/a  | EXC | NO  | ?   |
| ---- | ---- | ---- | --- | --- | --- |
| 1    | 249  | 0    | 12  | 0   | 0   |
| 2.1  | 260  | 0    | 0   | 0   | 1   |
| 2.2  | 188  | 70   | 3   | 0   | 0   |
| 2.3  | 253  | 0    | 7   | 0   | 1   |
| 2.4  | 20   | 241  | 0   | 0   | 0   |
| 2.5  | 15   | 245  | 0   | 0   | 1   |
| 3.1  | 76   | 170  | 15  | 0   | 0   |
| 3.2  | 166  | 93   | 2   | 0   | 0   |
| 3.3  | 252  | 8    | 1   | 0   | 0   |
| 3.4  | 2    | 259  | 0   | 0   | 0   |
| 4a   | 256  | 0    | 0   | 4   | 1   |
| 4b   | 196  | 0    | 0   | 45  | 20  |
| 4c   | 132  | 61   | 1   | 67  | 0   |
| 5.1  | 36   | 217  | 6   | 0   | 2   |
| 5.2  | 20   | 241  | 0   | 0   | 0   |
| 6.1  | 253  | 0    | 2   | 4   | 2   |
| 6.2  | 239  | 19   | 3   | 0   | 0   |
| 6.3  | 254  | 0    | 7   | 0   | 0   |
| all  | 2867 | 1624 | 59  | 120 | 28  |

Endpoints with at least one `NO`: 106. Endpoints with at least one `?`: 26.

### 2.2 Verdict

**No.** Not all endpoints follow the rules within the declared exceptions. The structure of the API does: every endpoint follows rules 1 to 3, 5, 6.2 and 6.3 (method, path, input, jobs, me, path parameters, tags), within the declared exceptions, with four open questions ([Q1](#q1), [Q2](#q2), [Q3](#q3), [Q8](#q8)). The deviations are in the output and in four names. Rule 4 has 116 `NO` cells: 4 routes answer without a body ([N1](#n1)), 45 cells are errors that answer the wrong status or end in 500 ([N2](#n2) to [N8](#n8)), and 67 cells are lists without a defined order ([N9](#n9) to [N18](#n18)). Most of the order cells have one cause: `memo_ids` comes from a relationship without `order_by` (48 endpoints, [N9](#n9)). Rule 6.1 has 4 `NO` cells ([N19](#n19)). 28 cells are open (`?`, [Q1](#q1) to [Q9](#q9)). The biggest is [Q5](#q5): the owner accepted 409 for a state conflict in `findings.md` 11.8 and 12.7, but the final rules file keeps 409 for foreign keys and unique constraints only.

### 2.3 All `NO` and `?` entries

| Entry       | Rule     | Endpoints                                                                                                                                      | What                                                    |
| ----------- | -------- | ---------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------- |
| [N1](#n1)   | 4a       | `GET /authentication/content`, `GET /authentication/oidc/login`, `POST /authentication/logout`, `POST /authentication/sync-session`            | routes answer without a body (null or a redirect)       |
| [N2](#n2)   | 4b       | 9 endpoints                                                                                                                                    | errors answer the wrong status                          |
| [N3](#n3)   | 4b       | 11 endpoints                                                                                                                                   | a client error ends in 500                              |
| [N4](#n4)   | 4b       | 15 endpoints                                                                                                                                   | filter values of the search system end in 500           |
| [N5](#n5)   | 4b       | `PATCH ~/timeline-analyses/{timeline_analysis_id}`                                                                                             | the timeline analysis update reaches `assert`s          |
| [N6](#n6)   | 4b       | `POST ~/document-samples`, `POST ~/statistics/codes`, `POST ~/statistics/tags`                                                                 | unbounded numbers end in 500                            |
| [N7](#n7)   | 4b       | `PATCH ~/codes/{code_id}`, `PATCH ~/codes/bulk`                                                                                                | a code can become its own ancestor                      |
| [N8](#n8)   | 4b       | 7 endpoints                                                                                                                                    | body ids are not read within the project                |
| [N9](#n9)   | 4c       | 48 endpoints                                                                                                                                   | `memo_ids` has no defined order                         |
| [N10](#n10) | 4c       | 5 endpoints                                                                                                                                    | classifier lists from unordered relationships           |
| [N11](#n11) | 4c       | 5 endpoints                                                                                                                                    | document tags and metadata from unordered relationships |
| [N12](#n12) | 4c       | `GET ~/whiteboards/{whiteboard_id}/data`                                                                                                       | whiteboard data: the project's codes and tags unordered |
| [N13](#n13) | 4c       | 7 endpoints                                                                                                                                    | generated job lists sort by creation time only          |
| [N14](#n14) | 4c       | `GET ~/jobs/duplicate-finder/{job_id}`                                                                                                         | duplicate finder clusters from sets                     |
| [N15](#n15) | 4c       | `POST ~/document-samples`                                                                                                                      | document samples follow the order of a set              |
| [N16](#n16) | 4c       | `GET /info/llms`                                                                                                                               | the LLM list keeps the provider's order                 |
| [N17](#n17) | 4c       | `POST ~/prompts/examples`                                                                                                                      | prompt example spans can tie                            |
| [N18](#n18) | 4c       | `POST ~/search-annotate/candidates`, `POST ~/search/source-documents`, `POST ~/similarity-search/sentences`, `POST ~/similarity-search/images` | relevance orders without a tie-break                    |
| [N19](#n19) | 6.1      | `POST ~/agreements`, `PUT /users/me/api-keys`, `DELETE /users/me/api-keys/{api_key_id}`, `GET /heartbeat`                                      | four handler names                                      |
| [Q1](#q1)   | 2.1      | `GET /heartbeat`                                                                                                                               | `/heartbeat` as a start                                 |
| [Q2](#q2)   | 2.3, 6.1 | `GET /authentication/content`                                                                                                                  | `GET /authentication/content`: end and name             |
| [Q3](#q3)   | 2.5      | `DELETE ~/span-groups/{span_group_id}/span-annotations/{span_annotation_id}`                                                                   | removing a span group link that does not exist          |
| [Q4](#q4)   | 4a       | `GET ~/perspectives/aspects/{aspect_id}/map-thumbnail-url`                                                                                     | `map-thumbnail-url` answers `null`                      |
| [Q5](#q5)   | 4b       | 11 endpoints                                                                                                                                   | 409 for a state conflict                                |
| [Q6](#q6)   | 4b       | 7 endpoints                                                                                                                                    | input stored without a check                            |
| [Q7](#q7)   | 4b       | 6 endpoints                                                                                                                                    | status codes the rule does not name directly            |
| [Q8](#q8)   | 5.1      | `PUT ~/experiments/{experiment_id}/runs`, `PUT ~/perspectives/aspects`                                                                         | a create that starts a job                              |
| [Q9](#q9)   | 6.1      | `PUT ~/annotation-scaling/suggestions/confirm`                                                                                                 | `confirm_suggestions`                                   |

Answers that are not the changed thing (issue #987, `ok` for 4a by the rule text): `PUT /members` and `DELETE /members/{user_id}` answer all links; `PUT /experiments/{experiment_id}/runs`, `DELETE …/runs/{run_id}` and `PATCH …/runs/{run_id}/refresh-scores` answer the experiment; `PUT /prompts/{prompt_id}/versions` answers the prompt; `PATCH /features/{feature}/enable` and `/disable` answer the list of enabled features but emit the project; `PATCH …/accept-labels` and `…/revert-labels` answer the visualization; the eight generated abort and retry routes answer a `bool` (`false` with 200 when nothing happened).

## 3. The list of endpoints

The list was built by script from `frontend/src/openapi.json` (appendix A): method, path, handler (operation id), tags, query parameters, body, answer, and the file and line of the handler.

Is the file current? It was compared with the backend source, without regenerating it:

- `openapi.json` has 261 operations on 187 paths.
- The source has 232 route decorators in 47 `*_endpoint.py` files. Of these, 231 are in the schema. The one that is not is `GET /`, which is hidden on purpose (`include_in_schema=False`, kept exception `root`).
- The other 30 operations are the generated job routes of `systems/job_system/job_endpoint.py`: 4 job types with all routes (classifier, crawler, llm-assistant, tag-recommendation; 5 each), 2 with start and read (export, duplicate-finder; 2 each), 3 with list and read (import, perspectives, cota-refinement; 2 each). That matches the `generate_endpoints` of the nine `@register_job` calls.
- `231 + 30 = 261`, and every path of the schema has its route in the source. The websocket route `/ws` is no HTTP operation and is in no schema.

So the count and the paths of `openapi.json` are current. The DTO schemas were not compared with the pydantic models.

## 4. The check

One table per first path segment, in alphabetical order (42 groups; `projects` holds the project itself and `PUT /projects`, `users` holds `/users/me`). `~` stands for `/projects/{project_id}`.

Cell values: `ok`; `n/a` (the rule does not apply); `EXC <name>` (a declared exception or accepted reading, section 1); `NO` (a deviation, linked to its entry in section 5); `?` (open, linked to its entry in section 6).

Columns 2.1, 3.1, 3.2, 3.4, 6.2 and 6.3 were decided by script (appendix A), with the list of the 42 starts read once for 2.1. Columns 1, 2.2 to 2.5, 3.3, 4a to 4c, 5.1, 5.2 and 6.1 were decided by reading the handler and what it calls, for every endpoint (section 7).

### `agreements`

| #   | Endpoint                          | 1               | 2.1 | 2.2 | 2.3             | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b           | 4c  | 5.1 | 5.2 | 6.1            | 6.2 | 6.3 |
| --- | --------------------------------- | --------------- | --- | --- | --------------- | --- | --- | --- | --- | --- | --- | --- | ------------ | --- | --- | --- | -------------- | --- | --- |
| 1   | `POST ~/agreements`               | ok              | ok  | n/a | ok              | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N2](#n2) | ok  | n/a | n/a | NO [N19](#n19) | ok  | ok  |
| 2   | `POST ~/agreements/export`        | EXC export-verb | ok  | n/a | EXC export-verb | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N2](#n2) | n/a | n/a | n/a | ok             | ok  | ok  |
| 3   | `POST ~/agreements/segment-texts` | ok              | ok  | n/a | ok              | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok  | n/a | n/a | ok             | ok  | ok  |

### `annotation-scaling`

| #   | Endpoint                                       | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b          | 4c  | 5.1 | 5.2 | 6.1         | 6.2 | 6.3 |
| --- | ---------------------------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ----------- | --- | --- | --- | ----------- | --- | --- |
| 1   | `POST ~/annotation-scaling/suggestions`        | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ? [Q6](#q6) | ok  | n/a | n/a | ok          | ok  | ok  |
| 2   | `PUT ~/annotation-scaling/suggestions/confirm` | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok          | ok  | n/a | n/a | ? [Q9](#q9) | ok  | ok  |

### `authentication`

| #   | Endpoint                              | 1                 | 2.1 | 2.2 | 2.3               | 2.4 | 2.5 | 3.1                 | 3.2       | 3.3 | 3.4 | 4a           | 4b           | 4c  | 5.1 | 5.2 | 6.1         | 6.2 | 6.3 |
| --- | ------------------------------------- | ----------------- | --- | --- | ----------------- | --- | --- | ------------------- | --------- | --- | --- | ------------ | ------------ | --- | --- | --- | ----------- | --- | --- |
| 1   | `GET /authentication/content`         | ok                | ok  | n/a | ? [Q2](#q2)       | n/a | n/a | ok                  | n/a       | ok  | n/a | NO [N1](#n1) | ok           | n/a | n/a | ok  | ? [Q2](#q2) | n/a | ok  |
| 2   | `POST /authentication/login`          | EXC login         | ok  | n/a | EXC login         | n/a | n/a | n/a                 | EXC login | n/a | n/a | ok           | ok           | n/a | n/a | ok  | ok          | n/a | ok  |
| 3   | `POST /authentication/logout`         | EXC session       | ok  | n/a | EXC session       | n/a | n/a | n/a                 | ok        | n/a | n/a | NO [N1](#n1) | ok           | n/a | n/a | ok  | ok          | n/a | ok  |
| 4   | `GET /authentication/oidc/callback`   | EXC oidc-callback | ok  | n/a | EXC oidc-callback | n/a | n/a | EXC required-filter | n/a       | n/a | n/a | ok           | NO [N2](#n2) | n/a | n/a | ok  | ok          | n/a | ok  |
| 5   | `GET /authentication/oidc/login`      | ok                | ok  | n/a | ok                | n/a | n/a | EXC required-filter | n/a       | n/a | n/a | NO [N1](#n1) | NO [N2](#n2) | n/a | n/a | ok  | ok          | n/a | ok  |
| 6   | `POST /authentication/refresh-access` | EXC session       | ok  | n/a | EXC session       | n/a | n/a | n/a                 | ok        | n/a | n/a | ok           | ok           | n/a | n/a | ok  | ok          | n/a | ok  |
| 7   | `PUT /authentication/register`        | ok                | ok  | n/a | ok                | n/a | n/a | n/a                 | ok        | n/a | n/a | ok           | NO [N2](#n2) | n/a | n/a | ok  | ok          | n/a | ok  |
| 8   | `POST /authentication/sync-session`   | ok                | ok  | n/a | ok                | n/a | n/a | n/a                 | ok        | ok  | n/a | NO [N1](#n1) | NO [N3](#n3) | n/a | n/a | ok  | ok          | n/a | ok  |

### `bbox-annotations`

| #   | Endpoint                                         | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1                 | 3.2 | 3.3 | 3.4 | 4a  | 4b          | 4c           | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------------------------------------ | --- | --- | --- | --- | --- | --- | ------------------- | --- | --- | --- | --- | ----------- | ------------ | --- | --- | --- | --- | --- |
| 1   | `GET ~/bbox-annotations`                         | ok  | ok  | ok  | ok  | n/a | n/a | EXC required-filter | n/a | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/bbox-annotations`                         | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ? [Q6](#q6) | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 3   | `DELETE ~/bbox-annotations/bulk`                 | ok  | ok  | ok  | ok  | ok  | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 4   | `PATCH ~/bbox-annotations/bulk`                  | ok  | ok  | ok  | ok  | ok  | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 5   | `DELETE ~/bbox-annotations/{bbox_annotation_id}` | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 6   | `GET ~/bbox-annotations/{bbox_annotation_id}`    | ok  | ok  | ok  | ok  | n/a | n/a | ok                  | n/a | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 7   | `PATCH ~/bbox-annotations/{bbox_annotation_id}`  | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |

### `classifiers`

| #   | Endpoint                                | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b           | 4c             | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | --------------------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ------------ | -------------- | --- | --- | --- | --- | --- |
| 1   | `GET ~/classifiers`                     | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | NO [N10](#n10) | n/a | n/a | ok  | ok  | ok  |
| 2   | `POST ~/classifiers/dataset-statistics` | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N3](#n3) | ok             | n/a | n/a | ok  | ok  | ok  |
| 3   | `GET ~/classifiers/info`                | ok  | ok  | n/a | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok             | n/a | n/a | ok  | ok  | ok  |
| 4   | `DELETE ~/classifiers/{classifier_id}`  | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | NO [N10](#n10) | n/a | n/a | ok  | ok  | ok  |
| 5   | `PATCH ~/classifiers/{classifier_id}`   | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | NO [N10](#n10) | n/a | n/a | ok  | ok  | ok  |

### `code-frequencies`

| #   | Endpoint                              | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b  | 4c           | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ------------ | --- | --- | --- | --- | --- |
| 1   | `POST ~/code-frequencies`             | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | ok           | n/a | n/a | ok  | ok  | ok  |
| 2   | `POST ~/code-frequencies/occurrences` | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |

### `codes`

| #   | Endpoint                   | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b           | 4c           | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | -------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ------------ | ------------ | --- | --- | --- | --- | --- |
| 1   | `GET ~/codes`              | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/codes`              | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok           | n/a | n/a | ok  | ok  | ok  |
| 3   | `PATCH ~/codes/bulk`       | ok  | ok  | ok  | ok  | ok  | n/a | n/a | ok  | ok  | n/a | ok  | NO [N7](#n7) | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 4   | `DELETE ~/codes/{code_id}` | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 5   | `GET ~/codes/{code_id}`    | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 6   | `PATCH ~/codes/{code_id}`  | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N7](#n7) | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |

### `concept-over-time-analyses`

| #   | Endpoint                                                          | 1              | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b           | 4c  | 5.1            | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ----------------------------------------------------------------- | -------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ------------ | --- | -------------- | --- | --- | --- | --- |
| 1   | `GET ~/concept-over-time-analyses`                                | ok             | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok  | n/a            | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/concept-over-time-analyses`                                | ok             | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok  | n/a            | n/a | ok  | ok  | ok  |
| 3   | `DELETE ~/concept-over-time-analyses/{cota_id}`                   | ok             | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok  | n/a            | n/a | ok  | ok  | ok  |
| 4   | `GET ~/concept-over-time-analyses/{cota_id}`                      | ok             | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok  | n/a            | n/a | ok  | ok  | ok  |
| 5   | `PATCH ~/concept-over-time-analyses/{cota_id}`                    | ok             | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok  | n/a            | n/a | ok  | ok  | ok  |
| 6   | `PATCH ~/concept-over-time-analyses/{cota_id}/annotate-sentences` | ok             | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N8](#n8) | ok  | n/a            | n/a | ok  | ok  | ok  |
| 7   | `PUT ~/concept-over-time-analyses/{cota_id}/duplicate`            | ok             | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok  | n/a            | n/a | ok  | ok  | ok  |
| 8   | `POST ~/concept-over-time-analyses/{cota_id}/refine`              | EXC job-action | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok  | EXC job-action | n/a | ok  | ok  | ok  |
| 9   | `PATCH ~/concept-over-time-analyses/{cota_id}/remove-sentences`   | ok             | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok  | n/a            | n/a | ok  | ok  | ok  |
| 10  | `PATCH ~/concept-over-time-analyses/{cota_id}/reset`              | ok             | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok  | n/a            | n/a | ok  | ok  | ok  |

### `doc-processing`

| #   | Endpoint                          | 1              | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1                 | 3.2 | 3.3 | 3.4 | 4a  | 4b           | 4c  | 5.1            | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | --------------------------------- | -------------- | --- | --- | --- | --- | --- | ------------------- | --- | --- | --- | --- | ------------ | --- | -------------- | --- | --- | --- | --- |
| 1   | `GET ~/doc-processing/columns`    | ok             | ok  | n/a | ok  | n/a | n/a | EXC required-filter | n/a | ok  | n/a | ok  | ok           | ok  | n/a            | n/a | ok  | ok  | ok  |
| 2   | `POST ~/doc-processing/recompute` | EXC job-action | ok  | n/a | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | NO [N3](#n3) | n/a | EXC job-action | n/a | ok  | ok  | ok  |
| 3   | `POST ~/doc-processing/retry`     | EXC job-action | ok  | n/a | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok           | n/a | EXC job-action | n/a | ok  | ok  | ok  |
| 4   | `GET ~/doc-processing/statuses`   | ok             | ok  | n/a | ok  | n/a | n/a | EXC required-filter | n/a | ok  | n/a | ok  | ok           | ok  | n/a            | n/a | ok  | ok  | ok  |
| 5   | `POST ~/doc-processing/statuses`  | ok             | ok  | n/a | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok           | ok  | ok             | n/a | ok  | ok  | ok  |
| 6   | `POST ~/doc-processing/upload`    | EXC job-action | ok  | n/a | ok  | n/a | n/a | n/a                 | n/a | ok  | ok  | ok  | NO [N2](#n2) | n/a | EXC job-action | n/a | ok  | ok  | ok  |

### `document-samples`

| #   | Endpoint                  | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b           | 4c             | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ------------ | -------------- | --- | --- | --- | --- | --- |
| 1   | `POST ~/document-samples` | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N6](#n6) | NO [N15](#n15) | n/a | n/a | ok  | ok  | ok  |

### `experiments`

| #   | Endpoint                                                           | 1               | 2.1 | 2.2 | 2.3             | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b          | 4c  | 5.1         | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------------------------------------------------------ | --------------- | --- | --- | --------------- | --- | --- | --- | --- | --- | --- | --- | ----------- | --- | ----------- | --- | --- | --- | --- |
| 1   | `GET ~/experiments`                                                | ok              | ok  | ok  | ok              | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok          | ok  | n/a         | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/experiments`                                                | ok              | ok  | ok  | ok              | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok          | ok  | n/a         | n/a | ok  | ok  | ok  |
| 3   | `DELETE ~/experiments/{experiment_id}`                             | ok              | ok  | ok  | ok              | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok          | ok  | ok          | n/a | ok  | ok  | ok  |
| 4   | `GET ~/experiments/{experiment_id}`                                | ok              | ok  | ok  | ok              | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok          | ok  | n/a         | n/a | ok  | ok  | ok  |
| 5   | `PATCH ~/experiments/{experiment_id}`                              | ok              | ok  | ok  | ok              | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok          | ok  | n/a         | n/a | ok  | ok  | ok  |
| 6   | `PATCH ~/experiments/{experiment_id}/refresh-scores`               | ok              | ok  | ok  | ok              | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ? [Q5](#q5) | ok  | n/a         | n/a | ok  | ok  | ok  |
| 7   | `PUT ~/experiments/{experiment_id}/runs`                           | ok              | ok  | ok  | ok              | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ? [Q5](#q5) | ok  | ? [Q8](#q8) | n/a | ok  | ok  | ok  |
| 8   | `DELETE ~/experiments/{experiment_id}/runs/{run_id}`               | ok              | ok  | ok  | ok              | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok          | ok  | ok          | n/a | ok  | ok  | ok  |
| 9   | `POST ~/experiments/{experiment_id}/runs/{run_id}/export-log`      | EXC export-verb | ok  | ok  | EXC export-verb | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok          | n/a | n/a         | n/a | ok  | ok  | ok  |
| 10  | `PATCH ~/experiments/{experiment_id}/runs/{run_id}/refresh-scores` | ok              | ok  | ok  | ok              | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ? [Q5](#q5) | ok  | n/a         | n/a | ok  | ok  | ok  |

### `features`

| #   | Endpoint                             | 1              | 2.1 | 2.2              | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b          | 4c  | 5.1            | 5.2 | 6.1 | 6.2              | 6.3 |
| --- | ------------------------------------ | -------------- | --- | ---------------- | --- | --- | --- | --- | --- | --- | --- | --- | ----------- | --- | -------------- | --- | --- | ---------------- | --- |
| 1   | `GET ~/features`                     | ok             | ok  | ok               | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok          | ok  | n/a            | n/a | ok  | ok               | ok  |
| 2   | `POST ~/features/{feature}/complete` | EXC job-action | ok  | EXC feature-name | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ? [Q5](#q5) | ok  | EXC job-action | n/a | ok  | EXC feature-name | ok  |
| 3   | `PATCH ~/features/{feature}/disable` | ok             | ok  | EXC feature-name | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ? [Q5](#q5) | ok  | n/a            | n/a | ok  | EXC feature-name | ok  |
| 4   | `PATCH ~/features/{feature}/enable`  | ok             | ok  | EXC feature-name | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ? [Q5](#q5) | ok  | EXC job-action | n/a | ok  | EXC feature-name | ok  |

### `folders`

| #   | Endpoint                                     | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b  | 4c  | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | -------------------------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1   | `GET ~/folders`                              | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/folders`                              | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | n/a | n/a | n/a | ok  | ok  | ok  |
| 3   | `PATCH ~/folders/bulk`                       | ok  | ok  | ok  | ok  | ok  | n/a | n/a | ok  | ok  | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | ok  |
| 4   | `DELETE ~/folders/{folder_id}`               | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | n/a | n/a | n/a | ok  | ok  | ok  |
| 5   | `GET ~/folders/{folder_id}`                  | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok  | n/a | n/a | n/a | ok  | ok  | ok  |
| 6   | `PATCH ~/folders/{folder_id}`                | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | n/a | n/a | n/a | ok  | ok  | ok  |
| 7   | `GET ~/folders/{folder_id}/source-documents` | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | ok  |

### `heartbeat`

| #   | Endpoint         | 1   | 2.1         | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b  | 4c  | 5.1 | 5.2 | 6.1            | 6.2 | 6.3 |
| --- | ---------------- | --- | ----------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | -------------- | --- | --- |
| 1   | `GET /heartbeat` | ok  | ? [Q1](#q1) | n/a | ok  | n/a | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | n/a | ok  | NO [N19](#n19) | n/a | ok  |

### `info`

| #   | Endpoint             | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b  | 4c             | 5.1 | 5.2 | 6.1 | 6.2 | 6.3      |
| --- | -------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | -------------- | --- | --- | --- | --- | -------- |
| 1   | `GET /info`          | ok  | ok  | n/a | ok  | n/a | n/a | ok  | n/a | n/a | n/a | ok  | ok  | ok             | n/a | ok  | ok  | n/a | EXC root |
| 2   | `GET /info/features` | ok  | ok  | n/a | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok  | ok             | n/a | ok  | ok  | n/a | EXC root |
| 3   | `GET /info/llms`     | ok  | ok  | n/a | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok  | NO [N16](#n16) | n/a | ok  | ok  | n/a | EXC root |

### `jobs`

| #   | Endpoint                                                 | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b           | 4c                          | 5.1 | 5.2 | 6.1        | 6.2 | 6.3 |
| --- | -------------------------------------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ------------ | --------------------------- | --- | --- | ---------- | --- | --- |
| 1   | `GET ~/jobs/classifier`                                  | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | NO [N10](#n10), [N13](#n13) | ok  | n/a | ok         | ok  | ok  |
| 2   | `POST ~/jobs/classifier`                                 | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok                          | ok  | n/a | ok         | ok  | ok  |
| 3   | `GET ~/jobs/classifier/{job_id}`                         | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | NO [N10](#n10)              | ok  | n/a | ok         | ok  | ok  |
| 4   | `POST ~/jobs/classifier/{job_id}/abort`                  | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | n/a                         | ok  | n/a | ok         | ok  | ok  |
| 5   | `POST ~/jobs/classifier/{job_id}/retry`                  | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | n/a                         | ok  | n/a | ok         | ok  | ok  |
| 6   | `GET ~/jobs/cota-refinement`                             | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | NO [N13](#n13)              | ok  | n/a | ok         | ok  | ok  |
| 7   | `GET ~/jobs/cota-refinement/{job_id}`                    | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok                          | ok  | n/a | ok         | ok  | ok  |
| 8   | `GET ~/jobs/crawler`                                     | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | NO [N13](#n13)              | ok  | n/a | ok         | ok  | ok  |
| 9   | `POST ~/jobs/crawler`                                    | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok                          | ok  | n/a | ok         | ok  | ok  |
| 10  | `GET ~/jobs/crawler/{job_id}`                            | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok                          | ok  | n/a | ok         | ok  | ok  |
| 11  | `POST ~/jobs/crawler/{job_id}/abort`                     | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | n/a                         | ok  | n/a | ok         | ok  | ok  |
| 12  | `POST ~/jobs/crawler/{job_id}/retry`                     | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | n/a                         | ok  | n/a | ok         | ok  | ok  |
| 13  | `POST ~/jobs/duplicate-finder`                           | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok                          | ok  | n/a | ok         | ok  | ok  |
| 14  | `GET ~/jobs/duplicate-finder/{job_id}`                   | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | NO [N14](#n14)              | ok  | n/a | ok         | ok  | ok  |
| 15  | `POST ~/jobs/export`                                     | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok                          | ok  | n/a | ok         | ok  | ok  |
| 16  | `GET ~/jobs/export/{job_id}`                             | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok                          | ok  | n/a | ok         | ok  | ok  |
| 17  | `GET ~/jobs/import`                                      | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | NO [N13](#n13)              | ok  | n/a | ok         | ok  | ok  |
| 18  | `POST ~/jobs/import`                                     | ok  | ok  | ok  | ok  | n/a | n/a | n/a | n/a | ok  | ok  | ok  | NO [N3](#n3) | ok                          | ok  | n/a | ok         | ok  | ok  |
| 19  | `GET ~/jobs/import/{job_id}`                             | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok                          | ok  | n/a | ok         | ok  | ok  |
| 20  | `GET ~/jobs/llm-assistant`                               | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | NO [N11](#n11), [N13](#n13) | ok  | n/a | ok         | ok  | ok  |
| 21  | `POST ~/jobs/llm-assistant`                              | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok                          | ok  | n/a | ok         | ok  | ok  |
| 22  | `GET ~/jobs/llm-assistant/{job_id}`                      | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | NO [N11](#n11)              | ok  | n/a | ok         | ok  | ok  |
| 23  | `POST ~/jobs/llm-assistant/{job_id}/abort`               | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | n/a                         | ok  | n/a | ok         | ok  | ok  |
| 24  | `POST ~/jobs/llm-assistant/{job_id}/retry`               | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | n/a                         | ok  | n/a | ok         | ok  | ok  |
| 25  | `GET ~/jobs/perspectives`                                | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | NO [N13](#n13)              | ok  | n/a | ok         | ok  | ok  |
| 26  | `POST ~/jobs/perspectives`                               | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ? [Q7](#q7)  | ok                          | ok  | n/a | ok         | ok  | ok  |
| 27  | `GET ~/jobs/perspectives/{job_id}`                       | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok                          | ok  | n/a | ok         | ok  | ok  |
| 28  | `GET ~/jobs/tag-recommendation`                          | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | NO [N13](#n13)              | ok  | n/a | ok         | ok  | ok  |
| 29  | `POST ~/jobs/tag-recommendation`                         | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok                          | ok  | n/a | ok         | ok  | ok  |
| 30  | `GET ~/jobs/tag-recommendation/{job_id}`                 | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok                          | ok  | n/a | ok         | ok  | ok  |
| 31  | `POST ~/jobs/tag-recommendation/{job_id}/abort`          | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | n/a                         | ok  | n/a | ok         | ok  | ok  |
| 32  | `GET ~/jobs/tag-recommendation/{job_id}/recommendations` | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | EXC tagrec                  | ok  | n/a | EXC tagrec | ok  | ok  |
| 33  | `POST ~/jobs/tag-recommendation/{job_id}/retry`          | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | n/a                         | ok  | n/a | ok         | ok  | ok  |

### `keyword-statistics`

| #   | Endpoint                    | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b  | 4c  | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | --------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1   | `POST ~/keyword-statistics` | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | ok  |

### `llm-assistant`

| #   | Endpoint                                          | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b  | 4c  | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------------------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1   | `POST ~/llm-assistant/existing-annotation-counts` | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | ok  |

### `members`

| #   | Endpoint                     | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3               | 3.4 | 4a  | 4b  | 4c  | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ---------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | ----------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1   | `GET ~/members`              | ok  | ok  | ok  | ok  | n/a | ok  | ok  | n/a | ok                | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/members`              | ok  | ok  | ok  | ok  | n/a | ok  | n/a | ok  | EXC members-email | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | ok  |
| 3   | `DELETE ~/members/{user_id}` | ok  | ok  | ok  | ok  | n/a | ok  | n/a | ok  | ok                | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | ok  |

### `memos`

| #   | Endpoint                              | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b           | 4c  | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ------------ | --- | --- | --- | --- | --- | --- |
| 1   | `GET ~/memos`                         | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ? [Q7](#q7)  | ok  | n/a | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/memos`                         | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | n/a | n/a | n/a | ok  | ok  | ok  |
| 3   | `DELETE ~/memos/bulk`                 | ok  | ok  | ok  | ok  | ok  | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok  | n/a | n/a | ok  | ok  | ok  |
| 4   | `PATCH ~/memos/bulk`                  | ok  | ok  | ok  | ok  | ok  | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok  | n/a | n/a | ok  | ok  | ok  |
| 5   | `POST ~/memos/suggestion`             | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N3](#n3) | n/a | n/a | n/a | ok  | ok  | ok  |
| 6   | `DELETE ~/memos/{memo_id}`            | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | n/a | n/a | n/a | ok  | ok  | ok  |
| 7   | `GET ~/memos/{memo_id}`               | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | n/a | n/a | n/a | ok  | ok  | ok  |
| 8   | `PATCH ~/memos/{memo_id}`             | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | n/a | n/a | n/a | ok  | ok  | ok  |
| 9   | `PATCH ~/memos/{memo_id}/mark-recent` | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | n/a | n/a | n/a | ok  | ok  | ok  |

### `perspectives`

| #   | Endpoint                                                            | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1                 | 3.2 | 3.3 | 3.4 | 4a          | 4b                                 | 4c  | 5.1         | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------------------------------------------------------- | --- | --- | --- | --- | --- | --- | ------------------- | --- | --- | --- | ----------- | ---------------------------------- | --- | ----------- | --- | --- | --- | --- |
| 1   | `GET ~/perspectives/aspects`                                        | ok  | ok  | ok  | ok  | n/a | n/a | ok                  | n/a | ok  | n/a | ok          | ok                                 | ok  | n/a         | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/perspectives/aspects`                                        | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok          | ok                                 | n/a | ? [Q8](#q8) | n/a | ok  | ok  | ok  |
| 3   | `DELETE ~/perspectives/aspects/{aspect_id}`                         | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok          | ok                                 | n/a | n/a         | n/a | ok  | ok  | ok  |
| 4   | `GET ~/perspectives/aspects/{aspect_id}`                            | ok  | ok  | ok  | ok  | n/a | n/a | ok                  | n/a | ok  | n/a | ok          | ok                                 | n/a | n/a         | n/a | ok  | ok  | ok  |
| 5   | `PATCH ~/perspectives/aspects/{aspect_id}`                          | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok          | ok                                 | n/a | n/a         | n/a | ok  | ok  | ok  |
| 6   | `PATCH ~/perspectives/aspects/{aspect_id}/accept-labels`            | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok          | NO [N4](#n4), [N8](#n8), [Q5](#q5) | ok  | n/a         | n/a | ok  | ok  | ok  |
| 7   | `GET ~/perspectives/aspects/{aspect_id}/cluster-similarities`       | ok  | ok  | ok  | ok  | n/a | n/a | ok                  | n/a | ok  | n/a | ok          | ok                                 | ok  | n/a         | n/a | ok  | ok  | ok  |
| 8   | `GET ~/perspectives/aspects/{aspect_id}/clusters`                   | ok  | ok  | ok  | ok  | n/a | ok  | EXC required-filter | n/a | ok  | n/a | ok          | ok                                 | ok  | n/a         | n/a | ok  | ok  | ok  |
| 9   | `PATCH ~/perspectives/aspects/{aspect_id}/clusters/{cluster_id}`    | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok          | NO [N3](#n3)                       | ok  | n/a         | n/a | ok  | ok  | ok  |
| 10  | `GET ~/perspectives/aspects/{aspect_id}/map-thumbnail-url`          | ok  | ok  | ok  | ok  | n/a | n/a | ok                  | n/a | ok  | n/a | ? [Q4](#q4) | ok                                 | n/a | n/a         | n/a | ok  | ok  | ok  |
| 11  | `PATCH ~/perspectives/aspects/{aspect_id}/revert-labels`            | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok          | NO [N4](#n4), [N8](#n8), [Q5](#q5) | ok  | n/a         | n/a | ok  | ok  | ok  |
| 12  | `GET ~/perspectives/aspects/{aspect_id}/source-documents/{sdoc_id}` | ok  | ok  | ok  | ok  | n/a | ok  | ok                  | n/a | ok  | n/a | ok          | ok                                 | n/a | n/a         | n/a | ok  | ok  | ok  |
| 13  | `POST ~/perspectives/aspects/{aspect_id}/visualization`             | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok          | NO [N4](#n4), [Q5](#q5)            | ok  | n/a         | n/a | ok  | ok  | ok  |

### `project-metadata`

| #   | Endpoint                                          | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b  | 4c  | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------------------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1   | `GET ~/project-metadata`                          | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/project-metadata`                          | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | n/a | n/a | n/a | ok  | ok  | ok  |
| 3   | `PATCH ~/project-metadata/bulk`                   | ok  | ok  | ok  | ok  | ok  | n/a | n/a | ok  | ok  | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | ok  |
| 4   | `DELETE ~/project-metadata/{project_metadata_id}` | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | n/a | n/a | n/a | ok  | ok  | ok  |
| 5   | `GET ~/project-metadata/{project_metadata_id}`    | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok  | n/a | n/a | n/a | ok  | ok  | ok  |
| 6   | `PATCH ~/project-metadata/{project_metadata_id}`  | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | n/a | n/a | n/a | ok  | ok  | ok  |

### `projects`

| #   | Endpoint        | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b  | 4c  | 5.1 | 5.2 | 6.1 | 6.2 | 6.3                 |
| --- | --------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ------------------- |
| 1   | `PUT /projects` | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | ok  | n/a | ok  | ok  | n/a | EXC projects-router |
| 2   | `DELETE ~`      | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | EXC projects-router |
| 3   | `GET ~`         | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | EXC projects-router |
| 4   | `PATCH ~`       | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | EXC projects-router |

### `prompts`

| #   | Endpoint                             | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1                 | 3.2 | 3.3 | 3.4 | 4a  | 4b           | 4c             | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------------------------ | --- | --- | --- | --- | --- | --- | ------------------- | --- | --- | --- | --- | ------------ | -------------- | --- | --- | --- | --- | --- |
| 1   | `GET ~/prompts`                      | ok  | ok  | ok  | ok  | n/a | n/a | ok                  | n/a | ok  | n/a | ok  | ok           | ok             | n/a | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/prompts`                      | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | NO [N2](#n2) | ok             | n/a | n/a | ok  | ok  | ok  |
| 3   | `GET ~/prompts/default`              | ok  | ok  | n/a | ok  | n/a | n/a | EXC required-filter | n/a | ok  | n/a | ok  | ok           | ok             | n/a | n/a | ok  | ok  | ok  |
| 4   | `POST ~/prompts/examples`            | ok  | ok  | n/a | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok           | NO [N17](#n17) | n/a | n/a | ok  | ok  | ok  |
| 5   | `POST ~/prompts/preview`             | ok  | ok  | n/a | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | NO [N2](#n2) | ok             | n/a | n/a | ok  | ok  | ok  |
| 6   | `GET ~/prompts/task-info`            | ok  | ok  | n/a | ok  | n/a | n/a | EXC required-filter | n/a | ok  | n/a | ok  | ok           | ok             | n/a | n/a | ok  | ok  | ok  |
| 7   | `GET ~/prompts/{prompt_id}`          | ok  | ok  | ok  | ok  | n/a | n/a | ok                  | n/a | ok  | n/a | ok  | ok           | ok             | n/a | n/a | ok  | ok  | ok  |
| 8   | `PATCH ~/prompts/{prompt_id}`        | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok           | ok             | n/a | n/a | ok  | ok  | ok  |
| 9   | `PUT ~/prompts/{prompt_id}/versions` | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | NO [N2](#n2) | ok             | n/a | n/a | ok  | ok  | ok  |

### `rag`

| #   | Endpoint            | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b           | 4c  | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ------------ | --- | --- | --- | --- | --- | --- |
| 1   | `POST ~/rag/answer` | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N3](#n3) | n/a | n/a | n/a | ok  | ok  | ok  |

### `search`

| #   | Endpoint                                    | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b           | 4c                        | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ------------ | ------------------------- | --- | --- | --- | --- | --- |
| 1   | `POST ~/search/bbox-annotations`            | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N4](#n4) | NO [N9](#n9), [N11](#n11) | n/a | n/a | ok  | ok  | ok  |
| 2   | `GET ~/search/bbox-annotations/columns`     | ok  | ok  | n/a | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok                        | n/a | n/a | ok  | ok  | ok  |
| 3   | `POST ~/search/bbox-annotations/groups`     | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N4](#n4) | ok                        | n/a | n/a | ok  | ok  | ok  |
| 4   | `POST ~/search/memos`                       | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N4](#n4) | ok                        | n/a | n/a | ok  | ok  | ok  |
| 5   | `GET ~/search/memos/columns`                | ok  | ok  | n/a | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok                        | n/a | n/a | ok  | ok  | ok  |
| 6   | `POST ~/search/memos/groups`                | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N4](#n4) | ok                        | n/a | n/a | ok  | ok  | ok  |
| 7   | `POST ~/search/sentence-annotations`        | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N4](#n4) | NO [N9](#n9), [N11](#n11) | n/a | n/a | ok  | ok  | ok  |
| 8   | `GET ~/search/sentence-annotations/columns` | ok  | ok  | n/a | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok                        | n/a | n/a | ok  | ok  | ok  |
| 9   | `POST ~/search/sentence-annotations/groups` | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N4](#n4) | ok                        | n/a | n/a | ok  | ok  | ok  |
| 10  | `POST ~/search/source-documents`            | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N4](#n4) | NO [N9](#n9), [N18](#n18) | n/a | n/a | ok  | ok  | ok  |
| 11  | `GET ~/search/source-documents/columns`     | ok  | ok  | n/a | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok                        | n/a | n/a | ok  | ok  | ok  |
| 12  | `POST ~/search/span-annotations`            | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N4](#n4) | NO [N9](#n9), [N11](#n11) | n/a | n/a | ok  | ok  | ok  |
| 13  | `GET ~/search/span-annotations/columns`     | ok  | ok  | n/a | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok                        | n/a | n/a | ok  | ok  | ok  |
| 14  | `POST ~/search/span-annotations/groups`     | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N4](#n4) | ok                        | n/a | n/a | ok  | ok  | ok  |

### `search-annotate`

| #   | Endpoint                            | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b  | 4c             | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ----------------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | -------------- | --- | --- | --- | --- | --- |
| 1   | `POST ~/search-annotate/candidates` | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | NO [N18](#n18) | n/a | n/a | ok  | ok  | ok  |

### `search-views`

| #   | Endpoint                                 | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1                 | 3.2 | 3.3 | 3.4 | 4a  | 4b                      | 4c  | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ---------------------------------------- | --- | --- | --- | --- | --- | --- | ------------------- | --- | --- | --- | --- | ----------------------- | --- | --- | --- | --- | --- | --- |
| 1   | `GET ~/search-views`                     | ok  | ok  | ok  | ok  | n/a | n/a | EXC required-filter | n/a | ok  | n/a | ok  | ok                      | ok  | n/a | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/search-views`                     | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok                      | ok  | n/a | n/a | ok  | ok  | ok  |
| 3   | `PATCH ~/search-views/reorder`           | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ? [Q7](#q7)             | ok  | n/a | n/a | ok  | ok  | ok  |
| 4   | `DELETE ~/search-views/{search_view_id}` | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ? [Q7](#q7)             | ok  | n/a | n/a | ok  | ok  | ok  |
| 5   | `PATCH ~/search-views/{search_view_id}`  | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | NO [N3](#n3), [Q7](#q7) | ok  | n/a | n/a | ok  | ok  | ok  |

### `sentence-annotations`

| #   | Endpoint                                                 | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1                 | 3.2 | 3.3 | 3.4 | 4a  | 4b          | 4c           | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | -------------------------------------------------------- | --- | --- | --- | --- | --- | --- | ------------------- | --- | --- | --- | --- | ----------- | ------------ | --- | --- | --- | --- | --- |
| 1   | `GET ~/sentence-annotations`                             | ok  | ok  | ok  | ok  | n/a | n/a | EXC required-filter | n/a | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/sentence-annotations`                             | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ? [Q6](#q6) | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 3   | `DELETE ~/sentence-annotations/bulk`                     | ok  | ok  | ok  | ok  | ok  | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 4   | `PATCH ~/sentence-annotations/bulk`                      | ok  | ok  | ok  | ok  | ok  | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 5   | `PUT ~/sentence-annotations/bulk`                        | ok  | ok  | ok  | ok  | ok  | n/a | n/a                 | ok  | ok  | n/a | ok  | ? [Q6](#q6) | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 6   | `POST ~/sentence-annotations/counts`                     | ok  | ok  | n/a | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | n/a          | n/a | n/a | ok  | ok  | ok  |
| 7   | `GET ~/sentence-annotations/sentence-map`                | ok  | ok  | n/a | ok  | n/a | n/a | EXC required-filter | n/a | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 8   | `DELETE ~/sentence-annotations/{sentence_annotation_id}` | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 9   | `GET ~/sentence-annotations/{sentence_annotation_id}`    | ok  | ok  | ok  | ok  | n/a | n/a | ok                  | n/a | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 10  | `PATCH ~/sentence-annotations/{sentence_annotation_id}`  | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |

### `similarity-search`

| #   | Endpoint                             | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b           | 4c             | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------------------------ | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ------------ | -------------- | --- | --- | --- | --- | --- |
| 1   | `POST ~/similarity-search/images`    | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N3](#n3) | NO [N18](#n18) | n/a | n/a | ok  | ok  | ok  |
| 2   | `POST ~/similarity-search/sentences` | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N3](#n3) | NO [N18](#n18) | n/a | n/a | ok  | ok  | ok  |

### `source-document-metadata`

| #   | Endpoint                                               | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1                 | 3.2 | 3.3 | 3.4 | 4a  | 4b  | 4c  | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------------------------------------------ | --- | --- | --- | --- | --- | --- | ------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1   | `GET ~/source-document-metadata`                       | ok  | ok  | ok  | ok  | n/a | n/a | EXC required-filter | n/a | ok  | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | ok  |
| 2   | `PATCH ~/source-document-metadata/bulk`                | ok  | ok  | ok  | ok  | ok  | n/a | n/a                 | ok  | ok  | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | ok  |
| 3   | `DELETE ~/source-document-metadata/{sdoc_metadata_id}` | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | ok  |
| 4   | `GET ~/source-document-metadata/{sdoc_metadata_id}`    | ok  | ok  | ok  | ok  | n/a | n/a | ok                  | n/a | ok  | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | ok  |
| 5   | `PATCH ~/source-document-metadata/{sdoc_metadata_id}`  | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok  | ok  | n/a | n/a | ok  | ok  | ok  |

### `source-documents`

| #   | Endpoint                                      | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1                 | 3.2 | 3.3 | 3.4 | 4a  | 4b          | 4c           | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | --------------------------------------------- | --- | --- | --- | --- | --- | --- | ------------------- | --- | --- | --- | --- | ----------- | ------------ | --- | --- | --- | --- | --- |
| 1   | `GET ~/source-documents`                      | ok  | ok  | ok  | ok  | n/a | n/a | EXC required-filter | n/a | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 2   | `DELETE ~/source-documents/bulk`              | ok  | ok  | ok  | ok  | ok  | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 3   | `GET ~/source-documents/count`                | ok  | ok  | ok  | ok  | n/a | n/a | ok                  | n/a | ok  | n/a | ok  | ok          | n/a          | n/a | n/a | ok  | ok  | ok  |
| 4   | `DELETE ~/source-documents/{sdoc_id}`         | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 5   | `GET ~/source-documents/{sdoc_id}`            | ok  | ok  | ok  | ok  | n/a | n/a | ok                  | n/a | ok  | n/a | ok  | ? [Q5](#q5) | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 6   | `PATCH ~/source-documents/{sdoc_id}`          | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 7   | `GET ~/source-documents/{sdoc_id}/annotators` | ok  | ok  | ok  | ok  | n/a | n/a | ok                  | n/a | ok  | n/a | ok  | ok          | ok           | n/a | n/a | ok  | ok  | ok  |
| 8   | `GET ~/source-documents/{sdoc_id}/data`       | ok  | ok  | ok  | ok  | n/a | n/a | ok                  | n/a | ok  | n/a | ok  | ? [Q5](#q5) | ok           | n/a | n/a | ok  | ok  | ok  |
| 9   | `GET ~/source-documents/{sdoc_id}/siblings`   | ok  | ok  | ok  | ok  | n/a | n/a | ok                  | n/a | ok  | n/a | ok  | ok          | ok           | n/a | n/a | ok  | ok  | ok  |
| 10  | `GET ~/source-documents/{sdoc_id}/urls`       | ok  | ok  | ok  | ok  | n/a | n/a | ok                  | n/a | ok  | n/a | ok  | ok          | n/a          | n/a | n/a | ok  | ok  | ok  |

### `span-annotations`

| #   | Endpoint                                         | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1                 | 3.2 | 3.3 | 3.4 | 4a  | 4b          | 4c           | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------------------------------------ | --- | --- | --- | --- | --- | --- | ------------------- | --- | --- | --- | --- | ----------- | ------------ | --- | --- | --- | --- | --- |
| 1   | `GET ~/span-annotations`                         | ok  | ok  | ok  | ok  | n/a | n/a | EXC required-filter | n/a | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/span-annotations`                         | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ? [Q6](#q6) | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 3   | `DELETE ~/span-annotations/bulk`                 | ok  | ok  | ok  | ok  | ok  | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | ok           | n/a | n/a | ok  | ok  | ok  |
| 4   | `PATCH ~/span-annotations/bulk`                  | ok  | ok  | ok  | ok  | ok  | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 5   | `PUT ~/span-annotations/bulk`                    | ok  | ok  | ok  | ok  | ok  | n/a | n/a                 | ok  | ok  | n/a | ok  | ? [Q6](#q6) | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 6   | `POST ~/span-annotations/counts`                 | ok  | ok  | n/a | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | n/a          | n/a | n/a | ok  | ok  | ok  |
| 7   | `DELETE ~/span-annotations/{span_annotation_id}` | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | n/a          | n/a | n/a | ok  | ok  | ok  |
| 8   | `GET ~/span-annotations/{span_annotation_id}`    | ok  | ok  | ok  | ok  | n/a | n/a | ok                  | n/a | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 9   | `PATCH ~/span-annotations/{span_annotation_id}`  | ok  | ok  | ok  | ok  | n/a | n/a | n/a                 | ok  | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |

### `span-groups`

| #   | Endpoint                                                                     | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5         | 3.1                 | 3.2 | 3.3 | 3.4 | 4a  | 4b          | 4c           | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ---------------------------------------------------------------------------- | --- | --- | --- | --- | --- | ----------- | ------------------- | --- | --- | --- | --- | ----------- | ------------ | --- | --- | --- | --- | --- |
| 1   | `GET ~/span-groups`                                                          | ok  | ok  | ok  | ok  | n/a | ok          | EXC required-filter | n/a | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/span-groups`                                                          | ok  | ok  | ok  | ok  | n/a | n/a         | n/a                 | ok  | ok  | n/a | ok  | ok          | n/a          | n/a | n/a | ok  | ok  | ok  |
| 3   | `DELETE ~/span-groups/{span_group_id}`                                       | ok  | ok  | ok  | ok  | n/a | n/a         | n/a                 | ok  | ok  | n/a | ok  | ok          | n/a          | n/a | n/a | ok  | ok  | ok  |
| 4   | `GET ~/span-groups/{span_group_id}`                                          | ok  | ok  | ok  | ok  | n/a | n/a         | ok                  | n/a | ok  | n/a | ok  | ok          | n/a          | n/a | n/a | ok  | ok  | ok  |
| 5   | `PATCH ~/span-groups/{span_group_id}`                                        | ok  | ok  | ok  | ok  | n/a | n/a         | n/a                 | ok  | ok  | n/a | ok  | ok          | n/a          | n/a | n/a | ok  | ok  | ok  |
| 6   | `GET ~/span-groups/{span_group_id}/span-annotations`                         | ok  | ok  | ok  | ok  | n/a | ok          | ok                  | n/a | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 7   | `DELETE ~/span-groups/{span_group_id}/span-annotations/{span_annotation_id}` | ok  | ok  | ok  | ok  | n/a | ? [Q3](#q3) | n/a                 | ok  | ok  | n/a | ok  | ok          | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 8   | `PUT ~/span-groups/{span_group_id}/span-annotations/{span_annotation_id}`    | ok  | ok  | ok  | ok  | n/a | ok          | n/a                 | ok  | ok  | n/a | ok  | ? [Q6](#q6) | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |

### `statistics`

| #   | Endpoint                  | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b           | 4c           | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ------------ | ------------ | --- | --- | --- | --- | --- |
| 1   | `POST ~/statistics/codes` | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N6](#n6) | ok           | n/a | n/a | ok  | ok  | ok  |
| 2   | `POST ~/statistics/tags`  | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N6](#n6) | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |

### `tag-recommendations`

| #   | Endpoint                             | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2        | 3.3 | 3.4 | 4a  | 4b  | 4c  | 5.1 | 5.2 | 6.1        | 6.2 | 6.3 |
| --- | ------------------------------------ | --- | --- | --- | --- | --- | --- | --- | ---------- | --- | --- | --- | --- | --- | --- | --- | ---------- | --- | --- |
| 1   | `PATCH ~/tag-recommendations/review` | ok  | ok  | n/a | ok  | n/a | n/a | n/a | EXC tagrec | ok  | n/a | ok  | ok  | ok  | n/a | n/a | EXC tagrec | ok  | ok  |

### `tags`

| #   | Endpoint                                     | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b           | 4c           | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | -------------------------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ------------ | ------------ | --- | --- | --- | --- | --- |
| 1   | `GET ~/tags`                                 | ok  | ok  | ok  | ok  | n/a | ok  | ok  | n/a | ok  | n/a | ok  | ok           | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/tags`                                 | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok           | n/a | n/a | ok  | ok  | ok  |
| 3   | `PATCH ~/tags/bulk`                          | ok  | ok  | ok  | ok  | ok  | n/a | n/a | ok  | ok  | n/a | ok  | ok           | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 4   | `DELETE ~/tags/bulk/source-documents`        | ok  | ok  | ok  | ok  | ok  | ok  | n/a | ok  | ok  | n/a | ok  | NO [N8](#n8) | ok           | n/a | n/a | ok  | ok  | ok  |
| 5   | `PATCH ~/tags/bulk/source-documents`         | ok  | ok  | ok  | ok  | ok  | ok  | n/a | ok  | ok  | n/a | ok  | NO [N8](#n8) | ok           | n/a | n/a | ok  | ok  | ok  |
| 6   | `PUT ~/tags/bulk/source-documents`           | ok  | ok  | ok  | ok  | ok  | ok  | n/a | ok  | ok  | n/a | ok  | ok           | ok           | n/a | n/a | ok  | ok  | ok  |
| 7   | `PATCH ~/tags/bulk/source-documents/replace` | ok  | ok  | ok  | ok  | ok  | ok  | n/a | ok  | ok  | n/a | ok  | NO [N8](#n8) | ok           | n/a | n/a | ok  | ok  | ok  |
| 8   | `POST ~/tags/counts`                         | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ? [Q7](#q7)  | ok           | n/a | n/a | ok  | ok  | ok  |
| 9   | `DELETE ~/tags/{tag_id}`                     | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 10  | `GET ~/tags/{tag_id}`                        | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 11  | `PATCH ~/tags/{tag_id}`                      | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | NO [N9](#n9) | n/a | n/a | ok  | ok  | ok  |
| 12  | `GET ~/tags/{tag_id}/source-documents`       | ok  | ok  | ok  | ok  | n/a | ok  | ok  | n/a | ok  | n/a | ok  | ok           | ok           | n/a | n/a | ok  | ok  | ok  |

### `timeline-analyses`

| #   | Endpoint                                                     | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b                      | 4c  | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------------------------------------------------ | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ----------------------- | --- | --- | --- | --- | --- | --- |
| 1   | `GET ~/timeline-analyses`                                    | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok                      | ok  | n/a | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/timeline-analyses`                                    | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok                      | ok  | n/a | n/a | ok  | ok  | ok  |
| 3   | `DELETE ~/timeline-analyses/{timeline_analysis_id}`          | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok                      | ok  | n/a | n/a | ok  | ok  | ok  |
| 4   | `GET ~/timeline-analyses/{timeline_analysis_id}`             | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok                      | ok  | n/a | n/a | ok  | ok  | ok  |
| 5   | `PATCH ~/timeline-analyses/{timeline_analysis_id}`           | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N4](#n4), [N5](#n5) | ok  | n/a | n/a | ok  | ok  | ok  |
| 6   | `PUT ~/timeline-analyses/{timeline_analysis_id}/duplicate`   | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok                      | ok  | n/a | n/a | ok  | ok  | ok  |
| 7   | `PATCH ~/timeline-analyses/{timeline_analysis_id}/recompute` | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok                      | ok  | n/a | n/a | ok  | ok  | ok  |

### `users`

| #   | Endpoint                                 | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b  | 4c  | 5.1 | 5.2 | 6.1            | 6.2 | 6.3 |
| --- | ---------------------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | -------------- | --- | --- |
| 1   | `DELETE /users/me`                       | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | n/a | n/a | ok  | ok             | n/a | ok  |
| 2   | `GET /users/me`                          | ok  | ok  | n/a | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok  | n/a | n/a | ok  | ok             | n/a | ok  |
| 3   | `PATCH /users/me`                        | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | n/a | n/a | ok  | ok             | n/a | ok  |
| 4   | `GET /users/me/api-keys`                 | ok  | ok  | n/a | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok  | ok  | n/a | ok  | ok             | n/a | ok  |
| 5   | `PUT /users/me/api-keys`                 | ok  | ok  | n/a | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | n/a | n/a | ok  | NO [N19](#n19) | n/a | ok  |
| 6   | `DELETE /users/me/api-keys/{api_key_id}` | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | n/a | n/a | ok  | NO [N19](#n19) | ok  | ok  |
| 7   | `GET /users/me/projects`                 | ok  | ok  | n/a | ok  | n/a | ok  | ok  | n/a | ok  | n/a | ok  | ok  | ok  | n/a | ok  | ok             | n/a | ok  |

### `virtual-users`

| #   | Endpoint                                   | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b  | 4c  | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | ------------------------------------------ | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1   | `PUT ~/virtual-users`                      | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | n/a | n/a | n/a | ok  | ok  | ok  |
| 2   | `DELETE ~/virtual-users/{virtual_user_id}` | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | n/a | n/a | n/a | ok  | ok  | ok  |
| 3   | `PATCH ~/virtual-users/{virtual_user_id}`  | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok  | n/a | n/a | n/a | ok  | ok  | ok  |

### `whiteboards`

| #   | Endpoint                                      | 1   | 2.1 | 2.2 | 2.3 | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b           | 4c                        | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | --------------------------------------------- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ------------ | ------------------------- | --- | --- | --- | --- | --- |
| 1   | `GET ~/whiteboards`                           | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok                        | n/a | n/a | ok  | ok  | ok  |
| 2   | `PUT ~/whiteboards`                           | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok                        | n/a | n/a | ok  | ok  | ok  |
| 3   | `DELETE ~/whiteboards/{whiteboard_id}`        | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok                        | n/a | n/a | ok  | ok  | ok  |
| 4   | `GET ~/whiteboards/{whiteboard_id}`           | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok                        | n/a | n/a | ok  | ok  | ok  |
| 5   | `PATCH ~/whiteboards/{whiteboard_id}`         | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N8](#n8) | ok                        | n/a | n/a | ok  | ok  | ok  |
| 6   | `GET ~/whiteboards/{whiteboard_id}/data`      | ok  | ok  | ok  | ok  | n/a | n/a | ok  | n/a | ok  | n/a | ok  | NO [N3](#n3) | NO [N9](#n9), [N12](#n12) | n/a | n/a | ok  | ok  | ok  |
| 7   | `PUT ~/whiteboards/{whiteboard_id}/duplicate` | ok  | ok  | ok  | ok  | n/a | n/a | n/a | ok  | ok  | n/a | ok  | ok           | ok                        | n/a | n/a | ok  | ok  | ok  |

### `word-frequencies`

| #   | Endpoint                         | 1               | 2.1 | 2.2 | 2.3             | 2.4 | 2.5 | 3.1 | 3.2 | 3.3 | 3.4 | 4a  | 4b           | 4c  | 5.1 | 5.2 | 6.1 | 6.2 | 6.3 |
| --- | -------------------------------- | --------------- | --- | --- | --------------- | --- | --- | --- | --- | --- | --- | --- | ------------ | --- | --- | --- | --- | --- | --- |
| 1   | `POST ~/word-frequencies`        | ok              | ok  | n/a | ok              | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N4](#n4) | ok  | n/a | n/a | ok  | ok  | ok  |
| 2   | `GET ~/word-frequencies/columns` | ok              | ok  | n/a | ok              | n/a | n/a | ok  | n/a | ok  | n/a | ok  | ok           | ok  | n/a | n/a | ok  | ok  | ok  |
| 3   | `POST ~/word-frequencies/export` | EXC export-verb | ok  | n/a | EXC export-verb | n/a | n/a | n/a | ok  | ok  | n/a | ok  | NO [N4](#n4) | n/a | n/a | n/a | ok  | ok  | ok  |

## 5. Deviations (`NO`)

Each entry gives the rule, what the endpoints do and the fix. Paths are without `/projects/{project_id}`; files are below `backend/src`. Several endpoints share one cause, so one entry covers them all; the tables link each cell to its entry.

### <a id="n1"></a>N1. Four routes answer without a body (4a)

- **Rule**: always 200 with a body; no empty answers.
- **What happens**: `GET /authentication/content` answers `null` on purpose (`core/auth/auth_endpoint.py:92-108`; nginx `auth_request` reads only the status). `POST /authentication/logout` answers `null` (`auth_endpoint.py:229-242`); the kept exception `session` covers its method and path, not its answer. `POST /authentication/sync-session` answers `null` (`auth_endpoint.py:284-300`). `GET /authentication/oidc/login` answers a redirect to the identity provider (`core/auth/oauth_service.py:57`), not 200; only the callback is declared.
- **Fix**: declare them as kept exceptions (browser and nginx routes), or answer a body (the user, the expiry, the authorization URL).

### <a id="n2"></a>N2. Errors answer the wrong status (4b)

- **Rule**: 400 a broken domain rule, 404 an id the route reads that is not in the project, 409 a foreign key or unique constraint, 422 a malformed request; no other codes.
- **What happens**:
  - `POST /agreements` and `/agreements/export`: an annotator who is no user of the project answers 400 (`AgreementAnnotatorsNotInProjectError`, `modules/agreement/agreement_exceptions.py:6`, raised at `agreement_service.py:268-271`). By the rule: 404.
  - `PUT /prompts`, `POST /prompts/preview`, `PUT /prompts/{prompt_id}/versions`: codes, tags or metadata fields of another project in the JSON selections answer 400 (`InvalidPromptError`, `core/prompt/prompt_service.py:500-535`). By the "Body ids" bullet: 404.
  - `PUT /authentication/register`: an existing email answers `HTTPException(400)` from the endpoint (`auth_endpoint.py:73-77`). The email is a unique column: 409.
  - `POST /doc-processing/upload`: malformed `settings` JSON answers 400 from an `except Exception` in the endpoint (`core/doc_processing/doc_processing_endpoint.py:105-108`): 422. An unsupported MIME type answers 406 (`doc_processing_exceptions.py:13`, raised at `doc_processing_service.py:112,363`): 406 is not in the rule.
  - `GET /authentication/oidc/login`: `except Exception` answers 400 for every failure (`auth_endpoint.py:121-122`): OIDC disabled, unknown provider, an unreachable provider.
  - `GET /authentication/oidc/callback`: `except Exception` answers 401 for every failure (`auth_endpoint.py:136-141`), including server errors while creating the user. 401 is not in the rule.
- **Fix**: map each cause to its code: 404 for the annotators and the prompt selections; no pre-check in `register` (the `IntegrityError` answers 409); 422 for the settings JSON and 400 for the MIME type; `@exception_handler` on the OIDC exceptions (disabled 403, unknown provider 404, failed login 403), server errors stay 500.

### <a id="n3"></a>N3. A client error ends in 500 (4b)

- **Rule**: errors by cause; a client error never ends in 500 (an unmapped exception answers 500, see `.github/instructions/backend.instructions.md`, "Error Handling").
- **What happens** (input → unmapped exception):
  - `POST /memos/suggestion`: `attached_object_type=span_group` and an audio or video document raise `NotImplementedError` (`core/memo/memo_generation_service.py:62-66,96`); an unknown `model` raises `ValueError` (`repos/llm_repo.py:148-159`).
  - `POST /rag/answer`: an unknown `model` raises `ValueError` (`repos/llm_repo.py:155-158`).
  - `POST /classifiers/dataset-statistics`: for a span model, an unknown `base_model_name` raises `OSError` in `AutoTokenizer.from_pretrained` (`modules/classifier/models/span_class_model_service.py:610`). `BaseModelDoesNotExistError` exists but is not mapped.
  - `POST /doc-processing/recompute`: a step that is not valid for the doctype raises `ValueError` (`core/doc_processing/doc_processing_service.py:320-322`).
  - `POST /jobs/import`: `import_job_type=EXPERIMENTS` raises `KeyError` (`modules/eximport/import_endpoint.py:84`; the map at `:50-66` has no entry for it).
  - `POST /similarity-search/images` and `/sentences`: a query like `"²"` passes `isdigit()`, then `int()` raises `ValueError` (`modules/simsearch/simsearch_service.py:34-36`).
  - `POST /authentication/sync-session`: an API key as bearer passes `get_current_user`, then `decode_jwt` re-raises the `jwt` error (`auth_endpoint.py:294`, `core/auth/security.py:99-101`).
  - `PATCH /perspectives/aspects/{aspect_id}/clusters/{cluster_id}`: `{"name": null}` is stored, then `ClusterRead` fails on the required `str` (`modules/perspectives/cluster_dto.py:32-38,76-77`).
  - `PATCH /search-views/{search_view_id}`: a patch that breaks the merged-state validators raises a pydantic `ValidationError` in the CRUD (`modules/search_view/search_view_crud.py:139`).
  - `GET /whiteboards/{whiteboard_id}/data`: a node whose `type` differs from its `data.type` (accepted by the `PATCH`) fails `model_validate` (`modules/whiteboard/whiteboard_service.py:63-113`).
- **Fix**: a domain exception mapped to 400 (or validation that answers 422) for each input; `isdecimal()` for the similarity query; an `EXPERIMENTS` entry in the import map.

### <a id="n4"></a>N4. Filter values of the search system end in 500 (4b)

- **Rule**: a client error never ends in 500.
- **What happens**: the filter tree of a body raises a plain `ValueError` for a list value of an ID-list operator (`systems/search_system/filtering_operators.py:248-252`) and for a non-numeric string (`int(value)` at `:257,284`, `filtering.py:378,390`). `FilterValue` allows these values, so parsing accepts them. Reached by every search `POST` (`/search/source-documents`, `/search/memos`, `/search/span-annotations`, `/search/sentence-annotations`, `/search/bbox-annotations` and their `/groups`), `POST /word-frequencies` and `/export`, `POST …/visualization`, `PATCH …/accept-labels` and `…/revert-labels` (through `find_sdoc_ids`, `perspectives_endpoint.py:435`) and `PATCH /timeline-analyses/{timeline_analysis_id}` (its concepts). Also: the memo search passes a string to an integer column (`filtering_operators.py:103-108`, a Postgres `DataError`, read, not run), and `POST /search/source-documents` raises `ValueError` for a page beyond 10,000 hits with a query (`repos/elastic/elastic_crud_base.py:180-185`).
- **Fix**: raise `InvalidFilterValueError` (400) before `int()` and in the list branch; map the Elasticsearch window to 400.

### <a id="n5"></a>N5. Timeline analysis update reaches `assert`s (4b)

- **Rule**: a client error never ends in 500; endpoint code never uses `assert` for input.
- **What happens**: `PATCH /timeline-analyses/{timeline_analysis_id}` with a concept whose filter type differs from the analysis type, or with `annotation_aggregation_type: null` for an annotation analysis, fails an `assert` (`modules/timeline_analysis/timeline_analysis_service.py:204,215,218,233,236,251,254`).
- **Fix**: check both in the service or a DTO validator and raise a 400 domain exception.

### <a id="n6"></a>N6. Unbounded numbers end in 500 (4b)

- **Rule**: a malformed request answers 422.
- **What happens**: `POST /statistics/codes` and `/statistics/tags`: a negative `top_k` (`modules/statistics/statistics_dto.py:36,44`) reaches `.limit()` (`statistics_service.py:36,93`); PostgreSQL raises a `DataError`. `POST /document-samples`: a negative `n` or a `frac` outside 0 to 1 (`modules/document_sampler/document_sampler_dto.py:19-20`) makes pandas `.sample` raise `ValueError` (`document_sampler_service.py:128,135`).
- **Fix**: `Field(ge=0)` for `top_k` and `n`, `Field(ge=0, le=1)` for `frac`.

### <a id="n7"></a>N7. A code can become its own ancestor (4b)

- **Rule**: a broken domain rule answers 400.
- **What happens**: `PATCH /codes/{code_id}` and `PATCH /codes/bulk` accept a `parent_id` that is the code or one of its descendants; the foreign key holds, so the cycle is stored with 200. With `enabled: true` in the same update, the ancestor walk `while parent is not None` (`core/code/code_crud.py:190-194`) never ends, so the request never answers. Tags check only the direct case (`TagOwnParentError`).
- **Fix**: reject such a `parent_id` with a 400 domain exception (`read_with_children` gives the descendants).

### <a id="n8"></a>N8. Body ids are not read within the project (4b)

- **Rule**: 404 for an id the route reads that is not in the project; an id that no foreign key holds (an id list, a JSON field) is read within the project (instruction, "Body ids").
- **What happens**:
  - `PATCH /concept-over-time-analyses/{cota_id}/annotate-sentences`: `concept_id` is stored without a check that it is a concept of the analysis (`modules/concept_over_time_analysis/cota_service.py:160`).
  - `PATCH /whiteboards/{whiteboard_id}`: the ids inside the content JSON are stored without a read (`modules/whiteboard/whiteboard_endpoint.py:131-140`).
  - `DELETE /tags/bulk/source-documents`, `PATCH /tags/bulk/source-documents` (`unlink_tag_ids`): unknown tag or document ids match nothing (`core/tag/tag_crud.py:230-234`); an unknown document appears in the answer with `[]`. `PATCH /tags/bulk/source-documents/replace`: an unknown document with an empty list answers `{id: []}` (`tag_crud.py:242-273`). Issue #987 names the tag case.
  - `PATCH …/accept-labels` and `…/revert-labels`: unknown `sdoc_ids` match nothing (`modules/perspectives/document_cluster_crud.py:116-172`).
- **Fix**: read the ids within the project first (`read_by_ids`, 404).

### <a id="n9"></a>N9. `memo_ids` has no defined order (4c)

- **Rule**: lists in a defined order, also inside answer objects.
- **What happens**: `memo_ids` of `CodeRead`, `TagRead`, `SourceDocumentRead`, `SpanAnnotationRead`, `SentenceAnnotationRead`, `BBoxAnnotationRead` and the search rows is `[memo.id for memo in self.object_handle.attached_memos]` (`core/code/code_orm.py:118-121`, `core/tag/tag_orm.py:107-111`, `core/doc/source_document_orm.py:170-173`, `core/annotation/span_annotation_orm.py:166-169`, `sentence_annotation_orm.py:135-138`, `bbox_annotation_orm.py:137-140`). The relationship `ObjectHandleORM.attached_memos` has no `order_by` (`core/memo/object_handle_orm.py:47-53`). `group_ids` next to it is sorted (`span_annotation_orm.py:161-163`). 48 endpoints answer such a DTO; the creates of codes and tags are `ok` because a new row has no memos, the annotation creates are not, as copies take over the memos of their source (`core/annotation/annotation_source_utils.py:124-150`).
- **Fix**: `order_by` on `attached_memos` (by memo id), one line for all 48 endpoints.

### <a id="n10"></a>N10. Classifier lists come from unordered relationships (4c)

- **What happens**: `ClassifierRead.evaluations` and `class_ids` come from relationships without `order_by` (`modules/classifier/classifier_orm.py:50-56,70-79,86-90`). Affects `GET /classifiers`, `PATCH` and `DELETE /classifiers/{classifier_id}`, `GET /jobs/classifier` and `/jobs/classifier/{job_id}`.
- **Fix**: `order_by` on the three relationships (by id).

### <a id="n11"></a>N11. Document tags and metadata come from unordered relationships (4c)

- **What happens**: the `tag_ids` of the span, sentence and bbox search rows (`core/search/span_anno_search/span_anno_search.py:131`, `core/search/sent_anno_search/sent_anno_search.py:121`, `core/search/bbox_anno_search/bbox_anno_search.py:129`) and `current_tag_ids` and `current_metadata` of the LLM assistant jobs (`modules/llm_assistant/tasks/tagging_task.py:38-45`, `modules/llm_assistant/tasks/metadata_extraction_task.py:45-53`) come from `SourceDocumentORM.tags` and `.metadata_`, without `order_by` (`core/doc/source_document_orm.py:92-98,134-139`). Affects `POST /search/span-annotations`, `/search/sentence-annotations`, `/search/bbox-annotations`, `GET /jobs/llm-assistant` and `/jobs/llm-assistant/{job_id}`.
- **Fix**: `order_by` on the relationships, or sort where the lists are built.

### <a id="n12"></a>N12. Whiteboard data reads the project's codes and tags unordered (4c)

- **What happens**: `GET /whiteboards/{whiteboard_id}/data` answers `codes` and `tags` from `ProjectORM.codes` and `.tags` (`modules/whiteboard/whiteboard_service.py:123-136`), which have no `order_by` (`core/project/project_orm.py:64-69,99-104`).
- **Fix**: read them through the ordered CRUD reads (`crud_code.read_by_project`, `crud_tag.read_by_project`).

### <a id="n13"></a>N13. Generated job lists sort by creation time only (4c)

- **What happens**: every generated `GET /jobs/<job-type>` sorts by `get_created()` only (`systems/job_system/job_endpoint.py:90`); nothing makes the time unique. Seven routes: classifier, cota-refinement, crawler, import, llm-assistant, perspectives, tag-recommendation.
- **Fix**: `key=lambda x: (x.get_created(), x.get_id())`.

### <a id="n14"></a>N14. Duplicate finder clusters come from sets (4c)

- **What happens**: `GET /jobs/duplicate-finder/{job_id}` answers clusters built from `nx.connected_components` sets (`modules/duplicate_finder/duplicate_finder_job.py:146`).
- **Fix**: `sorted(sorted(c) for c in nx.connected_components(G))`.

### <a id="n15"></a>N15. Document samples follow the order of a set (4c)

- **What happens**: `POST /document-samples` builds its group columns from a `set[str]` (`modules/document_sampler/document_sampler_service.py:109,124`); the order of the results and of their `tags` changes per process.
- **Fix**: sort the group names.

### <a id="n16"></a>N16. The LLM list keeps the provider's order (4c)

- **What happens**: `GET /info/llms` answers the provider's `/models` list without a sort (`repos/llm_repo.py:146`).
- **Fix**: `sorted(...)`.

### <a id="n17"></a>N17. Prompt example spans can tie (4c)

- **What happens**: `POST /prompts/examples` sorts the spans of an example by `(begin, end)` only (`core/prompt/prompt_service.py:596-604`), over a read without `ORDER BY` (`core/annotation/span_annotation_crud.py:142-163`). Two spans with the same offsets come in database order.
- **Fix**: sort by `(begin, end, code_id, id)`.

### <a id="n18"></a>N18. Relevance orders without a tie-break (4c)

- **What happens**: `POST /search-annotate/candidates` follows the Elasticsearch score (`modules/search_annotate/search_annotate.py:20-31,109`); `POST /similarity-search/images` and `/sentences` follow the Weaviate certainty (`repos/vector/embedding_crud_base.py:418-434`); `POST /search/source-documents` with a `search_query` follows the Elasticsearch score and drops the request's sorts (`core/search/sdoc_search/sdoc_search.py:166-174`). Equal scores tie.
- **Fix**: add the id as a last sort key.

### <a id="n19"></a>N19. Four handler names (6.1)

- **Rule**: standard names for the main thing of a file; otherwise named like the path (a read is `get_<noun>`, a computation a verb plus the path noun).
- **What happens**: `GET /heartbeat` is `heartbeat` (`core/info/heartbeat_endpoint.py:11`): no verb; the owner renamed `info` to `get_info` for the same reason (`findings.md` 17). `PUT /users/me/api-keys` is `create_api_key` and `DELETE /users/me/api-keys/{api_key_id}` is `delete_api_key` (`core/auth/api_key_endpoint.py:29,94`): the API key is the main thing of its file. `POST /agreements` is `compute_agreement` (`modules/agreement/agreement_endpoint.py:16`): the path noun is `agreements` (compare `compute_code_frequencies`).
- **Fix**: `get_heartbeat`, `create`, `delete_by_id`, `compute_agreements`. Each rename changes a client method (and an MCP tool where the router has `mcp`).

## 6. Open questions (`?`)

Each entry gives both readings. The owner decides.

### <a id="q1"></a>Q1. `/heartbeat` as a start (2.1)

- **Reading A (ok)**: the owner moved it to its own file and path (`findings.md` 15); the instruction names `heartbeat_endpoint.py` as its example of a route outside projects, and the docs page lists `/heartbeat` as a start.
- **Reading B (NO)**: rule 2.1 asks for a plural noun, the module's name or the namespace plus the thing; `heartbeat` is singular and the module is `core/info`, so the rule gives `/info/heartbeat`. The rules file does not declare it.

### <a id="q2"></a>Q2. `GET /authentication/content`: end and name (2.3, 6.1)

- **Reading A (ok)**: `content` names what the request is about, and `auth_content` reads "authorize content".
- **Reading B (NO)**: the route answers no data but checks access, so it is an action: a verb end (e.g. `/content/authorize`) and a verb name (`authorize_content`). The nginx config would follow.

### <a id="q3"></a>Q3. Removing a span group link that does not exist (2.5)

- `DELETE /span-groups/{span_group_id}/span-annotations/{span_annotation_id}` checks that both ids are in the project, but not that the annotation is in the group; it answers 200 with the annotation (`core/annotation/span_annotation_crud.py:385-401`).
- **Reading A (ok)**: both ids exist; removing a missing link is idempotent.
- **Reading B (NO)**: the path names a member of the group that is none, so 404 (the instruction: a nested child of another parent answers 404). Issue #987 lists this case.

### <a id="q4"></a>Q4. `GET …/map-thumbnail-url` answers `null` (4a)

- The route answers 200 with `null` until the thumbnail is computed (`modules/perspectives/perspectives_endpoint.py:147-150`).
- **Reading A (ok)**: `null` is the defined "not computed yet" value of `string | null`; the instruction forbids rejecting a request because data is still computed.
- **Reading B (NO)**: an empty answer; answer an object such as `{url: string | null}`.

### <a id="q5"></a>Q5. 409 for a state conflict (4b)

- These routes answer 409 when the state does not allow the request: `PATCH /features/{feature}/enable`, `/disable` and `POST …/complete` (`FeatureActionNotAllowedError`, `systems/feature_system/feature_exceptions.py:28`, raised at `feature_service.py:170-176`); `PATCH /experiments/{experiment_id}/refresh-scores`, `PUT …/runs` and `PATCH …/runs/{run_id}/refresh-scores` (`ExperimentGoldAnnotatorDeletedError`, `modules/experiment/experiment_exceptions.py:36-44`); `GET /source-documents/{sdoc_id}` and `/data` with `only_if_finished=true` (`SourceDocumentPreprocessingUnfinishedError`, `core/doc/source_document_exceptions.py:6-9`); `POST …/visualization`, `PATCH …/accept-labels` and `…/revert-labels` (`PerspectivesDataIncompleteError`, `modules/perspectives/perspectives_exceptions.py:16-21`).
- **Reading A (ok)**: the owner accepted 409 for "the state conflicts with the request" for the perspectives map and the unfinished document (`findings.md` 11.8 and 12.7, accepted in section 15); the other two are the same kind.
- **Reading B (NO)**: the final rules file gives 409 to a foreign key or unique constraint only and declares no exception; a broken domain rule is 400.
- If B: map the four exceptions to 400. If A: write "a state that conflicts with the request" into the 409 row of the rules.

### <a id="q6"></a>Q6. Input that is stored without a check (4b)

- `PUT /bbox-annotations`, `/sentence-annotations`, `/span-annotations` and the two `/bulk` creates: the create DTOs lack the bounds of the update DTOs (`ge=0`, `x_min <= x_max`; `core/annotation/bbox_annotation_dto.py:38-51`, `sentence_annotation_dto.py:40-62`, `span_annotation_dto.py:39-53`), and sentence ids are not checked against the document. The bulk creates skip a copy whose source annotation is gone and answer 200 with fewer items (`core/annotation/annotation_source_utils.py:114-115`); the single create answers 404.
- `POST /annotation-scaling/suggestions`: `top_k` has no bound and goes to Weaviate as `limit` (`modules/annoscaling/annoscaling_dto.py:7`, `annoscaling_service.py:104-110`); 0 or a negative value either cuts the results or ends in 500 (not run).
- `PUT /span-groups/{span_group_id}/span-annotations/{span_annotation_id}`: links an annotation of another document or user to the group without a check (`span_annotation_crud.py:367-383`).
- **Reading A (ok)**: rule 4b judges the errors that are raised, and all of these are mapped; no written domain rule is broken.
- **Reading B (NO)**: the update DTOs and the group's owner define these rules, so a request that breaks them must answer 422, 400 or 404, not 200.

### <a id="q7"></a>Q7. Status codes the rule does not name directly (4b)

- `GET /memos`: `attached_object_id` without `attached_object_type` answers 400 (`core/memo/memo_service.py:138-139`). A: a rule of the memo domain, 400. B: a malformed request, 422.
- `PATCH /search-views/reorder`: an unknown or foreign view id answers 400 (`InvalidSearchViewOrderError`, `modules/search_view/search_view_crud.py:107-113`). A: the body must be a permutation of the views, 400. B: "Body ids", 404.
- `DELETE` and `PATCH /search-views/{search_view_id}`: another member's view answers 403 (`assert_is_same_user`). A: a denied personal thing is 403. B: the rule gives 403 only to non-members and disabled features.
- `POST /tags/counts`: a tag of another project counts 0 (`core/tag/tag_crud.py:148,154`). A: the ids are filters of a read, which match nothing. B: "Body ids", 404.
- `POST /jobs/perspectives`: when the aspect's last job is gone from Redis, `get_job` raises `NoSuchJobError` (404) and blocks every new job (`modules/perspectives/perspectives_job_endpoint.py:44`). A: 404 for an id the route reads. B: a missing job is not a running job, so the start should go on.

### <a id="q8"></a>Q8. A create that starts a job (5.1)

- `PUT /perspectives/aspects` starts a perspectives job (`modules/perspectives/perspectives_endpoint.py:78-96`); `PUT /experiments/{experiment_id}/runs` starts the `experiment_run` job, which has no `/jobs` routes at all (`modules/experiment/experiment_service.py:153-161`, `experiment_run_job.py:24-32`).
- **Reading A (ok)**: the main effect is the create (rule 1), the job computes the new row, and review 3 called it acceptable (`review-3.md:358`).
- **Reading B (NO)**: rule 5.1 allows a job outside `/jobs` only for an action, and the accepted reading `job-action` names actions only; the run job is neither started nor read under `/jobs`.

### <a id="q9"></a>Q9. `confirm_suggestions` (6.1)

- `PUT /annotation-scaling/suggestions/confirm` is `confirm_suggestions`.
- **Reading A (ok)**: the suggestions are the thing of the path, and the name is the verb plus that thing.
- **Reading B (NO)**: an action is named like its path verb (`duplicate`, `reorder`), so `confirm`.

### Findings inside the kept exceptions

Not counted. The tag recommendation routes keep their shape until #976, but two things are worth fixing then: `GET /jobs/tag-recommendation/{job_id}/recommendations` orders by `prediction_score` only, so equal scores tie (`modules/tag_recommendation/tag_recommendation_crud.py:36`); the summary of `PATCH /tag-recommendations/review` says accepted recommendations set document tags, but the handler sets only `is_reviewed` (`tag_recommendation_endpoint.py:28,38-46`).

### Findings outside the rules

Not counted, noted by the readers: `PATCH` and `DELETE` of annotations do not check who owns the annotation, although `assert_can_annotate_as` says other users' annotations are read-only (`core/auth/authz_user.py:45-46`); a tag parent cycle over two tags is stored; folder create does not apply the NORMAL-parent rule of the move; `get_siblings` sorts by `"img"` while the doctype is `"image"` (`core/doc/source_document_endpoint.py:123`); the reuse of a revoked refresh token rolls back its own "revoke all" step, because the route raises afterwards (`core/auth/refresh_token_crud.py:46-52`); the sentence and bbox searches ignore `search_query`; `filter_hash` uses Python's `hash()` of a string, which changes per process.

## 7. How the check was done

- **Script** (appendix A): the list, and the columns 2.1 (kebab-case of every literal segment; the 42 starts were read once: plural nouns or module namespaces, except `/heartbeat`), 3.1 (no body on a `GET`, no `/by-…` segment, required query parameters marked), 3.2 (no query parameter outside a `GET`, a bare list body only on a `/bulk` path), 3.4 (form bodies), 4a (a 200 answer with a schema), 6.2 (every path id is `{<snake>_id}`; one name per entity over all routes; 26 names), 6.3 (first tag is the camelCase first segment, a second tag only `mcp`; one router per file, one first segment per router). A second script checked that no literal route is declared after a `/{…}` route that would match it (0 found).
- **Reading**: the endpoints were read in seven groups of files by seven reader agents with one shared brief (the checklist, the exceptions, the readings of section 1): A 38 endpoints (agreements, annotation scaling, authentication, features, heartbeat, info, members, projects, users, virtual users), B 40 (annotations, codes, span groups), C 36 (classifiers, code frequencies, COTA, doc processing, document samples, experiments, keyword statistics, LLM assistant), D 40 (jobs, RAG, search-annotate, similarity search, statistics, tag recommendations), E 46 (folders, memos, project metadata, prompts, source documents, source document metadata), F 32 (perspectives, search, search views), G 29 (tags, timeline analyses, whiteboards, word frequencies). Each reader read the handler, the service and the CRUD it calls, and wrote evidence with `file:line` for every endpoint (appendix B).
- **Verified by the reviewer**: 22 rows were read again in the code: `PUT /authentication/register`, `GET /authentication/content`, `GET /authentication/oidc/login`, `GET /authentication/oidc/callback`, `POST /authentication/logout`, `POST /authentication/sync-session`, `GET /heartbeat`, `GET /info`, `PUT /span-annotations` (3.3), `GET /codes` (4c), `PATCH /codes/bulk` (2.4, N7), `PATCH /codes/{code_id}` (N7), `PUT /whiteboards/{whiteboard_id}/duplicate` (1), `GET /whiteboards/{whiteboard_id}/data` (N12), `POST /jobs/import` (N3), `POST /similarity-search/images` (N3), `POST /doc-processing/recompute` (N3), `POST /statistics/codes` (N6), `POST /memos/suggestion` (N3), `PATCH …/clusters/{cluster_id}` (N3), `POST /search/memos` (N4) and `POST /code-frequencies/occurrences`. All matched the readers, except the last: its answer holds `SourceDocumentRead` and `CodeRead`, so 4c is `NO` (N9), not `ok`. Also read: the four 409 exceptions of Q5, `ObjectHandleORM.attached_memos` and the six `memo_ids` properties of N9.
- **Cross-check by script**: every answer schema that holds a DTO with `memo_ids` was listed (51 endpoints); each has a 4c `NO` with N9, except the creates of codes and tags and `PUT /annotation-scaling/suggestions/confirm`, whose new rows have no memos. This found the one miss above.
- **Changed by the reviewer** (a reading of section 1 applied the same way to every group): 4a of the #987 routes and of the abort, retry, accept-labels, revert-labels and feature routes from `NO` or `?` to `ok` (section 2.3); 4b of the 409 routes from `NO` to `?` (Q5); 2.2 of the span group link delete from `NO` to `ok`, and its 2.5 to `?` (Q3); 2.3 of `GET /sentence-annotations/sentence-map` to `ok` (the owner decided the singular, `findings.md` 15) and of `POST /classifiers/dataset-statistics` to `ok` ("statistics" names several results); 6.1 of `/users/me` (`get_me`, `update_me`, `delete_me`) and `get_api_keys` to `ok` (no standard name fits a thing without id); 6.1 of `compute_agreement` from `?` to `NO` (the path noun is plural, as in `compute_code_frequencies`). The evidence in appendix B is the readers' text; where a cell there differs, this list holds.

## 8. What was not checked

- No request was sent, no server was started, no test was run. Status codes were read in the code, not triggered. The endless loop of N7, the Postgres `DataError`s, the Weaviate limits and the library errors (`transformers`, `pandas`, `authlib`) are read, not observed.
- `openapi.json` was compared with the source by count and paths only, not by its DTO schemas; the client was not regenerated.
- Not part of the rules and not checked: the websocket events and sync, the MCP exposure, the endpoint anatomy (`response_model`, `summary`, section blocks), the location of the body DTOs (`lint/check_endpoints.py`).
- Errors that no request input causes: a missing Elasticsearch index, an expired job in Redis, a job input that no longer unpickles, concurrency.
- The order of lists that the jobs compute inside their outputs (classifier metrics, training statistics).
- Of the 4,698 cells, the reader cells of the 239 rows that were not sampled were taken from the readers' evidence.

## Appendix A: the scripts

Run from the repository root.

```python
"""The endpoint list of frontend/src/openapi.json with the file and line of each
handler, compared with the route decorators of the backend."""
import ast, json, pathlib, re, sys

M = ("get", "put", "post", "patch", "delete")
spec = json.load(open("frontend/src/openapi.json"))


def ref(s):
    if not s:
        return "none"
    if "$ref" in s:
        return s["$ref"].split("/")[-1]
    if s.get("type") == "array":
        return "list[" + ref(s.get("items")) + "]"
    if "anyOf" in s:
        return " | ".join(ref(x) for x in s["anyOf"])
    if s.get("type") == "object" and "additionalProperties" in s:
        return "dict[" + ref(s["additionalProperties"]) + "]"
    return s.get("type", "?")


source = {}  # (METHOD, path) -> (file, line, handler)
for f in sorted(pathlib.Path("backend/src").rglob("*_endpoint.py")):
    tree, prefixes = ast.parse(f.read_text()), {}
    for n in tree.body:
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call):
            fn, kw = getattr(n.value.func, "id", None), {k.arg: k.value for k in n.value.keywords}
            if fn == "project_router":
                prefixes[n.targets[0].id] = "/projects/{project_id}" + n.value.args[0].value
            elif fn == "APIRouter":
                prefixes[n.targets[0].id] = kw["prefix"].value if "prefix" in kw else ""
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for d in n.decorator_list:
                if (isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute)
                        and d.func.attr in M and getattr(d.func.value, "id", None) in prefixes):
                    path = prefixes[d.func.value.id] + d.args[0].value
                    source[(d.func.attr.upper(), path)] = (str(f), d.lineno, n.name)

gen = pathlib.Path("backend/src/systems/job_system/job_endpoint.py")
gen_lines = {m.group(1): i + 1 for i, line in enumerate(gen.read_text().splitlines())
             if (m := re.search(r'name=f"(\w+\{job_type\}\w+)"', line))}

rows = []
for path, ops in spec["paths"].items():
    for m, op in ops.items():
        if m not in M:
            continue
        body = "none"
        if "requestBody" in op:
            kind, c = next(iter(op["requestBody"]["content"].items()))
            body = ref(c["schema"]) if kind == "application/json" else f"form ({ref(c['schema'])})"
        ok = op["responses"].get("200", {}).get("content", {})
        hit = source.get((m.upper(), path))
        if not hit:  # a generated job route
            jt = path.split("/jobs/")[1].split("/")[0].replace("-", "_")
            hit = (str(gen), gen_lines.get(op["operationId"].replace(jt, "{job_type}", 1), 0), op["operationId"])
        rows.append(dict(
            method=m.upper(), path=path, handler=op["operationId"], tags=op.get("tags", []),
            query=[{"name": p["name"], "required": p.get("required", False)}
                   for p in op.get("parameters", []) if p["in"] == "query"],
            body=body, answer=ref(next(iter(ok.values()))["schema"]) if ok else "no body",
            file=hit[0], line=hit[1]))

keys = {(r["method"], r["path"]) for r in rows}
print(len(rows), "operations;", len(source), "decorators;", len(keys - set(source)),
      "generated; in the source only:", sorted(set(source) - keys), file=sys.stderr)
json.dump(rows, sys.stdout, indent=1)
```

The script columns, per row `r` of that list (`segs` are the path segments after `/projects/{project_id}`, `ids` the `{…}` segments, `first` the first segment or `projects`):

```python
KEBAB, PARAM = re.compile(r"^[a-z]+(-[a-z]+)*$"), re.compile(r"^\{[a-z]+(_[a-z]+)*_id\}$")
camel = lambda s: s.split("-")[0] + "".join(x.capitalize() for x in s.split("-")[1:])
rule_2_1 = all(KEBAB.match(s) for s in segs if not s.startswith("{"))
rule_3_1 = r["method"] != "GET" or (r["body"] == "none" and not any(s.startswith("by-") for s in segs))
rule_3_2 = r["method"] == "GET" or (not r["query"] and (not r["body"].startswith("list[") or "bulk" in segs))
rule_3_4 = r["body"].startswith("form")
rule_4a = r["answer"] not in ("no body", "none")
rule_6_2 = all(PARAM.match(s) for s in ids)  # plus: one name per entity over all rows
rule_6_3 = r["tags"][0] == camel(first) and all(t == "mcp" for t in r["tags"][1:])
# plus, per endpoint file: one router, and one first segment over its routes
```

## Appendix B: evidence of the reading

The readers' notes per endpoint, with `file:line`. Their row numbers count within their group list; section 7 lists where the final cell differs.

<details>
<summary>Group A: reading rules</summary>

#### Evidence

Common facts used below: `project_router` checks the logged-in user (`get_current_user`, 403 `credentials_exception` from `core/auth/auth_exceptions.py:5`) and the membership (`authz_user.assert_in_project` -> `ForbiddenError` 403, `core/auth/authz_user.py:62-77`) and the feature if given (`FeatureDisabledError` 403) for every project route (`common/project_router.py:43-58`). `NoSuchElementError` is a `NotFoundError` -> 404 (`common/common_exceptions.py:6`, `repos/db/sql_exceptions.py:5`). `IntegrityError` -> 409 for unique/FK violations, else 500 (`bootstrap.py:398-418`). `ProjectCRUDBase.read_by_ids` reads within the project, keeps the order of `ids`, raises `NoSuchElementError` for a missing id (`repos/db/project_crud_base.py:76-92`, `repos/db/crud_base.py:227-239`). Pydantic body errors -> 422.

1. `POST ~/agreements`: `compute_agreement` (`modules/agreement/agreement_endpoint.py:16-29`) -> `AgreementService.compute_agreement` (`modules/agreement/agreement_service.py:97-131`): reads documents, codes, annotators and annotations; stores nothing. Errors: unknown document / code -> 404 (`crud_sdoc.read_by_ids` 248, `crud_code.read_by_ids` 278); an annotator that is no user of the project -> `AgreementAnnotatorsNotInProjectError` 400 (`agreement_service.py:260-271`, `agreement_exceptions.py:6-7`) -> NO, see below; 403, 422. The `assert` at 517 is not reachable from input (span annotations always carry a token range, 400). Order: `code_scores` in request order (577-582), `confusion_matrix_code_ids` request order + null (557), `segments` by request document order (341) then sorted unique unit keys (346), `reference_code_ids`/`compared_code_ids` by request code order (489-494), TP/FN/FP lists derived in that order (66-75), annotation ids sorted (495-496). `reference_user_id`/`compared_user_id` (`agreement_dto.py:14-19`) are filters (whose annotations are compared), not an acting user. 6.1: `compute_agreement` vs path noun `agreements` (see `?`).
2. `POST ~/agreements/export`: `export` (`agreement_endpoint.py:32-43`) -> `export_counts` (`agreement_service.py:133-220`): writes a temporary CSV with `crud_export_file.write` (214-219), answers its URL (220). Same validation and the same 400 for annotators (150-152) -> NO. The answer is a string, no list.
3. `POST ~/agreements/segment-texts`: `compute_segment_texts` (`agreement_endpoint.py:46-59`) -> `read_segment_texts` (`agreement_service.py:222-242`): reads only. Unknown document -> 404 (233 -> 248); out-of-range begin/end only slice (240), no error; 403, 422. Order: the order of `ranges` (239-242). Plural noun for a list: ok.
4. `POST ~/annotation-scaling/suggestions`: `compute_suggestions` (`modules/annoscaling/annoscaling_endpoint.py:63-84`) -> `AnnoScalingService.suggest` (`annoscaling_service.py:174-229`): reads annotations (SQL 247-265), sentences and Weaviate neighbours; stores nothing. Acting user: `user_ids=[authz_user.user.id]` (endpoint 80). Codes of another project only match nothing (filter at 258-261). Errors: 403 (feature `ANNOTATION_SCALING`), 422; a positive sentence missing in Weaviate -> `WeaviateObjectUUIDNotFoundException` 404 (`repos/vector/embedding_crud_base.py:373-374`, `repos/vector/weaviate_exceptions.py:40`), which comes from stored data, not input. `top_k` (`annoscaling_dto.py:7`) has no bound and goes to Weaviate as `limit` (`embedding_crud_base.py:376-380`): see `?`. Order: score descending (158), ties in the stable order of the unique `(sdoc_id, sentence_id)` sort and dedupe (128-129): complete.
5. `PUT ~/annotation-scaling/suggestions/confirm`: `confirm_suggestions` (`annoscaling_endpoint.py:27-57`) -> `confirm_suggestions` (`annoscaling_service.py:35-90`) -> `SpanAnnotationService.create_multi` (`core/annotation/span_annotation_service.py:56-142`): creates span annotations of the logged-in user (`user_id=authz_user.user.id`, endpoint 45). Errors: document (data) not in project -> 404 (`crud_sdoc_data.read_by_ids`, service 47); sentence out of range -> `SentenceIndexOutOfRangeError` 400 (54-55, 72-73; `annoscaling_exceptions.py:6`); `code_id`/`reject_code_id` of another project -> composite FK -> 409; 403, 422. Answers the created annotations in the order accept, then reject, each in request order (52-86), kept by `create_multi` ("in the order of create_dtos", 79-80) and `_to_read_dtos` -> `read_by_ids` (215-224). 6.1: see `?`.
6. `GET /authentication/content`: `auth_content` (`core/auth/auth_endpoint.py:92-108`): reads the cookie user and checks membership of the project of `X-Original-URI`; stores nothing. Errors: no/invalid cookie -> 403 (`common/dependencies.py:96-98`, `resolve_user` 50/57/66-77), API key expired -> 401 (`dependencies.py:53`), no project path / not a member -> `ForbiddenError` 403 (107-108). Answers `None` (`response_model=None`, comment 103 "returns None on purpose") -> 4a NO. 2.3 and 6.1: see `?`.
7. `POST /authentication/login`: `login` (`auth_endpoint.py:184-226`): authenticates (`AuthService.authenticate`, `core/auth/auth_service.py:14-30`), creates a refresh token row (207-209), sets the cookie; method/form are the kept exception. Errors: wrong email/password/virtual user -> `credentials_exception` 403 (203-204); 422 for a malformed form. Answers `UserAuthorizationHeaderData`.
8. `POST /authentication/logout`: `logout` (`auth_endpoint.py:229-242`): revokes the refresh token (`crud_refresh_token.revoke`, `core/auth/refresh_token_crud.py:77-82`), deletes the cookie. Errors: unknown/expired/revoked token -> 403 (`refresh_token_crud.py:32`, `52`). Answers `None` (`response_model=None`, 231) -> 4a NO.
9. `GET /authentication/oidc/callback`: `oidc_callback` (`auth_endpoint.py:125-178`): `authenticate_oidc` (`core/auth/oauth_service.py:59-107`) reads or creates the user (94-96), then a refresh token row is created (145-147); a GET that stores, which the kept exception covers (the redirect URI registered at the identity provider). Answers 200 with an HTML page that posts the tokens to the opener (161-178). Errors: `except Exception` -> 401 for every failure (136-141): see NO.
10. `GET /authentication/oidc/login`: `oidc_login` (`auth_endpoint.py:111-122`) -> `OAuthService.login` (`oauth_service.py:55-57`): `authorize_redirect` keeps the OAuth state in the session cookie, no data store. Answers a redirect to the provider, not 200 with a body -> 4a NO. Errors: `except Exception` -> 400 for everything (121-122), also OIDC disabled (`OIDCNotEnabledError`, 111) and unknown provider (`OIDCProviderNotFoundError`, 114): see NO.
11. `POST /authentication/refresh-access`: `refresh_access` (`auth_endpoint.py:245-281`): revokes the token, deletes old tokens (`refresh_token_crud.py:58-73`), creates a new one (262-264), sets the cookie. Errors: invalid token -> 403 (`refresh_token_crud.py:32`, `52`). Answers `UserAuthorizationHeaderData`. Side finding (no rule cell): on reuse of a revoked token, `read_and_verify` executes "revoke all tokens of the user" (46-51) and then raises (52); the request transaction rolls back on every exception (`repos/db/sql_repo.py:126-129`), so that revocation is never committed.
12. `PUT /authentication/register`: `register` (`auth_endpoint.py:57-86`): `crud_user.create` (79) creates the user (password hashed, `core/user/user_crud.py:23-35`), sends a welcome mail. Errors: existing email -> `HTTPException(400)` (73-77) although the email is unique (`core/user/user_orm.py:27`) -> 4b NO; a race ends in `IntegrityError` 409; invalid email -> 422 (`EmailStr`, `user_dto.py:11`).
13. `POST /authentication/sync-session`: `sync_session` (`auth_endpoint.py:284-306`): sets the bearer token as cookie, stores nothing. Answers `None` (286) -> 4a NO. Errors: 403 (`get_current_user`), token without `exp` -> `TokenWithoutExpiryError` 403 (296-297, `auth_exceptions.py:18`). An API key (`dats_…`) passes `get_current_user` (`dependencies.py:45-62`), then `decode_jwt` (294) re-raises the `jwt` decode error unmapped (`core/auth/security.py:90-101`) -> 500 -> 4b NO.
14. `GET ~/features`: `get_by_project` (`systems/feature_system/feature_endpoint.py:20-30`) -> `read_project_features` (`feature_service.py:107-148`): reads only. 403 only. Order: `registry.declarations()` sorted by area position, then title (`feature_registry.py:81-87`); the 12 registered titles are distinct (`*_feature.py` `title=`), so the values do not tie (uniqueness is not enforced by the registry).
15. `POST ~/features/{feature}/complete`: `complete` (`feature_endpoint.py:83-101`) -> `complete_feature` (`feature_service.py:207-231`) -> `ArtefactService.compute` (`systems/artefact_system/artefact_service.py:90-121`): stores a pending artefact computation (115-120) and starts the job `artefact_computation` (121): a verb that starts a job. Errors: unknown feature -> `FeatureNotFoundError` 404 (`feature_service.py:75-78`, `feature_exceptions.py:47`); status not partly available -> `FeatureActionNotAllowedError` 409 (`feature_service.py:170-176`, `feature_exceptions.py:28-29`) -> 4b NO; 403, 422. Answers `project.enabled_features` (101), which Complete does not change. Order: the stored array, written sorted by every code path (`feature_service.py:265`, `project_service.py:52`, `add_features` 255); exception: projects last written by migration `f0bfbe883d73` keep its unsorted list (`migrations/alembic/versions/f0bfbe883d73_add_project_enabled_features.py:27-38,50`), which Complete returns unchanged (still a defined stored order).
16. `PATCH ~/features/{feature}/disable`: `disable` (`feature_endpoint.py:59-77`) -> `disable_feature` (`feature_service.py:233-246`): stores `enabled_features` (243-245, sorted at 265). Errors: 404 unknown feature, 409 `FeatureActionNotAllowedError` for a disabled/computing feature (241-242) -> 4b NO; 403. Emits `PROJECT_UPDATED` with the `ProjectRead` (55/76) but answers `list[str]` (77): see `?` (4a). Order: sorted at 265.
17. `PATCH ~/features/{feature}/enable`: `enable` (`feature_endpoint.py:36-56`) -> `enable_feature` (`feature_service.py:180-205`): stores `enabled_features` (195-197), sets the feature up (198) and, second effect, starts the artefact computation job (199-204 -> `artefact_service.py:121`). Errors: 404, 409 for a non-disabled feature (192-194) -> 4b NO; 403, 422. Answers `list[str]` while it emits the project: see `?`. Order: sorted at 265.
18. `GET /heartbeat`: `heartbeat` (`core/info/heartbeat_endpoint.py:10-12`): answers `true`, no user, no errors. Handler name has no verb: NO.
19. `GET /info`: `get_info` (`core/info/info_endpoint.py:18-28`): reads the config; public. List `oidc_provider_names` in the order of the config list `conf.auth.oidc` (27): defined.
20. `GET /info/features`: `get_features` (`info_endpoint.py:43-50`) -> `FeatureService.read_all` (`feature_service.py:49-69`): features by area and title (`feature_registry.py:85-87`), each `artefacts` list sorted by title (63-65; the artefact titles are distinct). Needs a logged-in user (403).
21. `GET /info/llms`: `get_llms` (`info_endpoint.py:33-40`) -> `LLMRepo.get_available_llms` -> `_fetch_available_models` (`repos/llm_repo.py:136-146`): `[model.id for model in conn.models.list().data]`, no sort: the order of the provider's answer -> 4c NO. Not connected -> `RuntimeError` 500 (144), a server state, not input.
22. `GET ~/members`: `get_by_project` (`core/user/members_endpoint.py:54-66`) -> `crud_user.read_by_project` (`user_crud.py:59-79`): members, then virtual users, each by id (77): complete. The membership link lives under the project; the user's side reads it as `GET /users/me/projects` (row 35).
23. `PUT ~/members`: `create` (`members_endpoint.py:21-48`): reads the user by email (33, unknown -> 404 `user_crud.py:149-150`), rejects a virtual user (`InvalidError` 400, 35-36, `auth_exceptions.py:27`), adds the link row (`project_crud.py:83-93`); an existing member -> duplicate PK of `ProjectUserLinkTable` (`project_orm.py:175-187`) -> 409. Answers `ProjectUserLinks` with all users of the project (40-46), not the added member -> 4a NO. Users ordered by `user_crud.py:77`. Email in the body: `EXC:members-email`.
24. `DELETE ~/members/{user_id}`: `delete_by_id` (`members_endpoint.py:72-95`) -> `crud_project.dissociate_user` (`project_crud.py:95-107`): removes the link; a user that is no member of this project -> 404 (100-102). `user_id` is the id of the member (the item), not an acting user. Answers all remaining users (87-93), not the removed one -> 4a NO (#987). Order `user_crud.py:77`.
25. `PUT /projects`: `create` (`core/project/project_endpoint.py:26-42`, second router = `EXC:projects-router`, which concerns the router, not these cells) -> `ProjectService.create_project` (`project_service.py:39-86`): creates the project, links the system user and the creator (58-62), metadata, prompts, ES index, Weaviate tenants. Errors: unknown feature name -> 404 (47, `feature_service.py:75-78`); 422. `enabled_features` sorted (52).
26. `DELETE ~`: `delete_by_id` (`project_endpoint.py:84-100`) -> `delete_project` (`project_service.py:88-107`): deletes the row (cascade), files, ES index, tenants, jobs (cleanup, no job route). Answers the deleted `ProjectRead` snapshot (90). Errors: 403 (unknown project = not a member, `project_router.py:48`), FK -> 409.
27. `GET ~`: `get_by_id` (`project_endpoint.py:48-55`) -> `crud_project.read`. An unknown project id answers 403 from the membership check before the read (`project_router.py:48`); the router documents this design. `enabled_features` is the stored array (see row 15 on migrated projects).
28. `PATCH ~`: `update_by_id` (`project_endpoint.py:61-78`) -> `crud_project.update` (title, description). Empty body or explicit null -> 422 (`repos/db/dto_base.py:22-40`, `project_dto.py:25-32`); 403.
29. `DELETE /users/me`: `delete_me` (`core/user/me_endpoint.py:73-94`) -> `crud_user.delete` (91) of the logged-in user; answers the deleted user. FK -> 409. 6.1: see `?`.
30. `GET /users/me`: `get_me` (`me_endpoint.py:22-28`): the logged-in user. 403 without login. 6.1: see `?`.
31. `PATCH /users/me`: `update_me` (`me_endpoint.py:50-67`) -> `crud_user.update` (62; password hashed, `user_crud.py:175-190`); answers the updated user. Errors: duplicate email -> unique `user_orm.py:27` -> 409; empty body / null -> 422. 6.1: see `?`.
32. `GET /users/me/api-keys`: `get_api_keys` (`core/auth/api_key_endpoint.py:75-88`) -> `crud_api_key.read_by_user` ordered by id (`api_key_crud.py:20-29`, order 25). 6.1: see `?`.
33. `PUT /users/me/api-keys`: `create_api_key` (`api_key_endpoint.py:29-69`) -> `crud_api_key.create` (44-54) for the logged-in user; answers the created key with the raw key once. 422 for an unknown `expires_in`. 6.1: main thing of the file named with its entity -> NO.
34. `DELETE /users/me/api-keys/{api_key_id}`: `delete_api_key` (`api_key_endpoint.py:94-117`): a key of another user or unknown -> 404 (106-112), then deletes (114); answers the deleted key. 6.1 -> NO.
35. `GET /users/me/projects`: `get_projects` (`me_endpoint.py:31-44`) -> `crud_project.read_by_user` ordered by id (`project_crud.py:17-35`, order 33). The other side of the membership link.
36. `PUT ~/virtual-users`: `create` (`core/user/virtual_users_endpoint.py:18-35`) -> `crud_user.create_virtual_user` (`user_crud.py:37-55`). Duplicate name -> `UC_virtual_user_name_unique_per_project` (`user_orm.py:98-102`) -> 409; empty name -> 422 (`user_dto.py:75-77`).
37. `DELETE ~/virtual-users/{virtual_user_id}`: `delete_by_id` (`virtual_users_endpoint.py:69-90`): reads the virtual user within the project (86, `user_crud.py:121-139` -> 404 for any other user), deletes it (88); the virtual user of an experiment run -> FK -> 409 (summary 72-75, `bootstrap.py:398-402`). Answers the deleted user.
38. `PATCH ~/virtual-users/{virtual_user_id}`: `update_by_id` (`virtual_users_endpoint.py:41-63`): reads within the project (54, 404), email/password -> `InvalidError` 400 (56-57), updates (60); duplicate name -> 409; empty body -> 422.

</details>

<details>
<summary>Group B: reading rules check (annotations, codes, span groups)</summary>

#### Evidence per endpoint

Shared facts the bullets refer to:

- **memo_ids (4c)**: every `*Read` of the bbox, sentence and span annotations and of the codes has `memo_ids: list[int]`, built by `[memo.id for memo in self.object_handle.attached_memos]` (`core/annotation/bbox_annotation_orm.py:137-140`, `core/annotation/sentence_annotation_orm.py:135-138`, `core/annotation/span_annotation_orm.py:166-169`, `core/code/code_orm.py:118-121`). The relationship `ObjectHandleORM.attached_memos` has no `order_by` (`core/memo/object_handle_orm.py:47-53`), and the selectin load of the CRUDs (`_load_options`, e.g. `core/annotation/bbox_annotation_crud.py:198-205`) adds none: the order of `memo_ids` is left to the database. `SpanAnnotationRead.group_ids` is sorted (`core/annotation/span_annotation_orm.py:161-163`), so only `memo_ids` fails.
- **read_by_ids / update_multi**: `ProjectCRUDBase.read_by_ids` returns the rows in the order of `ids` and raises `NoSuchElementError` (404) for a missing id (`repos/db/project_crud_base.py:76-92`, `repos/db/crud_base.py:227-239`). `update_multi` raises `DuplicateIdsError` (400) for a repeated id (`repos/db/crud_base.py:342-361`), 404 for a missing one, and returns in the order of `ids` (`repos/db/crud_base.py:263-287`); the flush there turns a foreign `code_id`/`parent_id` into an FK violation (409).
- **Annotation create**: `assert_can_annotate_as` (`core/auth/authz_user.py:42-60`) allows `user_id` None/own id or a virtual user of the project, else 403. `read_annotation_sources` raises `AnnotationSourceError` (400) for a source of another document and silently skips a copy whose source does not exist (`core/annotation/annotation_source_utils.py:68-121`, skip at :114-115). `crud_adoc.exists_or_create_multi` creates the annotation documents; a document of another project fails at the composite FK (409) or raises `AnnotationDocumentOfAnotherProjectError` (409) (`core/annotation/annotation_document_crud.py:100-178`). A `code_id` of another project fails at `FK_*_code_id` (409).

Bullets:

- `GET /bbox-annotations`: `get_by_project` (`core/annotation/bbox_annotation_endpoint.py:48-67`) reads `crud_bbox_anno.read_by_user` (`core/annotation/bbox_annotation_crud.py:105-144`), stores nothing. `user_id` required filter (EXC:required-filter is a 3.1 matter; for 3.3 it is a filter). Errors: 403, 422. Order: `order_by(self.model.id)` (`bbox_annotation_crud.py:144`); inner `memo_ids` unordered → 4c NO.
- `PUT /bbox-annotations`: `create` (`bbox_annotation_endpoint.py:23-42`) guards the optional body `user_id` with `assert_can_annotate_as` (`:36`), then `BBoxAnnotationService.create` → `create_multi` (`core/annotation/bbox_annotation_service.py:28-53`, `:55-140`) inserts the row via `crud_bbox_anno.create_multi` (`bbox_annotation_crud.py:23-40`). Errors: 403 (user), 404 (source annotation missing, `bbox_annotation_service.py:48`), 400 (`AnnotationSourceError`), 409 (code/sdoc FK, adoc of other project), 422. 4b `?`: `BBoxAnnotationCreate` (`core/annotation/bbox_annotation_dto.py:38-51`) has no `ge=0` and no `x_min <= x_max` check, which `BBoxAnnotationUpdate` enforces (`:62-112`), so a create stores such a box with 200. Answer `BBoxAnnotationRead` with `memo_ids` (copied memos of a source) → 4c NO.
- `DELETE /bbox-annotations/bulk`: `delete_bulk` (`bbox_annotation_endpoint.py:133-152`) → `delete_multi` (`bbox_annotation_service.py:186-211`): snapshot via `read_by_ids` (`:203`, 404 for any unknown id), then `crud_bbox_anno.delete_multi` (`:209`, `bbox_annotation_crud.py:171-178`). Answers the deleted annotations in the order of the request (`read_by_ids`, `crud_base.py:232-237`). Errors: 403, 404, 422. 4c NO (memo_ids).
- `PATCH /bbox-annotations/bulk`: `update_bulk` (`bbox_annotation_endpoint.py:88-107`) → `update_multi` (`bbox_annotation_service.py:142-170`) → `crud_bbox_anno.update_multi` (`bbox_annotation_crud.py:148-167`) changes `code_id`. Order of the request: `update_multi` order of ids and `_to_read_dtos` via `read_by_ids` (`bbox_annotation_service.py:213-222`). Errors: 400 (duplicate ids), 404, 409 (code FK), 422. 4c NO.
- `DELETE /bbox-annotations/{bbox_annotation_id}`: `delete_by_id` (`bbox_annotation_endpoint.py:155-171`) uses `delete_multi([id])[0]`; the snapshot `read_by_ids` raises 404 first, so `[0]` cannot fail. Answers the deleted annotation. 4c NO.
- `GET /bbox-annotations/{bbox_annotation_id}`: `get_by_id` (`bbox_annotation_endpoint.py:70-82`), `crud_bbox_anno.read(project_id, id)` (`project_crud_base.py:73-74`) → 404. 4c NO.
- `PATCH /bbox-annotations/{bbox_annotation_id}`: `update_by_id` (`bbox_annotation_endpoint.py:110-127`) → `BBoxAnnotationService.update` (`bbox_annotation_service.py:172-184`) → `crud_bbox_anno.update`. Errors: 404, 409 (code FK), 422 (resize fields, `bbox_annotation_dto.py:83-114`; empty body, `dto_base.py:30-31`). 4c NO.
- `GET /codes`: `get_by_project` (`core/code/code_endpoint.py:37-48`) → `crud_code.read_by_project` (`core/code/code_crud.py:82-97`), `order_by(id)` at `:95`. Errors: 403. 4c NO (memo_ids, `code_orm.py:118-121`).
- `PUT /codes`: `create` (`code_endpoint.py:16-31`) → `crud_code.create` (`project_crud_base.py:40-69`). Errors: 409 (unique name `UC_code_name_unique_per_project`, `code_orm.py:104-108`; parent FK `FK_code_parent_id`, `:109-114`), 422. 4c ok: a new code has no object handle, so `memo_ids` is always `[]`.
- `PATCH /codes/bulk`: `update_bulk` (`code_endpoint.py:69-95`) → `crud_code.update_multi` (`code_crud.py:170-196`), which also enables/disables descendants and enables ancestors. Order of the request (`code_crud.py:178-196` returns `codes` from `super().update_multi`). Errors: 400 (duplicate ids), 404, 409 (name unique, parent FK), 422. 4b NO: `parent_id` set to the code itself or a descendant is not rejected (no check in `code_crud.py`/`code_dto.py`); with `enabled: true` in the same item the ancestor loop `while parent is not None` (`code_crud.py:192-194`) never ends (the request hangs), without it a cycle is stored with 200. 4c NO.
- `DELETE /codes/{code_id}`: `delete_by_id` (`code_endpoint.py:120-136`) reads (404), snapshots, `crud_code.delete`; children cascade (`code_orm.py:109-114`). Answers the deleted code. Errors: 403, 404, 409 (any NO ACTION FK on a code). 4c NO.
- `GET /codes/{code_id}`: `get_by_id` (`code_endpoint.py:51-63`), `crud_code.read` → 404. 4c NO.
- `PATCH /codes/{code_id}`: `update_by_id` (`code_endpoint.py:98-114`) → `crud_code.update` → `update_multi` (`code_crud.py:170-196`). Errors: 404, 409, 422. 4b NO: same cycle hole as row 10. 4c NO.
- `GET /sentence-annotations`: `get_by_project` (`core/annotation/sentence_annotation_endpoint.py:84-103`) → `crud_sentence_anno.read_by_user` (`core/annotation/sentence_annotation_crud.py:107-146`), `order_by(id)` at `:146`. Errors: 403, 422. 4c NO.
- `PUT /sentence-annotations`: `create` (`sentence_annotation_endpoint.py:25-49`), `assert_can_annotate_as` at `:38`; `SentenceAnnotationService.create` (`core/annotation/sentence_annotation_service.py:31-56`) → `create_multi` (`:58-141`). Errors: 403, 404 (`:51`), 400, 409, 422 (start > end, `sentence_annotation_dto.py:52-57`). 4b `?`: `SentenceAnnotationCreate` (`sentence_annotation_dto.py:40-62`) has no `ge=0` that `SentenceAnnotationUpdate` has (`:75`, `:80`), and no route checks the ids against the document's sentences, so a negative or out-of-range sentence is stored with 200 (`read_by_sentence` later only logs it, `sentence_annotation_service.py:225-229`). 4c NO.
- `DELETE /sentence-annotations/bulk`: `delete_bulk` (`sentence_annotation_endpoint.py:196-215`) → `delete_multi` (`sentence_annotation_service.py:234-259`): snapshot `read_by_ids` (`:251`, 404), delete (`:257`). Request order (`read_by_ids`). 4c NO.
- `PATCH /sentence-annotations/bulk`: `update_bulk` (`sentence_annotation_endpoint.py:146-165`) → `update_multi` (`sentence_annotation_service.py:143-171`). Request order via `_to_read_dtos` (`:261-270`). Errors: 400, 404, 409, 422. 4c NO.
- `PUT /sentence-annotations/bulk`: `create_bulk` (`sentence_annotation_endpoint.py:52-78`) checks every distinct body `user_id` (`:65-66`), `create_multi` (`sentence_annotation_service.py:58-141`) creates in the order of the request, without the skipped copies (`annotation_source_utils.py:114-115`). Errors: 403, 400, 409, 422. 4b `?`: as row 15, plus a `source_annotation_id` that does not exist is skipped silently with 200 while the single create answers 404 for it. 4c NO.
- `POST /sentence-annotations/counts`: `count` (`sentence_annotation_endpoint.py:242-262`) → `count_by_codes_and_sdocs_and_user` (`sentence_annotation_crud.py:246-274`), stores nothing. Body `AnnotationCountRequest.user_id` is a filter (`core/annotation/annotation_document_dto.py:28-31`). Answer `dict[int, int]`, one count per code → plural noun ok. Errors: 403, 422 (ids of another project match nothing). 4c n/a (a map, no list).
- `GET /sentence-annotations/sentence-map`: `get_sentence_map` (`sentence_annotation_endpoint.py:106-123`) → `read_by_sentence` (`sentence_annotation_service.py:192-232`), stores nothing. 404 if the document has no text data in the project (`crud_sdoc_data.read`, `:212`). Map keys built from `range(len(sentences))` (`:213-215`), each list in `read_by_user` order (`sentence_annotation_crud.py:146`); inner `memo_ids` unordered → 4c NO. 2.3 `?`, see below.
- `DELETE /sentence-annotations/{sentence_annotation_id}`: `delete_by_id` (`sentence_annotation_endpoint.py:218-236`), `delete_multi([id])[0]`, 404 from the snapshot. 4c NO.
- `GET /sentence-annotations/{sentence_annotation_id}`: `get_by_id` (`sentence_annotation_endpoint.py:126-140`), `crud_sentence_anno.read` → 404. 4c NO.
- `PATCH /sentence-annotations/{sentence_annotation_id}`: `update_by_id` (`sentence_annotation_endpoint.py:168-190`) → `update` (`sentence_annotation_service.py:173-190`). Errors: 404, 409, 422 (`sentence_annotation_dto.py:85-107`). 4c NO.
- `GET /span-annotations`: `get_by_project` (`core/annotation/span_annotation_endpoint.py:76-95`) → `crud_span_anno.read_by_user` (`core/annotation/span_annotation_crud.py:165-204`), `order_by(id)` at `:204`; `group_ids` sorted, `memo_ids` not → 4c NO.
- `PUT /span-annotations`: `create` (`span_annotation_endpoint.py:25-44`), `assert_can_annotate_as` at `:38`; `SpanAnnotationService.create` (`core/annotation/span_annotation_service.py:29-54`) → `create_multi` (`:56-142`) → `crud_span_anno.create_multi` (`span_annotation_crud.py:29-77`, also creates the span text). Errors: 403, 404 (`span_annotation_service.py:49`), 400 (`AnnotationSourceError`; `EmptySpanAnnotationError`, `span_annotation_crud.py:41`, `:433-441`), 409, 422. 4b `?`: `SpanAnnotationCreate` (`span_annotation_dto.py:39-53`) lacks the `ge=0` of `SpanAnnotationUpdate` (`:66-81`), so a negative `begin`/`begin_token` (with `begin < end`) is stored with 200. 4c NO.
- `DELETE /span-annotations/bulk`: `delete_bulk` (`span_annotation_endpoint.py:161-180`) → `delete_multi` (`span_annotation_service.py:188-213`): snapshot `read_by_ids` (`:205`, 404), delete (`:211`). Answer `list[SpanAnnotationDeleted]` in request order; `SpanAnnotationDeleted` has no list (`span_annotation_dto.py:162-170`) → 4c ok.
- `PATCH /span-annotations/bulk`: `update_bulk` (`span_annotation_endpoint.py:116-135`) → `update_multi` (`span_annotation_service.py:144-172`) → `crud_span_anno.update_multi` (`span_annotation_crud.py:237-286`). Request order via `_to_read_dtos` (`span_annotation_service.py:215-224`). Errors: 400, 404, 409, 422. 4c NO.
- `PUT /span-annotations/bulk`: `create_bulk` (`span_annotation_endpoint.py:47-70`), user checks `:60-61`, `create_multi` keeps the request order without skipped copies. Errors: 403, 400, 409, 422. 4b `?`: as row 25, plus the silent skip of a missing source (single create: 404). 4c NO.
- `POST /span-annotations/counts`: `count` (`span_annotation_endpoint.py:205-225`) → `count_by_codes_and_sdocs_and_user` (`span_annotation_crud.py:403-431`). Body `user_id` is a filter. Errors: 403, 422. 4c n/a.
- `DELETE /span-annotations/{span_annotation_id}`: `delete_by_id` (`span_annotation_endpoint.py:183-199`), snapshot 404, answers `SpanAnnotationDeleted` (no list) → 4c n/a.
- `GET /span-annotations/{span_annotation_id}`: `get_by_id` (`span_annotation_endpoint.py:98-110`), `crud_span_anno.read` → 404. 4c NO.
- `PATCH /span-annotations/{span_annotation_id}`: `update_by_id` (`span_annotation_endpoint.py:138-155`) → `update` (`span_annotation_service.py:174-186`) → `update_multi` (`span_annotation_crud.py:237-286`, resize check `:253`, new span text `:270-277`). Errors: 404, 400 (`EmptySpanAnnotationError`), 409, 422 (`span_annotation_dto.py:90-128`). 4c NO.
- `GET /span-groups`: `get_by_project` (`core/annotation/span_group_endpoint.py:69-91`) → `read_with_annotations_by_user` (`core/annotation/span_group_service.py:80-134`) → `crud_span_group.read_by_user` (`core/annotation/span_group_crud.py:27-71`, `order_by(id)` at `:71`; other-side filter `span_annotation_id` at `:61-70`), members per group by `order_by(span_annotation_id)` (`span_group_crud.py:110`). `user_id` required filter. Errors: 403, 422. 4c NO (inner `SpanAnnotationRead.memo_ids`).
- `PUT /span-groups`: `create` (`span_group_endpoint.py:25-42`) → `SpanGroupService.create` (`span_group_service.py:23-51`): `crud_adoc.exists_or_create` for the logged-in user (`:39`), `crud_span_group.create` (`:44`). No `user_id` in `SpanGroupCreate` (`core/annotation/span_group_dto.py:22-23`). Errors: 403, 409 (sdoc FK / adoc of other project), 422. `SpanGroupRead` has no list → 4c n/a.
- `DELETE /span-groups/{span_group_id}`: `delete_by_id` (`span_group_endpoint.py:152-167`) → `crud_span_group.delete` (`project_crud_base.py:151-154`: read 404, delete); links cascade (`core/annotation/span_group_orm.py:111-116`). Answers the deleted group (validated after the delete from the loaded object). 4c n/a.
- `GET /span-groups/{span_group_id}`: `get_by_id` (`span_group_endpoint.py:94-106`), `crud_span_group.read` → 404. 4c n/a.
- `PATCH /span-groups/{span_group_id}`: `update_by_id` (`span_group_endpoint.py:128-146`) → `crud_span_group.update` → 404, 422 (null name, `span_group_dto.py:29`). 4c n/a.
- `GET /span-groups/{span_group_id}/span-annotations`: `get_span_annotations` (`span_group_endpoint.py:109-122`) → `read_annotations` (`span_group_service.py:53-78`): `exists(..., raise_error=True)` → 404 (`:69`), ids ordered by `span_annotation_id` (`span_group_crud.py:110`), `read_by_ids` keeps that order. 4c NO (memo_ids).
- `DELETE /span-groups/{span_group_id}/span-annotations/{span_annotation_id}`: `remove_span_annotation` (`span_group_endpoint.py:170-188`) → `crud_span_anno.remove_from_span_group` (`span_annotation_crud.py:385-401`): reads the span annotation (404, `:388`), checks the group (404, `:389-391`), deletes the link row (`:392-398`) without checking that a row was deleted. Answers the span annotation (its `group_ids` without the group). 2.2 NO (#987), see below. 4c NO.
- `PUT /span-groups/{span_group_id}/span-annotations/{span_annotation_id}`: `add_span_annotation` (`span_group_endpoint.py:45-63`) → `crud_span_anno.add_to_span_group` (`span_annotation_crud.py:367-383`): reads the span annotation (404, `:370`), checks the group (404, `:371-373`), inserts the link (`:374-380`); an existing link violates the link PK (`span_group_orm.py:99-104`) → 409. Answers the span annotation. 4b `?`, see below. 4c NO.

</details>

<details>
<summary>Group C: reading rules check (36 endpoints)</summary>

#### Evidence per endpoint

- `GET /classifiers`: `classifier_endpoint.py:49-60` → `crud_classifier.read_by_project` (`classifier_crud.py:49-64`), stores nothing. Errors: only 403. Order: top level `ORDER BY id` (`classifier_crud.py:62`). The nested lists of `ClassifierRead` have no order: `evaluations` is a relationship without `order_by` (`classifier_orm.py:50-56`), and `class_ids` is built from `tags`/`codes` relationships without `order_by` (`classifier_orm.py:70-79`, property `:86-90`). `train_loss`/`train_data_stats` are JSON lists returned in stored order.
- `POST /classifiers/dataset-statistics`: `classifier_endpoint.py:112-132` → `ClassifierService.get_model_service` (`classifier_service.py:36-45`) → `compute_dataset_statistics` of the doc service (`doc_class_model_service.py:420-505`), the sentence service (`sent_class_model_service.py:456-564`) or the span service (`span_class_model_service.py:589-688`). It builds the dataset in memory and stores nothing. Errors: `class_ids` are read with `crud_tag.read_by_ids`/`crud_code.read_by_ids` (`model_utils.py:213,234`) → 404. `tag_ids`/`user_ids` are filters (an unknown id matches nothing). **For a span model, `AutoTokenizer.from_pretrained(base_model_name)` (`span_class_model_service.py:610`) raises an unmapped `OSError` → 500 for an unknown model name.** The service does not call `check_hf_model_exists` here, which training does (`:715-716`). Order: `classes` in the order of `class_ids` (the `read_by_ids` order, `project_crud_base.py:76-92`). `problematic_sdocs` is sorted by (percentage, sdoc_id, labeled, total) (`doc_class_model_service.py:469`, `sent_class_model_service.py:525`, `span_class_model_service.py:663`). Rows that tie on all four keys are identical. `unannotated_sdocs` is sorted (`doc_class_model_service.py:629`, `sent_class_model_service.py:681`, `span_class_model_service.py:474`). 2.3: see the open questions (one object, plural noun).
- `GET /classifiers/info`: `classifier_endpoint.py:26-46` builds `ClassifierInfo` from `conf`, with no DB and nothing stored. Errors: only 403. Order: `transformer_models` and `embedding_models` come in config order (`:35-42`).
- `DELETE /classifiers/{classifier_id}`: `classifier_endpoint.py:90-106` → `ClassifierService.delete_classifier_by_id` (`classifier_service.py:53-66`). It reads within the project (404) and snapshots the read DTO. Then `crud_classifier.delete` and, as a second effect, deletes the classifier's files (`FileCRUDBase.delete_by_owner`, `:62-64`). Answers the deleted classifier. Order: the same unordered `evaluations`/`class_ids` as row 1.
- `PATCH /classifiers/{classifier_id}`: `classifier_endpoint.py:66-84` → `crud_classifier.update` (`project_crud_base.py:112-147`, 404). `ClassifierUpdate` rejects an empty body or a null name during parsing (`classifier_dto.py:249-253`, `dto_base.py:22-40`) → 422. A duplicate name hits `UC_unique_name_in_project` (`classifier_orm.py:83`) → 409. Order: the same unordered nested lists as row 1.
- `POST /code-frequencies`: `code_frequency_endpoint.py:17-35` → `CodeFrequencyService.compute_code_frequencies` (`code_frequency_service.py:25-127`), read-only aggregate queries. `user_ids` filters the annotation documents and is not an acting user. Errors: only 403/422. Unknown `code_ids` are not read, so they answer a 0 count (filter reading). Order: one result per requested code, in request order (`:115`).
- `POST /code-frequencies/occurrences`: `code_frequency_endpoint.py:38-56` → `compute_code_occurrences` (`code_frequency_service.py:129-305`), read-only. Errors: only 403/422. An unknown `code_id` is a filter and matches nothing. Order: span rows `ORDER BY sdoc.id, code.id, text` (`:178`), sentence rows `ORDER BY sdoc.id, code.id, start, end` (`:228-233`) and bbox rows `ORDER BY sdoc.id, code.id, adoc_id` (`:285-287`). Each ORDER BY equals the GROUP BY keys, so it is unique. They are then merged with a stable sort by (sdoc.id, code.id) (`:302-305`).
- `GET /concept-over-time-analyses`: `cota_endpoint.py:75-87` → `crud_cota.read_by_project` (`cota_crud.py:22-33`). Errors: 403 (feature). Order: `ORDER BY id` (`cota_crud.py:30`). `concepts` and `search_space` are JSON lists in stored order.
- `PUT /concept-over-time-analyses`: `cota_endpoint.py:32-51` → `COTAService.create` (`cota_service.py:32-63`). It creates the row (`:39`) and sets `timeline_settings.date_metadata_id` to the first DATE metadata of the project, if there is one (`:42-61`). Answers the created COTA. Errors: 403/422. There is no unique constraint on the name.
- `DELETE /concept-over-time-analyses/{cota_id}`: `cota_endpoint.py:201-217` → `crud_cota.delete` (`project_crud_base.py:151-154`, read first → 404). Answers the deleted COTA.
- `GET /concept-over-time-analyses/{cota_id}`: `cota_endpoint.py:90-103` → `crud_cota.read` (404).
- `PATCH /concept-over-time-analyses/{cota_id}`: `cota_endpoint.py:109-130` → `COTAService.update` (`cota_service.py:65-112`). `ConceptOverTimeAnalysisUpdate` rejects an empty body or nulls during parsing (`cota_dto.py:118-138`) → 422. `date_metadata_id` is read within the project (`cota_service.py:94-98`) → 404. Then `crud_cota.update` (404). Note: the metadata is not checked to be of type DATE.
- `PATCH /concept-over-time-analyses/{cota_id}/annotate-sentences`: `cota_endpoint.py:133-154` → `COTAService.annotate_sentences` (`cota_service.py:134-175`). It reads the COTA (404) and raises `COTASentenceNotFoundError` (a `NotFoundError`, `cota_exceptions.py:4`) → 404 for a sentence that is not in the search space (`:156-159`). It stores the search space (`:165-172`). **`concept_id` is stored without checking that it is a concept of the COTA (`:160`).** Answers the updated COTA, with `search_space` in stored order.
- `PUT /concept-over-time-analyses/{cota_id}/duplicate`: `cota_endpoint.py:54-69` → `crud_cota.duplicate_by_id` (`cota_crud.py:37-50`). It reads (404) and creates a new row "<name> (Copy)" with the same concepts and settings. Answers the new COTA.
- `POST /concept-over-time-analyses/{cota_id}/refine`: `cota_endpoint.py:223-238` → `COTAService.start_refinement_job` (`cota_service.py:219-247`). It reads (404), starts the `cota_refinement` job (`:231-236`; `generate_endpoints=READ`, `cota_refinement_job.py:24-35`, read at `/jobs/cota-refinement`) and, as a second effect, stores `last_refinement_job_id` (`:239-246`). Answers the updated COTA. Errors: 404, 422 (`extra="forbid"`, `cota_dto.py:219-220`), 503 (`JobQueueUnavailableError`). Note: the "at least two concepts" rule is checked only inside the job (`cota_refinement_job.py:55-56`), so the request answers 200 and the job fails.
- `PATCH /concept-over-time-analyses/{cota_id}/remove-sentences`: `cota_endpoint.py:157-177` → `COTAService.remove_sentences` (`cota_service.py:177-217`). It reads (404) and gives 404 for a sentence that is not in the search space (`:198-201`). It stores the reduced search space (`:207-214`).
- `PATCH /concept-over-time-analyses/{cota_id}/reset`: `cota_endpoint.py:180-195` → `COTAService.reset` (`cota_service.py:114-132`). It stores `search_space=[]` and `last_refinement_job_id=None` (404 via update). It does not stop a running refinement job.
- `GET /doc-processing/columns`: `doc_processing_endpoint.py:28-38` → `DocProcessingService.read_health_columns` (`doc_processing_service.py:143-161`), with no DB. Errors: 403/422 (the `doctype` enum). Order: pipeline order from `_order`, a topological sort with ties broken by (number of doctypes, step name) (`systems/artefact_system/pipeline_graph.py:259-273`). Titles join the artefacts sorted by name (`doc_processing_service.py:154-157`).
- `POST /doc-processing/recompute`: `doc_processing_endpoint.py:135-153` → `recompute_processing_step` (`doc_processing_service.py:293-358`). It reads the sdocs within the project (`:304`, 404). It raises 400 `SourceDocumentSelectionError` for an empty selection or mixed doctypes (`:306,312`). **It raises a plain `ValueError` for a step that is not valid for the doctype (`:320-322`) → 500.** It raises 400 `StepNotPlannedError` (`:336`). Stored effects: `plan_core_steps` writes the step plan (`systems/artefact_system/artefact_service.py:215-247`), and the jobs start (`step_execution.py:42-71`). Answers the number of started jobs (int).
- `POST /doc-processing/retry`: `doc_processing_endpoint.py:118-132` → `retry_jobs` (`doc_processing_service.py:248-291`). It reads the failed jobs of the project from Redis and requeues those of the given sdocs (`JobService.retry_job`, `job_service.py:383-397`). Nothing is stored in SQL. Answers a text message. Errors: 403/422. The `sdoc_ids` select among the failed jobs of the project (filter reading, no 404).
- `GET /doc-processing/statuses`: `doc_processing_endpoint.py:41-61` → `crud_sdoc.read_by_project_and_status` (`core/doc/source_document_crud.py:87-98`) plus `crud_sdoc_step_status.read_by_sdocs`. Errors: 403/422. Order: `ORDER BY id` (`source_document_crud.py:96`).
- `POST /doc-processing/statuses`: `doc_processing_endpoint.py:67-85` → `search_sdoc_health` (`doc_processing_service.py:163-245`), read-only. Errors: 400 `UnknownSortColumnError` (`:182-183`); `page_number`/`page_size` are bounded by the DTO (`doc_processing_dto.py:123-124`). Order: the sorts, then `name, id` (`systems/artefact_system/source_document_step_status_crud.py:146`). 5.1: it reads the failed jobs of the project to fill `failed_job_uuids` (`doc_processing_service.py:213-243`). That is an attribute of the health rows, not a job read route.
- `POST /doc-processing/upload`: `doc_processing_endpoint.py:88-115` → `start_preprocessing` (`doc_processing_service.py:59-141`). It stores the uploads as temporary files and starts `extract_archive`/`doc_chunking`/`sdoc_init` jobs. Answers the number of jobs (int). Errors: **invalid `settings` JSON → `HTTPException(400)` from an `except Exception` in the endpoint (`doc_processing_endpoint.py:105-108`)**; **`UnsupportedMimeTypeError` → 406 (`doc_processing_exceptions.py:13-19`, raised at `doc_processing_service.py:112,363`)**; 409 `SourceDocumentFilenameExistsError` (`:83`); 400 `UploadWithoutFilenameError` (`:368`); 400 `NoFilesProcessedError` (`:139`).
- `POST /document-samples`: `document_sampler_endpoint.py:15-32` → `DocumentSamplerService.sample_sdocs_by_tags` (`document_sampler_service.py:16-158`), read-only. Errors: **`n` and `frac` are unbounded (`document_sampler_dto.py:19-20`). A negative `n`, or a `frac` < 0 or > 1, makes pandas `.sample` raise `ValueError` (`document_sampler_service.py:128,135`) → 500.** Order: **`groups` is a `set[str]` (`:109`), and `list(groups)` (`:124,127,134`) sets both the order of the groupby keys and the order of the `tags` of each result. That order depends on string hashing, which changes per process.** `sdocs` follows `ORDER BY sdoc.id` (`:87`). `sample_fixed`/`sample_relative` are random samples in random order.
- `GET /experiments`: `experiment_endpoint.py:82-93` → `crud_experiment.read_by_project` (`experiment_crud.py:17-33`). Order: `created DESC, id DESC` (`:31`). Nested `runs` are ordered by `ExperimentRunORM.id` (`experiment_orm.py:75`). `sdoc_ids`/`code_ids` are stored arrays, de-duplicated in request order at create (`experiment_service.py:95-96`). `scores[].code_scores` follow the experiment's codes (`experiment_run_dto.py:27-29`).
- `PUT /experiments`: `experiment_endpoint.py:26-43` → `create_experiment` (`experiment_service.py:80-101`). Sdocs and codes are read within the project → 404 (`:435-436`). Gold not an annotator → 400 (`:442-446`). Gold annotations missing → 400 (`:456-459`). A non-annotating `task_type` fails the validator → 422 (`experiment_dto.py:37-41`). A duplicate name → 409 (UniqueConstraint `experiment_orm.py:80`). 3.3: `gold_user_id` is the reference annotator stored with the experiment, not an acting user.
- `DELETE /experiments/{experiment_id}`: `experiment_endpoint.py:218-241` → `delete_experiment` (`experiment_service.py:302-324`). It reads (404) and snapshots the DTO. It stops the active run jobs (`:318-319`, `_stop_job` `:535-537`), deletes the experiment with its runs, and deletes the runs' virtual users (`:321-323`). Answers the deleted experiment.
- `GET /experiments/{experiment_id}`: `experiment_endpoint.py:96-108` → `crud_experiment.read` (404). Order: as in row 25.
- `PATCH /experiments/{experiment_id}`: `experiment_endpoint.py:137-161` → `update_experiment` (`experiment_service.py:224-267`). It reads (404), renames the runs' virtual users (`:240-253`) and the experiment (`:256-258`). `ExperimentUpdate` gives 422 for an empty body, nulls or extra fields (`experiment_dto.py:52-58`). A duplicate name → 409. Answers the experiment.
- `PATCH /experiments/{experiment_id}/refresh-scores`: `experiment_endpoint.py:164-184` → `refresh_all_run_scores` (`experiment_service.py:283-298`). It reads (404) and stores the scores of the finished runs (`_store_scores` `:497-533`). **A deleted gold annotator raises `ExperimentGoldAnnotatorDeletedError` → 409 (`experiment_exceptions.py:36-44`, `experiment_service.py:292`).** Answers the experiment with its runs.
- `PUT /experiments/{experiment_id}/runs`: `experiment_endpoint.py:46-76` → `create_run` (`experiment_service.py:103-169`). It reads the experiment (404). Gold deleted → **409** (`:121`). It reads the prompt version within the project (404) and raises 400 `PromptMismatchError` (`core/prompt/prompt_exceptions.py:23`) or 400 `ExperimentPromptVersionNotEligibleError` (`:477-489`). It creates the virtual user and the run (`:127-149`; duplicate run name 409, `experiment_orm.py:174-178`). It starts the `experiment_run` job after the commit (`:153-161`); the job is registered without generated endpoints (`experiment_run_job.py:24-32`). 3.3: the run's `user_id` is the logged-in user (`experiment_endpoint.py:68`), and the body has no user field (`experiment_run_dto.py:33-52`). **Answers the experiment, not the run (#987).**
- `DELETE /experiments/{experiment_id}/runs/{run_id}`: `experiment_endpoint.py:190-215` → `delete_run` (`experiment_service.py:326-350`). The run is read against its experiment: `crud_experiment_run.read_by_experiment` filters `experiment_id` (`experiment_run_crud.py:61-91`), so a run of another experiment gives 404. It stops the job if it is active (`:338`) and deletes the run and its virtual user (`:340-342`). **Answers the experiment, not the deleted run (#987).**
- `POST /experiments/{experiment_id}/runs/{run_id}/export-log`: `experiment_endpoint.py:247-266` → `export_run_log` (`experiment_service.py:370-407`). It reads the run against its experiment (`_read_run_log` `:176`, `experiment_run_crud.py:61-91`) → 404. It writes a temporary export file (`:404-406`) and answers its URL (string). The bad `export_format` enum gives 422.
- `PATCH /experiments/{experiment_id}/runs/{run_id}/refresh-scores`: `experiment_endpoint.py:114-134` → `refresh_run_scores` (`experiment_service.py:269-281`). The run is read against its experiment (`:274-276`) → 404. **Gold deleted → 409 (`:277`).** It stores the run's scores (`:278`, `_store_scores` `:526-533`). **Answers the experiment, not the changed run.**
- `POST /keyword-statistics`: `keyword_statistics_endpoint.py:20-45` → `KeywordStatisticsService.compute_keyword_statistics` (`keyword_statistics_service.py:16-60`), read-only. Errors: 403 (feature)/422. Unknown `sdoc_ids` are filters. Note: `top_k` is unbounded, and a negative value slices from the end (`:78`) without an error. Order: (-count, keyword), which is unique (`:77`). With `sort_by_global`, a stable sort by `global_count` desc (`keyword_statistics_endpoint.py:43-44`) keeps that order for ties.
- `POST /llm-assistant/existing-annotation-counts`: `llm_assistant_endpoint.py:14-35` → `count_existing_assistant_annotations` (`modules/llm_assistant/llm_assistant_service.py:19-59`), read-only. `virtual_user_id` in the body is a filter (whose annotations are counted). Errors: 403/422. A non-annotating `task_type` answers `{}` (`:51-52`). Order: a map keyed in the order of the requested `code_ids` (`:55`).

</details>

<details>
<summary>Group D: reading rules check (40 endpoints)</summary>

#### Evidence

##### Shared evidence of the generated job routes (G1 to G6)

The generator `systems/job_system/job_endpoint.py` registers one set of routes per job type of `JobService().job_registry` (loop at :152-160), on `project_router("/jobs", tags=["jobs"])` (:14), which has no feature: it checks the membership only (403, `common/project_router.py:43-58`). `ALL` = start, list, by id, abort, retry. `MINIMAL` = start, by id. `READ` = list, by id (`job_system_enum.py:582-586`, `job_endpoint.py:49-50,116`).

- **G1 start** (`job_endpoint.py:65-84`, `name=start_<type>_job`): it builds the input with the project of the path. The body model is created with `extra="forbid"` (:54-62), and validator errors become a `RequestValidationError` (422, :20-28). Then it runs `validate_input` (:71-72) and calls `JobService.start_job` (`job_service.py:202-274`). That call stores only the RQ job in Redis (`queue.enqueue`, :240-265) and publishes it. It answers the new job as its read model. `JobInputError` (`job_exceptions.py:15`) has no handler, so it would answer 500, but it is raised only if the input fails to validate a second time (`job_service.py:221-232`). That input was already validated in `_job_input`, so I found no request input that reaches it. A `RedisError` answers 503 (`job_exceptions.py:24-25`). At start the job has no output (`return_value()` is None), so the only lists in the answer are `steps` (in the order the job sets) and the lists of the input (in request order).
- **G2 list** (`job_endpoint.py:88-100`, `get_<type>_jobs_by_project`): reads only Redis (`job_service.py:288-326`), the jobs of the type and the project. Order: `jobs.sort(key=lambda x: x.get_created(), reverse=True)` (`job_endpoint.py:90`). `created` is `datetime.now(UTC)` set at enqueue (`job_service.py:255`). Nothing makes it unique and there is no second key, so ties are left to the Redis iteration order. No 404 is possible. Membership gives 403.
- **G3 by id** (`job_endpoint.py:103-114`, `get_<type>_job_by_id`): `read_project_job` (`job_service.py:279-286`) returns `NoSuchJobError` (404, mapped in `bootstrap.py:419`) for an unknown id, and `JobNotFoundError` (a `NotFoundError`, so 404, `job_exceptions.py:7`) for a job of another project or another type. So `{job_id}` is checked against the project and the type.
- **G4 abort** (`job_endpoint.py:120-131`, `abort_<type>_job`): `read_project_job` (404 as in G3), then `stop_job` (`job_service.py:368-381`) sends an RQ stop command. It answers `bool`: false for a job that has not started or has already ended. It does not answer the job.
- **G5 retry** (`job_endpoint.py:134-149`, `retry_<type>_job`): `read_project_job` (404), then `validate_retry or validate_input` on the stored payload (:137-139), then `retry_job` (`job_service.py:383-397`). `retry_job` requeues a failed or stopped job and answers `bool`, false for any other state, which is left unchanged.
- **G6 names**: the handlers use the fixed generated scheme `start_/get_…_jobs_by_project/get_…_job_by_id/abort_/retry_<type>_job` (`job_endpoint.py:80,96,110,127,145`).
- **No feature gate on reads**: the generated GET, abort and retry routes of feature jobs (duplicate finder, tag recommendation) are not feature-gated. Only `validate_input`/`validate_retry` checks a feature. This matches `backend-endpoint.instructions.md` ("Generated job routes … gated by their validate_input hook"), so I count it as ok.

##### Per endpoint

1. `GET /jobs/classifier`: G2. The registration is ALL with `validate_input=validate_classifier_input` (`modules/classifier/classifier_job.py:28-38`). Order: G2 has `created` ties. Also, a finished training job's output holds `ClassifierRead.class_ids`. That list comes from `ClassifierORM.codes`/`.tags` (`classifier_orm.py:86-90`), relationships without `order_by` (:70-79). The training builds it at `models/sent_class_model_service.py:1020` (span and doc likewise). Codes: 403.
2. `POST /jobs/classifier`: G1. `validate_classifier_input` (`classifier_job.py:17-25`): for inference, `crud_user.read_virtual_user(project_id, id)` (`core/user/user_crud.py:121-139`) answers 404 for a user that is not a virtual user of the project. That is the check of 3.3 for the optional `virtual_user_id` (`classifier_dto.py:356`). `ClassifierJobInput.check_virtual_user` (`classifier_dto.py:384-396`) and the LoRA validator (:80-84) answer 422. `user_ids` (`classifier_dto.py:131`) is a filter of annotators. The other body ids (`classifier_id`, `sdoc_ids`, `tag_ids`, `class_ids`) are not read at start. The job reads them within the project later (e.g. `span_class_model_service.py:1031-1032`). Codes: 403, 404, 422. Lists: input lists in request order.
3. `GET /jobs/classifier/{job_id}`: G3. Codes: 403, 404. Order: `output.task_output.classifier.class_ids` is unordered, as in row 1.
4. `POST /jobs/classifier/{job_id}/abort`: G4. Answers `bool`. Codes: 403, 404.
5. `POST /jobs/classifier/{job_id}/retry`: G5 with `validate_classifier_input` (the virtual user is read again: 404). Answers `bool`. Codes: 403, 404.
6. `GET /jobs/cota-refinement`: G2. The registration is READ (`modules/concept_over_time_analysis/cota_refinement_job.py:24-35`), and it is started by the refine route of `cota_endpoint.py`. Read model `COTARefinementJobRead` (`cota_dto.py:243`), no output. Its input has no lists (`cota_dto.py:219-240`). Order: G2 has `created` ties. Codes: 403.
7. `GET /jobs/cota-refinement/{job_id}`: G3. The only list is `steps`, set by the job (`cota_refinement_job.py:38-45`). Codes: 403, 404.
8. `GET /jobs/crawler`: G2. The registration is ALL with no validate hook (`modules/crawler/crawler_job.py:42-49`). The output is `crawled_data_zip: Path` (:38-39). Order: G2 has `created` ties. Codes: 403.
9. `POST /jobs/crawler`: G1, with no `validate_input`. The input is `urls` plus `settings` (`crawler_job.py:31-35`, `systems/artefact_system/artefact_dto.py:7-19`). It has no user field. Empty `urls` passes the start and fails later in the job (`NoDataToCrawlError`, `crawler_job.py:52-53`). Codes: 403, 422. `urls` is in request order.
10. `GET /jobs/crawler/{job_id}`: G3. Codes: 403, 404. No lists other than `steps` and `urls`.
11. `POST /jobs/crawler/{job_id}/abort`: G4. Answers `bool`. Codes: 403, 404.
12. `POST /jobs/crawler/{job_id}/retry`: G5 with no validate hook. Answers `bool`. Codes: 403, 404.
13. `POST /jobs/duplicate-finder`: G1. The registration is MINIMAL (`modules/duplicate_finder/duplicate_finder_job.py:43-51`). `validate_duplicate_finder_input` (:37-40) answers `FeatureDisabledError` 403 (`systems/feature_system/feature_service.py:98-103`). `tag_id` is a filter of the job. Codes: 403, 422. Output None at start.
14. `GET /jobs/duplicate-finder/{job_id}`: G3. Order: `output.duplicates` is `[list(subgraph) for subgraph in nx.connected_components(G)]` (`duplicate_finder_job.py:146`). Every cluster is a Python set turned into a list, and the clusters follow the node order of a graph built from `read_by_project_and_doctype`, which has no `ORDER BY` (`core/artefacts/word_frequencies/word_frequency_crud.py:21-33`). Neither list is sorted. Codes: 403, 404.
15. `POST /jobs/export`: G1. The registration is MINIMAL with no validate hook (`modules/eximport/export_job.py:9-17`). `check_parameters_match_the_type` (`export_job_dto.py:92-112`) answers 422. The id lists (`sdoc_ids`, … `cota_ids`, :9-70) are in request order. Codes: 403, 422.
16. `GET /jobs/export/{job_id}`: G3. The output is `results_url` (`export_job_dto.py:116-119`). Codes: 403, 404.
17. `GET /jobs/import`: G2. The registration is READ with `read_model=ImportJobRead` (`modules/eximport/import_job.py:8-15`, `import_job_dto.py:22`), no output. Order: G2 has `created` ties. Codes: 403.
18. `POST /jobs/import`: hand-written (`modules/eximport/import_endpoint.py:72-124`). It stores the upload in a temporary folder (`crud_temporary_file.store_upload`, :108-111) and starts the `import` job (:114-123). `user_id` is set from `authz_user.user.id` (:119), not from the form. Codes: 400 `ImportFileInvalidError` (wrong MIME type, wrong suffix or no filename, :87-103, `import_exceptions.py:13`), 403, 422. **500**: `import_job_file_formats[import_job_type]` (:84) raises a `KeyError` for `ImportJobType.EXPERIMENTS`. That value is in the enum (`import_enum.py:19`) and the import service supports it (`import_service.py:67`), but it is missing from the map (:50-66). Name `start_import_job` follows the job scheme.
19. `GET /jobs/import/{job_id}`: G3. Codes: 403, 404.
20. `GET /jobs/llm-assistant`: G2. The registration is ALL with `validate_input` and `validate_retry` (`modules/llm_assistant/llm_assistant_job.py:60-71`). Order: G2 has `created` ties. Also, the output results are in the order of `sdoc_ids` (`tasks/llm_assistant_task.py:294`), but two lists inside them are not ordered. `TaggingResult.current_tag_ids` comes from `SourceDocumentORM.tags` (`tasks/tagging_task.py:38-45`; the relationship has no `order_by`, `core/doc/source_document_orm.py:134-139`). `MetadataExtractionResult.current_metadata` comes from `SourceDocumentORM.metadata_` (`tasks/metadata_extraction_task.py:45-53`; no `order_by`, `source_document_orm.py:92-98`). Codes: 403.
21. `POST /jobs/llm-assistant`: G1. `validate_llm_assistant_input` (`llm_assistant_job.py:22-27`) runs `crud_sdoc.read_by_ids` (404 for a document that is not in the project, `repos/db/project_crud_base.py:76-92`) and `read_virtual_user` (404, :30-36). That is the 3.3 guard of the optional `virtual_user_id` (`llm_assistant_job_dto.py:44`). `check_prompt_source` (:59-70) answers 422. `prompt_version_id` is not read at start, and the job fails later if it is invalid. Codes: 403, 404, 422.
22. `GET /jobs/llm-assistant/{job_id}`: G3. Order: `current_tag_ids` and `current_metadata` are unordered, as in row 20. Codes: 403, 404.
23. `POST /jobs/llm-assistant/{job_id}/abort`: G4. Answers `bool`. Codes: 403, 404.
24. `POST /jobs/llm-assistant/{job_id}/retry`: G5 with `validate_llm_assistant_retry` (virtual user only, 404). Answers `bool`. Codes: 403, 404.
25. `GET /jobs/perspectives`: G2. The registration is READ with `read_model=PerspectivesJobRead` (`modules/perspectives/perspectives_job.py:13-23`), no output. Order: G2 has `created` ties. Codes: 403.
26. `POST /jobs/perspectives`: hand-written (`modules/perspectives/perspectives_job_endpoint.py:27-77`). Main effect: it starts the job (:52-60). Second effect: it stores `aspect.most_recent_job_id` with `crud_aspect.update` (:63-70) and emits `ASPECT_UPDATED` (:71-75). Codes: 404 for an aspect that is not in the project (`crud_aspect.read`, :40), 400 `PerspectivesJobRunningError` (:49, `perspectives_exceptions.py:6`), 422 (`extra="forbid"`, `perspectives_job_dto.py:161-170`), 403. `js.get_job(aspect.most_recent_job_id)` (:44) raises `NoSuchJobError` (404) when the last job of the aspect no longer exists in Redis (see Deviations). Cluster and sdoc ids in `parameters` are not read at start. Name `start_perspectives_job` follows the job scheme.
27. `GET /jobs/perspectives/{job_id}`: G3. The input lists (`sdoc_ids`) are in request order. Codes: 403, 404.
28. `GET /jobs/tag-recommendation`: G2. The registration is ALL with `validate_input` (`modules/tag_recommendation/tag_recommendation_job.py:27-35`), no output. Order: G2 has `created` ties. Codes: 403.
29. `POST /jobs/tag-recommendation`: G1. `validate_tag_recommendation_input` (`tag_recommendation_job.py:19-24`) answers 403 when the feature is disabled. `tag_ids` (`tag_recommendation_dto.py:15`) is a filter, in request order. Codes: 403, 422.
30. `GET /jobs/tag-recommendation/{job_id}`: G3. Codes: 403, 404.
31. `POST /jobs/tag-recommendation/{job_id}/abort`: G4. Answers `bool`. Codes: 403, 404.
32. `GET /jobs/tag-recommendation/{job_id}/recommendations`: EXC:tagrec file `tag_recommendation_job_endpoint.py:23-40`, router with `feature=TAG_RECOMMENDATION` (:13-17). `read_project_job` (:34) answers 404 for another project or another type. `read_by_ml_job_id` (`tag_recommendation_crud.py:22-37`) is filtered by project and job, `ORDER BY prediction_score DESC` (:36), with no unique key. `group_by_document` (`tag_recommendation_service.py:126-146`) keeps the order of first appearance. `current_tag_ids` comes from `read_tags_for_documents`, ordered by `(source_document_id, Tag.id)` (`core/tag/tag_crud.py:102`), so it is ok. The documents and the lists of each document can tie on the score. Codes: 403, 404. Name `get_all_tagrecommendations_from_job` is EXC:tagrec.
33. `POST /jobs/tag-recommendation/{job_id}/retry`: G5 with `validate_tag_recommendation_input` (403 when the feature is disabled). Answers `bool`. Codes: 403, 404.
34. `POST /rag/answer`: `modules/rag/rag_endpoint.py:16-38`, router `feature=RAG_CHAT` (:10). `RAGService.retrieval_augmented_generation_with_session` (`rag_service.py:25-85`) does a CLIP embedding, a Weaviate search filtered by project and `sdoc_ids`, and `crud_sdoc_data.read` per hit. `LLMRepo.llm_chat_with_session` (`repos/llm_repo.py:189-274`) keeps the chat history in the process memory of `LLMRepo` (`__llm_chat_sessions`, :66-69,167-169,266). That is not a data store, so `POST` fits. The user comes from `authz_user` (:30). The body has no user id. Codes: 403, 404 `LLMChatSessionNotFoundError` for a session of another project or user (`llm_repo.py:202-204`), 422. **500**: an unknown `model` raises `ValueError` in `_validate_llm_name` (`llm_repo.py:155-158`). Answers one object (`ChatSessionResponse`) with no list.
35. `POST /search-annotate/candidates`: `modules/search_annotate/search_annotate_endpoint.py:15-30`. `search_and_auto_annotate` (`search_annotate.py:93-149`) runs an Elasticsearch phrase query with no `sort` (`_search_highlights`, :18-34) and `crud_sdoc_data.read_by_ids` (:117). It stores nothing. Order: `hits` follow the ES relevance order (`search_results["hits"]["hits"]`, :109,129-142) with no tie-break, then the text order within a document. Codes: 403, 422. `total_results` counts only the hits of the first ES page, because `size` is not set (:20-31).
36. `POST /similarity-search/images`: `modules/simsearch/simsearch_endpoint.py:40-58`, router `feature=SEMANTIC_SEARCH` (:11-13). `find_similar_images` (`simsearch_service.py:82-113`) calls `filter_sdoc_ids` and then Weaviate `near_vector` (`repos/vector/embedding_crud_base.py:394-434`). It stores nothing. Codes: 403, 404 for a query document that is not in the project (`crud_sdoc.read`, `simsearch_service.py:35-37`), 400 `QueryDocumentNotAnImageError` (:38-39, `simsearch_exceptions.py:6`), 422. **500**: `query.isdigit()` is true for strings like `"²"`, and `int("²")` then raises `ValueError` (`simsearch_service.py:34-36`, checked in Python). Order: Weaviate's certainty order (`embedding_crud_base.py:418-434`) with no tie-break. Identical images (duplicates) tie.
37. `POST /similarity-search/sentences`: `simsearch_endpoint.py:19-37`, `find_similar_sentences` (`simsearch_service.py:45-80`). The codes and the order are as in row 36 (the same `_encode_query` `ValueError`, the same certainty ties, e.g. identical sentences in two documents).
38. `POST /statistics/codes`: `modules/statistics/statistics_endpoint.py:17-43`, `compute_code_statistics` (`statistics_service.py:59-132`), read only. Order: `ORDER BY count DESC, SpanTextORM.id` (:92), the global query in that order (`array_position`, :118), and an optional stable `sort` by `global_count` (`statistics_endpoint.py:41-42`). Complete. Codes: 403, 422. **500**: `top_k` has no bound (`statistics_dto.py:36`). A negative value reaches `.limit(top_k)` (`statistics_service.py:93`), and PostgreSQL rejects a negative LIMIT, which SQLAlchemy raises as a `DataError` with no handler. A `code_id` of another project matches nothing.
39. `POST /statistics/tags`: `statistics_endpoint.py:46-71`, `compute_tag_statistics` (`statistics_service.py:16-57`), read only. Top-level order: `ORDER BY count DESC, TagORM.id` (:35), `array_position` (:50), and a stable sort (`statistics_endpoint.py:69-70`). Inner list: `TagStat.tag.memo_ids` (`TagRead`, `core/tag/tag_dto.py:45`) comes from `object_handle.attached_memos` (`core/tag/tag_orm.py:108-111`), a relationship without `order_by` (`core/memo/object_handle_orm.py:47-53`). Codes: 403, 422. **500**: a negative `top_k` (`statistics_dto.py:44`) reaches `.limit(top_k)` (`statistics_service.py:36`), as in row 38.
40. `PATCH /tag-recommendations/review`: EXC:tagrec file `tag_recommendation_endpoint.py:26-54`, router `feature=TAG_RECOMMENDATION` (:16-20). `crud_tag_recommendation_link.update_multi` (:38-46) sets only `is_reviewed=True`. The route summary says it sets document tags, but the code does not. It emits `TAG_RECOMMENDATION_REVIEWED_BATCH` (:48-53) and answers the updated links in request order (`project_crud_base.py:119-147`, `crud_base.py:263-287`). Codes: 404 `NoSuchElementError` for an id that is not in the project (`crud_base.py:236`), 400 `DuplicateIdsError` (`crud_base.py:361`), 403, 422. The `ValueError` for different lengths (`crud_base.py:351`) cannot happen, because the route builds one DTO per id. Name `update_recommendations` is not the path verb `review`: EXC:tagrec.

</details>

<details>
<summary>Group E: reading rules (folders, memos, project metadata, prompts, source document metadata, source documents)</summary>

#### Evidence per endpoint

1. `GET /folders`: reads all folders, or only those of `folder_type` (`core/doc/folder_endpoint.py:41-58` → `core/doc/folder_crud.py:49-55` / `57-68`). Errors: an invalid `folder_type` → 422 (enum). Order: `ORDER BY name, id` (`folder_crud.py:53`, `66`), complete.
2. `PUT /folders`: creates one folder row (`folder_endpoint.py:20-35` → `ProjectCRUDBase.create`, `repos/db/project_crud_base.py:40-69`). Errors: `parent_id` of another project or unknown → 409 (`FK_folder_parent_id`, `core/doc/folder_orm.py:80-85`); same name in the same parent → 409 (`UC_unique_folder_name_in_parent`, `folder_orm.py:77-79`); malformed → 422 (`FOLDER_NAME_MAX_LENGTH`, enum). Observation outside the cells: create does not apply the move rule "target must be a NORMAL folder" (`folder_crud.py:194-196` only runs for updates), so a folder can be created inside an SDOC_FOLDER.
3. `PATCH /folders/bulk`: updates the folders (`folder_endpoint.py:99-127` → `folder_crud.py:137-152`). Errors: unknown id → 404 (`read_by_ids`, `folder_crud.py:146`); duplicate id → 400; move into a non-NORMAL folder → 400 `FolderMoveToNonNormalFolderError` (`folder_crud.py:194-196`, `core/doc/folder_exceptions.py:6`); cycle → 400 `FolderMoveCycleError` (`folder_crud.py:228-229`, `folder_exceptions.py:22`); foreign parent / duplicate name → 409; empty item → 422. Order: request order (`folder_endpoint.py:114` ids from the body, `project_crud_base.py:119-147`).
4. `DELETE /folders/{folder_id}`: `FolderService.delete_folder` reads the folder (404), deletes the documents of the folder and all subfolders from every store, then the folder with its subfolders by cascade (`folder_endpoint.py:154-170` → `core/doc/folder_service.py:17-42`, `SourceDocumentService.delete_multi`). Answers the deleted folder (snapshot, `folder_service.py:21-23`); the deleted subfolders and documents are not in the answer and get no event. Errors: 404.
5. `GET /folders/{folder_id}`: `crud_folder.read` (`folder_endpoint.py:61-73`). Errors: 404. No list in `FolderRead` (`core/doc/folder_dto.py:42-47`).
6. `PATCH /folders/{folder_id}`: `crud_folder.update` → the overridden `update_multi` with the move checks (`folder_endpoint.py:130-148`, `folder_crud.py:137-152`). Errors: 404, 400 (non-NORMAL target, cycle), 409 (foreign parent, duplicate name), 422 (empty body, `name: null`).
7. `GET /folders/{folder_id}/source-documents`: reads the folder (404), 400 `FolderNotSdocFolderError` for a NORMAL folder (`folder_endpoint.py:76-93`, `folder_exceptions.py:14`); answers one id list per doctype, a map with one result per key, so the plural noun fits. Stores nothing. Order: every list sorted by `sdoc.id` (`folder_endpoint.py:91`); keys in `DocType` order (`folder_endpoint.py:90`).
8. `GET /memos`: `MemoService.read_by_project` → `crud_memo.read_by_project` (`core/memo/memo_endpoint.py:52-77`, `core/memo/memo_service.py:109-151`, `core/memo/memo_crud.py:114-183`); `user_id` is the author filter, `recent` uses the logged-in user (`memo_endpoint.py:71`, `memo_service.py:146`). Errors: `attached_object_id` without `attached_object_type` → 400 `InvalidError` (`memo_service.py:138-139`, `core/auth/auth_exceptions.py:27-28`) — see open questions; `limit < 1` → 422 (`memo_endpoint.py:65`). Order: `ORDER BY id`, or `last_opened DESC, id` for `recent` (`memo_crud.py:177`, `180`).
9. `PUT /memos`: creates the memo (and the object handle if missing) with the logged-in user as author (`memo_endpoint.py:29-46` → `memo_service.py:71-107` → `memo_crud.py:46-110`, `core/memo/object_handle_crud.py:30-78`). Errors: project object other than the own project → 404 (`memo_service.py:88-92`, `393-396`); an object of another project or unknown → 409 (composite FKs `core/memo/object_handle_orm.py:168-208`; `on_conflict_do_nothing` only skips existing handles); malformed (icon > 64, enum) → 422.
10. `DELETE /memos/bulk`: snapshots then deletes (`memo_endpoint.py:188-206` → `memo_service.py:361-391`). Errors: unknown id → 404 (`memo_service.py:384`). Order: request order (`read_by_ids`, `memo_service.py:384`).
11. `PATCH /memos/bulk`: favorites/unfavorites for the logged-in user and updates shared fields (`memo_endpoint.py:101-129` → `memo_service.py:294-359`). Errors: unknown id → 404 (`memo_service.py:323`); a memo repeated with shared fields → 400 (`DuplicateIdsError` from `crud_memo.update_multi`, `memo_service.py:343-351`); empty/null item → 422. Order: request order (`memo_service.py:357`).
12. `POST /memos/suggestion`: reads the attached object (404 for one not in the project, `memo_service.py:35-69`) and asks the LLM; stores nothing (`memo_endpoint.py:232-251` → `core/memo/memo_generation_service.py:57-83`). Errors: 404, 422 (enum); **500** for `attached_object_type=span_group` (no summary function, `NotImplementedError`, `memo_generation_service.py:46-54`, `62-66`), for an audio/video document (`NotImplementedError`, `memo_generation_service.py:96`) and for an unknown `model` (`ValueError`, `repos/llm_repo.py:148-159`, called from `llm_chat` `:286`). Answer one text: singular noun fits.
13. `DELETE /memos/{memo_id}`: `MemoService.delete_multi([memo_id])[0]` (`memo_endpoint.py:209-226`, `memo_service.py:381-391`). Answers the deleted memo. Errors: 404.
14. `GET /memos/{memo_id}`: `crud_memo.read` (`memo_endpoint.py:80-95`). Errors: 404. `MemoRead` has no list (`core/memo/memo_dto.py:90-115`).
15. `PATCH /memos/{memo_id}`: `MemoService.update` → `update_multi` (`memo_endpoint.py:132-161`, `memo_service.py:266-292`). Errors: 404 (`memo_service.py:323`), 422 (empty body, null for NOT NULL field via `MemoUpdate`, `memo_dto.py:32-66`).
16. `PATCH /memos/{memo_id}/mark-recent`: upserts the (user, memo) recent row (`memo_endpoint.py:164-182` → `memo_crud.py:223-241`), then answers the memo. Stores state, so `PATCH` fits; the answer is the path item, not the recent row (the rule table names this route as its `PATCH` example). Errors: 404 (`memo_crud.py:232`).
17. `GET /project-metadata`: `crud_project_meta.read_by_project` (`core/metadata/project_metadata_endpoint.py:47-58`). Order: `ORDER BY id` (`core/metadata/project_metadata_crud.py:139`).
18. `PUT /project-metadata`: creates the key and, as second effect, one empty value per document of its doctype (`project_metadata_endpoint.py:22-41` → `project_metadata_crud.py:25-60`). Errors: same key and doctype → 409 (`UC_unique_metadata_key_doctype_per_project`, `core/metadata/project_metadata_orm.py:50-55`); malformed → 422.
19. `PATCH /project-metadata/bulk`: `ProjectMetadataService.update_multi` (`project_metadata_endpoint.py:81-100` → `core/metadata/project_metadata_service.py:50-101`); a changed metatype replaces the document values (`project_metadata_crud.py:150-184`). Errors: unknown id → 404 (`project_metadata_service.py:76`); read-only key → 400 `ReadOnlyMetadataError` (`:81-82`, `core/metadata/metadata_exceptions.py:6`); duplicate id → 400; duplicate key → 409; 422. Order: request order (`project_metadata_service.py:96-101`).
20. `DELETE /project-metadata/{project_metadata_id}`: reads and checks writable (404, 400), deletes (values by cascade) (`project_metadata_endpoint.py:128-146` → `project_metadata_service.py:103-123`). Answers the snapshot. A key still used by an FK without cascade would answer 409 (`bootstrap.py:398-401`).
21. `GET /project-metadata/{project_metadata_id}`: `crud_project_meta.read` (`project_metadata_endpoint.py:61-75`). 404.
22. `PATCH /project-metadata/{project_metadata_id}`: `ProjectMetadataService.update` (`project_metadata_endpoint.py:103-122` → `project_metadata_service.py:17-48`). Errors: 404, 400 (read-only, `:125-133`), 409 (duplicate key), 422.
23. `GET /prompts`: `read_prompts_by_project` (`core/prompt/prompt_endpoint.py:110-120` → `core/prompt/prompt_service.py:227-231`). Order: `ORDER BY name` (`core/prompt/prompt_crud.py:29`), unique per project (`core/prompt/prompt_orm.py:64-68`); `versions` by `version` (`prompt_orm.py:58`), unique per prompt (`prompt_orm.py:126-131`); the JSON lists of a version come in their stored order.
24. `PUT /prompts`: validates, creates the prompt and version 1 with the logged-in user (`prompt_endpoint.py:35-52` → `prompt_service.py:88-127`). Errors: block rules → 400 `InvalidPromptError` (`prompt_service.py:393-455`, `core/prompt/prompt_exceptions.py:7`); examples → 400 `InvalidPromptExampleError` (`prompt_service.py:541-552`); **codes, tags or metadata fields of another project → 400** (`prompt_service.py:500-535`) — see deviations; duplicate name → 409; malformed (`PromptSettings` validator, span validator) → 422. Order: `versions` (`prompt_orm.py:58`).
25. `GET /prompts/default`: returns the default text of a format and language from a constant (`prompt_endpoint.py:96-107` → `prompt_service.py:258-262`, `core/prompt/prompt_defaults.py:155-176`, all formats and languages present). Errors: 422 (enums). One object: singular noun. Lists of `PromptContent` are empty.
26. `POST /prompts/examples`: builds examples from annotations, stores nothing (`prompt_endpoint.py:163-174` → `prompt_service.py:193-217`, `554-640`). Errors: unknown annotation id → 404 (`read_by_ids`, `:557`, `:619`); empty id list / bad kind → 422 (`core/prompt/prompt_dto.py:149-155`). Order: examples in the order of the annotation ids (dict insertion, `prompt_service.py:570-614`; `:627-640`); **the spans of a span example are sorted by `(begin, end)` only** (`prompt_service.py:596-604`) over `read_by_user_and_sdoc`, which has no `ORDER BY` (`core/annotation/span_annotation_crud.py:142-163`): two spans of one annotator with the same offsets and different codes tie.
27. `POST /prompts/preview`: renders a stored version or a draft, stores nothing (`prompt_endpoint.py:177-188` → `prompt_service.py:302-353`). Errors: both/none of version and draft → 422 (`prompt_dto.py:296-300`, so the `assert` at `prompt_service.py:311` is unreachable); unknown version → 404 (`:247`); unknown document → 404 (`:336-338`); message index too high → 400 `InvalidPromptPreviewError` (`:340-344`); draft rule violations → 400; **draft selections of another project → 400** (`:500-535`). Order: `blocks` in the fixed dict order of `_render_blocks` (`core/prompt/prompt_renderer.py:110-134`), `unknown_placeholders` in text order (`prompt_service.py:490-494`).
28. `GET /prompts/task-info`: describes a task from constants (`prompt_endpoint.py:83-93` → `prompt_service.py:264-300`). Errors: 422 (enum; every `TaskType` has a spec, `core/prompt/prompt_specs.py:48-79`). Order: tuples of `PromptTaskSpec` (`prompt_specs.py:22-30`), `default_prompt_names` in `PromptLanguage` order.
29. `GET /prompts/{prompt_id}`: `read_prompt` (`prompt_endpoint.py:123-134`, `prompt_service.py:221-225`). 404. Order: `versions` (`prompt_orm.py:58`).
30. `PATCH /prompts/{prompt_id}`: renames or (un)archives (`prompt_endpoint.py:140-157` → `prompt_service.py:357-369`). Errors: 404, 409 (name), 422 (empty, null, `min_length`). Order: `versions`.
31. `PUT /prompts/{prompt_id}/versions`: reads the prompt (404, `prompt_service.py:140`), validates, creates the next version (`:129-165`). **Answers the prompt, not the created version** (`prompt_endpoint.py:55-77`, `prompt_service.py:165`; #987). Errors: 404, 400 (rules), **400 for selections of another project** (`:500-535`), 409 for a concurrent save (`UC_prompt_version_unique_per_prompt`, `prompt_orm.py:126-131`), 422. Nested child of exactly one prompt, its parent read within the project. Order: `versions`.
32. `GET /source-document-metadata?sdoc_id=&key=`: values of one document, optionally one key (`core/metadata/source_document_metadata_endpoint.py:25-48` → `core/metadata/source_document_metadata_crud.py:154-166` / `127-152`). A document of another project matches nothing. Order: `ORDER BY id` (`source_document_metadata_crud.py:163`, `:149`, one batch for one key). `list_value` comes as stored.
33. `PATCH /source-document-metadata/bulk`: `SourceDocumentMetadataService.update_multi` (`source_document_metadata_endpoint.py:69-88` → `core/metadata/source_document_metadata_service.py:37-80`). Errors: unknown id → 404 (`:59-61`); read-only key → 400 (`:104-113`); wrong value type → 400 `MetadataValueTypeError` (`source_document_metadata_crud.py:179-186`, `metadata_exceptions.py:18`); duplicate id → 400; missing value fields → 422. Order: request order (`source_document_metadata_service.py:59-61`, `77-80`).
34. `DELETE /source-document-metadata/{sdoc_metadata_id}`: reads (404), checks writable (400), deletes (`source_document_metadata_endpoint.py:114-130` → `source_document_metadata_service.py:82-102`). Answers the snapshot.
35. `GET /source-document-metadata/{sdoc_metadata_id}`: `crud_sdoc_meta.read` (`source_document_metadata_endpoint.py:51-63`). 404.
36. `PATCH /source-document-metadata/{sdoc_metadata_id}`: `update` → `update_multi` (`source_document_metadata_endpoint.py:91-108`, `source_document_metadata_service.py:18-35`). Errors: 404, 400 (read-only, type), 422.
37. `GET /source-documents?filename=&only_finished=`: the document with the filename, as a list of zero or one (`core/doc/source_document_endpoint.py:41-58` → `core/doc/source_document_crud.py:135-150`; filename unique, `core/doc/source_document_orm.py:177-179`). **Order: `SourceDocumentRead.memo_ids`** (`core/doc/source_document_dto.py:49-52`) comes from `object_handle.attached_memos` (`source_document_orm.py:170-173`), a relationship without `order_by` (`core/memo/object_handle_orm.py:47-53`), loaded lazily without `ORDER BY`.
38. `DELETE /source-documents/bulk`: `SourceDocumentService.delete_multi`: reads (404), deletes rows by cascade, then the SDOC_FOLDERs that became empty (second effect; they are emitted, not answered), files, Elasticsearch and Weaviate (`source_document_endpoint.py:186-209` → `core/doc/source_document_service.py:58-104`). Errors: 404 (`:69-74`). Order: request order (`read_by_ids`, `:71`); **`memo_ids` in every item unordered** (as row 37).
39. `GET /source-documents/count?status=&date_metadata_id=`: `COUNT(*)` (`source_document_endpoint.py:24-38` → `source_document_crud.py:300-329`). Errors: 422 (enum). One number: singular noun.
40. `DELETE /source-documents/{sdoc_id}`: `delete_multi([sdoc_id])` (`source_document_endpoint.py:212-231`). Answers the deleted document; the deleted empty folder only goes into an event. Errors: 404. **`memo_ids` unordered** (row 37).
41. `GET /source-documents/{sdoc_id}?only_if_finished=`: optional status check, then `crud_sdoc.read` (`source_document_endpoint.py:61-83`, `source_document_crud.py:69-85`). Errors: 404 (`:77`); **unfinished with `only_if_finished=true` → 409** `SourceDocumentPreprocessingUnfinishedError` (`core/doc/source_document_exceptions.py:6-9`). **`memo_ids` unordered** (row 37).
42. `PATCH /source-documents/{sdoc_id}`: `crud_sdoc.update` (`source_document_endpoint.py:164-180`). Errors: 404; `folder_id` of another project → 409 (`FK_sourcedocument_folder_id`, `source_document_orm.py:180-185`); 422 (empty, null). **`memo_ids` unordered** (row 37).
43. `GET /source-documents/{sdoc_id}/annotators`: existence check (404, `source_document_endpoint.py:155`), then `read_annotators` (`source_document_crud.py:185-228`); the key exists after the check (outer join). Order: `array_agg(DISTINCT user_id ORDER BY user_id)` (`repos/db/sql_utils.py:6-11`).
44. `GET /source-documents/{sdoc_id}/data?only_if_finished=`: optional status check, then `crud_sdoc_data.read` (`source_document_endpoint.py:86-107`). Errors: 404 (document or its data row); **unfinished with the flag → 409** (as row 41). Order: tokens, offsets, sentences and transcriptions in document order from the stored arrays (`core/doc/source_document_data_orm.py:70-118`).
45. `GET /source-documents/{sdoc_id}/siblings`: the documents of the same folder (`source_document_endpoint.py:110-125`). Errors: 404. Order: `(doctype rank, filename)` (`:123-124`), complete because the filename is unique per project. Observation outside the cells: the rank map uses `"img"` (`:123`) while `DocType.image` is `"image"` (`common/doc_type_enum.py:6`), so images rank 99, after audio and video; and `.sort` sorts the relationship list in place.
46. `GET /source-documents/{sdoc_id}/urls`: reads the document (404) and builds the file URLs; stores nothing (`source_document_endpoint.py:128-141` → `source_document_service.py:38-56`). One object holding three URLs: read as "several results", so the plural fits. No list.

</details>

<details>
<summary>Group F: the reading rules (perspectives, search, search views)</summary>

#### Evidence

Shared facts used below:

- `project_router` (`common/project_router.py:43-58`) gives 403 for a non-member; `/perspectives` and `/search` and `/search-views` pass no `feature` (no `register_feature` for these modules), so no feature 403.
- `ProjectCRUDBase.read/update/delete/exists` (`repos/db/project_crud_base.py:73,112,151,171`) read by `(project_id, id)` and raise `NoSuchElementError` (`repos/db/crud_base.py:224,236,320`), a `NotFoundError` → 404 (`common/common_exceptions.py:6`). `IntegrityError` → 409 only for unique/FK violations, else 500 (`bootstrap.py:395-418`). `ValueError`, `AssertionError`, a pydantic `ValidationError` raised inside a handler and SQLAlchemy errors other than `IntegrityError` have no handler → 500.
- The filter tree of every search (`Filter[T]`) can end in 500 from request input: `IDListOperator.apply` raises `ValueError` for a list value (`systems/search_system/filtering_operators.py:248,252`), although its own guard accepts `list[str]` (`:236-237`); `IDLR_CONTAINS`/`IDLR_NOT_CONTAINS` map onto it (`:306-308`); `IDLR_CONTAINS_RECURSIVE` with a non-numeric string runs `int(expr.value)` (`systems/search_system/filtering.py:378,390`) and `int(v)` (`filtering_operators.py:284`) → `ValueError`. Every annotation column set and `SdocColumns` have such columns (`SdocColumns.USER_ID_LIST` `core/search/sdoc_search/sdoc_search_columns.py:44-45,61-62`; `TAG_ID_LIST_RECURSIVE` in span/sentence/bbox columns, e.g. `core/search/span_anno_search/span_anno_search_columns.py:47-48,68-69`). Metadata columns (`column: int`) skip the operator check (`filtering.py:118-119`), so e.g. `AttachedObjectOperator` on a metadata column raises `ValueError` (`filtering_operators.py:158`).
- Row searches end their order with the row key (`systems/search_system/search_builder.py:350-351`), groups with the grouped columns including the key (`systems/search_system/grouping.py:174-178`).
- `SourceDocumentRead.memo_ids` and `CodeRead.memo_ids` come from the ORM properties `memo_ids` (`core/doc/source_document_orm.py:170-173`, `core/code/code_orm.py:118-121`) over `ObjectHandleORM.attached_memos` (`core/memo/object_handle_orm.py:47-53`) without `order_by`; `SourceDocumentORM.tags` (`core/doc/source_document_orm.py:134-139`) has no `order_by` either.

Per endpoint:

- `GET /perspectives/aspects` (PE:106-117): reads `crud_aspect.read_by_project` ordered by id (`modules/perspectives/aspect_crud.py:24`, unique within the project); stores nothing; errors 403. `AspectRead` holds no list.
- `PUT /perspectives/aspects` (PE:64-100): creates the aspect (`crud_aspect.create` PE:76), starts a `perspectives` job (PE:79-87, second effect) and stores its id (PE:89-96); answers the created `AspectRead`. Errors: 403, 422 (DTO, `aspect_dto.py:61-74` validators run at parsing), 409 for a `tag_id` not in the project (composite FK `aspect_orm.py:193-198`), 503 `JobQueueUnavailableError` (`systems/job_system/job_exceptions.py:24`). 5.1: a plain create that starts a job, see deviations.
- `DELETE /perspectives/aspects/{aspect_id}` (PE:365-389): `exists(raise_error=True)` (PE:378, 404), deletes the cluster and aspect embeddings in Weaviate (PE:379-384), the row (`crud_aspect.delete` PE:385, read before delete `project_crud_base.py:151-154`) and the files (PE:387); answers the deleted aspect. Errors 403, 404.
- `GET /perspectives/aspects/{aspect_id}` (PE:120-132): `crud_aspect.read` (404). Errors 403, 404.
- `PATCH /perspectives/aspects/{aspect_id}` (PE:243-264): `crud_aspect.update` (404 via `_read_pks`); `AspectUpdate` only has `name`, an empty body or `name: null` are 422 (`repos/db/dto_base.py:22-40`, `aspect_dto.py:85`), so `AspectUpdateIntern(**aspect.model_dump())` never writes null. Errors 403, 404, 422.
- `PATCH …/accept-labels` (PE:298-327): checks the aspect (PE:310, 404), sets `is_accepted=True` on the document cluster rows of the body's `sdoc_ids` (`document_cluster_crud.py:116-172`, UPDATE … WHERE, unknown ids match nothing, nothing read), then builds the visualization (PE:392-506, second effect). Answers `PerspectivesVisualization`, not the changed rows (4a `?`). Errors: 403, 404, 409 `PerspectivesDataIncompleteError` (PE:426-430,452-455,472-475), 400 from the search exceptions, and 500 from the filter (`find_sdoc_ids` PE:435 when the filter has items). Order: docs by `sdoc_id` (PE:404), clusters by id (PE:500), `ClusterRead` arrays in stored order. 5.1: reads the aspect's job status internally (PE:407-417), starts/exposes no job → n/a.
- `GET …/cluster-similarities` (PE:192-237): reads the aspect (PE:205, 404), clusters sorted by id (PE:207), embeddings from Weaviate in the order of the ids (`repos/vector/embedding_crud_base.py:256-262`, missing → `WeaviateObjectIDNotFoundException`, a `NotFoundError`, 404), computes the matrix. Stores nothing. End: a matrix of one similarity per pair of clusters plus the clusters, plural ok.
- `GET …/clusters?sdoc_id=` (PE:173-189): checks the aspect (PE:185, 404), `crud_cluster.read_by_aspect_and_sdoc` filtered by project, aspect and document, ordered by cluster id (`modules/perspectives/cluster_crud.py:101`). The document ↔ cluster link read from the document's side with a filter (2.5 ok); a foreign `sdoc_id` matches nothing. Required filter: `EXC:required-filter` (rule 3.1, not this group's column).
- `PATCH …/clusters/{cluster_id}` (PE:267-295): child checked against its parent by `crud_cluster.read_by_aspect` (PE:281-283, `cluster_crud.py:15-45`, a cluster of another aspect → 404), then `crud_cluster.update` with `is_user_edited=True`. Errors 403, 404, 422 (empty body) and 500: `ClusterUpdate` (`cluster_dto.py:32-38`) has no `non_nullable_fields`, so `{"name": null}` or `{"description": null}` is stored (columns nullable, `cluster_orm.py:30-31`) and then `ClusterRead.model_validate` (PE:293) fails on `name: str` / `description: str` (`cluster_dto.py:76-77`) → pydantic `ValidationError` → 500.
- `GET …/map-thumbnail-url` (PE:135-153): checks the aspect (PE:146, 404), answers the file URL or `null` while it is not computed (PE:147-150). Errors 403, 404.
- `PATCH …/revert-labels` (PE:330-359): as accept-labels with `is_accepted=False` (PE:343-349); same answer, errors and order.
- `GET …/source-documents/{sdoc_id}` (PE:156-170): checks the aspect (PE:168), reads the document aspect by its key `(project_id, sdoc_id, aspect_id)` (PE:169, `SQLCRUDBase.read` → `_read_pk` 404), so a document without this aspect answers 404. The document aspect is the aspect ↔ document link (`aspect_orm.py:177-189`, `secondary="documentaspect"`) under the grouping aspect (2.5 ok). Answers one text.
- `POST …/visualization` (PE:512-531): only `_build_document_visualization` (PE:392-506), reads only. Errors 403, 404, 409 (incomplete data), 400 (search exceptions), 500 from the filter (PE:435). Order as accept-labels.
- `POST /search/bbox-annotations` (SE:256-270): `find_bbox_annotations` (`core/search/bbox_anno_search/bbox_anno_search.py:46-140`), reads only; `user_id` is the logged-in user (SE:269). Errors 403, 404 (metadata column of another project, `search_builder.py:181-185`), 400, 422, 500 from the filter. Order: rows complete (row key `BBoxAnnotationORM.id`), memo ids ordered (`repos/db/sql_utils.py:6-11`), but `tag_ids` (bbox_anno_search.py:129) from the unordered `sdoc_orm.tags`, and `code.memo_ids`/`sdoc.memo_ids` from the unordered `attached_memos`.
- `GET /search/bbox-annotations/columns` (SE:108-121): enum order plus the image metadata ordered by id (`core/metadata/project_metadata_crud.py:139`). Errors 403.
- `POST /search/bbox-annotations/groups` (SE:273-287): `find_bbox_annotation_groups` (bbox_anno_search.py:143-203); groups ordered completely (grouping.py:174-178); errors as the row search (filter 500, 400 `ColumnNotGroupableError`).
- `POST /search/memos` (SE:154-168): `find_memos` (`core/search/memo_search/memo_search.py:50-106`), default order `updated desc, id desc` (:79-82) plus row key, items in page order (:102-104). `MemoRead` holds no list. Errors 403, 400, 422, 500: memo columns have no ID list column, but `IDOperator` accepts any string (`filtering_operators.py:103-104`), so `M_USER_ID` (`memo_search_columns.py:197-198`) with `"abc"` compares an integer column to `'abc'` (Postgres `DataError`, unmapped → 500), and a metadata column (`int`) with a list operator raises `ValueError` (`filtering_operators.py:252`).
- `GET /search/memos/columns` (SE:67-73): the `MemoColumns` enum in declaration order, no database. Errors 403.
- `POST /search/memos/groups` (SE:171-185): `find_memo_groups` (memo_search.py:109-157); complete group order; errors as `/search/memos`.
- `POST /search/sentence-annotations` (SE:222-236): `find_sentence_annotations` (`sent_anno_search.py:44-128`); rows complete, `tag_ids` (:121) and the `memo_ids` of `code`/`sdoc` unordered; errors as bbox (filter 500). The request's `search_query` is ignored (no text search in this function).
- `GET /search/sentence-annotations/columns` (SE:92-105): enum order plus text metadata by id. Errors 403.
- `POST /search/sentence-annotations/groups` (SE:239-253): complete group order; filter 500; `search_query` ignored.
- `POST /search/source-documents` (SE:127-151): `find_sdocs` (`core/search/sdoc_search/sdoc_search.py:195-292`), reads only. Without a query the ids come from SQL with the row key (sdoc_search.py:114-121); with a query from Elasticsearch (`core/doc/sdoc_elastic_crud.py:35-88`, `repos/elastic/elastic_crud_base.py:219-226`): ordered by score only, no tie-breaker, and the request's sorts are dropped (sdoc_search.py:166-174 turn the sorted ids into a set). Errors 403, 404, 400, 422, and 500: the filter (above), and a page beyond the Elasticsearch window (`page_size > 10000` or `page_number*page_size > 10000`) raises `ValueError` (elastic_crud_base.py:180-185; the DTO has no upper bound, `search_dto.py:203-208`). Lists: `hits`/`sub_rows` follow the hit order, folders in first-appearance order (sdoc_search.py:232-234), annotators and tags ordered (`aggregate_ids`), but `sdocs[*].memo_ids` unordered. `folder_id` in the body is a filter (a foreign id matches nothing).
- `GET /search/source-documents/columns` (SE:54-64): enum order plus metadata by id (sdoc_search.py:28-47). Errors 403.
- `POST /search/span-annotations` (SE:188-202): `find_span_annotations` (`span_anno_search.py:49-138`); rows complete, `tag_ids` (:131) and the `memo_ids` of `code`/`sdoc` unordered; filter 500.
- `GET /search/span-annotations/columns` (SE:76-89): enum order plus text metadata by id. Errors 403.
- `POST /search/span-annotations/groups` (SE:205-219): complete group order; filter 500.
- `GET /search-views?entity_type=` (SVE:48-66): the logged-in user's views (`search_view_crud.py:48-65`), ordered `position, id` (:63). Lists inside a view (`filters.items`, `sorts`, `selected_properties`) in the stored request order. Errors 403, 422. Required filter: `EXC:required-filter` (rule 3.1). Personal, but stored per project (PK `(project_id, id)`), so 5.2 n/a.
- `PUT /search-views` (SVE:25-42): `SearchViewService.create` (`search_view_service.py:174-226`) stores the view for the logged-in user (`user_id=authz_user.user.id`, SVE:39; no `user_id` in the create DTOs, `search_view_dto.py:24-145`), appended after the last position. Errors 403, 422 (validators `search_view_dto.py:55-87`), 409 for a duplicate name (unique index `search_view_orm.py:75-82`). The ids inside the stored filter are filter values, not references.
- `PATCH /search-views/reorder` (SVE:72-96): `crud_search_view.reorder` (`search_view_crud.py:87-121`) sets the positions of the user's views of the entity type; answers the changed views in the order of the request (:115). Errors 403, 422 (duplicates, `search_view_dto.py:332-337`), 400 `InvalidSearchViewOrderError` (:107-113) also for an unknown or foreign view id.
- `DELETE /search-views/{search_view_id}` (SVE:126-144): reads (404), `assert_is_same_user` (SVE:140, `ForbiddenError` 403 for another member's view, `core/auth/authz_user.py:39-40,73-77`), snapshot, deletes; answers the deleted view.
- `PATCH /search-views/{search_view_id}` (SVE:99-120): reads (SVE:113, 404), 403 for another member's view (SVE:114), `crud_search_view.update` → `update_multi` → `_merge` (`search_view_crud.py:69-83,123-154`), which re-validates the merged state with `type(current).model_validate(merged_data)` (:139). The merged-state validators raise for request input that the update DTO accepts: `{"group_by": null}` on a board view or `{"layout": "board"}` on a view without a group (`search_view_dto.py:83-87`), or a non-groupable `group_by` (`:69-75`; the update DTO has no such validator) → pydantic `ValidationError` inside the CRUD → 500. Other errors 409 (duplicate name), 422.

</details>

<details>
<summary>Group G: reading check (tags, timeline analyses, whiteboards, word frequencies)</summary>

#### Shared facts used by several rows

- **403**: every route uses `project_router` (`common/project_router.py:43-58`): a non-member gets 403; `/word-frequencies` also checks the feature `WORD_FREQUENCY` (`modules/word_frequency/word_frequency_endpoint.py:13-15`). Tags (core), timeline analyses and whiteboards have no feature (`timeline_analysis_endpoint.py:18`, `whiteboard_endpoint.py:18`), and no `register_feature` exists for them.
- **Mapped exceptions**: `NoSuchElementError` -> `NotFoundError` -> 404 (`repos/db/sql_exceptions.py:5`, `common/common_exceptions.py:6`); `DuplicateIdsError` -> 400 (`common/common_exceptions.py:15`); `TagOwnParentError` -> 400 (`core/tag/tag_exceptions.py:6`); `IntegrityError` FK/unique -> 409, any other `IntegrityError` -> 500 (`bootstrap.py:398-418`); the search errors (`OperatorNotCompatibleWithColumnError`, `InvalidFilterValueError`, `InvalidFilterValueFormatError`, `FilterValueNotFoundError`) -> 400 (`systems/search_system/search_system_exceptions.py:11-77`). No handler exists for `ValueError`, `AssertionError` or pydantic's `ValidationError` raised inside a handler: they end in 500.
- **Empty or null update**: `UpdateDTOBase` (`repos/db/dto_base.py:22-40`) rejects an update without a set field and an explicit null of a NOT NULL field at request parsing: 422.
- **ProjectCRUDBase**: `read`/`exists`/`update`/`delete` read by `(project_id, id)` and raise `NoSuchElementError` (`repos/db/crud_base.py:216-225`, `315-321`); `update_multi` and `read_by_ids` return in the order of the ids (`repos/db/crud_base.py:227-239`, `263-287`; `repos/db/project_crud_base.py:119-147`); `delete` reads first, then deletes (`repos/db/project_crud_base.py:151-154`).
- **memo_ids is unordered**: `TagRead.memo_ids` (`core/tag/tag_dto.py:45`, from `TagORM.memo_ids`, `core/tag/tag_orm.py:107-111`) is built from `ObjectHandleORM.attached_memos` (`core/memo/object_handle_orm.py:47-53`), a relationship without `order_by`. The same property is used by `CodeORM` (`core/code/code_orm.py:118`), `SourceDocumentORM` (`core/doc/source_document_orm.py:170`), `SpanAnnotationORM` (`core/annotation/span_annotation_orm.py:166`), `SentenceAnnotationORM` (`core/annotation/sentence_annotation_orm.py:135`) and `BBoxAnnotationORM` (`core/annotation/bbox_annotation_orm.py:137`). For comparison, `group_ids` is sorted explicitly (`core/annotation/span_annotation_orm.py:161-163`). Every answer with a non-empty `memo_ids` therefore has a list in an undefined order.
- **Filter values that end in 500** (shared search system, used by word frequencies and timeline analysis concepts): `IDLR_CONTAINS`/`IDLR_NOT_CONTAINS` with a list value on an aggregated-array column raise `ValueError("Invalid value for IDListOperator!")` (`systems/search_system/filtering_operators.py:251-252`, reached through `:305-308`); a non-numeric string for an ID-list operator raises `ValueError` from `int(value)` (`filtering_operators.py:257`, `:284`) or from `int(expr.value)` in `resolve_recursive_filter` (`systems/search_system/filtering.py:378`, `:390`). `FilterValue` allows `str` and `list[str]` (`filtering_operators.py:13`), so request parsing accepts these values. A metadata column (int) with a mismatched operator is not validated (`filtering.py:110-119`, as its own docstring says) and fails only when the query runs.

#### Evidence per endpoint

- `GET /tags`: `tag_endpoint.py:94-106` -> `crud_tag.read_by_project` (`core/tag/tag_crud.py:20-40`), optional join on the link table for `sdoc_id` (`:34-39`), a filter id of another project matches nothing. Errors 403, 422. Order: `ORDER BY tag.id` (`tag_crud.py:40`, unique within the project) ok, but `memo_ids` of each tag is unordered (see shared facts) -> 4c NO. 2.5: this is the "other side" read `GET /tags?sdoc_id=` named in the rule.
- `PUT /tags`: `tag_endpoint.py:44-59` -> `crud_tag.create` (`repos/db/project_crud_base.py:40-69`) inserts one tag. `parent_id` of another project or missing violates `FK_tag_parent_id` (`core/tag/tag_orm.py:99-104`) -> 409; a duplicate name violates `UC_tag_name_unique_per_project` (`tag_orm.py:94-98`) -> 409; 422. `memo_ids` of a new tag is always `[]` (no object handle; `tag_orm.py:109-110`), so 4c ok.
- `PATCH /tags/bulk`: `tag_endpoint.py:147-173` -> `crud_tag.update_multi` (`tag_crud.py:111-126`): `TagOwnParentError` 400 (`:120-122`), `DuplicateIdsError` 400 (`crud_base.py:354-361`), unknown id 404 (`crud_base.py:234-236`), parent FK / unique name 409. The `ValueError` for different lengths (`crud_base.py:350-353`) is unreachable (both lists come from the same body). Answer in request order (`crud_base.py:232-238`, via `project_crud_base.py:145`). 4c NO: `memo_ids` inside each item is unordered; the relationships are expired after the update and lazily reloaded without order (`crud_base.py:280-285`).
- `DELETE /tags/bulk/source-documents`: `tag_endpoint.py:255-281` -> `crud_tag.unlink_multi` (`tag_crud.py:210-240`) deletes link rows filtered by project; answer `_read_sdoc_tag_links` (`tag_endpoint.py:25-38`). Unknown or foreign tag ids and document ids are not read: they match nothing and the answer holds `sdoc_id: []` for an unknown document (`tag_endpoint.py:35-37`) -> 4b NO (#987, "removing tags by unknown ids matches nothing"). Errors found: 403, 422 only. Order: map keys in request order (`tag_endpoint.py:35-37`), tag ids per document `ORDER BY source_document_id, tag.id` (`tag_crud.py:102`).
- `PATCH /tags/bulk/source-documents`: `tag_endpoint.py:176-208` -> `link_multi` (`tag_crud.py:177-208`, `INSERT ... ON CONFLICT DO NOTHING`; an unknown/foreign document or tag in `link_tag_ids` violates the composite FKs `tag_orm.py:130-141` -> 409) then `unlink_multi` (`tag_crud.py:210-240`; unknown ids in `unlink_tag_ids` match nothing) -> 4b NO for the unlink half (#987). Main effect: links added and removed, so `PATCH` ok. Order as in row 4.
- `PUT /tags/bulk/source-documents`: `tag_endpoint.py:62-88` -> `link_multi` (`tag_crud.py:177-208`) inserts every document x tag pair; `ON CONFLICT DO NOTHING` only absorbs existing links, an unknown/foreign id violates the FK -> 409 (body ids of a write left to the composite FK, as the rule asks). Errors 403, 409, 422. Order as in row 4.
- `PATCH /tags/bulk/source-documents/replace`: `tag_endpoint.py:211-230` -> `crud_tag.set_tags_multi` (`tag_crud.py:242-273`): reads the current links (`:255-257`), unlinks the surplus, links the missing ones (FK -> 409 for an unknown tag, or an unknown document with a non-empty list). A document id of another project with an empty tag list is never read: nothing happens and the answer holds `{sdoc_id: []}` (`tag_endpoint.py:227`, `:35-37`) -> 4b NO. Order: keys in request order (`list(links.links)`, `tag_endpoint.py:227`), tag ids by tag id (`tag_crud.py:102`).
- `POST /tags/counts`: `tag_endpoint.py:306-325` -> `crud_tag.count_by_sdocs` (`tag_crud.py:130-175`), a pure read (`SELECT ... GROUP BY tag_id`). With `tag_ids=null` all tags of the project (`:150-153`). A tag id of another project answers `0` (docstring `tag_crud.py:148`, initialisation `:154`), a document of another project is not counted. Errors 403, 422; see `?` below. Answer is a map, no list. 6.1: `count` is in the standard list.
- `DELETE /tags/{tag_id}`: `tag_endpoint.py:284-300`: `crud_tag.read` (404), snapshot, `crud_tag.delete` (`project_crud_base.py:151-154`); child tags go by `ON DELETE CASCADE` of `FK_tag_parent_id` (`tag_orm.py:99-104`) and are neither answered nor emitted (answer is the deleted tag, so 4a ok). 4c NO: snapshot `memo_ids` unordered.
- `GET /tags/{tag_id}`: `tag_endpoint.py:109-121` -> `crud_tag.read` (404 via `crud_base.py:216-225`). 4c NO: `memo_ids` unordered.
- `PATCH /tags/{tag_id}`: `tag_endpoint.py:233-249` -> `crud_tag.update` -> overridden `update_multi` (`tag_crud.py:111-126`): 400 own parent, 404, 409 parent FK / unique name, 422 empty or `name: null`. 4c NO: `memo_ids` unordered. Observation: a cycle over two tags (A.parent=B, then B.parent=A) is stored without error; only the direct self-parent is checked (`tag_crud.py:120-122`).
- `GET /tags/{tag_id}/source-documents`: `tag_endpoint.py:124-141`: `crud_tag.exists(..., raise_error=True)` (404, `tag_endpoint.py:135`) then `crud_sdoc.read_by_tags` (`core/doc/source_document_crud.py:168-183`), `ORDER BY sourcedocument.id` (`:181`). 2.5: "list the members of a group" of the tag. Answer `list[int]`, plural noun ok.
- `GET /timeline-analyses`: `timeline_analysis_endpoint.py:74-85` -> `crud_timeline_analysis.read_by_project` (`modules/timeline_analysis/timeline_analysis_crud.py:19-30`), `ORDER BY id` (`:27`). Inner lists: `concepts` in the stored order (the order of the last update request, `timeline_analysis_service.py:104-126`, `:152-160`), `results` sorted by unique date (`timeline_analysis_service.py:306`, `:309-315`), `data_ids` by `aggregate_ids` = `array_agg(DISTINCT x ORDER BY x)` (`repos/db/sql_utils.py:6-11`). Errors 403.
- `PUT /timeline-analyses`: `timeline_analysis_endpoint.py:24-46` -> `crud.create` with `TimelineAnalysisCreateIntern` (name, type; settings/concepts from the server defaults `timeline_analysis_orm.py:28-41`). No FK in the body. Errors 403, 422. `concepts` is `[]`.
- `DELETE /timeline-analyses/{timeline_analysis_id}`: `timeline_analysis_endpoint.py:157-176` -> `crud.delete` (reads first: 404; `project_crud_base.py:151-154`); answers the deleted analysis. Lists as in row 13.
- `GET /timeline-analyses/{timeline_analysis_id}`: `timeline_analysis_endpoint.py:88-102` -> `crud.read` (404). Lists as in row 13.
- `PATCH /timeline-analyses/{timeline_analysis_id}`: `timeline_analysis_endpoint.py:108-130` -> `TimelineAnalysisService.update_timeline_analysis` (`timeline_analysis_service.py:56-160`): updates name/settings (`:77-83`, 404 for the path id), reads `settings.date_metadata_id` within the project (`:68-75`, 404), recomputes changed concepts (`:128-150`) and stores them (`:152-160`). 500 reachable from the body: (a) a concept whose `ta_specific_filter` type differs from the analysis type: the new concept gets the analysis type (`:109`) and the request's filter (`:111`), then `assert isinstance(...)` fails (`:204`, `:215`, `:233`, `:251`); (b) `settings.annotation_aggregation_type: null` (allowed by `timeline_analysis_dto.py:103-106`) for a sentence/span/bbox analysis -> `assert ... is not None` (`:218`, `:236`, `:254`); (c) the filter values in the shared facts. Both (a) and (b) run only when a date metadata is set (`:199`). Mapped codes found: 403, 404, 400 (search errors), 422. -> 4b NO. Order as in row 13. Observation: a non-date metadata as `date_metadata_id` is accepted and only yields empty results (`:272-289`). Another observation, not a REST rule: `filter_hash` uses Python's `hash()` of a string (`:113`), which changes between processes.
- `PUT /timeline-analyses/{timeline_analysis_id}/duplicate`: `timeline_analysis_endpoint.py:49-68` -> `crud.duplicate_by_id` (`timeline_analysis_crud.py:34-49`): read (404) then create of a copy; answers the new copy. Rule 2.3 example `PUT /whiteboards/{id}/duplicate`.
- `PATCH /timeline-analyses/{timeline_analysis_id}/recompute`: `timeline_analysis_endpoint.py:133-151` -> `recompute_timeline_analysis` (`timeline_analysis_service.py:163-189`): read (404), recompute every stored concept, store the concepts (`:181-188`). Synchronous, no job, so 5.1 n/a. The asserts of row 17 are not reachable here: a stored analysis with a date metadata had all its concepts computed successfully when the date or the concepts were last stored. 404 for a metadata column of a concept filter that was deleted since (`systems/search_system/search_builder.py:178-183`). Errors 403, 404. Order as in row 13.
- `GET /whiteboards`: `whiteboard_endpoint.py:70-81` -> `crud_whiteboard.read_by_project` (`modules/whiteboard/whiteboard_crud.py:16-25`), `ORDER BY id` (`:22`); `content.nodes`/`edges` in their stored order (the order of the last update). Errors 403.
- `PUT /whiteboards`: `whiteboard_endpoint.py:24-44` -> `crud.create` with title only; content from the server default (`whiteboard_orm.py:36-41`). Errors 403, 422.
- `DELETE /whiteboards/{whiteboard_id}`: `whiteboard_endpoint.py:149-164` -> `crud.delete` (read first, 404); answers the deleted whiteboard.
- `GET /whiteboards/{whiteboard_id}`: `whiteboard_endpoint.py:84-96` -> `crud.read` (404).
- `PATCH /whiteboards/{whiteboard_id}`: `whiteboard_endpoint.py:118-143`: stores `title` and/or the whole `content` JSON via `crud.update` (404 for the path id; 422 for empty or null). The ids inside the content (`sdocId`, `memoId`, `codeId`, `tagId`, `spanAnnotationId`, `sentenceAnnotationId`, `bboxAnnotationId`, `whiteboard_dto.py:82-134`) are held by no foreign key and are not read within the project -> stored unchecked, in breach of "Body ids: ... a JSON field ... is read within the project ... so it answers 404" (backend-endpoint instructions). Also a node whose `type` (free `WhiteboardNodeType | str`, `whiteboard_dto.py:144-146`) does not match its `data.type` (discriminator, `:147-161`) is accepted; it makes `GET .../data` answer 500 (row 25). -> 4b NO.
- `GET /whiteboards/{whiteboard_id}/data`: `whiteboard_endpoint.py:99-112` -> `WhiteboardService.read_whiteboard_data` (`modules/whiteboard/whiteboard_service.py:35-138`): read (404), groups nodes by `node.type` (`:45-47`), then `XNodeData.model_validate(node.data)` (`:63-65`, `:76-78`, `:89-91`, `:102`, `:113`); a node with `type: "sdoc"` but text data fails pydantic validation inside the handler -> 500 (no handler) -> 4b NO. `read_by_ids` raises 404 for an id not in the project, also for an object deleted after it was placed (`:70-72`, `:83-85`, `:96-98`, `:107-109`, `:117-119`); that matches the rule text ("an id the route reads") but makes the data of such a whiteboard unreadable. Order: sdocs/annotations/memos in node order (read_by_ids keeps the input order and repeats duplicates, `crud_base.py:227-239`; memos `core/memo/memo_utils.py:44-45`) ok; `codes` and `tags` come from `crud_project.read(...).codes` / `.tags` (`whiteboard_service.py:123-136`), relationships without `order_by` (`core/project/project_orm.py:64-69`, `:99-104`) -> undefined; and `memo_ids` inside every item is unordered -> 4c NO. 2.3: `/data` is one object, singular noun ok.
- `PUT /whiteboards/{whiteboard_id}/duplicate`: `whiteboard_endpoint.py:47-64` -> `crud_whiteboard.duplicate_by_id` (`whiteboard_crud.py:29-44`): read (404) then create a copy; answers the copy.
- `POST /word-frequencies`: `word_frequency_endpoint.py:41-60` -> `WordFrequencyService.word_frequency` (`modules/word_frequency/word_frequency_service.py:47-156`), a read (two `SearchBuilder` queries), stores nothing. Metadata column of another project -> 404 (`search_builder.py:178-183`); operator/column mismatch -> 400 (`filtering.py:103-131`); 403 (feature), 422. 500 reachable from the body: the filter values in the shared facts (`filtering_operators.py:252`, `:257`, `:284`; `filtering.py:378`, `:390`). Not run, but likely also 500: a sort by a metadata column (advertised `sortable=True` by `column_info.py:57-64`) or by `WF_SOURCE_DOCUMENT_NAME` names a column outside the `GROUP BY word` of the outer query (`word_frequency_service.py:119-135`). -> 4b NO. Order: the given sorts, else `ORDER BY` first column desc, always ended by the row key `word` (`search_builder.py:342-351`, row key `word_frequency_service.py:134`), and `word` is unique per group -> complete.
- `GET /word-frequencies/columns`: `word_frequency_endpoint.py:21-35` -> `word_frequency_info` (`word_frequency_service.py:29-45`): the enum columns in declaration order, then the text metadata `ORDER BY id` (`core/metadata/project_metadata_crud.py:136-140`). Errors 403. 6.1 `get_columns` is verb plus path noun.
- `POST /word-frequencies/export`: `word_frequency_endpoint.py:63-79` -> `word_frequency_export` (`word_frequency_service.py:158-187`): runs the same computation without paging and writes a temporary CSV (`crud_export_file.write`, `:181-186`), answers its URL (a string; 4a ok). EXC:export-verb for 1 and 2.3. 4b NO for the same filter values as row 27 (sorts are fixed to `[]`, `:162`, so only the filter cases apply). The answer holds no list (4c n/a).

</details>
