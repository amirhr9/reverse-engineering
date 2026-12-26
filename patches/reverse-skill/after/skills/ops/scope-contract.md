# Case scope contract

Record the input sample/target, assets, network profile and established task authorization in scope.md. Local static analysis of a supplied sample can proceed without a separate project-license approval. The skill does not validate ownership of third-party software licenses or grant host/service entitlements.

## Target authorization

Use `## auth` / `- status: granted` only when target authorization is established by the active task. Record the basis/evidence when relevant. Absence of a status does not grant permission for network target operations. `denied`, `withdrawn` and `revoked` stop target operations in every mode, including on resume. Unsupported values are errors. Presets and `--force` cannot override recorded denial.

For already authorized actions, carry the existing scope forward; do not require repeated confirmation. Distinguish local inspection, controlled execution and active network testing. Do not expand the user's target range.

## Execution

`case-init` records inputs and accepts an established `--auth-status`/`--auth-granted`. It rejects explicit denial and preserves a denied saved case. `case-guard --inputs-only` validates read-only routing metadata without granting execution authorization; ordinary `case-guard` requires recorded target authorization for non-offline operations. Both honor explicit denial. Strict case review rejects denied scope and unsupported network authorization.

The orchestrator checks the ordinary guard before specialist execution, including retries. Routing, archive triage and catalogue lookup do not execute the target. Offline mode means local processing; lab modes remain bound to recorded targets. No mode grants arbitrary production-network access.
