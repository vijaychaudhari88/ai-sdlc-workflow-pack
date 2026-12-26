# SPEC-<id>: <title>

- **Ticket:** `<TICKET.md link/id>`
- **Risk track:** `<Fast / Standard / High-Assurance>`
- **Author:** `sdlc-architect`
- **Human design owner:** `<Tech lead>`
- **Status:** `<draft / approved / superseded>`

## Objectives

<What this change achieves, tied to ticket acceptance criteria.>

## Non-Goals

- <Explicitly excluded behavior, scope, or optimization.>

## Boundaries

- **In scope:** <modules, services, APIs, data stores, docs>
- **Out of scope / must not change:** <protected contracts, other services>
- **Trust boundaries:** <untrusted inputs, auth boundaries, external systems>
- **Human gates:** <Product owner, Tech lead, Engineer review, Release manager, On-call>

## Numeric Limits (Checked Against the Original Request)

| Limit | Requested / source value | Spec value | Verified against original request? | Notes |
|---|---|---|---|---|
| <latency / timeout> | <value from ticket/request> | <value> | `<yes/no>` | <source location> |
| <payload / size> | | | `<yes/no>` | |
| <rate / concurrency> | | | `<yes/no>` | |
| <retry / budget cap> | max 2 CI rounds + step cap | | `<yes/no>` | |

> If the original request contains no numeric limit, write `none stated`; do not invent one.

## Dependencies and Blast Radius

| Dependency | Type | Contract / version | Risk | Owner |
|---|---|---|---|---|
| <name> | <library/service/schema> | <constraint> | <low/med/high> | <team/person> |

- **Affected components:**
- **Data or schema changes:**
- **Feature flags / rollout controls:**
- **Rollback strategy:**

## Acceptance Criteria

- [ ] <Criterion mapped to Ticket ID>
- [ ] <Criterion with verification method>
- [ ] <Negative / error-path criterion>

## Threat Notes

- **Assets and actors:**
- **Entry points / abuse cases:**
- **Mitigations in scope:**
- **Residual risk accepted by:** <name, required for High-Assurance>

## Test and Verification Plan

- Unit:
- Integration / contract:
- End-to-end / manual:
- Security / dependency checks:
- Test-diff constraints: no deletion, skip, weakening, or silencing of existing tests.

## ADR and Task Links

- ADR: `<templates/ADR.md link>`
- Feature/task list: `<templates/feature_list.json link>`
- Open questions:
