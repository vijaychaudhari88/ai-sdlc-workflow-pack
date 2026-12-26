# Project-Type Profiles — Index

Thin declarative overlays under `profiles/*.json`. They never fork or rewrite vendored skills: agents read `.sdlc-profile.json` (and `docs/profile.md` when present) at repo root to learn project-specific `verify_stack`, protected `manifests`, and `release_model` rules.

| Profile | Best for | Release / recovery | In-depth guide |
|---|---|---|---|
| [`web`](../../profiles/web.json) | SPAs, SSR, full-stack web | preview deploy → prod flags; **rollback** | — |
| [`android`](../../profiles/android.json) | Kotlin/Compose, Flutter, RN-Android | Play staged rollout; **halt-and-hotfix** (higher `versionCode`) | [docs/profiles/android.md](android.md) |
| [`ios`](../../profiles/ios.json) | iOS / iPadOS Swift/SwiftUI | TestFlight → App Store phased; **halt-and-hotfix** | — |
| [`macos`](../../profiles/macos.json) | macOS Swift/Electron/Tauri | notarized DMG/PKG or MAS + Sparkle; **halt-and-hotfix** | — |
| [`windows`](../../profiles/windows.json) | .NET/WPF/WinUI, Electron, Tauri, C++ | staged ring rollout; **rollback** | — |
| [`linux`](../../profiles/linux.json) | GTK/Qt/Electron/Tauri + daemons | package channel; **rollback** | — |
| [`cli-scripts`](../../profiles/cli-scripts.json) | CLI tools, shell/Python/Node scripts | tagged release; **yank-and-revert** | — |
| [`backend-api`](../../profiles/backend-api.json) | REST/GraphQL/gRPC, workers | GitOps/canary; **rollback** (DB forward-fix) | — |
| [`library-sdk`](../../profiles/library-sdk.json) | Packages, SDKs, frameworks, plugins | SemVer RC/canary; **yank-and-revert** | — |

## Single Profile

```sh
./scripts/install.sh --profile android --target /path/to/repo
# writes <target>/.sdlc-profile.json, <target>/docs/profile.md,
# and <target>/docs/profiles/android.md (deep guide)
```

## Multi-Profile Stacking

Repeat `--profile` or pass comma-separated names; order is preserved and lists are unioned with dedupe:

```sh
./scripts/install.sh --profile web --profile backend-api --target /path/to/repo
./scripts/install.sh --profile android,ios --target /path/to/repo
```

Merged output combines `verify_stack` lists per tier, `manifests`, `recommended_skills`, `optional_external_tools`, `release_model` (array when >1 profile), and `docs_guides`. `--dry-run` prints the merged summary without writing files.

## Custom Profile

Copy any `profiles/<type>.json` into `profiles/custom-<name>.json` inside your target repo and keep the same schema:

```json
{
  "id": "custom-api", "name": "My API", "summary": "...", "runtime_env": "...",
  "verify_stack": {"static": [], "unit": [], "visual": [], "e2e": [], "release_gate": []},
  "release_model": {"strategy": "...", "recovery": "rollback", "notes": "..."},
  "manifests": [], "recommended_skills": [], "optional_external_tools": [], "docs_guide": null
}
```

Then apply with `python3 scripts/apply_profile.py --profile custom-api --profiles-dir /path/to/repo/profiles --target /path/to/repo`. Required keys are validated by `scripts/local-ci.sh`.
