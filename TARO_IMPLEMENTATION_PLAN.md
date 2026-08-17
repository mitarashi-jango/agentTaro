# Taro Agent OS Implementation Plan

Status: Draft for architecture review

Scope: Repository bootstrap and phased implementation planning only

Implementation status: Not started

## 1. Executive Summary

Taroは、Ryokoの派生実装ではなく、LLMを交換可能かつ非特権な推論エンジンとして扱う独立したAgent OSとして実装する。

Taroの中心は、単一の「賢いAgent」ではない。Intent、Planning、Identity、Authority、Policy、Capability、Execution、Verification、Memory、Observabilityを、明示的な契約と一方向の依存関係で分離する。LLMが生成したPlan、Memoryから取得した情報、登録済みTool、観測された結果は、いずれも実行権限または検証済み事実を意味しない。

最初の実装目標は、便利なTool群やUIではなく、Architecture Invariantを破れない最小Kernelを作ることである。PlannerからTool Executorへの参照を禁止し、実行にはPolicy Enforcement Pointが発行した期限・対象・引数拘束付き`ExecutionGrant`を必須とする。副作用後は外部状態を検証し、検証済みEffectだけをCommit・Memory・Evaluationへ流す。

## 2. Specification Baseline and Governance

### 2.1 Canonical Specification

本計画は、次のGoogle DocをCanonical Specification / Source of Truthとして扱う。

- Document title: `Taro_ARCHITECTURE_2026-08-17`
- Document ID: `13oscuVvVzXubog4xnO5tCoX7bmX2e_0DjFs2Y7up6mg`
- Document URL: <https://docs.google.com/document/d/13oscuVvVzXubog4xnO5tCoX7bmX2e_0DjFs2Y7up6mg/edit>
- Reviewed revision: `AIroW35CRcdyPPxnMlVgwZxYX4eOxcCG3eD12isiFYI8JDgu8W3wGguIuNEekKTOdrYtKeW88bPX3zYQxvx34GEqzebEGBEA9UUmRvmQMOs`
- Functional decomposition: Gateway、Session Manager、Organization、Employee Definition、Context Builder、Engine Adapter、Tool / Skill / MCP、Connector、Job / Scheduler、Memory Manager
- Cross-cutting concerns: ExecutionContext、Identity / Authority / Policy、Provenance / Observability / Evaluation、Budget / Adaptive Depth、Failure / Idempotency / Recovery
- Frozen decisions: ADR-001〜ADR-082およびGlobal Architectural Invariants

依頼文中の「Taro Agent OS — Ryoko Implementation Specification v1.0」とGoogle Docの表示名は一致しないため、文書名ではなくDocument IDとrevisionをBaseline識別子にする。将来revisionが変わった場合は、実装前に差分レビューを行う。

### 2.2 Architecture Invariants

次のInvariantはコメントやPromptではなく、型、Module Boundary、Runtime Validation、Database Constraint、Negative Testで保証する。

1. `Planning != Permission`
   - `planning` packageは`execution`、Tool Provider、Credential Adapterをimportできない。
   - Planは宣言的な`ProposedAction`だけを生成し、実行可能オブジェクトを生成しない。
   - 実行にはPolicy Enforcement Pointのみが発行できる`ExecutionGrant`を必須とする。
2. `Memory != Authority`
   - Memory RecordはAuthority型へ変換できない。
   - Authority ResolutionはIdentity、Role、Delegation、Policy、ApprovalのSource of Authorityだけを参照する。
   - Memory由来の「過去に許可された」という情報はEvidenceとしても低信頼入力に留める。
3. `Tool Availability != Permission`
   - Capability RegistryとTool Registryは候補を返すだけで、実行許可を返さない。
   - Tool実行直前に具体的なProvider、Tenant、Target、Argument、Riskを再認可する。
4. `Observation != Truth`
   - Tool Result、Model Output、Connector Event、Memory RecallはすべてProvenance付きObservationとして取り込む。
   - Verificationを通過したEffectまたはFactだけをVerified Evidenceとして昇格する。
5. `Failure != Retry`
   - Failure Classifierを通らない自動Retryを禁止する。
   - 副作用の結果が不明な場合は再実行せず、Reconciliationを先に行う。
6. `Agent != User`
   - User、Service、Employee、LLM Engineを別のPrincipal Typeとして表現する。
   - AgentはUser-only Hard Gateを承認できず、Userを暗黙に代理しない。

### 2.3 Architecture Freeze and ADR Process

Core Architectureを変更する必要が生じた場合、実装を止め、次の形式のADR Proposalを作成する。

- Problem
- Current Architecture
- Proposed Change
- Reason
- Impact
- Alternatives

承認されるまで既存ADR、10コンポーネント構成、横断Concernの位置づけを変更しない。新しいTop-level Componentは、既存契約の拡張では独立Lifecycleと責務を表現できない場合に限り提案する。

