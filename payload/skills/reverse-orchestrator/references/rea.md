# Optional REA execution specialist

Use the embedded `backends/rea/scripts/rea.py` launcher and read [its guide](../backends/rea/GUIDE.md). This optional tool is saved inside this orchestrator; it does not require a separate installed skill record or a presumed hosted-session MCP registration. The core case schema remains version 1. Existing cases can use the new command after their normal route and input guard succeed.

```bash
python3 "$ORCH" doctor
python3 "$ORCH" rea --case "$CASE" --timeout 300 -- inspect-android-package @input --format json
python3 "$ORCH" rea --case "$CASE" --timeout 300 -- search-android-classes @input --help
python3 "$ORCH" verify --case "$CASE"
```

For focused selectors, inspect actual release help or schema and use returned class/method identities. `@input` is expanded only as a complete argument and resolves to the immutable copied sample, after its hash is checked. For extracted libraries, supplied assemblies or JS trees, pass an absolute case-local path and register any additional input evidence. URL cases have no `@input`; use only a concrete authorized target and command.

Every `rea` invocation uses the existing `run_step` path, scope guard, input guard, per-attempt directory, timeout, process-group cleanup and failure retention. Outputs are registered as separate hashed evidence artifacts under `rea-analysis`; repeating a query creates a new attempt. Use case evidence IDs in findings, retaining REA's canonical producer IDs inside stdout. Do not treat stdout and stderr from one query as independent validation. Exported files require explicit `evidence` registration.

`doctor.optional_backends.rea` separates installation and runtime readiness from the four core dependencies. Missing optional REA does not change core `connections_ready`. Native providers and dynamic execution may still be unavailable even when the core REA CLI is ready.

Inspect its `owned_subprocess_ready` and `android_analysis_ready` fields. A mismatch between the execution PID namespace and mounted procfs blocks owned-child families such as JADX and isolated JavaScript parsing on affected Work hosts. Record the host blocker; do not infer full readiness from an installed JAR, bypass ownership checks or repeatedly reinstall dependencies. In-process static operations can remain available.

Keep ownership explicit:

- REA supplies selected analysis operations and per-query facts.
- Reverse Skill supplies methodology, specialist routing and case guard/review.
- The shared Apktool provider owns APK resource decode/build.
- Android Test owns devices, launch, UI assertions, logs and cleanup; Artemis remains its selected exploration specialist.
- This orchestrator owns the case, findings, acceptance, resume and final report.

REA's Flutter support does not promise complete Dart recovery; static call graphs do not establish runtime execution. Do not run REA setup/update/uninstall through a case. Restore its pinned runtime through the embedded launcher when needed. See `backends/rea/references/verification.json` for measured fixture checks, separately from real user-application validation.

Read the report's REA command outcomes and `report/summary.json.rea_attempts`, not only the latest aggregate `rea-analysis` status. A help/schema query proves discovery only. A later successful operation must not conceal a different failed operation; review its preserved logs and evidence IDs.
