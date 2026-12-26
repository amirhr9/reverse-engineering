# Runtime and case integration

The embedded REA backend pins npm `rea-agents` 6.7.0. `release.json` identifies the source, npm integrity and archive SHA-256, plus JADX 0.7.1's official release URL and SHA-256. `assets/package-lock.json` pins the restored dependency graph. The exact public package URL and integrity values are retained, with its license/notices. Restore the package to the runtime cache when absent; do not treat network availability as guaranteed. Upstream skill references match this published package rather than repository main.

The launcher uses `XDG_DATA_HOME/rea-work/6.7.0`, defaulting to `~/.local/share/rea-work/6.7.0`. `REA_DATA_ROOT` can select an isolated cache root. An installation marker binds the archive, dependency lock and CLI entry point. Corrupt releases or cached JADX are rejected. npm restoration uses `ci --omit=dev --omit=optional --ignore-scripts --no-audit --no-fund`; tools requiring omitted optional native dependencies need separate setup and verification.

Commands:

| Command | Effect |
|---|---|
| `python3 "$REA" doctor` | Verify core readiness, the selected JADX file, JDK and Node process ownership; no installs, device allocation or client edits |
| `python3 "$REA" install` | Restore pinned core runtime with integrity verification |
| `python3 "$REA" install --android` | Also require an existing full JDK and restore verified JADX |
| `python3 "$REA" run -- COMMAND ...` | Execute REA CLI with checksum-verified selected JADX and existing Java, preserving explicit environment overrides |
| `python3 "$REA" run -- --mcp` | Start a local stdio server only when an actual client requests this transport |

No separate skill record, bare `rea` shell alias, global MCP registration, model credentials or background service is needed for the orchestrator's CLI adapter. The environment's supported Node and npm must be available after cache loss. Java/provider prerequisites remain host dependencies.

Keep core readiness, verified JADX, full-JDK readiness and owned-child process readiness separate. On this Work host, the execution PID namespace can disagree with mounted procfs. REA's safety boundary then rejects child-process analysis (JADX and isolated JavaScript parsing) even with valid dependencies. Preserve that failure, continue in-process operations such as Flutter build detection, and require a host with consistent PID/procfs semantics before claiming those families work. Do not change system isolation or weaken REA's ownership checks to force a pass.

For a case, use:

```bash
python3 "$ORCH" route --case "$CASE"
python3 "$ORCH" rea --case "$CASE" --timeout 300 -- inspect-android-package @input --format json
python3 "$ORCH" verify --case "$CASE"
```

Read the selected command's `--help` before choosing query flags. The dedicated case command uses the normal scope/input guard and records every invocation as a separate `rea-analysis` attempt. Nonzero exit or timeout retains failure logs and cannot mark the operation passed. Full canonical Evidence is the attempt's `stdout.txt`; use its case evidence ID when recording a finding. stderr from the same operation is not independent confirmation.

For Flutter, .NET and JavaScript commands, select exact release schemas before calling. For native analysis, configure only the engine needed for the case and retain its version and limitations. For rebuilds, continue through shared Apktool and Android Test; this adapter does not make missing modules, source code or runtime behavior available.

Keep upstream instructions as `references/upstream/workflow.md`, rather than a nested `SKILL.md`. This is an optional embedded backend with one orchestrator registration; an embedded vendor reference must not be auto-discovered as an independently installed skill. The vendor instructions and reference content remain available on demand.