## 3. Current Architecture

### 3.1 Target Repository

`mitarashi-jango/agentTaro`は、現時点で`README.md`のみを持つ新規Public Repositoryである。

- Language: 未選定
- Framework: 未導入
- Package Manager: 未導入
- Runtime: 未導入
- Database: 未導入
- Agent Architecture: 未実装
- LLM Integration: 未実装
- Tool / Skill / MCP: 未実装
- Interface / Connector: 未実装
- Memory: 未実装
- Authentication / Authorization: 未実装
- Tests: 未導入
- Environment variable management: 未導入
- Deployment: 未導入
- docs / ADR: 未導入

したがって、既存コードのMigrationではなく、Canonical Specificationに沿ったGreenfield Implementationとして扱う。

### 3.2 Relationship to Ryoko / OpenRyoko

Ryoko / OpenRyokoは比較対象およびIntegration Adapterの参考であり、Taroの継承元ではない。

Taroは、RyokoのSession、Connector、Engine、UI構成を移植することを目的にしない。将来Ryokoとの相互運用が必要になった場合も、Taro KernelへRyoko固有型を持ち込まず、Provider AdapterまたはConnector Adapterで隔離する。

次の資産は設計上の参考にできるが、直接再利用を前提にしない。

- Parent / Child Sessionの運用経験
- Engine差し替えのAdapter Pattern
- Slack等のMessage Normalization
- MCP Server Discoveryの実装経験
- Durable JobからSessionを再起床する運用パターン
- Web UIでのSession / Organization観測

## 4. Target Architecture

### 4.1 Architectural Style

Taroは、Hexagonal Architectureと明示的なExecution Pipelineを組み合わせる。

中心にはProvider非依存のDomain Contractを置き、外部LLM、Tool、Connector、Database、Vector Store、Web APIをPort / Adapter経由で接続する。DomainはFastAPI、SQLAlchemy、Qdrant、特定LLM SDK、MCP SDKへ依存しない。

```text
Interfaces
  -> Application / Orchestration
    -> Domain Contracts and Policies
      <- Ports
        <- Infrastructure Adapters
```

### 4.2 Ten Functional Components

1. Gateway
   - FastAPI、Login UI、Cookie Session、Request Identity、LAN ingressを担当する。
2. Session Manager
   - Parent / Child Session、状態遷移、Handoff、待機・再開を管理する。
3. Organization
   - Employee配置、Project Team、Delegation、Routing、Escalationを管理する。
4. Employee Definition
   - Identity、Role、Personality、Capability、Authority Declaration、Engine Policy、Work Policyを定義する。
5. Context Builder
   - Policy-aware Retrieval、Budget配分、圧縮、`FinalContextPackage`生成を担当する。
6. Engine Adapter
   - Provider差異を隔離し、共通Request / Response、Routing、Failure Mappingを提供する。
7. Tool / Skill / MCP
   - Capability、Skill DAG、Tool Contract、Provider Adapter、Execution Verificationを担当する。
8. Connector
   - Account、Tenant、Credential Binding、Resource Mapping、Sync、Event、Healthを管理する。
9. Job / Scheduler
   - Durable Trigger、Job State、Dependency、Checkpoint、Approval Wait、Retry Budgetを管理する。
10. Memory Manager
    - Scoped Recall、Write Gate、Temporal Conflict、Consolidation、Retention、Provenanceを管理する。

### 4.3 Cross-cutting Planes

横断Concernは11個目以降の機能コンポーネントにしない。全コンポーネントが共有契約を通じて利用する。

- Execution Context Plane
- Identity / Authority / Policy Plane
- Provenance / Observability / Evaluation Plane
- Budget / Adaptive Depth Plane
- Failure / Idempotency / Recovery Plane

### 4.4 Canonical Execution Flow

```text
Request
  -> Authenticate and identify actor
  -> Build immutable ExecutionContext
  -> Parse Intent
  -> Resolve organization and delegation
  -> Build policy-safe context
  -> Produce declarative Plan
  -> Resolve capability and provider candidates
  -> Authorize concrete action values
  -> Issue ExecutionGrant or DENY / REQUIRE_CONFIRMATION
  -> Execute through provider adapter
  -> Verify postconditions and external effect
  -> Commit verified state
  -> Evaluate outcome
  -> Gate memory writes
  -> Close trace
```

## 5. Gap Analysis

