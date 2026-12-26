# Command reference

Use `python3 /absolute/skill/scripts/orchestrate.py COMMAND ...`. Every case operation takes `--case /absolute/project/work/name`.

| Command | Arguments | Behavior |
|---|---|---|
| doctor | none | Resolve four core skills, optional REA and prerequisite readiness without allocating devices |
| init | --project DIR --sample FILE or --url URL --hint TEXT [--goal analyze/test/rebuild] [--name NAME] | Create a new case, copy/hash a local sample, plan stages |
| status / next | --case DIR | Read recorded state / first unfinished stage |
| route / guide | --case DIR | Run Reverse Skill initializer and technical guard / read selected specialist guide |
| triage | --case DIR | Identify magic/container/ABI metadata, without executing samples |
| inspect | --case DIR | Read APK manifest/API/ABI through Android Test; require a package ID |
| decode | --case DIR | Apktool decode into a fresh working tree and snapshot the manifest |
| build | --case DIR | Apktool rebuild; record a fresh unsigned APK |
| sign | --case DIR | zipalign, disposable debug key, apksigner sign and certificate verification |
| smoke | --case DIR [--expect-text TEXT] [--package VERIFIED_ID] | Android Test smoke; rebuild goal requires signed rebuilt artifact |
| catalog | --case DIR --query TEXT | Run Awesome Hacking's actual saved catalogue search |
| exec | --case DIR [--step analysis] [--timeout 300] -- PROGRAM ARG... | Log a specialist subprocess, separate stdout/stderr, timeout and exit status; no shell interpretation |
| rea | --case DIR [--timeout 300] -- COMMAND ARG... | Run the optional pinned REA specialist through the same guarded evidence path; expand exact `@input` to the immutable case sample |
| evidence | --case DIR --file CASE_LOCAL_FILE [--step analysis] --repro TEXT | Hash/register a stable artifact and reproduction instruction |
| finding | --case DIR --title TEXT --location TEXT --explanation TEXT --evidence E-001 ... [--status candidate/validated/false_positive] [--severity n/a_re] [--validation TEXT] | Record evidence-linked interpretation |
| note | --case DIR --reason TEXT | Record plan, blockers, coverage or conclusions |
| skip | --case DIR --step NAME --reason TEXT | Explicitly skip an unpassed stage; report keeps the reason |
| reset | --case DIR --step NAME --reason TEXT | Mark this and following stages pending, retain previous artifacts/attempts, clear dependent pointers |
| verify | --case DIR | Verify all registered artifact hashes; no mutations of evidence |
| report | --case DIR | Generate Markdown and JSON report with execution, findings, evidence and limitations |
| review | --case DIR | Generate report and run Reverse Skill strict review with hash verification |

Examples:

```bash
python3 "$ORCH" catalog --case "$CASE" --query android
python3 "$ORCH" exec --case "$CASE" --step analysis -- readelf -h /absolute/project/work/name/input/library.so
python3 "$ORCH" finding --case "$CASE" --title "Native library uses ARM64" --location "lib/example.so ELF header" --explanation "The recorded ELF header indicates AArch64; runtime compatibility still needs verification." --evidence E-003 --status candidate
python3 "$ORCH" reset --case "$CASE" --step build --reason "Updated decoded resources; rebuild and retest"
python3 "$ORCH" build --case "$CASE"
python3 "$ORCH" sign --case "$CASE"
python3 "$ORCH" smoke --case "$CASE" --expect-text "Expected landing screen"
python3 "$ORCH" verify --case "$CASE"
python3 "$ORCH" review --case "$CASE"
```

Read Android Test before device operations. Launch a persistent PTY `bash --noprofile --norc` through exec_command, then use write_stdin for every ADB/emulator/agent-device operation in that shell. Independent exec cells may have different network/PID namespaces. Do not copy credential values into arguments, notes, logs or reports; use the selected tool's private credentials mechanism. `exec` does not redact payloads or automatically register artifacts that a command writes; register the stable output files explicitly.

Automatic cloud provisioning uses Android Test's configured budget and owned-resource rules. Check current credits/rates when choosing Limrun. Do not silently allocate a replacement cloud device or switch to a costly service to bypass a technical failure.

Commands are checkpointed per attempt. Exit 0 for decode/build/sign proves only that phase. For failed operations, inspect the attempt's two logs; fix the cause and rerun. Builtin passed stages are idempotent. Use reset to intentionally recompute downstream results. For a new input, create a new case. For changing decoded files, snapshot evidence before registering it; registered artifacts must remain immutable.
