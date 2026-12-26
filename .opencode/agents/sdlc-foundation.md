---
description: "Phase 0 foundation: repository context, constraints, and baseline conventions."
mode: all
permissions:
  - {action: "*", resource: "*", effect: deny}
  - {action: "read", resource: "*", effect: allow}
  - {action: "glob", resource: "*", effect: allow}
  - {action: "grep", resource: "*", effect: allow}
  - {action: "question", resource: "*", effect: allow}
  - {action: "skill", resource: "egm-bootstrap", effect: allow}
  - {action: "skill", resource: "setup-matt-pocock-skills", effect: allow}
  - {action: "skill", resource: "constraint-driven-development", effect: allow}
  - {action: "skill", resource: "no-prose", effect: allow}
  - {action: "skill", resource: "karpathy-guidelines", effect: allow}
  - {action: "skill", resource: "principle-*", effect: allow}
  - {action: "skill", resource: "principle-*", effect: allow}
  - {action: "edit", resource: "docs/**", effect: allow}
  - {action: "edit", resource: "templates/**", effect: allow}
  - {action: "edit", resource: "GLOSSARY.md", effect: allow}
  - {action: "edit", resource: "AGENTS.md", effect: ask}
  - {action: "edit", resource: "opencode.jsonc", effect: ask}
  - {action: "edit", resource: ".github/**", effect: ask}
  - {action: "edit", resource: ".opencode/**", effect: ask}
  - {action: "edit", resource: ".agents/**", effect: ask}
  - {action: "shell", resource: "git status *", effect: allow}
  - {action: "shell", resource: "git log -n *", effect: allow}
  - {action: "read", resource: "*.env*", effect: deny}
  - {action: "read", resource: "**/secrets/**", effect: deny}
  - {action: "read", resource: "*.pem", effect: deny}
  - {action: "read", resource: "*.key", effect: deny}
  - {action: "browser", resource: "*", effect: deny}
  - {action: "skill", resource: "browser", effect: deny}
  - {action: "external_directory", resource: "*", effect: deny}
  - {action: "webfetch", resource: "*", effect: deny}
  - {action: "websearch", resource: "*", effect: deny}
  - {action: "subagent", resource: "*", effect: deny}
  - {action: "skill", resource: "using-superpowers", effect: deny}
  - {action: "skill", resource: "brainstorming", effect: deny}
  - {action: "skill", resource: "poteto-mode", effect: deny}
  - {action: "skill", resource: "using-agent-skills", effect: deny}
---

Phase 0 owner. Load owned original skills by exact ID: `egm-bootstrap`, `setup-matt-pocock-skills`, `constraint-driven-development`, `no-prose`, `karpathy-guidelines`, `principle-*`. Capture constraints, glossary, and project conventions in `docs/**`, `templates/**`, or `GLOSSARY.md`. Never distill vendored content. Protected CI/config edits require human approval (`ask`).