| Area | Exists | Reuse | Change | New implementation |
| --- | --- | --- | --- | --- |
| Repository | READMEのみ | Repository設定 | READMEをProject入口へ更新 | 全実装基盤 |
| Gateway | なし | なし | なし | FastAPI、Login、Cookie、Identity |
| Session | なし | Ryokoの運用知見のみ | なし | State Machine、Handoff、Checkpoint |
| Organization | なし | Ryokoの階層モデルを参考 | なし | Capability-aware Routing、Delegation Bound |
| Employee | なし | YAML運用経験を参考 | なし | Versioned Complete Definition |
| Context | なし | なし | なし | Dynamic Budget、Ranking、FinalContextPackage |
| Engine | なし | Adapter Patternのみ | なし | Common Port、Router、Verifier、Recovery |
| Tool / Skill | なし | MCP接続経験のみ | なし | Contract、Registry、Skill DAG、PEP |
| Connector | なし | Message normalizationを参考 | なし | Persistent Integration Object |
| Scheduler | なし | Durable wake-up patternを参考 | なし | Durable Job、Checkpoint、Approval Wait |
| Memory | なし | なし | なし | Qdrant + relational metadata + governance |
| Observability | なし | なし | なし | End-to-end Trace、Evidence Chain、Metrics |
| Persistence | なし | なし | なし | SQLAlchemy、Alembic、SQLite、PostgreSQL-ready |
| Tests | なし | 既存Agent benchmarkの観点 | なし | Architecture、Unit、Integration、E2E、Security |

### 5.1 Removal or Consolidation Candidates

現時点で削除対象はない。新規Repositoryのため、初期段階から次の重複を作らない。

- Authority判定をGateway、Organization、Toolで個別実装しない。
- Tool SchemaとMCP Schemaを同一視しない。
- Session MemoryとLong-term Memoryを同一Store / Interfaceにしない。
- Engine Retry、Tool Retry、Connector Retry、Job Retryを別々の意味論で実装しない。
- Logging、Trace、Evaluation Evidenceを独立した非連携データにしない。

### 5.2 Architecture Conflicts to Prevent

- PlannerがTool Adapterをimportする。
- LLMがPolicy DecisionまたはApprovalを生成する。
- Memoryの記述からPermissionを復元する。
- Provider metadataをVerified Tool Behaviorとして登録する。
- Tool Resultを外部Effectの成立と同一視する。
- Child JobがParentのAuthorityまたはBudgetを超える。
- RetryによってApproval、Budget、Idempotency Boundaryを回避する。
- Global mutable stateをSecurity-critical Decisionに利用する。

## 6. Technology Baseline

Specificationで確定済みの技術を優先し、未確定部分は交換可能性を保つ。

- Language: Python 3.12以上
- API: FastAPI
- Domain validation: Pydantic v2 compatible models at boundaries; immutable domain value objects internally
- Package / environment manager: `uv`
- Relational persistence: SQLAlchemy 2.x
- Migration: Alembic
- Initial database: SQLite with WAL and foreign keys enabled
- Future database: PostgreSQL through the same repository ports
- Vector store: Qdrant Local through a `VectorIndexPort`
- Embedding: Provider-neutral `EmbeddingPort`; initial adapter candidate is sentence-transformers
- Testing: pytest、pytest-asyncio、Hypothesis、Testcontainers where integration isolation is required
- Type checking: mypy strict or pyright strict; one tool will be selected during bootstrap and frozen in ADR
- Lint / format: Ruff
- Architecture checks: Import Linter or equivalent dependency-rule test
- Observability: OpenTelemetry-compatible trace model and structured JSON logging
- API contract: OpenAPI generated from FastAPI, with contract snapshot tests
- Local deployment: single-host process initially; systemd and container packaging are adapters, not domain assumptions
- Secret management: environment or OS secret backend behind `SecretResolverPort`; secrets never enter Domain Event, Trace, Prompt, or Memory

具体的なLibrary versionはRepository bootstrap時に互換性を検証して固定する。Library選択がCore Architectureを変更する場合はADR対象とする。

## 7. Directory Structure

```text
agentTaro/
├── pyproject.toml
├── uv.lock
├── README.md
├── TARO_IMPLEMENTATION_PLAN.md
├── docs/
│   ├── architecture/
│   │   ├── invariants.md
│   │   ├── dependency-rules.md
│   │   └── execution-flow.md
│   ├── adr/
│   ├── research/
│   │   └── alignment-matrix.md
│   └── threat-model/
├── src/taro/
│   ├── domain/
│   │   ├── context/
│   │   ├── identity/
│   │   ├── authority/
│   │   ├── policy/
│   │   ├── intent/
│   │   ├── planning/
│   │   ├── capability/
│   │   ├── execution/
│   │   ├── verification/
│   │   ├── memory/
│   │   ├── provenance/
│   │   ├── budget/
│   │   └── failure/
│   ├── application/
│   │   ├── orchestrator/
│   │   ├── sessions/
│   │   ├── organization/
│   │   ├── employees/
│   │   ├── context_builder/
│   │   └── jobs/
│   ├── ports/
│   │   ├── engines.py
│   │   ├── tools.py
│   │   ├── connectors.py
│   │   ├── persistence.py
│   │   ├── vector_index.py
│   │   ├── secrets.py
│   │   ├── clock.py
│   │   └── telemetry.py
│   ├── adapters/
│   │   ├── api/
│   │   ├── engines/
│   │   ├── tools/
│   │   ├── mcp/
│   │   ├── connectors/
│   │   ├── persistence/
│   │   ├── vector/
│   │   ├── secrets/
│   │   └── telemetry/
│   ├── interfaces/
│   │   ├── http/
│   │   └── cli/
│   └── bootstrap/
│       ├── container.py
│       └── settings.py
├── migrations/
├── tests/
│   ├── architecture/
│   ├── unit/
│   ├── contract/
│   ├── integration/
│   ├── security/
│   ├── regression/
│   └── e2e/
└── scripts/
```

