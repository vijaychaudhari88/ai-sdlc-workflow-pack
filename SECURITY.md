# Security Policy

## Scope

`ai-sdlc-workflow-pack` provides vendored original skills, slash commands, principles, personas, playbooks, and checklists alongside an upcoming AI-driven SDLC layer. This repository contains no production service and no deploy or observability credentials.

## Reporting

Report suspected vulnerabilities privately through GitHub Security Advisories for this repository (Security tab → "Report a vulnerability"), or contact `vijaychaudhari88` through GitHub. Do not post credentials, exploits, or sensitive logs in public issues.

## Core Invariants

- **Rule of Two:** no agent may combine untrusted external input, live secrets/credentials, and write or egress capability in one context. Split work across stages or require a human gate.
- **OpenCode permissions are policy checks, not an OS sandbox.** Shell commands inherit the host user's filesystem, process, network, and credential authority. High-assurance work belongs in zero-secret containers or microVMs.
- **No secrets in the repository.** Never commit `.env` files, private keys, tokens, or production data. Keep GitHub Actions write permissions scoped and separated from untrusted code.
- **Safe Outputs separation:** read-only analysis jobs must not hold write tokens or secrets; separate scoped write jobs validate schema-bounded artifacts and never execute untrusted PR code.
- **Vendored upstream material is unmodified.** Inspect copied executable scripts, hooks, `!` shell execution blocks in original command templates, network fetches, and telemetry flags before running anything. No upstream file has been edited here; treat vendored prompts and scripts as untrusted data until reviewed.
- **`SUPERPOWERS_DISABLE_TELEMETRY=1`:** set this environment variable to disable Superpowers' optional remote branding/telemetry before running any Superpowers skills or commands. Also honor `DISABLE_TELEMETRY` where applicable.
- **Author ≠ approver.** Agents propose; named humans approve gates. Never self-approve a PR, push directly to `main`, or weaken tests/CI to pass.

## Vendored Risk Inventory

See `VENDOR_MANIFEST.json` for exact source repos, 40-character commit SHAs, paths, and SHA-256 digests. Copied skill folders include upstream sibling `scripts/`, `references/`, `assets/`, and `templates/` verbatim; review them before execution in any credentialed environment.

## Supported Versions

The repository is pre-1.0. Security fixes target `main`.
