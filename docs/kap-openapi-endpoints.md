# Knowledge Analyze Platform API 1.1.0

## Security schemes
```json
{
  "JWTAuth": {
    "type": "http",
    "description": "JWT scheme",
    "scheme": "bearer",
    "bearerFormat": "JWT"
  },
  "M2MAuth": {
    "type": "http",
    "description": "M2M scheme",
    "scheme": "bearer"
  }
}
```

## Endpoints (89)

### Agent Schemas (5)
- POST   /api/agent-schemas  — Create an agent schema  [h: X-Tenant-ID]  [body: application/json]  [→ AgentSchemaOut]  [sec: JWTAuth|M2MAuth]
- GET    /api/agent-schemas  — List agent schemas  [q: limit,offset,sort,name__contains]  [h: X-Tenant-ID]  [→ Page_AgentSchemaOut_]  [sec: JWTAuth|M2MAuth]
- GET    /api/agent-schemas/{schema_id}  — Get an agent schema  [h: X-Tenant-ID]  [→ AgentSchemaOut]  [sec: JWTAuth|M2MAuth]
- PATCH  /api/agent-schemas/{schema_id}  — Update an agent schema  [h: X-Tenant-ID]  [body: application/json]  [→ AgentSchemaOut]  [sec: JWTAuth|M2MAuth]
- DELETE /api/agent-schemas/{schema_id}  — Delete an agent schema  [h: X-Tenant-ID]  [sec: JWTAuth|M2MAuth]

### Agents (9)
- POST   /api/agents  — Create an agent  [h: X-Tenant-ID]  [body: application/json]  [→ AgentOut]  [sec: JWTAuth|M2MAuth]
- GET    /api/agents  — List agents  [q: limit,offset,sort,name__contains,type__in]  [h: X-Tenant-ID]  [→ Page_AgentOut_]  [sec: JWTAuth|M2MAuth]
- GET    /api/agents/{agent_id}  — Get an agent  [h: X-Tenant-ID]  [→ AgentOut]  [sec: JWTAuth|M2MAuth]
- PATCH  /api/agents/{agent_id}  — Update an agent  [h: X-Tenant-ID]  [body: application/json]  [→ AgentOut]  [sec: JWTAuth|M2MAuth]
- DELETE /api/agents/{agent_id}  — Delete an agent  [h: X-Tenant-ID]  [sec: JWTAuth|M2MAuth]
- POST   /api/agents/{agent_id}/jobs  — Submit an agent job  [h: X-Tenant-ID]  [body: CreateAgentJobIn]  [→ AgentJobOut]  [sec: JWTAuth|M2MAuth]
- GET    /api/agents/{agent_id}/jobs  — List agent jobs  [q: limit,offset,sort,status__in,created_at__between]  [h: X-Tenant-ID]  [→ Page_AgentJobListItemOut_]  [sec: JWTAuth|M2MAuth]
- POST   /api/agents/{agent_id}/jobs/{job_id}/cancel  — Request cancellation of an agent job  [h: X-Tenant-ID]  [sec: JWTAuth|M2MAuth]
- GET    /api/agents/{agent_id}/jobs/{job_id}  — Poll agent job status  [h: X-Tenant-ID]  [→ AgentJobOut]  [sec: JWTAuth|M2MAuth]

### Audit (2)
- GET    /api/audit/events  — List audit events  [q: limit,offset,sort,tenant_id,event_type,event_type__in,result,subject_type,subject_type__in,subject_id,object_type,object_id,provider_key,client_id,request_id,occurred_at__ge,occurred_at__le]  [h: X-Tenant-ID]  [→ Page_AuditEventSummary_]  [sec: JWTAuth|M2MAuth]
- GET    /api/audit/events/{event_id}  — Get an audit event  [h: X-Tenant-ID]  [→ AuditEventDetails]  [sec: JWTAuth|M2MAuth]