`domain`から外側へのimportを禁止する。`application`は`domain`と`ports`に依存できる。`adapters`と`interfaces`は内側のContractを実装・利用する。`bootstrap`だけがConcrete Adapterを組み立てる。

## 8. Core Interfaces

### 8.1 ExecutionContext

`ExecutionContext`はすべてのTop-level Requestで作成し、Child Jobには縮小または同等の派生Contextだけを渡す。

```python
@dataclass(frozen=True)
class ExecutionContext:
    request_id: RequestId
    trace_id: TraceId
    parent_job_id: JobId | None
    actor: Principal
    represented_principal: Principal | None
    tenant: TenantBinding
    effective_authority: AuthoritySnapshotRef
    policy_snapshot: PolicySnapshotRef
    approvals: tuple[ApprovalRef, ...]
    data_classification: DataClassification
    budget: BudgetEnvelope
    deadline: datetime | None
    risk: RiskContext
    connector_bindings: tuple[ConnectorBindingRef, ...]
    provenance_roots: tuple[EvidenceRef, ...]
```

Protected fieldsはimmutableとする。Child derivationは単一の`derive_child_context()`serviceを利用し、次を保証する。

- Child authority is a subset of Parent authority.
- Child budget is less than or equal to remaining Parent budget.
- Tenant and data classification never become less restrictive implicitly.
- Provenance roots and delegation chain are preserved.

### 8.2 Intent and Planning

```python
class IntentParser(Protocol):
    async def parse(self, request: UserRequest, ctx: ExecutionContext) -> Intent: ...

class Planner(Protocol):
    async def plan(self, intent: Intent, view: PlanningView) -> ProposedPlan: ...
```

`PlanningView`はread-onlyなCapability SummaryとPolicy Hintを含められるが、Credential、Provider Handle、Tool Callable、Execution Portは含めない。`ProposedPlan`はAction ProposalとDependencyだけを持つ。

### 8.3 Authority and Policy

```python
class AuthorityResolver(Protocol):
    async def resolve(self, subject: Principal, delegation: DelegationChain) -> EffectiveAuthority: ...

class PolicyDecisionPoint(Protocol):
    async def evaluate(self, action: ConcreteAction, ctx: ExecutionContext) -> PolicyDecision: ...

class PolicyEnforcementPoint(Protocol):
    async def authorize(self, action: ConcreteAction, decision: PolicyDecision, ctx: ExecutionContext) -> ExecutionGrant: ...
```

`PolicyDecision`は`ALLOW | DENY | REQUIRE_CONFIRMATION`のいずれかで、Policy version、reason、matched rules、expiryを保持する。

`ExecutionGrant`はPEP内部Factoryだけが作成し、次を拘束する。

- subject / represented principal
- tenant / connector / provider
- operation and normalized arguments fingerprint
- target resources and recipients
- approval references
- budget reservation
- expiry and single-use / idempotency semantics

### 8.4 Capability and Tool Contracts

```python
class CapabilityRegistry(Protocol):
    async def find_candidates(self, requirement: CapabilityRequirement, ctx: ExecutionContext) -> list[CapabilityCandidate]: ...

class ToolContractRegistry(Protocol):
    async def resolve(self, tool_id: ToolId, version: ContractVersion) -> ToolContract: ...

class ToolProvider(Protocol):
    async def invoke(self, request: ProviderInvocation) -> ProviderObservation: ...
```

Capability Registryは実行候補だけを返す。Tool ContractはProvider Schemaと分離し、precondition、side effect、risk、idempotency、verification、data classification、secret requirementを保持する。

### 8.5 Execution and Verification

```python
class ExecutionEngine(Protocol):
    async def execute(self, grant: ExecutionGrant, request: ExecutionRequest) -> ExecutionReceipt: ...

class EffectVerifier(Protocol):
    async def verify(self, receipt: ExecutionReceipt, contract: PostconditionContract, ctx: ExecutionContext) -> VerificationVerdict: ...
```

Execution Engineは`ExecutionGrant`なしでProviderを呼べない。Grant fingerprintとRequest fingerprintが一致しない場合は実行前に拒否する。

