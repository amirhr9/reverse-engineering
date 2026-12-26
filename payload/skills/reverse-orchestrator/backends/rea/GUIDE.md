# REA analysis specialist

Use the independent REA 6.7.0 runtime from `morluto/rea`. Keep this skill as an optional execution specialist under `reverse-orchestrator`; let the orchestrator own the case, findings, acceptance, retries and report. Use ordinary repository tools for complete source-repository architecture questions.

Use this embedded Work adapter on Linux/POSIX with Python 3.11+, supported Node.js and npm. The upstream product's wider host support does not make this Python/flock adapter a Windows launcher.

Resolve `REA` to this installation's absolute `scripts/rea.py`. Use the embedded backend path selected by the orchestrator; no standalone skill registration is required. Read [integration.md](references/integration.md) for commands and evidence handling. Read the relevant [upstream workflow](references/upstream/workflow.md) and its linked references on demand; use this adapter's pinned launcher instead of upstream `npx`, setup or update instructions.

## Restore or execute

```bash
python3 "$REA" doctor
python3 "$REA" install --android
python3 "$REA" run -- inspect-android-package /absolute/sample.apk --format json
```

`doctor` is read-only and reports local runtime readiness, not task success. `install` restores the pinned npm release using the retained dependency lock and verified SHA-256/npm SHA-512 integrity, with lifecycle scripts and optional npm dependencies disabled. `--android` also verifies an existing full JDK and downloads the pinned JADX 0.7.1 JAR with SHA-256 verification. Keep runtime caches outside the skill. Do not commit runtime caches or application evidence.

Check `owned_subprocess_ready`, `javascript_analysis_ready` and `android_analysis_ready` separately from `runtime_ready`. Doctor probes the real process table from Node, matching REA's runtime rather than inferring readiness from Python. A Linux PID namespace whose mounted procfs reports different PIDs blocks REA's owned-child safety boundary, including JADX and isolated JavaScript parsing. Do not bypass that boundary, substitute fabricated process listings or declare those families ready. Continue supported in-process static operations and record the host limitation. This cannot be repaired by reinstalling the JAR or registering MCP.

Preserve an explicit `REA_JADX_MCP_JAR` selection. Readiness and checksum checks apply to that selected file; a valid default cache must not conceal a missing or corrupt override. For a compatible future host, repeat the actual APK and JavaScript fixture queries before reporting those analysis families verified.

`run` restores a missing core runtime and then executes the exact CLI arguments without a shell. For APK code work after cache loss, restore `install --android` first. Native tools and commercial providers are separate prerequisites. Frida, Ghidra, Hopper, IDA and JEB are not installed by this adapter. Do not infer their readiness from REA's core readiness.

No client configuration is changed. CLI execution is available through the host shell; this installation does not claim to expose tools in a hosted session's MCP tool list. For a separately requested local MCP client, the pinned stdio command is `python3 /absolute/skill/scripts/rea.py run -- --mcp`; inspect that client's configuration before making a scoped change. Do not run automatic global setup or updates.

## Select the smallest useful analysis

| Target / question | Initial REA command | Boundary |
|---|---|---|
| APK identity and declarations | `inspect-android-package PATH` | Static JADX analysis; no APK execution or signature verification |
| APK classes / methods / callers | `search-android-classes`, `inspect-android-class`, `inspect-android-method`, `trace-android-references` | Read the actual command `--help`; use reported class names and overload indices |
| Flutter APK | `identify-flutter-build PATH`, then `inspect-dart-aot` as needed | Build/snapshot facts and partial AOT inspection; not complete Dart source recovery |
| Managed PE/CLI | `inspect-managed-artifact PATH`, `inspect-managed-members PATH` | Builtin metadata/CIL analysis; do not execute the assembly |
| JS/Electron tree or ASAR | `analyze-javascript-application PATH` | Static relationships do not prove runtime execution |
| Native binary / .so | Select an actually configured provider and command | Ghidra/IDA/Hopper and other engines remain external |

Prefer `--format json` to retain full canonical Evidence. Use `run -- COMMAND --help` or `--schema` for exact release-specific arguments. Keep hashes, original producer output, locations, coverage, limitations and unknowns. Query summaries/pages when supported without discarding the full underlying evidence.

For APK resource decode/build, keep the existing independent `apktool` skill as the single provider through Reverse Skill's shared bridge. Do not install a second Apktool. Let Android Test own device selection/provisioning, install/launch, UI assertions, logs and cleanup; use Artemis only through its existing explicit workflow. REA's ADB capabilities do not replace these responsibilities.

## Preserve the existing case

Read `reverse-orchestrator` before case execution. Use its dedicated `rea` command:

```bash
python3 "$ORCH" rea --case "$CASE" --timeout 300 -- inspect-android-package @input --format json
```

`@input` selects the case's immutable hashed sample. The orchestrator logs the exact command, timestamps, status and separate stdout/stderr, then registers their hashes as evidence. Repeated calls create new attempts. Register additional exported files explicitly using its `evidence` command. Keep findings candidate until independently validated; command success is not a completed investigation. Preserve failed attempts and report missing prerequisites honestly.

Read [verification.json](references/verification.json) for measured installation checks and their limits. Fixture results do not establish correctness for a user's current application.
