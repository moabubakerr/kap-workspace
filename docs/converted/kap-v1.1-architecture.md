Knowledge Analysis Platform (KAP)

Architecture Description

Component Diagram, Subsystems, and Data Flows for Key Scenarios

| Parameter | Value |
|---|---|
| Stage | 1.1 |
| Document Date | 06.10.2026 |

## Contents

1. Introduction

2. Glossary

3. Component Diagram

4. Technology Stack

5. Subsystems and Their Implementation

6. Data Flows for Key Scenarios

7. Non-Functional Characteristics

## 1. Introduction

### 1.1. Purpose of the Document

This document describes the architecture of the Knowledge Analysis Platform (KAP) as of Stage 1.1: its components, business subsystems and their technical implementation, data flows for key scenarios, and non-functional characteristics. The document is updated with each subsequent Stage.

The platform connects to external document sources, processes documents in collections and indexes them for semantic search, runs LLM agents with built-in tools and tools from MCP servers, stores numerical metrics for precise, deterministic retrieval by agents, and isolates customer (tenant) data within a single installation.

### 1.2. Architectural Principles

| Principle | Description |
|---|---|
| API-first | Every function is available through the REST API. The platform's user-facing interfaces are the REST API and the administration console; there is no product web interface. |
| Tenant Isolation | All data and operations are associated with the operation's tenant; isolation is enforced in PostgreSQL, vector, and object storage. |
| Asynchronous Processing | Resource-intensive operations—agent tasks and pipelines—are registered and acknowledged immediately; results are available through the tasks API. |
| PostgreSQL as the Source of Truth | The state of each background task is stored in the PostgreSQL execution registry; the broker message only signals an attempt to execute it. |
| Configuration in PostgreSQL | Configuration resources are modified through the REST API, take effect without a restart, and are versioned. |
| Secrets Outside the Platform | Resource credentials are stored in an external secrets store; the configuration contains only a reference to the secret version. |
| API Description | Each endpoint is described in an OpenAPI 3.1 specification generated from the code. |
| Unified Audit Log | Significant changes and login attempts are recorded in an immutable audit log. |

## 2. Glossary

| Term | Definition |
|---|---|
| Tenant | A customer of the installation. All data and configuration belong to a single tenant and are inaccessible from another tenant's context. |
| Superuser | An installation-wide system account; created during installation and cannot be assigned through the API. |
| Service Account | An external system account (service_account) in a single tenant; authenticated using OAuth 2.0 Client Credentials |
| OAuth Client | Service account credentials (client_id, client_secret) used to issue an access token |
| Role, Group, Assignment | A role is a set of permissions <resource type>:<action>; an assignment links a role to a group for all resources of a type or for a single resource; an account receives roles through groups |
| Model Provider | Connection to a model of type chat or embedding using the OpenAI protocol or a compatible protocol |
| Connector | Connection to S3-compatible storage from which the collection retrieves files |
| Pipeline | A chain of stages for processing collection files: document (parser, transformer, embedding) or metrics (csv_loader) |
| Collection | A set of files from one or more connectors, processed by a single pipeline; a source of knowledge for agents |
| Entity Type | JSON Schema of entity attributes into which the collection groups related files |
| Agent | LLM agent configuration: model, system prompt, collections, permitted tools, input and output schemas. Types: workflow, planner_and_executor |
| Agent Schema | JSON Schema of the agent's input or output data |
| MCP Server | External tool server using the Model Context Protocol |
| Job | An asynchronous unit of work: an agent job or a pipeline job; statuses waiting, running, succeeded, failed, cancelled |
| Task Queue | kap.agent — agent jobs; kap.pipeline — processing collection files |
| Metric, Observation | A metric is a numerical catalog indicator; an observation is a metric value for a period with status valid or needs_review |
| Configuration Version | A snapshot of the tenant configuration after an accepted change; the configuration can be rolled back to this version |
| Secret Provider | An abstraction for reading secrets from HashiCorp Vault or Azure Key Vault |

## 3. Component Diagram

The diagram shows platform components, external systems, and the connections between them.

### 3.1. Platform Components