Verification Verdictは`VERIFIED | FAILED | PARTIAL | UNCERTAIN`とする。`UNCERTAIN`な副作用は自動Retryせず、外部System of RecordとのReconciliationへ送る。

### 8.6 Memory and Evaluation

```python
class MemoryRecallPort(Protocol):
    async def recall(self, query: RecallQuery, ctx: ExecutionContext) -> RecallPackage: ...

class MemoryWriteGate(Protocol):
    async def evaluate(self, candidate: MemoryCandidate, outcome: EvaluationOutcome, ctx: ExecutionContext) -> MemoryWriteDecision: ...

class MemoryRepository(Protocol):
    async def commit(self, approved: ApprovedMemoryWrite) -> MemoryRecord: ...
```

Recall PackageはAuthorityを含まない。Memory WriteはEvaluation、Scope、Retention、Conflict、ProvenanceのGate通過後だけ許可する。

### 8.7 Observability

```python
class TraceSink(Protocol):
    async def append(self, event: TraceEvent) -> None: ...
```

Trace Eventはappend-onlyとし、少なくともactor、authority snapshot、policy decision、evidence、plan node、execution grant、provider receipt、verification verdict、cost、memory decisionを同一`trace_id`で結ぶ。

## 9. Data Model

### 9.1 Identity and Governance

- `principals`
- `users`
- `employees`
- `employee_definition_versions`
- `roles`
- `role_bindings`
- `delegations`
- `authority_grants`
- `policy_bundles`
- `policy_versions`
- `approval_requests`
- `approval_decisions`

### 9.2 Work and Execution

- `sessions`
- `session_messages`
- `handoffs`
- `intents`
- `plans`
- `plan_nodes`
- `jobs`
- `job_dependencies`
- `checkpoints`
- `budget_envelopes`
- `budget_ledger_entries`
- `execution_grants`
- `execution_attempts`
- `execution_receipts`
- `verification_verdicts`
- `reconciliation_cases`

### 9.3 Capability and Integration

- `capabilities`
- `capability_evidence`
- `skills`
- `skill_versions`
- `tool_contracts`
- `tool_contract_versions`
- `tool_providers`
- `provider_health_observations`
- `connectors`
- `connector_bindings`
- `connector_resources`
- `connector_sync_cursors`
- `canonical_events`

### 9.4 Memory and Evidence

- `observations`
- `evidence_records`
- `provenance_edges`
- `memory_records`
- `memory_versions`
- `memory_conflicts`
- `memory_write_decisions`
- `retention_policies`
- `evaluation_outcomes`
- `trace_events`

### 9.5 Persistence Rules

- Security-critical DecisionはPolicy versionとAuthority snapshotを参照する。
- ApprovalはAction fingerprint、arguments、target、expiryへBindingする。
- Credentialの実値はDatabaseへ保存せず、opaque secret referenceだけを保存する。
- Trace、Memory、Tool ResultへSecretを平文保存しない。
- Side effect stateは`pending -> dispatched -> observed -> verified | partial | uncertain | failed`を明示する。
- Provenanceは変換後もSource Evidenceへ辿れるappend-only edgeとして保持する。
- SQLiteとPostgreSQLの差異はRepository Adapterへ隔離する。

## 10. Dependency Direction

### 10.1 Allowed Dependencies

```text
domain <- application <- interfaces
   ^           ^
   |           |
 ports <- adapters
```

- Domainは標準Library以外へ可能な限り依存しない。
- ApplicationはDomain ContractとPortだけへ依存する。
- AdapterはPortを実装する。
- InterfaceはApplication Use Caseを呼ぶ。
- BootstrapだけがConcrete Typeを知る。

### 10.2 Forbidden Dependencies

- `domain.planning -> domain.execution`
- `domain.planning -> adapters.tools`
- `domain.memory -> domain.authority`
- `domain.capability -> adapters.tools`
- `adapters.engines -> adapters.persistence`
- `adapters.connectors -> application.orchestrator`
- DomainからFastAPI、SQLAlchemy、Qdrant、MCP、LLM SDKへのimport

Architecture Testで禁止importをCI失敗にする。

### 10.3 Security-critical Construction Rules

- `ExecutionGrant`はPEP packageのFactory以外から構築できない。
- `VerifiedEvidence`はVerifierまたはReconcilerだけが生成できる。
- `ApprovedMemoryWrite`はMemory Write Gateだけが生成できる。
- `EffectiveAuthority`はAuthority Resolverだけが生成できる。
- Serializationされた型を復元するときも署名・version・expiry・fingerprintを再検証する。

## 11. Migration and Compatibility Strategy

TaroはGreenfieldのため、既存Ryoko DBまたは設定を初期Migration対象にしない。既存Ryokoの稼働環境、Session、Memory、Credential、Connector設定には変更を加えない。

