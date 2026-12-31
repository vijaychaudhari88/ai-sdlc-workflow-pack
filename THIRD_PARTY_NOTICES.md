# Third-Party Notices

Pack-owned glue code (agents, commands, scripts, templates, checklists, docs) is licensed under the **[MIT License](LICENSE)** (Copyright © 2026 Vijay Chaudhari).

This repository also redistributes verbatim upstream files (Track A, tracked in `VENDOR_MANIFEST.json`) and documents concept-rewrite / adapted-rule sources (Track B, tracked in `DISTILL_MANIFEST.json`).

---

## Track A — Verbatim Vendored Packs (`VENDOR_MANIFEST.json`)

All files below are preserved unmodified at their pinned 40-character commit SHAs:

| Pack | Upstream Repository | Pinned Commit SHA | Entries | License / Copy | Destination Prefixes |
| --- | --- | --- | ---: | --- | --- |
| `egm` | https://github.com/google/elephant-goldfish-model | `b60338cdfbccfd2783ada25473513f3b2a20ac5f` | 22 | Apache-2.0 — [LICENSES/elephant-goldfish-model.Apache-2.0.txt](LICENSES/elephant-goldfish-model.Apache-2.0.txt) | `.agents/rules`, `.agents/skills`, `vendor/agents`, `vendor/principles` |
| `mattpocock` | https://github.com/mattpocock/skills | `688f28b1fffc493a91d0d92f4a41ec1a8a853194` | 19 | MIT — [LICENSES/mattpocock-skills.MIT.txt](LICENSES/mattpocock-skills.MIT.txt) | `.agents/skills`, `vendor/skills-skipped` |
| `superpowers` | https://github.com/obra/superpowers | `522986dabe61efd8bee711a6ffe30df679cf6195` | 15 | MIT — [LICENSES/superpowers.MIT.txt](LICENSES/superpowers.MIT.txt) | `.agents/skills` |
| `pstack` | https://github.com/backnotprop/pstack | `8b6f0a1f7f2bb11009816b76701f03ed5ebb56c7` | 86 | MIT — [LICENSES/pstack.MIT.txt](LICENSES/pstack.MIT.txt) | `.agents/rules`, `.agents/skills`, `vendor/agents`, `vendor/automations`, `vendor/playbooks`, `vendor/principles`, `vendor/skills-skipped` |
| `addyosmani` | https://github.com/addyosmani/agent-skills | `702dac3bb2282d8c88c003acb15070e21331cd08` | 31 | MIT — [LICENSES/addyosmani-agent-skills.MIT.txt](LICENSES/addyosmani-agent-skills.MIT.txt) | `.agents/rules`, `.agents/skills`, `.opencode/commands`, `vendor/agents`, `vendor/checklists`, `vendor/commands`, `vendor/principles`, `vendor/skills-skipped` |
| `karpathy` | https://github.com/multica-ai/andrej-karpathy-skills | `2c606141936f1eeef17fa3043a72095b4765b9c2` | 5 | **No root `LICENSE` file upstream** *(note below)* | `.agents/rules`, `.agents/skills`, `vendor/principles` |

> **Transparency note on `karpathy` (`multica-ai/andrej-karpathy-skills`):** `.agents/skills/karpathy-guidelines/SKILL.md` declares `license: MIT` in its YAML frontmatter, but the upstream repository contains no root `LICENSE`, `COPYING`, or `NOTICE` file at pinned commit `2c606141936f1eeef17fa3043a72095b4765b9c2` (also latest `HEAD` as of 2026-12-31). No fabricated license text has been added under `LICENSES/`.

---

## Track B — Concept-Rewrite & Adapted-Rule Sources (`DISTILL_MANIFEST.json`)

The 22 entries below are pack-owned concept rewrites or adapted implementations tracked in `DISTILL_MANIFEST.json` (not verbatim copies). `vijaychaudhari88/allrounder-workflow-plugins` is authored by the same maintainer.

