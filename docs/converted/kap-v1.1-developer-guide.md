Knowledge Analysis Platform (KAP)

Developer Guide

OpenAPI 3.1 Specification and API Method Call Sequences for Typical Workflows

| Parameter | Value |
|---|---|
| Product Version | 1.0.0 |
| Specification Version | OpenAPI 3.1.0 |
| Machine-Readable Specification | file kap-openapi-3.1.json, provided with this document |
| Document Date | 06.10.2026 |

## Contents

1. Purpose of This Document

2. API Overview

3. Authentication, Access Rights, and Tenant Context

4. General Conventions

5. Typical Workflows

6. Operations Reference

7. Enumerated Values Reference

## 1. Purpose of This Document

This document is intended for developers of external systems that connect to the KAP platform through the REST API, and for administrators who automate platform configuration. It describes API calling conventions and call sequences that implement typical business logic: connecting an external system, granting permissions, preparing configuration, processing documents, launching agents, and working with metrics, tenants, and configuration history.

The package consists of two parts:

- this document — calling conventions, typical workflows with examples, and an operations reference;

- file kap-openapi-3.1.json — a machine-readable OpenAPI 3.1.0 specification: the complete list of operations, parameters, request and response schemas, codes, and error types. The file is used to generate clients and automated tests.

Notation used in the examples:

- <…> — a value supplied by the developer (installation address, identifier, name) or returned by the platform (identifier, date and time, token);

- request and response bodies are shown according to the specification schemas; fields not needed for a workflow step are omitted from responses, and the complete set of fields is specified in the specification;

- Secret values are not included in this document: keys and passwords are passed as a reference to a secret version in an external secrets store (section 4.5).

## 2. API Overview

### 2.1. Platform Interfaces

The platform's programmatic interface is a REST API. Operations are published under the prefix /api. OAuth 2.0 token issuance and revocation operations are located at the root: /oauth/token and /oauth/revoke. The administrative panel is available at the same address at /admin.

| https://<адрес API>/api/<путь операции> |
|---|

### 2.2. API Description Published by the Installation

Each installation publishes its API description at the standard addresses:

| Resource | Address | Purpose |
|---|---|---|
| Swagger UI | /docs | Interactive description with the ability to invoke operations |
| ReDoc | /redoc | Description for reading |
| OpenAPI JSON | /openapi.json | Machine-Readable OpenAPI 3.1.0 Specification |

The info.version field in the specification contains the version of the installed build. The specification for an installation running in production mode does not include a debug authentication scheme; the kap-openapi-3.1.json file included in the package corresponds to this mode.

### 2.3. Data Formats

- Request and response bodies use JSON (Content-Type: application/json). Exceptions: OAuth token retrieval and revocation (application/x-www-form-urlencoded) and downloading file contents (application/octet-stream).

- Date and time — ISO 8601 with time zone.

- Identifiers — UUIDs.

- Request body size — no more than 1 MiB; larger requests are rejected with code 413 and type request_entity_too_large_error.

### 2.4. Request ID

Each response contains the x-request-id header with the request ID. The ID is recorded in the platform logs and audit log (field request_id). When contacting support about an error, provide the value of this header.

| x-request-id: <uuid> |
|---|

## 3. Authentication, Access Rights, and Tenant Context

### 3.1. Authentication Methods

