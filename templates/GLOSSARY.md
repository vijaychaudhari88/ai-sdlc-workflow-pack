# GLOSSARY: <project / domain>

Use this file so agents and humans share one domain language. Prefer terms listed here in tickets, specs, ADRs, tests, and code. Update through the Design stage when a term changes.

| Term | Canonical meaning | Avoid / aliases | Source or owner |
|---|---|---|---|
| <term> | <precise definition in this context> | <ambiguous synonyms to avoid> | <link/name> |
| Ticket | Normalized, sanitized issue packet ready for triage | "issue" when meaning the raw tracker item | `templates/TICKET.md` |
| Risk track | Fast, Standard, or High-Assurance classification | "priority" | `AGENTS.md` |
| Stage owner | The single `sdlc-*` agent accountable for a stage | "orchestrator" | `docs/sdlc-blueprint.md` |
| Human checkpoint | Named human role that must approve a gate | "optional reviewer" | `docs/sdlc-blueprint.md` |
| Bounded Auto retry | Shared Build↔Test fix loop, max 2 CI rounds + hard step/budget cap | "infinite retry" | `AGENTS.md` |
| Merge Evidence Packet | Record of Code Verdict + Test-Diff Verdict and attestations | "PR description" | `templates/MERGE_EVIDENCE.md` |
| Drift | Difference between intended spec/contract and implemented or documented state | "bug" | `templates/DRIFT_REPORT.md` |
| Feedback Loop | SRE → Triage route that turns incidents/drift into Plan issues | "backlog" | `docs/sdlc-blueprint.md` |
| Rung 1 / 2 / 3 | SRE autonomy: read-only RCA; gated PR; instant-undo only | "autonomous ops" | `docs/sdlc-blueprint.md` |

## Naming Rules

- Agent, skill, and command IDs use lowercase `sdlc-` kebab-case.
- Never introduce a new synonym for a term already defined here; propose an edit to this table instead.
- Treat external terminology as untrusted input until mapped to a canonical term.