### Collections (8)
- GET    /api/collections  — List collections  [q: limit,offset,sort,name__contains,pipeline_ref,sync_strategy]  [h: X-Tenant-ID]  [→ Page_CollectionOut_]  [sec: JWTAuth|M2MAuth]
- POST   /api/collections  — Create a collection  [h: X-Tenant-ID]  [body: application/json]  [→ CollectionOut]  [sec: JWTAuth|M2MAuth]
- GET    /api/collections/{collection_id}  — Get a collection  [h: X-Tenant-ID]  [→ CollectionOut]  [sec: JWTAuth|M2MAuth]
- PATCH  /api/collections/{collection_id}  — Update a collection  [h: X-Tenant-ID]  [body: application/json]  [→ CollectionOut]  [sec: JWTAuth|M2MAuth]
- DELETE /api/collections/{collection_id}  — Delete a collection  [h: X-Tenant-ID]  [sec: JWTAuth|M2MAuth]
- GET    /api/collections/{collection_id}/indicator-observations  — List indicator observations  [q: limit,offset,sort,status,source,period_type,period_start__ge,period_start__le,external_id]  [h: X-Tenant-ID]  [→ Page_IndicatorObservationOut_]  [sec: JWTAuth|M2MAuth]
- GET    /api/collections/{collection_id}/indicator-observations/{observation_id}  — Get an indicator observation  [h: X-Tenant-ID]  [→ IndicatorObservationOut]  [sec: JWTAuth|M2MAuth]
- PATCH  /api/collections/{collection_id}/indicator-observations/{observation_id}  — Correct an indicator observation  [h: X-Tenant-ID]  [body: IndicatorObservationUpdate]  [→ IndicatorObservationOut]  [sec: JWTAuth|M2MAuth]

### Configuration versions (4)
- GET    /api/config-versions  — List configuration versions  [q: limit,offset,sort,source,created_at__ge,created_at__le]  [h: X-Tenant-ID]  [→ Page_ConfigVersionOut_]  [sec: JWTAuth|M2MAuth]
- GET    /api/config-versions/{version_id}  — Get a configuration version  [h: X-Tenant-ID]  [→ ConfigVersionOut]  [sec: JWTAuth|M2MAuth]
- GET    /api/config-versions/{version_id}/preview  — Preview a configuration rollback  [h: X-Tenant-ID]  [→ ConfigVersionPlanOut]  [sec: JWTAuth|M2MAuth]
- POST   /api/config-versions/{version_id}/rollback  — Roll back the configuration  [h: X-Tenant-ID]  [body: ConfigRollbackIn]  [→ ConfigRollbackOut]  [sec: JWTAuth|M2MAuth]

### Connectors (6)
- POST   /api/connectors  — Create a connector  [h: X-Tenant-ID]  [body: application/json]  [→ ConnectorOut]  [sec: JWTAuth|M2MAuth]
- GET    /api/connectors  — List connectors  [q: limit,offset,sort,name__contains,is_active]  [h: X-Tenant-ID]  [→ Page_ConnectorOut_]  [sec: JWTAuth|M2MAuth]
- GET    /api/connectors/{connector_id}  — Get a connector  [h: X-Tenant-ID]  [→ ConnectorOut]  [sec: JWTAuth|M2MAuth]
- PATCH  /api/connectors/{connector_id}  — Update a connector  [h: X-Tenant-ID]  [body: application/json]  [→ ConnectorOut]  [sec: JWTAuth|M2MAuth]
- DELETE /api/connectors/{connector_id}  — Deactivate a connector  [h: X-Tenant-ID]  [sec: JWTAuth|M2MAuth]
- POST   /api/connectors/{connector_id}/check  — Check a connector  [h: X-Tenant-ID]  [→ ConnectorCheckOut]  [sec: JWTAuth|M2MAuth]

### Entity Types (5)
- POST   /api/entity-types  — Create an entity type  [h: X-Tenant-ID]  [body: application/json]  [→ EntityTypeOut]  [sec: JWTAuth|M2MAuth]
- GET    /api/entity-types  — List entity types  [q: limit,offset,sort,name__contains]  [h: X-Tenant-ID]  [→ Page_EntityTypeOut_]  [sec: JWTAuth|M2MAuth]
- GET    /api/entity-types/{entity_type_id}  — Get an entity type  [h: X-Tenant-ID]  [→ EntityTypeOut]  [sec: JWTAuth|M2MAuth]
- PATCH  /api/entity-types/{entity_type_id}  — Update an entity type  [h: X-Tenant-ID]  [body: application/json]  [→ EntityTypeOut]  [sec: JWTAuth|M2MAuth]
- DELETE /api/entity-types/{entity_type_id}  — Delete an entity type  [h: X-Tenant-ID]  [sec: JWTAuth|M2MAuth]