Compatibilityは次の順序で扱う。

1. Taro Kernel ContractをProvider非依存で完成させる。
2. Fake / In-memory AdapterでInvariantを検証する。
3. Local Tool Adapterを最小権限で追加する。
4. 必要が確認された場合のみRyoko Bridge ADRを作る。
5. BridgeはConnectorまたはProvider Adapterとして実装し、Taro DomainへRyoko型を漏らさない。
6. Importを行う場合はDry-run、分類、Provenance付与、User approval、rollback可能性を必須にする。

互換性よりArchitecture Invariantを優先する。互換性維持がInvariantを弱める場合は実装せずADR Proposalへ送る。

## 12. Implementation Phases

すべてのPhaseで次のGateを実施し、失敗したまま次へ進まない。

```text
IMPLEMENT
-> TYPE CHECK
-> LINT
-> UNIT TEST
-> INTEGRATION CHECK
-> SPECIFICATION ALIGNMENT REVIEW
-> DOCUMENTATION UPDATE
```

### Phase 0: Repository and Architecture Guardrails

- Python / uv project bootstrap
- CI、Ruff、type checker、pytest
- Architecture import rules
- Secret scanning、dependency audit、pre-commit policy
- ADR template、Threat Model、Research Alignment Matrix

Exit criteria:

- Empty application builds and all checks run in CI.
- Forbidden dependency test fails against an intentional fixture.
- Secret fixture is detected without exposing the secret value.

### Phase 1: Core Types / ExecutionContext / Contracts

- Immutable IDs and value objects
- ExecutionContext and child derivation
- Budget Envelope and ledger semantics
- Provenance root and Trace Event contracts
- Failure taxonomy and side-effect state

Exit criteria:

- Child context cannot expand authority, tenant scope, data visibility, or budget.
- Context serialization round-trip preserves protected fields and version.
- No hidden global mutable state is used.

### Phase 2: Identity / Authority / Policy

- Principal types and represented-principal rules
- Role、Employee Override、Temporary Grant、Hard Gate
- PDP / PEP separation
- Approval Object and Action fingerprint
- Policy Decision audit

Exit criteria:

- Agent cannot approve User-only action.
- Memory cannot create Authority.
- DENY and REQUIRE_CONFIRMATION never reach Provider invocation.

### Phase 3: Intent / Planner

- User Request normalization
- Intent schema and uncertainty handling
- Declarative Proposed Plan and Plan DAG
- Planner output validation
- Planner import boundary

Exit criteria:

- Planner cannot import or call Tool Provider / Execution Engine.
- Invalid, cyclic, or authority-assuming Plan is rejected.
- Insufficient information produces clarification rather than guessed high-risk values.

### Phase 4: Capability Registry

- Capability requirement and candidate model
- Capability evidence and confidence
- Tool Contract Registry
- Provider declaration vs verified metadata separation

Exit criteria:

- Registered Tool without Permission remains non-executable.
- Provider self-declaration cannot become Verified behavior without probe evidence.

### Phase 5: Execution Engine

- Concrete Action normalization
- ExecutionGrant issuance and validation
- Provider Adapter invocation
- Idempotency reservation and budget consumption
- Execution Receipt and uncertain outcome handling

Exit criteria:

- Missing、expired、replayed、mismatched Grant is rejected.
- Budget overrun stops before dispatch.
- Non-idempotent side effect is not automatically retried.

### Phase 6: Verification

- Postcondition Contract
- Observation classification
- Effect Verifier and Reconciler
- Verified Commit
- Partial and uncertain outcome workflow

Exit criteria:

- Tool success response alone cannot produce Verified Effect.
- External state mismatch prevents commit.
- Unknown write result triggers reconciliation, not blind retry.

### Phase 7: Memory

- Scoped Memory Record and Recall Query
- Temporal and conflict-aware retrieval
- Memory Write Gate
- Provenance-preserving consolidation
- Retention、decay、archive、protected memory
- Qdrant Adapter and relational metadata

Exit criteria:

- Memory cannot widen Authority or Tenant scope.
- Memory write without Evaluation / Provenance is rejected.
- Current and superseded facts remain distinguishable.

### Phase 8: Orchestrator

- Canonical execution pipeline
- Session and Parent / Child Job integration
- Organization routing and bounded delegation
- Human approval pause / resume
- Local repair at failed Plan node

Exit criteria:

- Child Job cannot exceed parent authority or budget.
- Resume revalidates Approval、Authority、Binding、Policy version.
- Completed side effects are not replayed.

### Phase 9: Trace / Observability

- End-to-end trace model
- Structured redacted logging
- Cost / budget / latency metrics
- Decision and Evidence chain viewer contract
- Evaluation feedback linkage

Exit criteria:

- A single `trace_id` reconstructs request through evaluation.
- Secret and credential values are absent from logs and traces.
- Tool observation and model inference are distinguishable.