| Distillation ID | Source Repository | Pinned Commit SHA | Target Pack File(s) |
| --- | --- | --- | --- |
| `allrounder-check-careful` | https://github.com/vijaychaudhari88/allrounder-workflow-plugins | `2b7e60ca21491a562829684798d5177982a6d121` | `scripts/check_careful.py` *(same-author)* |
| `allrounder-prove-run` | https://github.com/vijaychaudhari88/allrounder-workflow-plugins | `2b7e60ca21491a562829684798d5177982a6d121` | `scripts/prove_run.py` *(same-author)* |
| `allrounder-link-containment` | https://github.com/vijaychaudhari88/allrounder-workflow-plugins | `2b7e60ca21491a562829684798d5177982a6d121` | `scripts/validate_skills.py` *(same-author)* |
| `allrounder-security-gate` | https://github.com/vijaychaudhari88/allrounder-workflow-plugins | `2b7e60ca21491a562829684798d5177982a6d121` | `docs/checklists/security-gate.md` *(same-author)* |
| `allrounder-ui-review` | https://github.com/vijaychaudhari88/allrounder-workflow-plugins | `2b7e60ca21491a562829684798d5177982a6d121` | `docs/checklists/ui-review.md` *(same-author)* |
| `allrounder-spec-delta` | https://github.com/vijaychaudhari88/allrounder-workflow-plugins | `2b7e60ca21491a562829684798d5177982a6d121` | `templates/SPEC-DELTA.md`, `.opencode/agents/sdlc-planner.md` *(same-author)* |
| `allrounder-subagent-brief` | https://github.com/vijaychaudhari88/allrounder-workflow-plugins | `2b7e60ca21491a562829684798d5177982a6d121` | `templates/SUBAGENT_BRIEF.md`, `.opencode/agents/sdlc-{architect,coding,qa,review}.md` *(same-author)* |
| `allrounder-upstream-watch` | https://github.com/vijaychaudhari88/allrounder-workflow-plugins | `2b7e60ca21491a562829684798d5177982a6d121` | `scripts/check_upstream_updates.py` *(same-author)* |
| `ponytail-review-lean` | https://github.com/DietrichGebert/ponytail | `c01848810e995f356b91dfcf5d1d24fa8c5dda67` | `docs/checklists/review-lean.md`, `.opencode/agents/sdlc-{review,coding}.md` |
| `anthropics-frontend-design` | https://github.com/anthropics/skills | `719bc4d770751e89b8937629f83a2f87bcdef070` | `docs/checklists/ui-review.md` |
| `nextlevelbuilder-ui-ux-heuristics` | https://github.com/nextlevelbuilder/ui-ux-pro-max-skill | `c5bf3c9af7498dd38ffc0cf74b3c244208d42ea6` | `docs/checklists/ui-review.md`, `docs/checklists/ui-native.md` |
| `gstack-careful-gaps` | https://github.com/garrytan/gstack | `61a22f75b3cd08a6397c23e428f82d90549636ca` | `scripts/check_careful.py` |
| `gstack-digital-twin` | https://github.com/garrytan/gstack | `61a22f75b3cd08a6397c23e428f82d90549636ca` | `docs/checklists/digital-twin.md`, `.opencode/agents/sdlc-qa.md` |
| `gstack-review-lean-gate` | https://github.com/garrytan/gstack | `61a22f75b3cd08a6397c23e428f82d90549636ca` | `docs/checklists/review-lean.md`, `templates/MERGE_EVIDENCE.md` |
| `gstack-eval-cut-context-bill` | https://github.com/garrytan/gstack | `61a22f75b3cd08a6397c23e428f82d90549636ca` | `evals/README.md`, `scripts/validate_skills.py` |
| `leonxlnx-taste-skill-heuristics` | https://github.com/Leonxlnx/taste-skill | `033b4aa63209158a6a8dd90c8a20bc2e782efbca` | `docs/checklists/ui-review.md` |
| `pbakaus-impeccable-ui-checklists` | https://github.com/pbakaus/impeccable | `627cccb231eb9d83bd38ef8bcdbbae0fca7d3048` | `docs/checklists/ui-review.md`, `docs/checklists/ui-native.md`, `docs/checklists/ui-craft.md` |
| `mattpocock-code-review-two-axis` | https://github.com/mattpocock/skills | `558baad362af1352fb24c7998d758ba15ed8d581` | `docs/checklists/review-lean.md` |
| `addyosmani-doc-drift-shallow` | https://github.com/addyosmani/agent-skills | `702dac3bb2282d8c88c003acb15070e21331cd08` | `docs/checklists/review-lean.md` |
| `ehmo-android-a11y-privacy` | https://github.com/ehmo/platform-design-skills | `571fd52e2d9705253a73b8f919a424ff95ad5bbe` | `docs/checklists/ui-native.md` |
| `android-compose-effects-hygiene` | https://github.com/android/skills | `c3391a1fd07434c7d4e4b34838cbca26e5f569d0` | `docs/checklists/ui-native.md` |
| `chrisbanes-compose-focus-safety` | https://github.com/chrisbanes/skills | `9f8742eece5a69ce3e8739594b121bf27ee90d66` | `docs/checklists/ui-native.md` |