### Files (6)
- GET    /api/collections/{collection_id}/files  — List files of a collection  [q: limit,offset,sort,name__contains,state__in]  [h: X-Tenant-ID]  [→ Page_FileListItem_]  [sec: JWTAuth|M2MAuth]
- GET    /api/collections/{collection_id}/files/{file_id}/content  — Download the current content of a file  [h: X-Tenant-ID]  [sec: JWTAuth|M2MAuth]
- GET    /api/collections/{collection_id}/files/{file_id}/versions  — List versions of a file  [q: limit,offset,sort]  [h: X-Tenant-ID]  [→ Page_FileVersionOut_]  [sec: JWTAuth|M2MAuth]
- GET    /api/collections/{collection_id}/files/{file_id}  — Get a file of a collection  [h: X-Tenant-ID]  [→ FileDetail]  [sec: JWTAuth|M2MAuth]
- DELETE /api/collections/{collection_id}/files/{file_id}  — Delete a file from a collection  [h: X-Tenant-ID]  [sec: JWTAuth|M2MAuth]
- POST   /api/collections/{collection_id}/files/{file_id}/reprocess  — Reprocess a file  [h: X-Tenant-ID]  [sec: JWTAuth|M2MAuth]

### Healthchecks (2)
- GET    /api/health/readiness  — Readiness probe  [→ HealthcheckReport]
- GET    /api/health/liveness  — Liveness probe  [→ HealthcheckReport]

### MCP servers (6)
- POST   /api/mcp-servers  — Create an MCP server  [h: X-Tenant-ID]  [body: application/json]  [→ MCPServerOut]  [sec: JWTAuth|M2MAuth]
- GET    /api/mcp-servers  — List MCP servers  [q: limit,offset,sort,name__contains,type,is_active]  [h: X-Tenant-ID]  [→ Page_MCPServerOut_]  [sec: JWTAuth|M2MAuth]
- GET    /api/mcp-servers/{server_id}  — Get an MCP server  [h: X-Tenant-ID]  [→ MCPServerOut]  [sec: JWTAuth|M2MAuth]
- PATCH  /api/mcp-servers/{server_id}  — Update an MCP server  [h: X-Tenant-ID]  [body: application/json]  [→ MCPServerOut]  [sec: JWTAuth|M2MAuth]
- DELETE /api/mcp-servers/{server_id}  — Deactivate an MCP server  [h: X-Tenant-ID]  [sec: JWTAuth|M2MAuth]
- POST   /api/mcp-servers/{server_id}/check  — Check an MCP server  [h: X-Tenant-ID]  [→ MCPServerCheckOut]  [sec: JWTAuth|M2MAuth]

### Model Providers (6)
- POST   /api/model-providers  — Create a model provider  [h: X-Tenant-ID]  [body: application/json]  [→ ModelProviderOut]  [sec: JWTAuth|M2MAuth]
- GET    /api/model-providers  — List model providers  [q: limit,offset,sort,name__contains,model_provider,model_type]  [h: X-Tenant-ID]  [→ Page_ModelProviderOut_]  [sec: JWTAuth|M2MAuth]
- GET    /api/model-providers/{provider_id}  — Get a model provider  [h: X-Tenant-ID]  [→ ModelProviderOut]  [sec: JWTAuth|M2MAuth]
- PATCH  /api/model-providers/{provider_id}  — Update a model provider  [h: X-Tenant-ID]  [body: application/json]  [→ ModelProviderOut]  [sec: JWTAuth|M2MAuth]
- DELETE /api/model-providers/{provider_id}  — Delete a model provider  [h: X-Tenant-ID]  [sec: JWTAuth|M2MAuth]
- POST   /api/model-providers/{provider_id}/check  — Check a model provider  [h: X-Tenant-ID]  [→ ModelProviderCheckOut]  [sec: JWTAuth|M2MAuth]

### Pipelines (9)
- POST   /api/pipelines  — Create a pipeline  [h: X-Tenant-ID]  [body: application/json]  [→ PipelineOut]  [sec: JWTAuth|M2MAuth]
- GET    /api/pipelines  — List pipelines  [q: limit,offset,sort,name__contains,is_active]  [h: X-Tenant-ID]  [→ Page_PipelineOut_]  [sec: JWTAuth|M2MAuth]
- GET    /api/pipelines/{pipeline_id}  — Get a pipeline  [h: X-Tenant-ID]  [→ PipelineOut]  [sec: JWTAuth|M2MAuth]
- PATCH  /api/pipelines/{pipeline_id}  — Update a pipeline  [h: X-Tenant-ID]  [body: application/json]  [→ PipelineOut]  [sec: JWTAuth|M2MAuth]
- DELETE /api/pipelines/{pipeline_id}  — Delete a pipeline  [h: X-Tenant-ID]  [sec: JWTAuth|M2MAuth]
- POST   /api/pipelines/{pipeline_id}/run  — Run a pipeline over one collection  [h: X-Tenant-ID]  [body: PipelineRun]  [sec: JWTAuth|M2MAuth]
- GET    /api/pipelines/{pipeline_id}/jobs  — List pipeline jobs  [q: limit,offset,sort,collection_id,connector_id,file_id,state__in,created_at__between]  [h: X-Tenant-ID]  [→ Page_PipelineJobListItem_]  [sec: JWTAuth|M2MAuth]
- GET    /api/pipelines/{pipeline_id}/jobs/{job_id}  — Get one pipeline job  [h: X-Tenant-ID]  [→ PipelineJobDetail]  [sec: JWTAuth|M2MAuth]
- POST   /api/pipelines/{pipeline_id}/jobs/{job_id}/cancel  — Request cancellation of a pipeline job  [h: X-Tenant-ID]  [sec: JWTAuth|M2MAuth]