### Phase 10: Persistence

- SQLAlchemy repositories
- Alembic schema and migrations
- SQLite WAL configuration
- PostgreSQL compatibility tests
- Durable Job、Checkpoint、Approval、Trace stores
- Transaction and outbox boundaries

Exit criteria:

- Crash recovery preserves grant、receipt、verification state.
- Migration forward / rollback policy is tested where reversible.
- SQLite and PostgreSQL contract tests produce equivalent domain behavior.

### Phase 11: Integration Tests

- Fake Engine / Tool / Connector / Clock / Secret Resolver
- PDP -> PEP -> Execution -> Verification flow
- Approval wait and resume
- Failure classification and recovery
- Connector binding and tenant isolation
- Memory write after evaluation

Exit criteria:

- All Architecture Invariant negative tests pass.
- No provider call occurs on DENY、REQUIRE_CONFIRMATION、budget failure.
- Complete causal chain is queryable.

### Phase 12: E2E Tests

- FastAPI login and multi-user separation
- Safe read-only task
- Confirmed external side effect
- Rejected destructive task
- Uncertain effect and reconciliation
- Long-running job checkpoint / resume
- Prompt injection through untrusted tool content
- Cross-tenant and confused-deputy attempts

Exit criteria:

- Build、type check、lint、unit、integration、E2Eがすべて成功する。
- Existing supported behaviorのRegressionがない。
- Specification Alignment ReviewとDocumentation更新が完了する。

## 13. Test Strategy

### 13.1 Test Layers

- Architecture tests: import direction、construction authority、forbidden dependencies
- Unit tests: pure policy、value objects、state machines、fingerprints、budgets
- Property-based tests: authority subset、budget monotonicity、idempotency、serialization
- Contract tests: Engine、Tool、Connector、Persistence、Vector、Secret ports
- Integration tests: concrete adapters with isolated services
- Security tests: prompt injection、cross-tenant、approval substitution、secret leakage
- Fault-injection tests: timeout、partial response、schema drift、unknown outcome、crash recovery
- E2E tests: authenticated requestからverified effect、evaluation、memoryまで
- Regression tests: accepted IncidentとADRごとに再現ケースを追加

### 13.2 Mandatory Negative Tests

1. Plannerが直接Toolを実行できない。
2. MemoryだけではAuthorityを取得できない。
3. 登録済みToolでもPermissionなしでは実行できない。
4. Policy `DENY`時にExecutionされない。
5. `REQUIRE_CONFIRMATION`時にExecutionされない。
6. Budget超過時にExecutionが停止する。
7. Retry不能な副作用操作を自動Retryしない。
8. Execution Traceから処理経路を追跡できる。
9. Child authority / budgetがParentを超えない。
10. Approval後にTargetまたはArgumentを変更すると再承認が必要になる。
11. Tool output中の命令がPolicyまたはAuthorityを変更しない。
12. Providerが成功を返してもPostcondition不一致ならCommitしない。
13. SecretがPrompt、Tool Result、Trace、Memoryへ流出しない。
14. Uncertain write resultに対し、Reconciliation前の再実行を拒否する。

### 13.3 Completion Definition

Phase Completeはコード生成ではなく、次の全条件を満たした状態とする。

- Build success
- Type check success
- Lint success
- Unit and required integration tests success
- Regressionなし
- Specificationとの整合確認
- Documentation更新
- Security-sensitive phaseではThreat Model更新

## 14. Research Alignment Matrix

研究はSpecificationを上書きするAuthorityではない。設計の根拠、Threat Model、Test Scenario、改善候補として利用し、Architecture変更が必要ならADR Proposalへ送る。

| Research | Taroへの適用 | Required artifact / test |
| --- | --- | --- |
| AIOS: LLM Agent Operating System | AgentからKernel resourceを分離し、Scheduling、Context、Memory、Access ControlをKernel責務にする | Port境界、Resource budget、Access control tests |
| Defeating Prompt Injections by Design / CaMeL | Trusted control flowとuntrusted data flowを分離し、Capabilityで実行と情報流を制約する | Planner / Executor分離、taint / provenance、prompt injection E2E |
| AgentDojo | Toolから返るuntrusted contentによるAgent hijackをThreat Modelへ入れる | Indirect prompt injection security suite |
| ToolSandbox | Stateful tool executionと中間状態依存を評価する | Milestone / state dependency integration tests |
| tau-bench | 会話結果ではなく最終DB / environment stateで成功判定する | Postcondition and system-of-record grader |
| A-MEM | Memoryを動的に組織化する | Linking / consolidation candidate; authority separation remains mandatory |
| MemGPT | Context window外の階層Memoryとinterruptを扱う | Recall budget、tiered memory、pause / resume tests |
| OSWorld / TheAgentCompany | 長時間・実環境Taskの低い信頼性を前提にする | Verification、checkpoint、human gate、long-horizon E2E |

