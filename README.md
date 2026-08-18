# Taro Agent OS

Taro is a greenfield Agent OS separating intent, planning, identity, authority, policy,
capability, execution, verification, memory, and observability. Its canonical architecture is
the **Taro Agent OS — Ryoko Implementation Specification v1.0**.

The architecture treats these as executable invariants:

- Planning ≠ Permission
- Memory ≠ Authority
- Tool Availability ≠ Permission
- Observation ≠ Truth
- Failure ≠ Retry
- Agent ≠ User

## Current state

Phase 0 establishes repository, build, test, security, and architecture guardrails. It does not
implement Agent OS domain behavior. See `TARO_IMPLEMENTATION_PLAN.md` for the phased plan.

## Development

Python 3.12 and [uv](https://docs.astral.sh/uv/) are required.

```bash
uv sync --locked --all-groups
uv build
uv run ruff format --check src tools tests
uv run ruff check .
uv run mypy
uv run pytest
uv run python -m tools.check_architecture
uv run python -m tools.check_secrets
uv run pip-audit
```

Frozen core changes require a proposal based on `docs/adr/0000-template.md` and must not be
implemented before approval.