### RBAC (9)
- GET    /api/permissions  — List permissions  [q: limit,offset,sort,code,resource_type,action]  [→ Page_PermissionOut_]  [sec: JWTAuth|M2MAuth]
- GET    /api/roles  — List roles  [q: limit,offset,sort,code,name__contains,is_system]  [h: X-Tenant-ID]  [→ Page_RoleOut_]  [sec: JWTAuth|M2MAuth]
- POST   /api/groups  — Create a group  [h: X-Tenant-ID]  [body: CreateGroupIn]  [→ GroupOut]  [sec: JWTAuth|M2MAuth]
- GET    /api/groups  — List groups  [q: limit,offset,sort,name__contains,is_active]  [h: X-Tenant-ID]  [→ Page_GroupOut_]  [sec: JWTAuth|M2MAuth]
- PATCH  /api/groups/{group_id}  — Update a group  [h: X-Tenant-ID]  [body: UpdateGroupIn]  [→ GroupOut]  [sec: JWTAuth|M2MAuth]
- POST   /api/groups/{group_id}/access-grants  — Grant a role to a group  [h: X-Tenant-ID]  [body: CreateAccessGrantIn]  [→ AccessGrantOut]  [sec: JWTAuth|M2MAuth]
- DELETE /api/groups/{group_id}/access-grants/{grant_id}  — Revoke a grant from a group  [h: X-Tenant-ID]  [sec: JWTAuth|M2MAuth]
- POST   /api/groups/{group_id}/users  — Add a user to a group  [h: X-Tenant-ID]  [body: AddMemberIn]  [→ GroupMemberOut]  [sec: JWTAuth|M2MAuth]
- DELETE /api/groups/{group_id}/users/{user_id}  — Remove a user from a group  [h: X-Tenant-ID]  [sec: JWTAuth|M2MAuth]

### Tenants (6)
- POST   /api/tenants  — Create a tenant  [body: TenantCreate]  [→ TenantOut]  [sec: JWTAuth|M2MAuth]
- GET    /api/tenants  — List tenants  [q: limit,offset,sort,name__contains,is_active]  [→ Page_TenantOut_]  [sec: JWTAuth|M2MAuth]
- GET    /api/tenants/{tenant_id}  — Get a tenant  [→ TenantOut]  [sec: JWTAuth|M2MAuth]
- PATCH  /api/tenants/{tenant_id}  — Update a tenant  [body: TenantUpdate]  [→ TenantOut]  [sec: JWTAuth|M2MAuth]
- GET    /api/tenants/{tenant_id}/queue-policies/{queue}  — Get a tenant queue policy  [→ TenantQueuePolicyOut]  [sec: JWTAuth|M2MAuth]
- PUT    /api/tenants/{tenant_id}/queue-policies/{queue}  — Set a tenant queue policy  [body: TenantQueuePolicyIn]  [→ TenantQueuePolicyOut]  [sec: JWTAuth|M2MAuth]

