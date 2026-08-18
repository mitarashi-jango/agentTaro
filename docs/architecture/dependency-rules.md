# Dependency Rules

Phase 0 installs executable guardrails for the specification's architecture invariants.

## Enforced now

- `taro.domain.planning` cannot import execution or tool adapters.
- `taro.domain.memory` cannot import authority.
- `taro.domain.capability` cannot import tool adapters.
- Domain code cannot import transport, persistence, vector database, MCP, or LLM SDKs.

The check in `tools/check_architecture.py` runs locally, in tests, in pre-commit, and in CI.
Each later phase must extend the rules before adding a dependency edge.

Dependencies point inward: adapters and application orchestration may depend on domain ports;
domain types never depend on adapters. Policy and authority decisions are explicit inputs to
execution, not facts inferred from plans, memory, available tools, or observations.
