# Research Alignment Matrix

A paper is informative; the canonical specification remains authoritative. Frozen architecture
changes require an approved ADR proposal.

| Concern | Canonical invariant | Research concept | Required evidence | Status |
|---|---|---|---|---|
| Planning | Planning ≠ Permission | Plan/action separation | Planner has no executor/tool dependency | Guardrail installed |
| Authority | Agent ≠ User | Principal/delegation separation | Explicit identity and authority contracts | Phase 2 |
| Capability | Tool Availability ≠ Permission | Least privilege | Registry lookup cannot authorize | Phase 4 |
| Memory | Memory ≠ Authority | Untrusted retrieval | Memory cannot mint authority | Guardrail installed |
| Verification | Observation ≠ Truth | Independent evidence | Observation and verification types differ | Phase 6 |
| Recovery | Failure ≠ Retry | Idempotency/side-effect safety | Retry requires operation semantics | Phase 5 |
| Evaluation | Cross-cutting | Agent safety evaluation | Invariant, integration, and E2E suites | Phases 1–12 |

For every paper added later, record its stable citation, claim used, affected component,
limitations, and the test or interface that makes the alignment observable.