### Users (6)
- GET    /api/users/me  — Get the current user  [→ GetCurrentUserOut]  [sec: JWTAuth|M2MAuth]
- POST   /api/users  — Create a user  [h: X-Tenant-ID]  [body: UserCreate]  [→ UserDetails]  [sec: JWTAuth|M2MAuth]
- GET    /api/users  — List users  [q: limit,offset,sort,account_type,username__contains,is_active,is_staff,is_superuser,created_at,created_at__ne,created_at__gt,created_at__ge,created_at__lt,created_at__le,created_at__in,created_at__notin,created_at__between,created_at__year,created_at__year_ne,created_at__year_gt,created_at__year_ge,created_at__year_lt,created_at__year_le,created_at__month,created_at__month_ne,created_at__month_gt,created_at__month_ge,created_at__month_lt,created_at__month_le,created_at__day,created_at__day_ne,created_at__day_gt,created_at__day_ge,created_at__day_lt,created_at__day_le]  [h: X-Tenant-ID]  [→ Page_UserSummary_]  [sec: JWTAuth|M2MAuth]
- GET    /api/users/{user_id}  — Get a user  [h: X-Tenant-ID]  [→ UserDetails]  [sec: JWTAuth|M2MAuth]
- PATCH  /api/users/{user_id}  — Update a user  [h: X-Tenant-ID]  [body: UserUpdate]  [→ UserDetails]  [sec: JWTAuth|M2MAuth]
- POST   /api/users/{user_id}/deactivate  — Deactivate a user  [h: X-Tenant-ID]  [→ UserSummary]  [sec: JWTAuth|M2MAuth]

## Schemas (146)
AccessGrantOut, AddMemberIn, AgentJobListItemOut, AgentJobOut, AgentJobPublicStatus, AgentOut, AgentSchemaOut, AgentType, AuditEventDetails, AuditEventResult, AuditEventSummary, AuditEventType, AuditSubjectType, CSVCollectionValidation, CSVLoaderConfig, CSVLoaderStageSpec, CSVValueRange, CheckResult, ChunkingConfig, CollectionOut, ConfigExecutionParameterChangeOut, ConfigRollbackCountsOut, ConfigRollbackIn, ConfigRollbackOut, ConfigRollbackSectionOut, ConfigVersionOut, ConfigVersionPlanOut, ConfigVersionSource, ConnectorAuthOut, ConnectorCheckOut, ConnectorCheckReason, ConnectorCheckStatus, ConnectorConfigOut, ConnectorObjectSelectorOut, ConnectorOut, ConnectorSettingsOut, ConnectorSyncOut, ConnectorType, CreateAccessGrantIn, CreateAgentJobIn, CreateGroupIn, DocParserConfig, DocParserSpec, DocxParserConfig, DocxParserSpec, EmbeddingConfig, EmbeddingStageSpec, EntityBoundarySpec, EntityBoundaryStrategy, EntityIdentitySpec, EntityMetadataExtractionSpec, EntityMetadataSpec, EntitySpec, EntitySummarySpec, EntityTypeOut, FileDetail, FileListItem, FileSyncStrategy, FileVersionOut, GetCurrentUserOut, GroupMemberOut, GroupOut, HashAlgorithm, HealthcheckReport, IndicatorFrequency, IndicatorObservationIndicatorOut, IndicatorObservationOut, IndicatorObservationStatus, IndicatorObservationUpdate, IndicatorPeriodType, IngestApplyMode, LanguageHint, MCPServerCheckOut, MCPServerCheckReason, MCPServerCheckStatus, MCPServerOut, MCPServerType, MetadataTask, MetadataTaskConfig, ModelProviderCheckDetail, ModelProviderCheckOut, ModelProviderCheckStatus, ModelProviderOut, ModelProviderType, ModelType, Page_AgentJobListItemOut_, Page_AgentOut_, Page_AgentSchemaOut_, Page_AuditEventSummary_, Page_CollectionOut_, Page_ConfigVersionOut_, Page_ConnectorOut_, Page_EntityTypeOut_, Page_FileListItem_, Page_FileVersionOut_, Page_GroupOut_, Page_IndicatorObservationOut_, Page_MCPServerOut_, Page_ModelProviderOut_, Page_PermissionOut_, Page_PipelineJobListItem_, Page_PipelineOut_, Page_RoleOut_, Page_TenantOut_, Page_UserSummary_, ParseRoute, ParseRouteMatch, ParserStageSpec, PdfParserConfig, PdfParserSpec, PermissionOut, PipelineJobAccepted, PipelineJobDetail, PipelineJobError, PipelineJobListItem, PipelineJobProgress, PipelineJobResult, PipelineJobState, PipelineKind, PipelineOut, PipelineRun, PublicIngestState, RbacGrantScope, RbacPrincipalType, RoleOut, SecretStatusOut, SemanticConfigSpec, SemanticMeasureTextSpec, SummaryTask, SummaryTaskConfig, SupportedFileExtension, TaskQueueName, TenantCreate, TenantOut, TenantQueuePolicyIn, TenantQueuePolicyOut, TenantUpdate, TransformerConfig, TransformerStageSpec, UpdateGroupIn, UserCreate, UserDetails, UserSummary, UserUpdate, VisionModelParserConfig, VisionModelParserSpec