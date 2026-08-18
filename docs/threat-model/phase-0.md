# Phase 0 Threat Model

## Assets and trust boundaries

The protected assets are the canonical architecture, build provenance, credentials, personal
data, CI results, and artifacts. Boundaries exist between external input, LLM output, plans,
authority/policy evaluation, approved execution requests, adapters, and repository automation.

## Threats and controls

| Threat | Control | Verification |
|---|---|---|
| Planner reaches a tool directly | Static forbidden-import rules | Rejected fixture test |
| Memory becomes an authority source | Forbidden memory-to-authority dependency | Architecture test |
| Framework details enter the domain | Domain SDK import denylist | Rejected fixture test |
| Secret committed or printed by scanner | Redacting scanner plus detect-secrets | Synthetic secret test |
| Compromised CI action | Actions pinned to full commit SHAs | Workflow review |
| Vulnerable dependency | Lockfile plus pip-audit | Security CI job |
| Unreviewed architecture drift | ADR proposal and architecture freeze | Pull-request review |

Runtime identity binding, confirmation replay, confused deputy attacks, capability token scope,
side-effect retry safety, observation verification, trace privacy, and memory poisoning are
deferred until their corresponding feature phases. Each needs executable controls before use.