All operations, except health checks /api/health/*, require an Authorization header with a Bearer token. The specification describes the following schemes:

| Scheme in the specification | Who uses it | How the token is obtained |
|---|---|---|
| KAPClientCredentials, M2MAuth | External systems. Service account (account_type: service_account) in a single tenant | OAuth 2.0 Client Credentials: POST /oauth/token using OAuth client credentials (scenario 5.1) |
| JWTAuth | User accounts, including the installation superuser | User API token issued in the admin console on the account details page |

External system integrations use a service account and OAuth 2.0 Client Credentials. The user API token is a legacy mechanism: it is retained for compatibility, and new integrations are not built on it. A user token is required where a service account is not applicable: installation superuser operations and OAuth client management operations /api/oauth-clients, which accept only the JWTAuth.

Single sign-on (SSO) and M2M authentication are enabled by an installation parameter and are disabled by default. When the parameter is disabled, the API does not include the following operations: /oauth/token, /oauth/revoke, /api/oauth-clients, /api/oidc/group-mappings and /api/users/{user_id}/external-identities.

Responses for authentication failures:

| Code | When returned |
|---|---|
| 401 | The Authorization header is missing, or the token is invalid, expired, or revoked |
| 503 | The token validation store is unavailable; the response includes a Retry-After |

### 3.2. Access Rights

Each operation requires a permission of the form <resource type>:<action>, for example agent:execute. The required permission is specified in the operation description in the specification and in the reference for section 6. Permissions are included in roles; a role is assigned to a group for all resources of a type (scope ALL) or for one resource (scope RESOURCE); an account receives roles through group membership (scenario 5.2). System roles: administrator, analyst, viewer. Custom roles are created in the admin console; roles can only be read through the API.

| Code | Meaning |
|---|---|
| 403 | The caller has no required permission for any resource (forbidden_error) |
| 404 | The object does not exist or is outside the caller's access scope. Responses are identical in these two cases to avoid revealing the existence of objects belonging to others |

### 3.3. Tenant Context

All platform data belongs to tenants. A regular or service account always operates within its own tenant; the X-Tenant-ID header is optional for these accounts and may specify only their own tenant. An installation superuser does not belong to a tenant and specifies the tenant using the X-Tenant-ID header in every request for tenant data. Operations under /api/tenants are cross-tenant: the target tenant is specified by the ID in the path; the X-Tenant-ID header does not change it.

| X-Tenant-ID: <tenant uuid> |
|---|

| Code | Error type | When returned |
|---|---|---|
| 422 | tenant_context_not_initialized | Tenant is not specified: the superuser did not provide X-Tenant-ID |
| 403 | tenant_selection_forbidden | The account specified another tenant in X-Tenant-ID |
| 403 | tenant_inactive | Tenant is deactivated |
| 404 | tenant_not_found | A tenant with the specified ID does not exist |
| 400 | cross_tenant_reference | The request body references an object belonging to another tenant |

## 4. General Conventions

### 4.1. Pagination

List operations accept the parameters limit (from 1 to 200, 20 by default) and offset (from 0, 0 by default). The response contains the fields items, total, limit, offset, has_next. The access scope is applied before totalis calculated, so total reflects only the records available to the caller.

| { "items": [ "<record>" ], "total": "<number of records>", "limit": 20, "offset": 0, "has_next": false} |
|---|

### 4.2. Sorting and Filtering

- The sort parameter can be passed multiple times; fields are applied in the order passed, and a - sign before a field name indicates descending order. Allowed fields and the default order are specified in the description of each operation in the specification.

- A filter is written as a field name (exact match) or a field name with an operator suffix: name__contains, status__in, created_at__between, occurred_at__ge and others. Filters are combined using logical AND. Allowed filters are specified in the operation description.

- An unknown sort field, unknown filter, or invalid value is rejected with code 422.

| GET /api/agents?limit=50&offset=0&sort=-created_at&name__contains=report |
|---|

### 4.3. Error Format

Errors are returned in a uniform format:

| { "type": "<machine-readable error type>", "message": "<human-readable description>", "data": {}} |
|---|

A request validation error (422) lists all rejected fields at once: each data.errors element contains the field path location and the error type type.

| { "type": "validation_error", "message": "Validation failed.", "data": { "errors": [ { "location": [ "<path>", "<fields>" ], "message": "<description>", "type": "<field error type>" } ] }} |
|---|

Response codes and client actions:

| Code | Meaning | Client action |
|---|---|---|
| 400 | Invalid request | Correct the request |
| 401 | No valid authentication | Obtain a new token |
| 403 | No permission for the operation or the field is prohibited for the subject | Request permissions from the administrator |
| 404 | Object is missing or outside the access scope | Check the ID, tenant, and permissions |
| 409 | State conflict: reference to an object from another resource, concurrent configuration change, invalid state transition | Read the current status, resolve the cause, retry |
| 413 | Request body larger than 1 MiB | Reduce the request body |
| 422 | Body, parameters, filters, or sorting validation error | Correct the fields listed in the response |
| 429 | Request rate limit exceeded | Retry after the number of seconds in the header Retry-After |
| 503 | Unavailable dependency: storage, queue, secret store, rate limit counter store | Retry later; if a header is present Retry-After — no earlier than the specified time |
| 500 | Internal error (internal_server_error) | Report the value of x-request-id |

### 4.4. Request Rate Limiting

The request rate is limited for each “caller–path template” pair. Typical values: reads — 20 requests per second; changes and runs — 5 requests per second; creation and revocation of OAuth clients — 2 requests per second. The limit for each operation is specified in the Section 6 reference and in the operation description in the specification. If the limit is exceeded, code 429 is returned with the Retry-After.

### 4.5. Secrets

Resource credentials — model provider API key (settings.api_key), S3 connector keys (config.auth.access_key, config.auth.secret_key), MCP server secret headers (headers— are passed as a reference to a secret version previously stored in an external secrets store (HashiCorp Vault or Azure Key Vault). The platform does not write secret values to storage.

| { "$secret": { "backend": "vault", "secret_id": "<secret UUID>", "version": "1" }} |
|---|

- backend — vault or azure_key_vault; version is required.

- In responses, the secret value is not returned; instead, an indicator of its presence is returned: {"is_set": true}.

- In secrets storage mode, required the plaintext value is rejected with code 422 and field error type secret_plaintext_forbidden.

- If the secret store is not configured or is unavailable, the write operation is rejected with code 503 (secret_provider_not_configured, secret_provider_unavailable).

- Exception — client_secret of the OAuth client: it is returned once in the response to client creation.

### 4.6. Asynchronous Operations

Resource-intensive operations — starting an agent and starting a pipeline — are asynchronous. The start operation returns the task ID as soon as it is registered, not after it has been executed. The task status is obtained by polling its card; the recommended polling interval is 2–5 seconds. Public task statuses:

| Condition | Value |
|---|---|
| waiting | The task has been registered and is not yet being executed |
| running | The task is being performed |
| succeeded | Task completed successfully; the result is in the field result |
| failed | The task completed with an error; description in the error |
| canceled | Task canceled |

A cancellation request is accepted with code 202 and means a request to stop: a job that has not yet been submitted for execution is canceled immediately; a running job is stopped at the nearest safe point. A repeated cancellation again returns 202 and changes nothing. Canceling a job in the succeeded or failed state is rejected with code 409.

### 4.7. Configuration Changes

- Configuration resources — model providers, connectors, entity types, pipeline, collections, agent schemas, MCP servers, and agents — are stored in PostgreSQL and modified through the REST API. An accepted change is applied without restarting the platform.

- Each change that modifies a tenant’s configuration creates a new configuration version (scenario 5.10). A request that makes no changes returns the current state and does not create a version.

- PATCH modifies only the fields provided. The rules for merging nested objects are specified in the operation description in the specification.

- Deleting a model provider, connector, MCP server, entity type, agent schema, pipeline, or agent deactivates it: the record retains its identifier. Creating a resource with the name of a deactivated resource restores it with its previous identifier; in this case, a connector, MCP server, or pipeline returns 200 instead of 201.

- Deleting a resource referenced by other resources is rejected with code 409; the response lists the referencing resources. References are not rewritten automatically.

- A concurrent configuration change is rejected with code 409; read the current state and retry the request.

- Resources reference each other by name: model_ref, pipeline_ref, connectors, collections, input_schema_ref, output_schema_ref, entity_type_ref. An unresolved reference is rejected with code 422.

### 4.8. Agent Job Completion Notification

If callback_urlis provided when launching an agent job, after the job completes the platform sends a request to that address POST with a JSON body and the headers from callback_headers:

| { "request_id": "<launch request ID>", "job_id": "<job uuid>", "user_id": "<uuid of the account that launched the job>", "status": "succeeded", "result": "<agent result>", "error": null} |
|---|

- The connection timeout is 10 seconds; the request timeout is 30 seconds.

- A response outside the 2xx range or a timeout is considered a failed delivery; delivery is retried with increasing delays of 10 s, 30 s, and 60 s, then with the delay doubling up to 1 hour, for no more than 25 attempts in total.

- A failed delivery does not change the job’s status or result; the result is always available by polling the job record.

- callback_headers are stored with the job; use separate revocable credentials for authentication on the receiving side.

## 5. Common Workflows

Each workflow describes a sequence of calls for a single application task: prerequisites, a table of steps with the required permissions and expected result, followed by the requests and responses for each step. All requests include the Authorization: Bearer <access_token>header; it is shown in the examples only where it is relevant to the step.

### 5.1. Connecting an External System Using OAuth 2.0 Client Credentials

Task: Provide an external system with its own credentials, obtain an access token, and call a protected operation, then replace or revoke the credentials.

Prerequisites:

- the single sign-on and M2M authentication setting is enabled in the installation;

- an administrator with the is_staff flag and the user:create permission (or user:manage), rbac:manage, oauth_client:create permission (or oauth_client:manage) uses a user token ( JWTAuth);

- a group exists with a role sufficient for the integration tasks (scenario 5.2).

| № | Call | Permission | Expected Result |
|---|---|---|---|
| 1 | POST /api/users | user:create or user:manage; rbac:manage; is_staff flag | 201, service account created in the group |
| 2 | POST /api/oauth-clients | oauth_client:create or oauth_client:manage | 201, client_id and returned only once client_secret |
| 3 | POST /oauth/token | OAuth client credentials (HTTP Basic) | 200, access_token, expires_in, scope: kap.api |
| 4 | GET /api/users/me | authenticated account | 200, account_type: service_account |
| 5 | POST /api/oauth-clients/{oauth_client_id}/revoke | oauth_client:manage | 200, status: revoked |
| 6 | POST /oauth/revoke | OAuth client credentials (HTTP Basic) | 200, token revoked |

#### Step 1. Create a service account and add it to a group

A service account is created using the user management operation with account_type: service_account. It cannot have a password, log in to the admin panel, or have administrative privileges. Permissions are determined by the group roles from group_ids.

Request

| POST /api/usersContent-Type: application/json{ "username": "<account_name>", "account_type": "service_account", "description": "<integration purpose>", "group_ids": [ "<group uuid>" ]} |
|---|

Response 201

| { "id": "<account uuid>", "username": "<account_name>", "account_type": "service_account", "is_staff": false, "is_superuser": false, "is_active": true, "groups": [ { "id": "<group uuid>", "name": "<group name>" } ], "effective_roles": [ { "code": "<role code>" } ], "created_at": "<date and time in ISO 8601, UTC>"} |
|---|

Possible errors: 400; 401; 403 (tenant_inactive, tenant_selection_forbidden, forbidden_error, quota_exceeded); 404 (tenant_not_found, group_not_found); 422 (tenant_context_not_initialized, validation_error); 503 (service_unavailable_error, tenant_quota_lock_busy).

#### Step 2. Create an OAuth client for the service account

The operation accepts only a user token (JWTAuth). client_secret is returned only once—in this response—and is not issued again; store it in the external system’s secret store. The optional field expires_at specifies the credentials’ expiration time.

Request

| POST /api/oauth-clientsAuthorization: Bearer <administrator user token>Content-Type: application/json{ "user_id": "<account uuid>", "label": "<client label>"} |
|---|

Response 201

| { "id": "<OAuth client uuid>", "user_id": "<account uuid>", "client_id": "<client_id>", "label": "<client label>", "status": "active", "expires_at": null, "client_secret": "<client_secret>", "created_at": "<date and time in ISO 8601, UTC>"} |
|---|

Possible errors: 400; 401; 403 (tenant_inactive, tenant_selection_forbidden, forbidden_error); 404 (tenant_not_found, service_account_not_found); 422 (tenant_context_not_initialized, validation_error, oauth_client_create_form); 503 (service_unavailable_error).

#### Step 3. Obtain an access token

The request is sent without the /apiprefix. Client credentials are sent only in the HTTP Basic header; a request with client_id and client_secret in the body is rejected. The body is application/x-www-form-urlencoded. The scope is fixed (kap.api) and does not expand permissions. No refresh token is issued: when expires_in seconds have elapsed, repeat the request.

Request

| POST /oauth/tokenAuthorization: Basic <base64(client_id:client_secret)>Content-Type: application/x-www-form-urlencodedgrant_type=client_credentials&scope=kap.api |
|---|

Response 200

| { "access_token": "<access_token>", "token_type": "Bearer", "expires_in": "<validity period in seconds>", "scope": "kap.api"} |
|---|

Errors are returned in the OAuth 2.0 protocol format with codes 400 and 401.

#### Step 4. Call a protected operation

Request

| GET /api/users/meAuthorization: Bearer <access_token> |
|---|

Response 200

| { "id": "<account uuid>", "username": "<account_name>", "account_type": "service_account", "is_active": true} |
|---|

Permissions are checked on every request against the account's current group membership. A valid token without the required permission receives a 403 response.

#### Step 5. Replace credentials and revoke the old OAuth client

Rotation is performed by creating a new OAuth client (step 2), switching the external system to the new credentials, and revoking the old client. Revocation is irreversible; repeating the revocation changes nothing. Deactivating a service account (POST /api/users/{user_id}/deactivate) revokes all its OAuth clients and issued tokens.

Request

| POST /api/oauth-clients/{oauth_client_id}/revokeAuthorization: Bearer <administrator user token> |
|---|

Response 200

| { "id": "<OAuth client uuid>", "status": "revoked", "revoked_at": "<date and time in ISO 8601, UTC>"} |
|---|

#### Step 6. Revoke an individual token

The token is revoked by the OAuth client that issued it. The response is always 200 with an empty body, including for an unknown or already revoked token.

Request

| POST /oauth/revokeAuthorization: Basic <base64(client_id:client_secret)>Content-Type: application/x-www-form-urlencodedtoken=<access_token> |
|---|

### 5.2. Granting permissions through groups and roles

Task: Give accounts permission to run agents, and some of them permission to run pipelines as well; restrict access to a single agent. Permissions are granted only through groups: a role is assigned to a group, and an account receives the role through group membership.

Prerequisites:

- an account token with the rbac:manage permission in the tenant;

- a custom role with the required set of permissions has been created in the admin panel (Roles section), if the system roles administrator, analyst, viewer are insufficient;

- the accounts to which permissions will be granted exist (scenario 5.1, step 1).

| № | Call | Permission | Expected result |
|---|---|---|---|
| 1 | GET /api/roles | rbac:read | 200, roles with permissions; select the id of the role |
| 2 | GET /api/permissions | rbac:read | 200, permission catalog |
| 3 | POST /api/groups | rbac:manage | 201, group created |
| 4 | POST /api/groups/{group_id}/access-grants | rbac:manage | 201, role assigned to group |
| 5 | POST /api/groups/{group_id}/users | rbac:manage | 201, account added to group |
| 6 | GET /api/users/{user_id} | user:read | 200, group in groups, role in effective_roles |
| 7 | POST /api/agents/{agent_id}/jobs | agent:execute | 201 if permission is granted, 403 otherwise |

#### Step 1. Find a role

Request

| GET /api/roles?code=analyst |
|---|

Response 200

| { "items": [ { "id": "<role uuid>", "code": "analyst", "name": "<role name>", "is_system": true, "permissions": [ { "code": "agent:read", "resource_type": "agent", "action": "read" }, { "code": "agent:execute", "resource_type": "agent", "action": "execute" }, { "code": "collection:read", "resource_type": "collection", "action": "read" } ] } ], "total": 1, "limit": 20, "offset": 0, "has_next": false} |
|---|

#### Step 2. Retrieve the permissions catalog

The catalog is immutable; it defines which permissions a role can contain.

Request

| GET /api/permissions?resource_type=pipeline |
|---|

Response 200

| { "items": [ { "id": "<uuid>", "code": "pipeline:execute", "resource_type": "pipeline", "action": "execute" } ], "total": "<number>", "limit": 20, "offset": 0, "has_next": false} |
|---|

#### Step 3. Create a group

The group name must be unique; duplicate names are rejected with code 409. Deleting a group via the API is not supported.

Request

| POST /api/groupsContent-Type: application/json{ "name": "<group name>", "description": "<group purpose>"} |
|---|

Response 201

| { "id": "<group uuid>", "name": "<group name>", "description": "<group purpose>", "is_active": true, "created_at": "<date and time in ISO 8601, UTC>", "updated_at": "<date and time in ISO 8601, UTC>"} |
|---|

#### Step 4. Assign a role to the group

Scope ALL applies the role to all resources of type resource_type, resource_id is not passed. Scope RESOURCE limits the role to a single resource, resource_id is required. Types audit, rbac, user accept only ALL. Duplicate assignments are rejected with code 409.

Assignment to all agents:

Request

| POST /api/groups/{group_id}/access-grantsContent-Type: application/json{ "role_id": "<role uuid>", "resource_type": "agent", "scope": "ALL"} |
|---|

Assignment to one agent:

Request

| POST /api/groups/{group_id}/access-grantsContent-Type: application/json{ "role_id": "<role uuid>", "resource_type": "agent", "scope": "RESOURCE", "resource_id": "<agent uuid>"} |
|---|

Response 201

| { "id": "<assignment uuid>", "group_id": "<group uuid>", "role_id": "<role uuid>", "resource_type": "agent", "scope": "RESOURCE", "resource_id": "<agent uuid>", "created_at": "<date and time in ISO 8601, UTC>"} |
|---|

Running a pipeline checks access to the pipeline itself and to the collection and connector specified in the request body. The group running the pipeline must be assigned roles for the resource types pipeline, collection and connector.

Possible errors: 400; 401; 403 (tenant_inactive, tenant_selection_forbidden, forbidden_error); 404 (tenant_not_found, group_not_found, role_not_found); 409; 422 (tenant_context_not_initialized, validation_error); 503 (service_unavailable_error).

#### Step 5. Add a user account to the group

Request

| POST /api/groups/{group_id}/usersContent-Type: application/json{ "user_id": "<user account uuid>"} |
|---|

Response 201

| { "group_id": "<group uuid>", "user_id": "<user account uuid>", "created_at": "<date and time in ISO 8601, UTC>"} |
|---|

#### Step 6. Check the account’s effective roles

Request

| GET /api/users/{user_id} |
|---|

Response 200

| { "id": "<account UUID>", "username": "<name>", "groups": [ { "id": "<group UUID>", "name": "<group name>" } ], "effective_roles": [ { "code": "analyst" } ]} |
|---|

#### Step 7. Check access

With a token for an account in a group with the role analyst on type agent: POST /api/agents/{agent_id}/jobs returns 201, POST /api/pipelines/{pipeline_id}/run returns 403 because the role does not have the pipeline:executepermission. For a group assigned to a single agent, launching another agent returns 403, while GET /api/agents returns only the permitted agent.

Permissions are revoked by deleting the assignment (DELETE /api/groups/{group_id}/access-grants/{grant_id}) or by removing the account from the group (DELETE /api/groups/{group_id}/users/{user_id}); both operations return 204.

### 5.3. Tenants: creation, quotas, and queue policies

Task: Serve multiple customers in a single installation—create a tenant with quotas, set task queue policies, populate the tenant with accounts, and verify data isolation.

Prerequisites:

- An installation superuser token; tenant creation, reading the global tenant list, changing the active status and quotas, and reading and setting queue policies are available only to the superuser.

| № | Call | Permission | Expected result |
|---|---|---|---|
| 1 | POST /api/tenants | superuser only | 201, tenant with built-in administrator, analyst, viewer roles |
| 2 | PUT /api/tenants/{tenant_id}/queue-policies/{queue} | superuser only | 201 for kap.agent and for kap.pipeline |
| 3 | POST /api/users | user:create or user:manage; rbac:manage; is_staff flag | 201, account in the tenant (with X-Tenant-ID) |
| 4 | GET /api/tenants/{tenant_id} | tenant:read | 200, quotas and usage |
| 5 | PATCH /api/tenants/{tenant_id} | tenant:update | 200, quotas updated |
| 6 | GET /api/agents | agent:read | data for own tenant only; 403 for another tenant’s X-Tenant-ID |

#### Step 1. Create a tenant

Quota null or a missing field means the tenant is not limited by this quota; 0 means growth is prohibited. Quotas limit the number of active agents, collections, and accounts. Tenant names do not have to be unique: repeating the request creates another tenant.

Request

| POST /api/tenantsAuthorization: Bearer <superuser token>Content-Type: application/json{ "name": "<tenant name>", "max_agents": 20, "max_collections": 10, "max_users": 50} |
|---|

Response 201

| { "id": "<tenant UUID>", "name": "<tenant name>", "is_active": true, "max_agents": 20, "max_collections": 10, "max_users": 50, "used_agents": 0, "used_collections": 0, "used_users": 0, "created_at": "<date and time in ISO 8601, UTC>", "updated_at": "<date and time in ISO 8601, UTC>"} |
|---|

#### Step 2. Set the tenant’s queue policies

The policy is set for each of the two queues: kap.agent (agent tasks) and kap.pipeline (collection file processing). All three fields are required: scheduling_weight — the share of the tenant’s new execution slots, max_in_flight_tasks — the number of the tenant’s tasks allowed to run simultaneously, priority_ceiling — the highest priority of the tenant’s tasks (0–3). A new policy returns 201; a replacement returns 200. With the RabbitMQ task broker, a background task for a tenant without a policy for its queue fails with tenant_queue_policy_missing; adding a policy later does not resume the task — the operation must be started again.

Request

| PUT /api/tenants/{tenant_id}/queue-policies/kap.agentContent-Type: application/json{ "scheduling_weight": 1, "max_in_flight_tasks": 10, "priority_ceiling": 3} |
|---|

Response 201

| { "tenant_id": "<tenant UUID>", "queue": "kap.agent", "scheduling_weight": 1, "max_in_flight_tasks": 10, "priority_ceiling": 3, "created_at": "<date and time in ISO 8601, UTC>", "updated_at": "<date and time in ISO 8601, UTC>"} |
|---|

The same request is made for the kap.pipeline.

#### Step 3. Create tenant accounts

The superuser operates within a tenant by specifying it in the X-Tenant-IDheader. Accounts, groups, and role assignments are created as in scenarios 5.1 and 5.2. If the quota is reached, creation is rejected with code 403 and type quota_exceeded; nothing is created.

Request

| POST /api/usersAuthorization: Bearer <superuser token>X-Tenant-ID: <tenant UUID>Content-Type: application/json{ "username": "<account_name>", "account_type": "service_account", "group_ids": [ "<tenant group UUID>" ]} |
|---|

#### Step 4. Read quotas and usage

A tenant account with the tenant:read permission can read only its own active tenant; a different tenant, an unknown tenant, and its own deactivated tenant all return the same 404 response.

Request

| GET /api/tenants/{tenant_id} |
|---|

Response 200

| { "id": "<tenant UUID>", "max_agents": 20, "used_agents": "<number of active agents>", "max_collections": 10, "used_collections": "<number>", "max_users": 50, "used_users": "<number>"} |
|---|

#### Step 5. Change quotas

A quota passed as nullis removed. Reducing a quota below current usage does not delete resources, but prevents growth. A tenant account that is not a superuser can change only its own tenant’s name ; a request with any other field is rejected in full with code 403 (tenant_field_forbidden).

Request

| PATCH /api/tenants/{tenant_id}Content-Type: application/json{ "max_agents": 30, "max_users": null} |
|---|

#### Step 6. Verify data isolation

Tenant A’s account receives only Tenant A’s agents from GET /api/agents . The same request with Tenant B’s X-Tenant-ID returns 403 (tenant_selection_forbidden); a request for Tenant B’s agent record returns 404; POST /api/tenants returns 403. The superuser receives data for the tenant specified in X-Tenant-ID.

### 5.4. Configuration setup: model provider, connector, pipeline, collection

Objective: Bring the tenant to a state where a collection receives documents from storage and processes them: connect models and storage, describe the processing pipeline, and create a collection.

Prerequisites:

- an account token with the tenant’s administrator role;

- secrets (model API key, S3 access keys) are stored in the external secrets store for the tenant; the secret_id and version number of each secret are known;

- A bucket in S3-compatible storage containing documents exists.

| № | Call | Permission | Expected result |
|---|---|---|---|
| 1 | POST /api/model-providers | model_provider:create | 201, model provider of type chat, key is a secret reference |
| 2 | POST /api/model-providers | model_provider:create | 201, model provider of type embedding |
| 3 | POST /api/model-providers/{provider_id}/check | model_provider:execute | 200, status: ok |
| 4 | POST /api/connectors | connector:create | 201, S3 connector |
| 5 | POST /api/connectors/{connector_id}/check | connector:execute | 200, status: ok |
| 6 | POST /api/pipelines | pipeline:create | 201, document processing pipeline |
| 7 | POST /api/collections | collection:create | 201, collection |

#### Step 1. Create a model provider

model_provider — openai or openai-api-compatible; model_type — chat or embedding; neither field can be changed after creation. Optional rpm, tpm, max_wait_seconds limit requests to the model within the tenant; tpm requires settings.params.max_tokens.

Request

| POST /api/model-providersContent-Type: application/json{ "name": "<provider name>", "model_type": "chat", "model_provider": "openai", "settings": { "model_name": "<model name>", "base_url": "<model API address>", "api_key": { "$secret": { "backend": "vault", "secret_id": "<secret uuid>", "version": "1" } } }} |
|---|

Response 201

| { "id": "<provider uuid>", "name": "<provider name>", "model_provider": "openai", "model_type": "chat", "model_name": "<model name>", "base_url": "<model API address>", "params": {}, "api_key": { "is_set": true }, "rpm": null, "tpm": null, "max_wait_seconds": 30.0, "created_at": "<date and time in ISO 8601, UTC>", "updated_at": "<date and time in ISO 8601, UTC>"} |
|---|

The same request with "api_key": "<plaintext value>" in secret-storage mode required returns 422 with a field error for settings.api_key of type secret_plaintext_forbidden. An embedding model provider is created with the same request using "model_type": "embedding".

Possible errors: 400; 401; 403 (tenant_inactive, tenant_selection_forbidden, forbidden_error, quota_exceeded); 404; 409; 422 (tenant_context_not_initialized, model_provider_create_form); 503 (model_provider_persistence_unavailable, secret_provider_not_configured, secret_provider_unavailable, tenant_quota_lock_busy, service_unavailable_error).

#### Step 2. Check model provider availability

The check contacts the provider address and the selected model and does not change the configuration. An unavailable provider is a check result (a 200 response with the corresponding status), not an API error.

Request

| POST /api/model-providers/{provider_id}/check |
|---|

Response 200

| { "status": "ok", "checked_at": "<date and time in ISO 8601, UTC>", "detail": "available", "provider_status_code": null, "retry_after_seconds": null} |
|---|

The values for status and detail are listed in Section 7.

#### Step 3. Create an S3 connector

Access keys are transmitted only as references to secret versions. settings.object_selector specifies the prefix and object selection patterns, settings.sync.interval — the synchronization interval (ISO 8601 duration, default PT3M), settings.sync.max_file_size — the maximum file size in bytes (default and maximum 1610612736). After creation, the connector is scanned on its schedule.

Request

| POST /api/connectorsContent-Type: application/json{ "name": "<connector_name>", "type": "s3", "settings": { "object_selector": { "prefix": "<prefix>/", "include_globs": [ "**/*.pdf", "**/*.docx" ], "exclude_globs": [] }, "sync": { "interval": "PT1H" } }, "config": { "bucket_name": "<bucket name>", "endpoint_url": "https://<S3 address>", "use_ssl": true, "verify_tls": true, "auth": { "type": "static_keys", "access_key": { "$secret": { "backend": "vault", "secret_id": "<secret uuid>", "version": "1" } }, "secret_key": { "$secret": { "backend": "vault", "secret_id": "<secret uuid>", "version": "1" } } } }} |
|---|

Response 201

| { "id": "<connector uuid>", "name": "<connector_name>", "type": "s3", "config": { "bucket_name": "<bucket name>", "auth": { "type": "static_keys", "access_key": { "is_set": true }, "secret_key": { "is_set": true } } }, "is_active": true} |
|---|

Possible errors: 400; 401; 403 (tenant_inactive, tenant_selection_forbidden, forbidden_error, quota_exceeded); 404; 409; 422 (tenant_context_not_initialized, connector_create_form); 503 (connector_persistence_unavailable, connector_schedule_unavailable, secret_provider_not_configured, secret_provider_unavailable, tenant_quota_lock_busy, service_unavailable_error).

#### Step 4. Check connector availability

The check connects to the storage and bucket, verifies the keys, and writes and deletes a temporary object. The configuration, schedule, and status are not changed. If unavailable, the 200 response contains status: unavailable and reason_code (section 7).

Request

| POST /api/connectors/{connector_id}/check |
|---|

Response 200

| { "status": "ok", "checked_at": "<date and time in ISO 8601, UTC>", "reason_code": null} |
|---|

#### Step 5. Create a document processing pipeline

The document pipeline (kind: document) consists of stages in the following order: parser, transformer (optional), embedding. The parser stage selects a parser based on the file extension: pdf, doc, docx or vision_model (requires a model of type chat). The transformer stage performs the summary and metadata tasks using a model of type chat. The embedding stage splits the text into chunks (chunk_size 50–4096, default 800; overlap 0–1024, default 120) and generates embeddings using a model of type embedding. The entire configuration is validated before it is saved.

Request

| POST /api/pipelinesContent-Type: application/json{ "name": "<pipeline_name>", "kind": "document", "stages": [ { "name": "parse", "type": "parser", "routes": [ { "match": { "extensions": [ "pdf" ] }, "parser": { "provider": "pdf", "output": "markdown" } }, { "match": { "extensions": [ "docx" ] }, "parser": { "provider": "docx", "output": "markdown" } } ] }, { "name": "transform", "type": "transformer", "config": { "model_ref": "<chat provider name>", "tasks": [ { "name": "summary" }, { "name": "metadata" } ] } }, { "name": "embed", "type": "embedding", "config": { "model_ref": "<embedding provider name>", "chunking": { "chunk_size": 800, "overlap": 120 } } } ]} |
|---|

Response 201

| { "id": "<pipeline uuid>", "name": "<pipeline_name>", "kind": "document", "stages": [ "<stages in saved form>" ], "is_active": true, "created_at": "<date and time in ISO 8601, UTC>", "updated_at": "<date and time in ISO 8601, UTC>"} |
|---|

Updating a pipeline (PATCH /api/pipelines/{pipeline_id}) completely reprocesses every collection that uses it: the collection's processing data is cleared, and all files return to the pending.

Possible errors: 400; 401; 403 (tenant_inactive, tenant_selection_forbidden, forbidden_error, quota_exceeded); 404; 409; 422 (tenant_context_not_initialized, pipeline_create_form); 429; 503 (pipeline_persistence_unavailable, pipeline_stored_config_invalid, tenant_quota_lock_busy, service_unavailable_error).

#### Step 6. Create a collection

A collection references a pipeline by name (pipeline_ref) and one or more connectors by name (connectors). sync_strategy determines the behavior when file paths from different connectors match: overwrite or unique_name. The entity field is required; when "enabled": true , the collection groups files into entities according to the entity rules and references an entity type (entity_type_ref) created by the operation POST /api/entity-types. The response is returned after the collection's external resources have been prepared.

Request

| POST /api/collectionsContent-Type: application/json{ "name": "<collection_name>", "pipeline_ref": "<pipeline_name>", "connectors": [ "<connector_name>" ], "sync_strategy": "unique_name", "entity": { "enabled": false }} |
|---|

Response 201

| { "id": "<collection uuid>", "name": "<collection_name>", "pipeline_ref": "<pipeline_name>", "connectors": [ "<connector_name>" ], "sync_strategy": "unique_name", "entity": { "enabled": false }, "task_priority": null, "max_in_flight_tasks": null, "created_at": "<date and time in ISO 8601, UTC>", "updated_at": "<date and time in ISO 8601, UTC>"} |
|---|

Possible errors: 400; 401; 403 (tenant_inactive, tenant_selection_forbidden, forbidden_error, quota_exceeded); 404; 409; 422 (tenant_context_not_initialized, collection_create_form); 503 (collection_persistence_unavailable, collection_stored_config_invalid, tenant_quota_lock_busy, service_unavailable_error).

### 5.5. Processing collection documents

Task: upload documents to a collection, start and track their processing, read the file list and status, retrieve content, and, if necessary, retry processing a file.

The REST API does not accept file uploads. Documents are placed in a bucket (by prefix), which the collection connector reads; the connector discovers them during the next scheduled synchronization or when the pipeline is run manually. An unchanged object does not create a new file version; a modified object creates the next version. An object deleted from the source disappears from the collection during the next synchronization.

| № | Call | Permission | Expected result |
|---|---|---|---|
| 1 | POST /api/pipelines/{pipeline_id}/run | pipeline:execute | 202, job waiting, header Location |
| 2 | GET /api/pipelines/{pipeline_id}/jobs/{job_id} | pipeline:read | 200, running → succeeded, result |
| 3 | GET /api/pipelines/{pipeline_id}/jobs | pipeline:read | 200, run history |
| 4 | GET /api/collections/{collection_id}/files | collection:read | 200, files and their statuses |
| 5 | GET /api/collections/{collection_id}/files/{file_id} | collection:read | 200, record with the current version |
| 6 | GET /api/collections/{collection_id}/files/{file_id}/content | collection:read | 200, content of the current version |
| 7 | GET /api/collections/{collection_id}/files/{file_id}/versions | collection:read | 200, version history |
| 8 | POST /api/collections/{collection_id}/files/{file_id}/reprocess | collection:execute | 202, file queued for processing |
| 9 | POST /api/pipelines/{pipeline_id}/jobs/{job_id}/cancel | pipeline:execute | 202, cancellation request accepted |

#### Step 1. Run the pipeline for the collection

The collection must be active and reference this pipeline. Optional connector_id limits the run to files from a single connector. A 202 response means the job has been reliably registered, not that processing has started. Each request creates a separate run; unchanged files are not processed again. Without collection_id the request is rejected with code 422.

Request

| POST /api/pipelines/{pipeline_id}/runContent-Type: application/json{ "collection_id": "<collection UUID>"} |
|---|

202 response

| Location: /api/pipelines/<pipeline UUID>/jobs/<job UUID>{ "id": "<job UUID>", "state": "waiting", "created_at": "<date and time in ISO 8601, UTC>"} |
|---|

Possible errors: 400; 401; 403 (tenant_inactive, tenant_selection_forbidden, forbidden_error); 404 (tenant_not_found, pipeline_not_found, pipeline_run_collection_not_found, pipeline_run_connector_not_found); 422 (tenant_context_not_initialized, pipeline_run_form); 429; 503 (pipeline_stored_config_invalid, collection_stored_config_invalid, pipeline_lifecycle_unavailable, service_unavailable_error).

#### Step 2. Poll the job record until it reaches a terminal state

progress.total and progress.percent are nulluntil file discovery is complete. A run waiting for submitted files to be processed displays waitingagain; progress is tracked through progress.completed. After reaching a terminal state, result contains the number of files that succeeded, failed, cancelled; when failed , the error field contains code and message.

Request

| GET /api/pipelines/{pipeline_id}/jobs/{job_id} |
|---|

200 response

| { "id": "<task uuid>", "pipeline_id": "<pipeline uuid>", "collection_id": "<collection uuid>", "connector_id": null, "state": "succeeded", "progress": { "total": 5, "completed": 5, "percent": 100 }, "created_at": "<date and time in ISO 8601, UTC>", "running_at": "<date and time in ISO 8601, UTC>", "finished_at": "<date and time in ISO 8601, UTC>", "result": { "succeeded": 5, "failed": 0, "cancelled": 0 }, "error": null} |
|---|

#### Step 3. Read the run history

One row represents one run for one collection. Filters: collection_id, connector_id, file_id, created_at__between; sorted by created_at (default -created_at), running_at, finished_at. Completed runs older than the retention period configured during installation are deleted from the history.

Request

| GET /api/pipelines/{pipeline_id}/jobs?collection_id=<collection uuid>&limit=20 |
|---|

#### Step 4. Get the collection's file list

Filter name__contains; sorted by name (default), created_at, updated_at, content_changed_at. The state field contains the file processing status; embedded indicates successful document processing, and failed_* states indicate processing failed before retry. Deleted files are not listed.

Request

| GET /api/collections/{collection_id}/files?name__contains=<part of name> |
|---|

Response 200

| { "items": [ { "id": "<file uuid>", "collection_id": "<collection uuid>", "connector_id": "<connector uuid>", "name": "<file name>", "source_path": "<path in source>", "state": "embedded", "file_type": "<file type>", "size_bytes": "<size>", "current_version_number": 1, "version_count": 1, "content_changed_at": "<date and time in ISO 8601, UTC>" } ], "total": 1, "limit": 20, "offset": 0, "has_next": false} |
|---|

#### Step 5. Open the file details

Request

| GET /api/collections/{collection_id}/files/{file_id} |
|---|

Response 200

| { "id": "<file uuid>", "state": "embedded", "current_version_number": 1, "current_version": { "version_number": 1, "content_sha256": "<hash>", "hash_algorithm": "full", "size_bytes": "<size>", "is_current": true, "processed_at": "<date and time in ISO 8601, UTC>" }} |
|---|

#### Step 6. Download the current version's contents

The contents are sent as an attachment (application/octet-stream). A file with no current version returns 409; a missing storage object or unavailable storage returns 503. Byte range requests (HTTP Range) are not supported.

Request

| GET /api/collections/{collection_id}/files/{file_id}/content |
|---|

#### Step 7. Read the file version history

Sorted by version_number (default -version_number) or created_at.

Request

| GET /api/collections/{collection_id}/files/{file_id}/versions |
|---|

#### Step 8. Reprocess a file

No new version is created: a file with a current version is reprocessed starting from parsing, while a file without a version is reprocessed starting from upload. A file whose processing has not completed returns 409. To delete a file from a collection, use DELETE /api/collections/{collection_id}/files/{file_id} (204): the source and the same file in other collections are unaffected.

Request

| POST /api/collections/{collection_id}/files/{file_id}/reprocess |
|---|

Response 202

#### Step 9. Cancel a pipeline run

The currently executing file-processing stage is completed; subsequent stages are not started. Files written before cancellation are preserved; result contains the number of files for each outcome.

Request

| POST /api/pipelines/{pipeline_id}/jobs/{job_id}/cancel |
|---|

Response 202

### 5.6. Launching an Agent and Retrieving the Result

Purpose: describe the input and output data structures, create an agent, start a job, retrieve the result by polling or notification, read job history, and cancel a job.

An agent of type workflow accepts a structured payload according to the input_schema_ref; user_prompt complements the prompt template. An agent of type planner_and_executor is controlled by the text user_prompt and does not use payload.

| № | Call | Permission | Expected result |
|---|---|---|---|
| 1 | POST /api/agent-schemas | agent_schema:create | 201, input data schema |
| 2 | POST /api/agent-schemas | agent_schema:create | 201, output data schema |
| 3 | POST /api/agents | agent:create | 201, agent |
| 4 | POST /api/agents/{agent_id}/jobs | agent:execute | 201, job waiting |
| 5 | GET /api/agents/{agent_id}/jobs/{job_id} | agent:read | 200, running → succeeded, result |
| 6 | GET /api/agents/{agent_id}/jobs | agent:read | 200, job history |
| 7 | POST /api/agents/{agent_id}/jobs/{job_id}/cancel | agent:execute | 202, cancellation request accepted |

#### Step 1. Create input and output data schemas

The schema is JSON Schema. The top level is an object with properties. The following keywords are allowed: for an object, type, properties, required; for a dictionary, type and additionalProperties with a schema; for an array, type, items, minItems, maxItems; for a scalar, type; a union, anyOf or type as a list with one non-null member; at any position, title, description, examples, $comment, $schema; default for a property. Other keywords (enum, pattern, format, numeric and string bounds, $ref and others) are rejected with code 422, specifying the keyword and path.

Request

| POST /api/agent-schemasContent-Type: application/json{ "name": "invoice_in", "description": "<input data description>", "schema": { "type": "object", "properties": { "document_id": { "type": "string" }, "language": { "type": "string" } }, "required": [ "document_id" ] }} |
|---|

Response 201

| { "id": "<schema uuid>", "name": "invoice_in", "description": "<input data description>", "schema": { "type": "object", "properties": { "document_id": { "type": "string" }, "language": { "type": "string" } }, "required": [ "document_id" ] }, "created_at": "<date and time in ISO 8601, UTC>", "updated_at": "<date and time in ISO 8601, UTC>"} |
|---|

The output data schema is created using the same request with a different name and result structure.

#### Step 2. Create an agent

All agent references — model_ref (a model provider of type chat), collections (no more than two collections), allowed_tools, config.input_schema_ref, config.output_schema_ref — must resolve in the tenant configuration. system_prompt is accepted when written and is not returned; the response includes the system_prompt_is_setflag. Optional task_priority and max_in_flight_tasks are described in scenario 5.9.

Request

| POST /api/agentsContent-Type: application/json{ "name": "<agent_name>", "type": "workflow", "description": "<agent purpose>", "model_ref": "<chat provider name>", "collections": [ "<collection name>" ], "system_prompt": "<system prompt>", "config": { "input_schema_ref": "invoice_in", "output_schema_ref": "<output schema name>", "user_prompt": "<request template>" }} |
|---|

201 Response

| { "id": "<agent uuid>", "name": "<agent_name>", "type": "workflow", "model_ref": "<chat provider name>", "collections": [ "<collection name>" ], "system_prompt_is_set": true, "allowed_tools": [], "task_priority": null, "max_in_flight_tasks": null, "config": { "input_schema_ref": "invoice_in", "output_schema_ref": "<output schema name>", "user_prompt": "<request template>" }, "created_at": "<date and time in ISO 8601, UTC>", "updated_at": "<date and time in ISO 8601, UTC>"} |
|---|

Possible errors: 400; 401; 403 (tenant_inactive, tenant_selection_forbidden, forbidden_error, quota_exceeded); 404; 409; 422 (tenant_context_not_initialized, agent_create_form); 429; 503 (service_unavailable_error, agent_persistence_unavailable, agent_stored_config_invalid, tenant_quota_lock_busy).

#### Step 3. Run an agent job

Request body: user_prompt (up to 4096 characters), payload (object), callback_url (an http or https address, up to 2048 characters), callback_headers (up to 20 headers). If the agent has an input schema, payload is required and validated against it; each violation is returned as a separate 422 error with a path within payload. The agent is addressed only by its ID.

Request

| POST /api/agents/{agent_id}/jobsContent-Type: application/json{ "user_prompt": "<request addition>", "payload": { "document_id": "<document ID>", "language": "ru" }, "callback_url": "https://<receiving system address>/<path>", "callback_headers": { "Authorization": "Bearer <receiving system token>" }} |
|---|

201 Response

| { "id": "<job uuid>", "agent_id": "<agent uuid>", "created_by": "<account uuid>", "status": "waiting", "retry_count": 0, "payload": { "document_id": "<document ID>", "language": "ru" }, "user_prompt": "<request addition>", "result": null, "error": null, "running_at": null, "finished_at": null, "callback_url": "https://<receiving system address>/<path>"} |
|---|

Possible errors: 400; 401; 403 (tenant_inactive, tenant_selection_forbidden, forbidden_error); 404 (tenant_not_found, agent_not_found); 422 (tenant_context_not_initialized, validation_error, agent_job_dispatch_form); 429; 500; 503 (service_unavailable_error, agent_schema_stored_config_invalid, agent_stored_config_invalid).

#### Step 4. Get the result

Poll the job record until its state is succeeded, failed or cancelled , at intervals of 2–5 seconds. The result is the result field when succeeded; the error description is the error field when failed. If callback_urlis provided, the result is also delivered as a notification (section 4.8).

Request

| GET /api/agents/{agent_id}/jobs/{job_id} |
|---|

Response 200

| { "id": "<job UUID>", "agent_id": "<agent UUID>", "status": "succeeded", "retry_count": 0, "result": "<agent result>", "error": null, "running_at": "<date and time in ISO 8601, UTC>", "finished_at": "<date and time in ISO 8601, UTC>"} |
|---|

#### Step 5. Read the agent's job history

Filters: status__in (public statuses), created_at__between; sort by created_at (default -created_at), running_at, finished_at. An empty page means the agent is available and has no jobs.

Request

| GET /api/agents/{agent_id}/jobs?status__in=failed&status__in=cancelled&sort=-finished_at |
|---|

#### Step 6. Cancel a job

A job that has not started is not executed. A running job stops at the nearest safe point and is not forcibly interrupted; a result obtained after cancellation does not change the job's status to succeeded. Poll the job record until status: cancelled.

Request

| POST /api/agents/{agent_id}/jobs/{job_id}/cancel |
|---|

Response 202

### 5.7. Connect an MCP server

Task: connect an external MCP server, check its availability, and make its tools available to the agent.

| № | Call | Permission | Expected result |
|---|---|---|---|
| 1 | POST /api/mcp-servers | mcp_server:create | 201, MCP server |
| 2 | POST /api/mcp-servers/{server_id}/check | mcp_server:execute | 200, status: ok |
| 3 | PATCH /api/agents/{agent_id} | agent:update | 200, allowed_tools agent updated |

#### Step 1. Create an MCP server

type — streamable_http or sse. Header values in headers can be provided as a plain value or as a reference to a secret version, depending on the secret storage mode; header values are not returned in responses.

Request

| POST /api/mcp-serversContent-Type: application/json{ "name": "<MCP server name>", "type": "streamable_http", "base_url": "https://<MCP server address>", "headers": { "Authorization": { "$secret": { "backend": "vault", "secret_id": "<secret UUID>", "version": "1" } } }} |
|---|

Response 201

| { "id": "<MCP server UUID>", "name": "<MCP server name>", "type": "streamable_http", "base_url": "https://<MCP server address>", "headers": { "Authorization": { "is_set": true } }, "is_active": true} |
|---|

Possible errors: 400; 401; 403 (tenant_inactive, tenant_selection_forbidden, forbidden_error, quota_exceeded); 404; 409; 422 (tenant_context_not_initialized, mcp_server_create_form); 429; 503 (mcp_server_persistence_unavailable, secret_provider_not_configured, secret_provider_unavailable, tenant_quota_lock_busy, service_unavailable_error).

#### Step 2. Check MCP server availability

The check uses the server's TLS settings and timeout and makes no changes. If unavailable, the 200 response contains status: unavailable and reason_code. The missing_tools field lists configured tools that are not available on the server.

Request

| POST /api/mcp-servers/{server_id}/check |
|---|

Response 200

| { "status": "ok", "checked_at": "<date and time in ISO 8601, UTC>", "reason_code": null, "missing_tools": null} |
|---|

#### Step 3. Allow the agent server tools

The agent receives access only to the tools listed in allowed_tools; each name must reference a tenant configuration tool. The REST API does not include operations for changing the list of tools. The changed agent configuration applies to subsequent jobs without a restart.

Request

| PATCH /api/agents/{agent_id}Content-Type: application/json{ "allowed_tools": [ "<tool name>" ]} |
|---|

### 5.8. Indicator Metrics

Task: upload an indicator metrics package from CSV files, review and correct values flagged for review, and get the exact indicator value from the agent.

| № | Call | Permission | Expected result |
|---|---|---|---|
| 1 | POST /api/pipelines | pipeline:create | 201, indicator metrics pipeline kind: indicators |
| 2 | POST /api/collections | collection:create | 201, indicator metrics collection |
| 3 | POST /api/pipelines/{pipeline_id}/run | pipeline:execute | 202, package upload |
| 4 | GET /api/collections/{collection_id}/indicator-observations | collection:read | 200, observations, filter status=needs_review |
| 5 | PATCH /api/collections/{collection_id}/indicator-observations/{observation_id} | collection:update | 200, observation corrected |
| 6 | POST /api/agents/{agent_id}/jobs | agent:execute | 201, question for the agent |
| 7 | GET /api/agents/{agent_id}/jobs/{job_id} | agent:read | 200, answer with exact value |

#### Step 1. Create an indicator metrics pipeline

The indicator metrics pipeline contains exactly one stage csv_loader and requires embedding_model_ref — the name of an embedding model provider embedding. config.files maps file patterns to target datasets; the registry and observations datasets are required. mode — snapshot (the package is the complete state; rows missing from it are deleted) or delta (additions and updates only). Specification example:

Request

| POST /api/pipelinesContent-Type: application/json{ "name": "indicator_pipeline", "kind": "indicators", "mode": "delta", "embedding_model_ref": "embed_default", "semantic": { "measure_texts": { "share_improving": { "description": "Improving observations" } } }, "stages": [ { "name": "load_csv", "type": "csv_loader", "config": { "files": { "registry*.csv": "registry", "observations*.csv": "observations" } } } ]} |
|---|

Invalid ranges and settings are returned with request field paths, for example stages.0.config.validation.observations.value_ranges.value. Changing an indicator metrics pipeline resets the associated collections; restoration requires the provider’s complete dataset.

#### Step 2. Create a collection and upload a package

The collection is created as in scenario 5.4 with the pipeline_ref indicator metrics pipeline. The package CSV files are placed in the connector source; loading is performed during connector synchronization or by running the pipeline (scenario 5.5, steps 1–2). Package files go through the states loading, loaded or failed_load.

#### Step 3. Find observations flagged for review

Filters: status (valid, needs_review), source, period_type (month, quarter, year), external_id; sort by period_start (default: -period_start) or updated_at.

Request

| GET /api/collections/{collection_id}/indicator-observations?status=needs_review |
|---|

Response 200

| { "items": [ { "id": "<observation uuid>", "indicator": { "external_id": "<indicator identifier>", "name_en": "<name>", "name_ar": null, "unit": "<unit>", "frequency": "<frequency>", "source": "<source>" }, "period_type": "quarter", "period_start": "<period start date>", "dimension": "<dimension>", "value": "<value>", "status": "needs_review", "issues": [ "<flag reason>" ], "source_file": "<file name>", "source_row": "<row number>", "updated_at": "<date and time in ISO 8601, UTC>" } ], "total": 1, "limit": 20, "offset": 0, "has_next": false} |
|---|

#### Step 4. Correct an observation

Body — status and/or value. Changing to valid is allowed when the observation has a value and all flag reasons are due to the value being outside the permitted range; the reasons are then cleared. Changing to needs_review preserves the reasons and adds a manual review reason. A rejected correction returns 422 with the field and error type. The next package upload overwrites the observation with the same indicator, period, and dimension.

Request

| PATCH /api/collections/{collection_id}/indicator-observations/{observation_id}Content-Type: application/json{ "status": "valid", "value": "<corrected value>"} |
|---|

#### Step 5. Get an indicator value from the agent

An agent of type planner_and_executor with indicator tools receives a question in user_prompt, including in Arabic. The indicator value is determined by a deterministic query using the indicator identifier and period; an observation value with status needs_review is returned with the flag data_quality_warning: true, and a missing value results in an explicit refusal.

Request

| POST /api/agents/{agent_id}/jobsContent-Type: application/json{ "user_prompt": "<question about the indicator value for a period>"} |
|---|

The result is read from the job card, as in scenario 5.6, step 4.

### 5.9. Background Task Priorities

Objective: Set background task priorities for agents and collections. Agent jobs run in the kap.agentqueue; collection file processing runs in the kap.pipeline.

| № | Call | Permission | Expected result |
|---|---|---|---|
| 1 | PATCH /api/agents/{agent_id} | agent:update | 200, task_priority: 3 |
| 2 | PATCH /api/collections/{collection_id} | collection:update | 200, task_priority: 0 |

task_priority — an integer from 0 to 3; higher values run earlier; if omitted, priority 1 applies. A value above the tenant queue policy's priority_ceiling is rejected without automatic reduction. Priority is applied by the task broker in RabbitMQ mode; in Redis mode, the value is stored but does not affect execution order. max_in_flight_tasks limits the number of agent or collection tasks admitted for concurrent execution in RabbitMQ mode. The new value applies to tasks registered after the change.

Request

| PATCH /api/agents/{agent_id}Content-Type: application/json{ "task_priority": 3} |
|---|

Response 200

| { "id": "<agent uuid>", "task_priority": 3} |
|---|

Request

| PATCH /api/collections/{collection_id}Content-Type: application/json{ "task_priority": 0} |
|---|

Response 200

| { "id": "<collection uuid>", "task_priority": 0} |
|---|

### 5.10. Configuration History and Rollback

Task: find a tenant configuration version, assess the consequences of rolling back, and restore the configuration to that version.

Each accepted change to a configuration resource creates a tenant configuration version; versions are numbered within the tenant. A rollback restores the entire configuration of the selected version and creates a new version. Only version metadata is returned: the configuration snapshot and links to secrets are not transmitted.

| № | Call | Permission | Expected result |
|---|---|---|---|
| 1 | GET /api/config-versions | configuration_version:read | 200, version history |
| 2 | GET /api/config-versions/{version_id}/preview | configuration_version:read, configuration_version:rollback | 200, rollback plan and expected_current_version |
| 3 | POST /api/config-versions/{version_id}/rollback | configuration_version:read, configuration_version:rollback | 200, new current version |

#### Step 1. Read the version history

Filter source; sort by version (default -version) or created_at.

Request

| GET /api/config-versions |
|---|

Response 200

| { "items": [ { "id": "<version uuid>", "tenant_id": "<tenant uuid>", "version": 12, "created_at": "<date and time in ISO 8601, UTC>", "author_id": "<author uuid>", "author_display": "<author>", "source": "api_update", "restored_from_version_id": null, "is_current": true, "structure_hash": "<hash>" } ], "total": 12, "limit": 20, "offset": 0, "has_next": false} |
|---|

#### Step 2. Preview the rollback plan

The response lists resources that will be created, modified, resumed, and deactivated; collections to be reset; connectors with schedules that will change; and execution parameters that will change. Previewing does not write anything. If the selected version cannot be applied now (an unresolved reference, a prohibited secret representation, a missing secret version, or a quota being exceeded), the response is 422 with a list of fields.

Request

| GET /api/config-versions/{version_id}/preview |
|---|

Response 200

| { "selected_version": 10, "current_version": 12, "expected_current_version": 12, "changed": true, "resulting_version": 13, "sections": { "<section>": "<changes>" }, "collection_resets": [], "changed_connectors": [], "rebuild_schedules": false, "execution_parameter_changes": [], "quota_exceeded": []} |
|---|

#### Step 3. Confirm the rollback

The request body contains expected_current_version from the response in step 2. If the current version has changed, the response is 409 (config_rollback_conflict): repeat step 2. A rollback to a state identical to the current one does not create a version and returns changed: false. post_commit_pending: true , meaning the rollback has been committed, and subsequent actions (reindexing, schedules) will be retried later; do not repeat the rollback. A 503 response with type config_commit_state_unknown means the commit outcome is unknown: do not automatically retry the request; instead, find the version in the history (step 1).

Request

| POST /api/config-versions/{version_id}/rollbackContent-Type: application/json{ "expected_current_version": 12} |
|---|

Response 200

| { "tenant_id": "<tenant uuid>", "selected_version_id": "<version uuid>", "previous_version": 12, "changed": true, "resulting_version": { "version": 13, "source": "api_rollback", "is_current": true }, "post_commit_pending": false} |
|---|

### 5.11. Single Sign-On (SSO) User Permissions

Task: grant permissions to users who sign in to the administrative panel through the corporate OIDC provider. On first sign-in, the platform creates a local account without a password; permissions are granted by mapping provider groups to platform groups.

Prerequisites:

- The OIDC provider is configured through installation parameters; its key is known provider_key;

- Platform groups with the required role assignments have been created (scenario 5.2).

| № | Call | Permission | Expected result |
|---|---|---|---|
| 1 | POST /api/oidc/group-mappings | rbac:manage | 201, mapping created |
| 2 | GET /api/oidc/group-mappings | rbac:read | 200, list of mappings |
| 3 | PATCH /api/oidc/group-mappings/{mapping_id} | rbac:manage | 200, mapping deactivated |

The provider group name (external_group) is compared exactly, including case. A user without a mapped group can sign in with the provider but does not gain access to the administrative panel. Deleting a mapping via the API is not supported; the mapping is deactivated using the field is_active.

Request

| POST /api/oidc/group-mappingsContent-Type: application/json{ "provider_key": "<provider key>", "external_group": "<provider group>", "group_id": "<platform group uuid>"} |
|---|

Response 201

| { "id": "<mapping uuid>", "provider_key": "<provider key>", "external_group": "<provider group>", "group_id": "<platform group uuid>", "group_name": "<platform group name>", "is_active": true, "created_at": "<date and time in ISO 8601, UTC>", "updated_at": "<date and time in ISO 8601, UTC>"} |
|---|

Request

| PATCH /api/oidc/group-mappings/{mapping_id}Content-Type: application/json{ "is_active": false} |
|---|

### 5.12. Audit Log

Task: determine who performed a significant action, when, and with what result. The log contains change events and sign-in attempts; events cannot be changed or deleted through the platform. Events do not contain secret values, tokens, request bodies, or document contents.

| № | Call | Permission | Expected result |
|---|---|---|---|
| 1 | GET /api/audit/events | audit:read | 200, events matching filters |
| 2 | GET /api/audit/events/{event_id} | audit:read | 200, event with fields recorded_at and data |

Filters: tenant_id, event_type and event_type__in, result (success, failure), subject_type and subject_type__in, subject_id, object_type, object_id, provider_key, client_id, request_id, occurred_at__ge, occurred_at__le (date and time with time zone). Sorted by occurred_at, by default -occurred_at. The request_id filter finds events for a specific request by the value of the x-request-id.

Request

| GET /api/audit/events?event_type=rbac.group.access_granted&occurred_at__ge=2026-10-01T00:00:00Z |
|---|

Response 200

| { "items": [ { "id": "<event UUID>", "occurred_at": "<date and time in ISO 8601, UTC>", "event_type": "rbac.group.access_granted", "result": "success", "subject_type": "user", "subject_id": "<account UUID>", "tenant_id": "<tenant UUID>", "object_type": "<object type>", "object_id": "<object identifier>", "source_ip": "<address>", "request_id": "<request identifier>", "reason_code": null, "provider_key": null, "client_id": null } ], "total": 1, "limit": 20, "offset": 0, "has_next": false} |
|---|

Superuser without the X-Tenant-ID header can read events from all tenants; a tenant administrator can read events from their own tenant. The list of event types is provided in Section 7.

### 5.13. Health Checks

Health check operations do not require authentication and are used by monitoring and orchestration tools.

| Operation | Purpose | Response |
|---|---|---|
| GET /api/health/liveness | The API process is running | 200 if checks pass, 503 otherwise |
| GET /api/health/readiness | The API is ready to serve requests: dependencies are available | 200 if checks pass, 503 otherwise |

200 Response

| { "healthy": true, "checks": [ { "name": "<check name>", "passed": true, "details": null } ]} |
|---|

## 6. Operations Reference

The reference lists all API operations by section. For each operation, it specifies the purpose, required permission, rate limit (requests per second per caller), and successful response codes. Parameters, request and response schemas, and the list of errors for each operation are provided in the specification kap-openapi-3.1.json. “—” in the “Limit” column means that the specification does not indicate a limit for the operation.

### 6.1. Health Checks

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| GET /api/health/readiness | Readiness check | not required | — | 200 |
| GET /api/health/liveness | Process liveness check | not required | — | 200 |

### 6.2. Token Issuance and Revocation (OAuth 2.0)

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| POST /oauth/token | Obtain an access token (Client Credentials) | OAuth client credentials (HTTP Basic) | — | 200 |
| POST /oauth/revoke | Revoke an access token | OAuth client credentials (HTTP Basic) | — | 200 |

### 6.3. OAuth Clients for Service Accounts

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| POST /api/oauth-clients | Create an OAuth client for a service account | oauth_client:create or oauth_client:manage | 2 | 201 |
| GET /api/oauth-clients | List OAuth clients | oauth_client:read | 20 | 200 |
| GET /api/oauth-clients/{oauth_client_id} | OAuth client details | oauth_client:read | 20 | 200 |
| PATCH /api/oauth-clients/{oauth_client_id} | Update an OAuth client | oauth_client:manage | 5 | 200 |
| POST /api/oauth-clients/{oauth_client_id}/revoke | Revoke OAuth client | oauth_client:manage | 2 | 200 |

### 6.4. Users and Service Accounts

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| GET /api/users/me | Current account | authenticated account | 10 | 200 |
| POST /api/users | Create a user or service account | user:create or user:manage; rbac:manage; is_staff flag | 5 | 201 |
| GET /api/users | User list | user:read | 20 | 200 |
| GET /api/users/{user_id} | User profile with groups and active roles | user:read | 20 | 200 |
| PATCH /api/users/{user_id} | Update user | user:manage; rbac:manage; is_staff flag | 5 | 200 |
| POST /api/users/{user_id}/deactivate | Deactivate user | user:manage | 5 | 200 |
| GET /api/users/{user_id}/external-identities | User's external accounts (OIDC) | user:read | 20 | 200 |
| POST /api/users/{user_id}/external-identities | Link an external account (OIDC) | user:manage | 5 | 201 |
| DELETE /api/users/{user_id}/external-identities/{identity_id} | Unlink an external account (OIDC) | user:manage | 5 | 204 |

### 6.5. Roles, Permissions, and Groups

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| GET /api/permissions | Permission catalog | rbac:read | 20 | 200 |
| GET /api/roles | Role list | rbac:read | 20 | 200 |
| POST /api/groups | Create group | rbac:manage | 5 | 201 |
| GET /api/groups | Group list | rbac:read | 20 | 200 |
| PATCH /api/groups/{group_id} | Update group | rbac:manage | 5 | 200 |
| POST /api/groups/{group_id}/access-grants | Assign a role to a group | rbac:manage | 5 | 201 |
| DELETE /api/groups/{group_id}/access-grants/{grant_id} | Revoke role assignment | rbac:manage | 5 | 204 |
| POST /api/groups/{group_id}/users | Add user to group | rbac:manage | 5 | 201 |
| DELETE /api/groups/{group_id}/users/{user_id} | Remove user from group | rbac:manage | 5 | 204 |

### 6.6. OIDC Group Mapping

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| GET /api/oidc/group-mappings | OIDC group mapping list | rbac:read | 20 | 200 |
| POST /api/oidc/group-mappings | Create OIDC group mapping | rbac:manage | 5 | 201 |
| GET /api/oidc/group-mappings/{mapping_id} | OIDC group mapping details | rbac:read | 20 | 200 |
| PATCH /api/oidc/group-mappings/{mapping_id} | Update OIDC group mapping | rbac:manage | 5 | 200 |

### 6.7. Tenants, Quotas, and Queue Policies

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| POST /api/tenants | Create tenant | superuser only | 5 | 201 |
| GET /api/tenants | List tenants | superuser only | 20 | 200 |
| GET /api/tenants/{tenant_id} | Tenant details with quotas and usage | tenant:read | 20 | 200 |
| PATCH /api/tenants/{tenant_id} | Update tenant | tenant:update | 5 | 200 |
| GET /api/tenants/{tenant_id}/queue-policies/{queue} | Tenant queue policy | superuser only | 20 | 200 |
| PUT /api/tenants/{tenant_id}/queue-policies/{queue} | Set tenant queue policy | superuser only | 5 | 201, 200 |

### 6.8. Model Providers

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| POST /api/model-providers | Create model provider | model_provider:create | 5 | 201 |
| GET /api/model-providers | List model providers | model_provider:read | 20 | 200 |
| GET /api/model-providers/{provider_id} | Model provider details | model_provider:read | 20 | 200 |
| PATCH /api/model-providers/{provider_id} | Update model provider | model_provider:update | 5 | 200 |
| DELETE /api/model-providers/{provider_id} | Deactivate model provider | model_provider:delete | 5 | 204 |
| POST /api/model-providers/{provider_id}/check | Check model provider availability | model_provider:execute | 5 | 200 |

### 6.9. Connectors

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| POST /api/connectors | Create S3 connector | connector:create | 5 | 201, 200 |
| GET /api/connectors | List connectors | connector:read | 20 | 200 |
| GET /api/connectors/{connector_id} | Connector details | connector:read | 20 | 200 |
| PATCH /api/connectors/{connector_id} | Update connector | connector:update | 5 | 200 |
| DELETE /api/connectors/{connector_id} | Deactivate connector | connector:delete | 5 | 204 |
| POST /api/connectors/{connector_id}/check | Check connector availability | connector:execute | 5 | 200 |

### 6.10. Entity Types

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| POST /api/entity-types | Create entity type | entity_type:create | 5 | 201 |
| GET /api/entity-types | List of entity types | entity_type:read | 20 | 200 |
| GET /api/entity-types/{entity_type_id} | Entity type details | entity_type:read | 20 | 200 |
| PATCH /api/entity-types/{entity_type_id} | Change entity type | entity_type:update | 5 | 200 |
| DELETE /api/entity-types/{entity_type_id} | Deactivate entity type | entity_type:delete | 5 | 204 |

### 6.11. Pipelines and pipeline jobs

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| POST /api/pipelines | Create pipeline | pipeline:create | 5 | 201, 200 |
| GET /api/pipelines | List of pipelines | pipeline:read | 20 | 200 |
| GET /api/pipelines/{pipeline_id} | Pipeline details | pipeline:read | 20 | 200 |
| PATCH /api/pipelines/{pipeline_id} | Change pipeline | pipeline:update | 5 | 200 |
| DELETE /api/pipelines/{pipeline_id} | Deactivate pipeline | pipeline:delete | 5 | 204 |
| POST /api/pipelines/{pipeline_id}/run | Run pipeline for a collection | pipeline:execute | 5 | 202 |
| GET /api/pipelines/{pipeline_id}/jobs | List of pipeline jobs | pipeline:read | 20 | 200 |
| GET /api/pipelines/{pipeline_id}/jobs/{job_id} | Pipeline job status, progress, and result | pipeline:read | 20 | 200 |
| POST /api/pipelines/{pipeline_id}/jobs/{job_id}/cancel | Cancel pipeline job | pipeline:execute | 5 | 202 |

### 6.12. Collections and indicator observations

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| GET /api/collections | List of collections | collection:read | 20 | 200 |
| POST /api/collections | Create collection | collection:create | 5 | 201 |
| GET /api/collections/{collection_id} | Collection details | collection:read | 20 | 200 |
| PATCH /api/collections/{collection_id} | Change collection | collection:update | 5 | 200 |
| DELETE /api/collections/{collection_id} | Delete collection | collection:delete | 5 | 204 |
| GET /api/collections/{collection_id}/indicator-observations | List of indicator observations | collection:read | 20 | 200 |
| GET /api/collections/{collection_id}/indicator-observations/{observation_id} | Indicator observation details | collection:read | 20 | 200 |
| PATCH /api/collections/{collection_id}/indicator-observations/{observation_id} | Correct indicator observation | collection:update | 5 | 200 |

### 6.13. Collection files

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| GET /api/collections/{collection_id}/files | Collection file list | collection:read | 20 | 200 |
| GET /api/collections/{collection_id}/files/{file_id}/content | Download the current file version | collection:read | 20 | 200 |
| GET /api/collections/{collection_id}/files/{file_id}/versions | File version history | collection:read | 20 | 200 |
| GET /api/collections/{collection_id}/files/{file_id} | File details | collection:read | 20 | 200 |
| DELETE /api/collections/{collection_id}/files/{file_id} | Remove file from collection | collection:delete | 5 | 204 |
| POST /api/collections/{collection_id}/files/{file_id}/reprocess | Reprocess file | collection:execute | 5 | 202 |

### 6.14. Agent Schemas

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| POST /api/agent-schemas | Create agent schema | agent_schema:create | 5 | 201 |
| GET /api/agent-schemas | Agent schema list | agent_schema:read | 20 | 200 |
| GET /api/agent-schemas/{schema_id} | Agent schema details | agent_schema:read | 20 | 200 |
| PATCH /api/agent-schemas/{schema_id} | Update agent schema | agent_schema:update | 5 | 200 |
| DELETE /api/agent-schemas/{schema_id} | Deactivate agent schema | agent_schema:delete | 5 | 204 |

### 6.15. MCP Servers

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| POST /api/mcp-servers | Create MCP server | mcp_server:create | 5 | 201, 200 |
| GET /api/mcp-servers | MCP server list | mcp_server:read | 20 | 200 |
| GET /api/mcp-servers/{server_id} | MCP server details | mcp_server:read | 20 | 200 |
| PATCH /api/mcp-servers/{server_id} | Update MCP server | mcp_server:update | 5 | 200 |
| DELETE /api/mcp-servers/{server_id} | Deactivate MCP server | mcp_server:delete | 5 | 204 |
| POST /api/mcp-servers/{server_id}/check | Check MCP server availability | mcp_server:execute | 5 | 200 |

### 6.16. Agents and Agent Jobs

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| POST /api/agents | Create agent | agent:create | 5 | 201 |
| GET /api/agents | Agent list | agent:read | 20 | 200 |
| GET /api/agents/{agent_id} | Agent details | agent:read | 20 | 200 |
| PATCH /api/agents/{agent_id} | Update agent | agent:update | 5 | 200 |
| DELETE /api/agents/{agent_id} | Deactivate agent | agent:delete | 5 | 204 |
| POST /api/agents/{agent_id}/jobs | Run agent job | agent:execute | 5 | 201 |
| GET /api/agents/{agent_id}/jobs | List of agent jobs | agent:read | 20 | 200 |
| POST /api/agents/{agent_id}/jobs/{job_id}/cancel | Cancel agent job | agent:execute | 5 | 202 |
| GET /api/agents/{agent_id}/jobs/{job_id} | Agent job status and result | agent:read | 20 | 200 |

### 6.17. Configuration Versions

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| GET /api/config-versions | Configuration version history | configuration_version:read | 20 | 200 |
| GET /api/config-versions/{version_id} | Configuration version details | configuration_version:read | 20 | 200 |
| GET /api/config-versions/{version_id}/preview | Rollback preview | configuration_version:read, configuration_version:rollback | 5 | 200 |
| POST /api/config-versions/{version_id}/rollback | Roll back configuration to version | configuration_version:read, configuration_version:rollback | 5 | 200 |

### 6.18. Audit Log

| Operation | Purpose | Permission | Limit | Success |
|---|---|---|---|---|
| GET /api/audit/events | List of audit events | audit:read | 20 | 200 |
| GET /api/audit/events/{event_id} | Audit event details | audit:read | 20 | 200 |

## 7. Enumerated Values Reference

| Enumeration | Values |
|---|---|
| Account type (account_type) | user, service_account |
| Role assignment scope (scope) | ALL, RESOURCE |
| OAuth client status | active, revoked |
| Task queue | kap.agent, kap.pipeline |
| Model provider type | openai, openai-api-compatible |
| Model type | chat, embedding |
| Model provider check result (status) | ok, unreachable, unauthorized, invalid_model, invalid_model_type, unexpected_status, rate_limited, limiter_unavailable |
| Model provider check detail (detail) | available, base_url_unreachable, base_url_unauthorized, base_url_unexpected_status, model_unreachable, model_not_found, model_type_not_allowed, model_unexpected_status, local_rate_limit, upstream_rate_limit, rate_limit_store_unavailable |
| Connector check result (status) | ok, unavailable |
| Connector unavailability reason (reason_code) | connection_error, tls_error, authorization_error, bucket_not_found, not_writable, timeout, secret_unavailable |
| MCP server type | streamable_http, sse |
| MCP server check result (status) | ok, unavailable |
| MCP server unavailability reason (reason_code) | connection_error, tls_error, timeout, protocol_error, secret_unavailable |
| Agent type | workflow, planner_and_executor |
| Agent job state | waiting, running, succeeded, failed, cancelled |
| Pipeline job state | waiting, running, succeeded, failed, cancelled |
| Collection synchronization strategy | overwrite, unique_name |
| File processing state | pending, syncing, synced, failed_sync, parsing, parsed, failed_parse, transforming, transformed, failed_transform, embedding, embedded, failed_embed, loading, loaded, failed_load, validating, validated, failed_validate, activating, activated, failed_activate |
| File version hash algorithm | full, sampled, unknown |
| Indicator observation status | valid, needs_review |
| Observation period type | month, quarter, year |
| Configuration version source | yaml_import, cli_rollback, rest_api, api_update, admin_rollback, api_rollback, db_import |
| Audit event outcome | success, failure |
| Audit event subject type | user, service_account, system, anonymous |
| Audit event type | configuration.rollback, user.created, user.updated, user.activated, user.deactivated, user.password_changed, rbac.role.created, rbac.role.updated, rbac.role.deleted, rbac.role.permissions_replaced, rbac.group.created, rbac.group.updated, rbac.group.deleted, rbac.group.member_added, rbac.group.member_removed, rbac.group.access_granted, rbac.group.access_revoked, auth.login, model_provider.created, model_provider.updated, model_provider.deleted, model_provider.check, model_provider.rate_limit_incident, agent.created, agent.updated, agent.deleted, agent_job.dispatched, agent_job.cancellation_requested, agent_job.finished, agent_job.delivery_failed, agent_schema.created, agent_schema.updated, agent_schema.deleted, connector.created, connector.updated, connector.activated, connector.deactivated, entity_type.created, entity_type.updated, entity_type.deleted, mcp_server.created, mcp_server.updated, mcp_server.activated, mcp_server.deactivated, pipeline.created, pipeline.updated, pipeline.run_requested, pipeline.job_cancel_requested, pipeline.activated, pipeline.deleted, collection.created, collection.updated, collection.activated, collection.deactivated, file.deleted, file.reprocess_requested, tenant.created, tenant.updated, tenant_queue_policy.created, tenant_queue_policy.updated, oauth_client.created, oauth_client.updated, oauth_client.revoked, m2m.token.issued, m2m.token.revoked, secret.written, secret.migrated, indicator_observation.updated |