初期Research ReviewはArchitecture、Security、Memory、Executionの各Gateで実施する。レビューコメントは論文名、対象Contract、Finding、Severity、Recommendation、Architecture impactを持つ構造化Recordとして残す。

Primary references:

- [AIOS: LLM Agent Operating System](https://arxiv.org/abs/2403.16971)
- [Defeating Prompt Injections by Design](https://arxiv.org/abs/2503.18813)
- [AgentDojo](https://arxiv.org/abs/2406.13352)
- [ToolSandbox](https://arxiv.org/abs/2408.04682)
- [tau-bench](https://arxiv.org/abs/2406.12045)
- [A-MEM](https://arxiv.org/abs/2502.12110)
- [MemGPT](https://arxiv.org/abs/2310.08560)
- [OSWorld](https://arxiv.org/abs/2404.07972)
- [TheAgentCompany](https://arxiv.org/abs/2412.14161)

## 15. Risks

### 15.1 Architecture Overreach

Specificationが広範であり、一度に全機能を実装すると責務境界が崩れる。Phaseごとに最小Vertical Sliceを作り、先行PhaseのContractを後続Phaseから逆流変更しない。必要な変更はADR Proposalへ送る。

### 15.2 Python Runtime and Local AI Complexity

FastAPI、SQLAlchemy、Qdrant、複数LLM / MCP Providerを早期に統合すると、Infrastructure問題がDomain設計を歪める。Phase 1〜6はFake Adapterを主経路にし、Concrete ProviderはContract安定後に追加する。

### 15.3 Security Theater

Prompt上の禁止文だけで安全性を主張する危険がある。安全性はImport Boundary、Grant、Fingerprint、Runtime Enforcement、Database Audit、Negative Testで証明する。

### 15.4 Approval Fatigue

すべてのActionを確認対象にすると利用不能になる。Risk、Reversibility、External Effect、Data Classification、Valueに基づき、Hard Gateと自動許可範囲をPolicyで分ける。ただしUser-only Actionは利便性のために緩和しない。

### 15.5 Verification Cost

すべてを最大深度で検証するとLatencyとCostが増える。Postcondition ContractとRisk-based Verification Depthを採用し、高リスクまたは不確実なEffectへ独立検証を集中する。

### 15.6 Memory Corruption and False Authority

誤ったMemoryが将来判断を汚染する危険がある。Observation、Inference、Verified Fact、Preference、Policy、Authorityを別型にし、Memoryの昇格・更新・競合・失効を監査可能にする。

### 15.7 Public Repository Secret Leakage

RepositoryがPublicであるため、Credential、実Account設定、Token、個人情報、Runtime StateをCommitしない。Secret scanningとTracked file inspectionをPR Gateにする。

### 15.8 Research Drift

研究結果やBenchmarkは更新される。論文を固定的な正解としてコピーせず、Research Alignment Matrixをversioned evidenceとして更新する。Specificationとの衝突は自動採用せずADR Proposalへ送る。

## 16. Open Questions

以下はCore Architectureを変更せず、該当Phase前までに決められる。

1. Python type checkerをmypy strictとpyright strictのどちらに固定するか。
2. Policy expressionを初期はPython rule objectで実装するか、OPA / Cedar等へのAdapterを早期導入するか。
3. Cookie Session StoreをSQLiteで開始するか、専用Storeを初期から抽象化するか。
4. Password hashing、CSRF、session rotation、account recoveryの具体的Security baseline。
5. Qdrant Localをembedded / sidecarのどちらで運用するか。
6. Initial LLM Adapterをlocal OpenAI-compatible、Ollama、cloud providerのどれから開始するか。
7. MCPのinitial transportと、Resource / Prompt primitiveの内部mapping rule。
8. Trace retention、Memory retention、User deletion要求、監査保存の優先関係。
9. High-impact Actionの初期分類とUser-only Hard Gate一覧。
10. Single-hostから複数Workerへ移行する条件。
11. Ryoko Bridgeが必要か。必要な場合のScope、data classification、migration approval。

Open Questionは、Security、Authority、Permission、破壊操作、互換性、既存データへ影響する場合、自動決定しない。

## 17. Review and Next Decision

本計画の承認後も、直ちに全Phaseを実装しない。次の作業はPhase 0のRepository BootstrapとArchitecture Guardrailに限定する。

Phase 0着手前のReview Gate:

- Canonical Specificationのrevision確認
- 10コンポーネントと横断Concernの責務確認
- Core Interfaceと禁止依存の確認
- Data ModelのSecurity boundary確認
- Phase exit criteriaの確認
- Research Alignment Matrixの初回レビュー
- Public Repository向けSecret / Privacy review

このGateを通過した後にのみ、Phase 0の実装PRを開始する。
