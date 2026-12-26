---
name: reverse-orchestrator
description: Coordinate end-to-end reverse engineering through Reverse Skill, Apktool, Android Test, Awesome Hacking and optional REA analysis, with resumable cases, immutable input hashes, specialist routing, recorded tool execution, evidence-linked findings and verified reports. Use when the user invokes this workflow by its preferred Persian name مهندسی معکوس, asks for اورکستریتور مهندسی معکوس, coordinated APK analysis or rebuild, reverse engineering pipelines, static and dynamic Android investigation, or continuing a reverse-analysis case.
---

# Reverse Engineering Orchestrator

Route APK decode/build through Reverse Skill’s shared Apktool bridge. Keep the independent `apktool` skill as the single provider; do not install another copy. Its pinned launcher owns the JAR cache and verification. Apply this route only to cases that need Apktool.

Recognize **مهندسی معکوس** as the user's preferred invocation name for this orchestrator. Route action requests such as «مهندسی معکوس را شروع کن» or «با مهندسی معکوس این APK را بررسی کن» to this workflow. Keep the canonical installation name `reverse-orchestrator` for dependency resolution. Answer conceptual questions normally; mentioning the name alone does not authorize unspecified project actions.

Use one shared case to coordinate the four core skills and optional embedded REA execution specialist. Resolve installed skills by frontmatter name, not cached skill IDs. Work in the user's project; never put application evidence inside this skill. Keep this workflow task-scoped; do not install global hooks or change the hosted model.

## Start or resume

Set `ORCH` to this skill's absolute `scripts/orchestrate.py` path. Run:

```bash
python3 "$ORCH" doctor
python3 "$ORCH" init --project /absolute/project --sample /absolute/input.apk --hint "Android APK reverse analysis" --goal analyze --name app-analysis
python3 "$ORCH" route --case /absolute/project/work/app-analysis
python3 "$ORCH" triage --case /absolute/project/work/app-analysis
python3 "$ORCH" guide --case /absolute/project/work/app-analysis
```

For a URL, use `--url` instead of `--sample`; initialization makes no network request. For an existing case, use `status`, `verify`, then `next`; do not initialize over it. Resolve technical blockers and continue the recorded step. A terminated operation becomes `interrupted` on resume. Read [commands.md](references/commands.md) for exact commands and reset semantics.

`doctor` checks installed adapters and runtime readiness; it does not authenticate, allocate a cloud device or prove an application test. Restore missing prerequisites using the dependency's own skill, with official pinned downloads. Run it again after restoration. An installed guide is distinct from an installed specialist executable.

## Coordinate specialists

Read the selected skill's `SKILL.md` before using its capability. Load only relevant references and specialist guides.

| Responsibility | Delegate | Concrete integration |
|---|---|---|
| Case scope, format-specific methodology and routing | reverse-skill | Pinned source restoration, case-init, technical case-guard, selected guide and strict case review |
| APK resources, manifest and smali | apktool | Decode/build adapters, isolated framework directory, preserved originals |
| APK compatibility, Android launch, UI and diagnostics | android-test | Inspect/smoke, agent-device workflows, configured Limrun/local/Docker routing |
| Additional reversing/security tools | awesome-hacking | Search the saved catalogue; select a few relevant resources and check current primary documentation |
| Structured APK/JADX, Flutter, .NET, JS/Electron and selected native analysis | rea (optional) | Pinned CLI backend through `rea --case CASE -- COMMAND`; retained stdout/stderr evidence and immutable `@input` selector |

Select REA for deeper shipped-code analysis when useful; its absence must not block core resource/build/device work. Read the embedded [REA backend guide](backends/rea/GUIDE.md) before use; resolve `REA` to `backends/rea/scripts/rea.py` in this installation. Run `python3 "$REA" install --android` if JADX prerequisites need restoration. Use `python3 "$ORCH" rea --case "$CASE" --timeout 300 -- inspect-android-package @input --format json` for static APK identity, then focused class/method/reference commands. Native providers remain separate. Keep shared Apktool and Android Test as the existing rebuild and device owners. Read [rea.md](references/rea.md) for exact integration and limits.

For file-format and device decisions, read [routing.md](references/routing.md). Use the Reverse Skill primary guide as methodology; it cannot make missing executables available. For native Android libraries, route a native analysis subtask in addition to manifest/smali work. For split packages/AABs, resolve the correct package set before testing; never call standalone smoke on the container.

## Execute the actual task

1. Define the requested goal and observable acceptance conditions. Use `analyze`, `test` or `rebuild`; do not rebuild an inspection-only task. Build a concrete plan in case notes, including missing tools and test coverage.
2. Inspect APK compatibility through `inspect`; decode through `decode`. Read the manifest/resources/smali and selected guide. Use `exec` for relevant installed specialist commands, and `evidence` to register their output artifacts. Successful command exit means that operation succeeded; it is not a completed investigation or a proven finding.
3. Record findings with evidence IDs, source location and reasoning. Keep unproven hypotheses `candidate`. A `validated` finding requires distinct evidence artifacts and a stated validation rationale; do not manufacture confirmation from two copies of the same observation.
4. For requested edits, modify only the decoded working tree. Preserve before/after excerpts and a change rationale. Reset from `build` after additional edits; build a new unsigned artifact, debug-sign only for a requested local test, and verify the signature. Production signing uses the user's own process and secrets, never the disposable key.
5. For Android testing, follow the Android Test skill in **one persistent PTY shell**. Run `smoke` there; it uses the configured Android Test backend and the rebuilt signed artifact for a rebuild case. Check API/ABI compatibility and verify an expected landmark. Expand to actual workflows with fresh agent-device snapshot refs, asserted waits and case-local screenshots/logs. Preserve output via `exec` and `evidence`. Do not infer business-function correctness from launch/capture.
6. Stop owned devices using Android Test cleanup, including after interruptions. Record cleanup errors; do not claim deletion without evidence. Snack previews apply only to compatible Expo prototypes and cannot substitute for APK/ADB validation. Never run APKs on Snack.
7. Run `verify`, `report` and `review`. Fix evidence/structure errors without hiding failures. Report unfinished/skipped stages, specialist limitations, device test status and remaining hypotheses. Do not claim universal tool availability, decompilation fidelity or full test coverage.

The case preserves input SHA-256, immutable command/evidence records, attempts, findings, workitems and timeline. Repeating specialist `exec`, catalogue searches and reviews creates new attempts. Reset invalidates downstream status and artifact pointers while preserving historical evidence. Original samples are copied read-only; a changed copy blocks further dependent operations.

Use [case-contract.md](references/case-contract.md) for evidence and resumption rules. This orchestrator adds no package-specific permission/signoff gate; follow the current user task and host instructions. Service authentication, purchased-tool entitlements and host controls remain external requirements.