| Component | Purpose |
|---|---|
| Public API (api) | REST API under the /apiprefix, token issuance at /oauth/*, admin panel at /admin, API documentation at /docs, /redoc, /openapi.json. Performs authentication, tenant identification, permission checks, rate limiting, and job registration. Runs system checks at startup and does not start if they fail |
| Task Admission & Dispatch | Part of the API process: the recovery leader (elected using a PostgreSQL advisory lock) admits tasks for publication based on tenant policies and group limits, publishes them to the broker, and recovers stuck attempts |
| Workers (worker) | Run background tasks: Agent Runner—agent jobs; Semantic Pipeline Worker—document synchronization, parsing, transformation, and vectorization; Numeric Pipeline Worker—loading metric CSV batches. Scale horizontally using pools |
| Scheduler (worker-beat) | The sole scheduler in the installation for periodic tasks: scheduled connector synchronization, execution registry maintenance, and metrics |
| Message Broker | Task delivery to workers: RabbitMQ (queues kap.agent, kap.pipeline with priorities) or Redis (compatible mode) |
| Metrics Process | When monitoring is enabled, exposes Prometheus metrics on a separate port in each container: /metrics |
| Migration Step | Applies migrations to two databases: the platform database and the metrics database |
| Secret Provider | Reads secret versions from an external secret store using references in the configuration |

### 3.2. Storage

| Storage | What it stores |
|---|---|
| PostgreSQL, platform database | Tenants, user accounts, roles and groups, configuration resources and their versions, collections and a file registry with versions, agent tasks and pipelines, background task execution registry, audit log |
| PostgreSQL, metrics database | Catalog of numeric metrics, observations, ingestion batches |
| Redis-compatible storage | Storage for TaskIQ results and schedules, API rate-limit counters and model request budgets, OIDC login state, admission wake-up signals; task broker in Redis mode |
| Weaviate | Vector representations of document chunks, summaries, and metric cards; each collection has technical collections with native multi-tenancy |
| S3-compatible object storage | Source files, file versions, and processing artifacts under the prefix tenants/{tenant_id}/ |

### 3.3. External Systems

| System | Role | Who deploys it |
|---|---|---|
| Secrets store (HashiCorp Vault KV v2 or Azure Key Vault) | Storage of resource credentials | Customer |
| OIDC provider (e.g., Keycloak) | Interactive administrator login (SSO) | Customer |
| Model providers (LLMs, embeddings) | Generation, image analysis, vectorization | Customer |
| MCP servers | External agent tools | Customer |
| Prometheus, Alertmanager, event collector, notification history storage, Grafana | Metrics collection, system notifications, notification history, dashboards | Customer |
| PostgreSQL, Redis-compatible storage, RabbitMQ, Weaviate, S3-compatible storage | Platform storage and broker | Customer |

## 4. Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.13 |
| REST API | FastAPI, ASGI server Uvicorn/Gunicorn |
| Admin panel | SQLAdmin |
| Data access and migrations | SQLAlchemy 2 (async), asyncpg, Alembic |
| Background tasks | TaskIQ, TaskIQ scheduler |
| Task broker | RabbitMQ 4.3 and later (priority quorum queues) or Redis |
| Agents | pydantic-ai, MCP client |
| Relational DBMS | PostgreSQL, two instances |
| Vector DBMS | Weaviate with native multi-tenancy |
| Object storage | S3-compatible (MinIO or cloud-based) |
| Cache and counters | Redis |
| Secrets store | HashiCorp Vault KV v2, Azure Key Vault |
| Metrics | Prometheus format, Grafana dashboards |
| Build | PyInstaller (executables without source code), Docker images |
| Deployment | Docker Compose, Helm chart for Kubernetes |

## 5. Subsystems and Their Implementation

### 5.1. Multi-Tenancy

Business purpose: logical and physical isolation of data and configurations for different customers in a single installation.

| Technical Component | Purpose in the Subsystem |
|---|---|
| Public API | Determines the operation's tenant: regular and service accounts use their own tenant; a superuser specifies the tenant in the X-Tenant-IDheader. Checks tenant status and quotas |
| PostgreSQL | Each record contains tenant_id; the data access mechanism adds a tenant predicate to every query; a reference to another tenant's object is rejected |
| Weaviate | Technical collections are created with native multitenancy; each query specifies a tenant |
| Object Storage | Tenant objects are stored under the prefix tenants/{tenant_id}/; the shared storage adapter adds the prefix |
| Secret Store | Tenant resource secrets are addressed in the tenant namespace: Vault tenants/{tenant_id}/kap/{secret_id}, Azure Key Vault {prefix}-{tenant_id}-{secret_id} |
| Workers | The task's tenant is taken from the execution registry, not the broker message; a task for a disabled tenant is rejected |
| Task Admission | Tenant queue policies: slot share, concurrent task limit, highest priority |

Tenant quotas limit the number of active agents, collections, and accounts; if a quota is exceeded, creation is rejected with code 403. Usage and quotas are published as metrics for each tenant.

### 5.2. Access Control and Authentication

Business purpose: controlling people's and external systems' access to platform resources.

| Technical Component | Purpose in the Subsystem |
|---|---|
| RBAC | Permissions <resource type>:<action> are grouped into roles; system roles administrator, analyst, viewer; custom roles are created in the admin panel. A role is assigned to a group for all resources of a type (ALL) or for a single resource (RESOURCE); an account's permissions are the union of the roles assigned to its groups. Permissions are evaluated on every request |
| Single Sign-On (OIDC) | Sign in to the admin panel through an OIDC provider (Authorization Code with PKCE). A local account is created on first sign-in; permissions are granted by mapping the provider's groups to platform groups |
| M2M | A service account obtains an access token using OAuth 2.0 Client Credentials (POST /oauth/token); the platform itself issues OAuth client credentials and signs tokens |
| User API Token | Legacy mechanism retained for compatibility |
| Rate Limiting | Redis counters for each “caller—route” pair; over-limit response: 429 |

Single sign-on and M2M authentication are enabled through an installation parameter.

### 5.3. Secrets and Connection Security

| Technical Component | Purpose in the Subsystem |
|---|---|
| Secret Provider | Modes disabled, optional, required. In required mode, resources accept only a reference to a secret version. The API and workers only read secrets; secret versions are created by the operator in the secret store |
| Resources with Secrets | Model provider key, S3 connector keys, secret headers for the MCP server; API responses include only the is_set |
| TLS | Connections to PostgreSQL, Redis, RabbitMQ, S3, Weaviate, the secrets store, model providers, MCP servers, and the OIDC provider are protected by TLS with certificate verification; in production mode, an insecure configuration halts startup |

### 5.4. Audit Log

The log records configuration and account changes, login attempts, token issuance and revocation, and job starts and cancellations. Each record contains the event type, result, subject, tenant, object, source address, and request ID; secret values and request bodies are not recorded. Events are written asynchronously to PostgreSQL and read via GET /api/audit/events; modifying or deleting events is not supported.

### 5.5. Data Sources and File Storage

| Technical Component | Purpose in the Subsystem |
|---|---|
| S3 Connector | Selects objects by prefix and patterns, synchronizes on a schedule, and limits file size |
| Collection | Combines connectors and a pipeline; when entities are enabled, groups files into entities by entity type |
| File Registry | Collection files and their versions in PostgreSQL; an unchanged object does not create a version, while a changed one creates the next version |
| Object Storage | Version contents and processing artifacts |

File uploads via the REST API are not supported: documents are ingested from connector sources.

### 5.6. Document Processing

| Technical Component | Purpose in the Subsystem |
|---|---|
| Document Pipeline | Stages parser (parsing pdf, doc, docx or using the vision_model), transformer (summaries and metadata using the chat), embedding (chunks and vectors using the embedding) |
| Semantic Pipeline Worker | File discovery, synchronization, parsing, transformation, and vectorization of each file |
| Pipeline Job | Manual pipeline run on a collection, with history, progress, results, and cancellation |
| Weaviate | Chunks and summaries for semantic search |

### 5.7. Numeric Metrics

Business purpose: storing numeric metrics for accurate, deterministic retrieval by agents without LLM involvement in generating the value.

| Technical Component | Purpose in the Subsystem |
|---|---|
| Metrics Pipeline | One stage csv_loader: mapping CSV files to catalog datasets (registry, observations and others), snapshot or deltamode, value validation rules |
| Numeric Pipeline Worker | Package loading, validation, application to the catalog, and reindexing of metric records |
| Metrics Database (PostgreSQL) | Catalog of metrics and observations with valid or needs_review |
| Observations REST API | Read observations with filters and manually correct a value or status |
| Agent Metrics Tools | Deterministic queries to the catalog; a value with needs_review status is returned with the data_quality_warning: trueflag, while a missing value is explicitly rejected |

### 5.8. Agent Factory

| Technical Component | Purpose in the Subsystem |
|---|---|
| Agents and Agent Schemas | Agent configuration in PostgreSQL; input and output schemas use JSON Schema |
| Agent Runner | Agent execution (pydantic-ai): model, system prompt, collection context, internal tools and MCP server tools; limits on requests, tool calls, and tokens |
| MCP servers | Connecting external tools via streamable_http or sse |
| Agent task | Starting, polling status and result, history, and cancellation; completion notification to callback_url with delivery retries |

### 5.9. Load Management

| Mechanism | Details |
|---|---|
| Two queues | kap.agent and kap.pipeline do not compete with each other. By default, one worker pool serves both queues; separate pools are enabled in the Helm chart in RabbitMQ mode |
| Priority | task_priority of the agent or collection, from 0 to 3 (default 1); applied by RabbitMQ broker to published tasks in a single queue |
| Group admission control | max_in_flight_tasks of the agent or collection limits the number of admitted, published, and executing tasks across the entire deployment (RabbitMQ mode) |
| Tenant queue policies | Share of slots, limit on concurrent tasks, and highest tenant priority in each queue (RabbitMQ mode) |
| Model request limits | rpm, tpm, max_wait_seconds for the model provider; a single budget per tenant-provider pair across all processes, with counters in Redis; on a provider 429 response, retries accounting for Retry-After and pausing |
| Recovery | The recovery leader returns stuck attempts after the lease expires; duplicate delivery is rejected based on the attempt number |

### 5.10. Configuration and Configuration Versions

Tenant configuration is stored in PostgreSQL. Each accepted resource change through the REST API creates a configuration version; rollback restores the entire configuration of the selected version as a new version. History, preview, and confirmation of a rollback are available through the REST API and in the administration panel. Changes are applied without restarting processes; a running task completes using the configuration with which it started.

### 5.11. Observability and System Notifications

The api, worker and worker-beat processes publish Prometheus metrics: HTTP API (latency, errors, throughput), queues and tasks (time from publication to execution start, admission wait, number of tasks by state), file processing, model requests, and usage by tenant relative to quotas. Tenant metrics are published with the tenant identifier label. Grafana dashboards “Platform overview” and “Task queues” are available for the metrics. Processes write logs to the container's standard output.

System notification conditions are evaluated by Prometheus rules; grouping, deduplication, routing, and delivery are handled by Alertmanager. Notification history is saved in external storage through the Alertmanager webhook and an event collector. The Customer deploys and operates Prometheus, Alertmanager, the event collector, and the history store.

## 6. Data Flows for Key Scenarios

### 6.1. REST API Request Processing

| № | Component | Action |
|---|---|---|
| 1 | Public API | Assigns the request an identifier x-request-id; checks the body size (no more than 1 MiB) |
| 2 | Public API | Authenticates the Bearer token (JWTAuth or M2M) |
| 3 | Public API | Determines the operation's tenant and checks that it is active |
| 4 | Public API | Checks the operation's permission based on the account group roles |
| 5 | Public API, Redis | Checks the rate limit for the caller–route pair |
| 6 | Service, PostgreSQL | Validates the request format, performs the operation in a transaction; a configuration change creates a version |
| 7 | Audit log | Records an event for a significant change |

### 6.2. Obtaining a token by an external system

1. The external system sends POST /oauth/token with the OAuth client credentials in the HTTP Basic header and grant_type=client_credentials.

2. The platform validates the client and service account, issues a signed access token with the kap.api scope, and records the m2m.token.issued.

3. The external system calls the API with the Authorization: Bearer <токен>header; permissions are evaluated for each request based on the service account's groups.

### 6.3. Processing collection documents

| № | Component | Action |
|---|---|---|
| 1 | worker-beat or Public API | Scheduled connector synchronization or manual launch POST /api/pipelines/{pipeline_id}/run |
| 2 | Public API, PostgreSQL | Registers the pipeline task and root registry entry in a single transaction; responds with 202 |
| 3 | Task Admission, broker | Admits and publishes the task to the kap.pipeline |
| 4 | Semantic Pipeline Worker, S3 | Deletes files that have disappeared from the source; detects files, creates a child entry for each file, and stores new versions in object storage |
| 5 | Semantic Pipeline Worker | For each file: parsing, transformation by the chatmodel, chunking and vectorization by the embedding |
| 6 | Weaviate | Stores chunk vectors and summaries in the tenant's namespace |
| 7 | PostgreSQL | File states and task progress; task result after all files are complete |

### 6.4. Running an agent

| № | Component | Action |
|---|---|---|
| 1 | External system | POST /api/agents/{agent_id}/jobs with user_prompt and/or payload |
| 2 | Public API, PostgreSQL | Validates the input against the agent schema, registers the task (waiting), responds with 201 |
| 3 | Task Admission, broker | Admits and publishes the task to the kap.agent queue with the agent's priority |
| 4 | Agent Runner | Claims the attempt, renews the lease; runs the agent: model calls within the provider budget, internal tools for collections and metrics, and tools of MCP servers |
| 5 | PostgreSQL | Saves the result or error; the task transitions to succeeded or failed |
| 6 | Worker | If callback_url is present, sends a completion notification with delivery retries |
| 7 | External system | Polls GET /api/agents/{agent_id}/jobs/{job_id} or receives a notification |

### 6.5. Uploading metrics and agent responses based on numerical data

| № | Component | Action |
|---|---|---|
| 1 | Data provider | Places the package CSV files in the source of the metrics collection connector |
| 2 | Numeric Pipeline Worker | Loads the package, validates rows, applies the package to the metrics database catalog; disputed values are assigned the status needs_review |
| 3 | Numeric Pipeline Worker, Weaviate | Reindexes cards for changed metrics |
| 4 | Administrator | Checks and corrects observations through the REST API |
| 5 | Agent Runner | Metric tools perform a deterministic catalog query; the agent response contains the value and source |

## 7. Nonfunctional Characteristics

### 7.1. Delivery Model

Application components are built into PyInstaller executables without readable source code and delivered as Docker images and a Helm chart through an image registry approved by the Customer. Installation is performed using Docker Compose or a Helm chart in Kubernetes.

The Helm chart deploys the application components: API, workers, scheduler, and migration job. PostgreSQL, Redis-compatible storage, RabbitMQ, Weaviate, object storage, the OIDC provider, and the secrets store are deployed on the Customer's side; the application connects to them using configuration parameters.

In Azure, the application is deployed in AKS; Azure Key Vault is used as the secrets store, and Azure OpenAI as the model provider type.

### 7.2. Scaling

- The API and workers are stateless and scale by the number of replicas and processes.

- Workers scale using pools: by default, one pool serves both queues; separate pools kap.agent and kap.pipeline with their own concurrency and autoscaling are enabled in the Helm chart in RabbitMQ mode.

- The scheduler worker-beat runs as a single instance per installation.

### 7.3. Fault Tolerance

- Background task state is stored in PostgreSQL; attempts that fail to renew their lease or publications without broker confirmation are recovered by the recovery leader.

- A broker failure during task registration does not cancel the task: publication is retried.

- The application works with PostgreSQL, Redis-compatible storage, object storage, and Weaviate in high-availability mode, provided each service is accessible at a single connection endpoint. High-availability configuration and failover testing are performed by the Customer.

### 7.4. Security

- Resource credentials are provided only as references to secret versions in an external store; infrastructure credentials come from the deployment environment's secrets store.

- TLS 1.2 or later with certificate validation for all connections in production mode.

- API request rate limiting; 429 response.

- At-rest data encryption and network isolation of storage are provided by the Customer's infrastructure.

- Image and dependency vulnerability scanning during the build.

<!-- 1 embedded images not converted: word/media/image1.png -->
