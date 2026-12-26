# Case, evidence and recovery contract

Each case lives at `PROJECT/work/NAME`. The CLI currently runs on Linux/POSIX with Python 3.11+ and Bash; Windows-host execution requires an adapter, while Reverse Skill's own PowerShell workflows remain independently available.

| Path | Meaning |
|---|---|
| state.json | Versioned case goal, input identity, stages, command attempts, findings and artifact pointers |
| input/ | Read-only copied sample; original path and SHA-256 recorded |
| scope.md | Reverse Skill's actual technical case metadata |
| analysis/ | Triage, route, decoded working trees, Android inspection and device capture directories |
| artifacts/ | Unsigned/aligned/debug-signed outputs and disposable debug key |
| runs/STEP-NNN/ | Per-attempt stdout, stderr, exact argv, return code, timestamps and timeout |
| evidence/E-NNN.md | Reverse Skill-compatible evidence metadata linked to hashed artifacts |
| timeline.md / workitems.md | Append-only action history and derived phase status |
| report/ | Markdown/JSON summary, findings and evidence references |

Use a single writer per case. The CLI uses a nonblocking advisory lock and atomic state replacement. It preserves failed attempts; a running stage found on resume becomes interrupted. Durable run logs absent from the checkpoint are reconciled on resume with new evidence IDs and an interrupted status; a recovered exit code never silently becomes a pass. `reset` does not erase logs or previous outputs. To replace a sample or alter a registered artifact, open a new case or snapshot rather than overwriting evidence.

Record facts separately from interpretation. Findings reference case evidence IDs. A validated finding must describe how independent observations support the conclusion; two log files from one failed command are not substantive independent confirmation. Command success proves execution, not absence of flaws. Maintain an acceptance plan and coverage notes for the actual task; stage status alone is insufficient.

Strict review checks metadata, evidence/hash references, workitems, timeline and report structure. It does not prove every finding, test every business flow or establish reverse engineering completeness. Review failures block a clean handoff for technical consistency reasons; they introduce no package permission check.

Before sharing an application report, inspect and redact credentials and personal data from copies. Never embed production keys, API tokens or secrets in subprocess arguments, case notes or this skill. The disposable debug key is local to a case with a known public debug password, and is suitable only for testing.

For user-facing saved deliverables, preserve the case/reports using the host's durable project storage or Library workflow. The skill's own installation is persistent independently of transient case runtime files. Do not claim that scratch-only application evidence is durably saved.

## Scoped execution

Route supplied files locally without a separate project-license check. URL routing and archive triage collect metadata and do not grant target-execution authorization. Record authorization established by the active task in `scope.md` for network/lab target operations. Carry it forward without repeated confirmation.

The execution guard runs before specialist commands, cached-step reuse and retries. Explicit denial or revocation remains effective. `exec --step route/catalog/review` is still command execution and cannot use a metadata exception. Metadata operations do not modify established authorization. Host/tool controls remain authoritative.
