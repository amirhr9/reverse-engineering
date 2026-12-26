---
name: artemis-android
description: "Install and use pinned Google Artemis for bounded Android UI exploration, natural-language workflows, replay traces and diagnostics. Use when the user invokes Artemis or ARTEMIS, or Android Test selects its optional exploratory specialist. Requires an existing ADB device and separate model access; does not supply cloud devices."
---

# Artemis Android

Use Artemis as an optional exploration specialist. Read [runtime.md](references/runtime.md) for installation, commands and observed limitations.

## Prepare
1. Run `python3 scripts/install.py` in this skill's resolved directory if the runtime is missing. It pins upstream source/dependencies and builds the UI. Do not run upstream start.sh or global rule/MCP installers.
2. Run `~/.local/bin/artemis-work doctor`. Installed software is not a passed device/model test. Keep credentials in private runtime settings, never in chat, source, skills, project dotenv files or reports.
3. Have Android Test own device provisioning, API/ABI checks, APK install, credit preflight, tunnel and cleanup. Reuse its verified ADB serial in the SAME persistent shell. Do not create another device or enable keepalive.
4. Select verified model names and multimodal/tool-call capability. Do not assume defaults exist or are free. This conversation's model is not a provider credential. A text-only gateway smoke test does not prove vision support.

## Execute
Use `artemis-work run --serial SERIAL --goal 'TASK AND ASSERTIONS' --config /absolute/model-config.jsonc --out /absolute/evidence --profile pro --seconds 180`.

- Supply a concrete goal, expected results and synthetic data. Prefer Flash for short navigation; Pro with strict verification for multi-step investigation.
- Keep automatic routing disabled until a real device + model fixture succeeds. If blocked, use agent-device when that route is ready; do not silently spend model/device credits.
- Run only one UI controller on a device. Close the agent-device session before handoff; avoid competing helper/UiAutomation services. Disable continuous loops.
- The adapter requires explicit serial/config and model credentials, uses standalone mode, saves traces and kills its own process group at the deadline. It never allocates/deletes a device.
- Check the device's remaining lifetime. Leave cleanup time inside the Limrun hard cap. Use at most one bounded experiment at a time.
- Independently assert the final app state and inspect the trace. CLI exit zero means execution_completed, NOT app passed. Preserve failed/inconclusive results.
- Return to Android Test for targeted regression, screenshots/logcat and deleting only its owned instance even after errors. Save sanitized requested evidence.

## Division of work
Android Test owns infrastructure, compatibility, install, baseline smoke, deterministic assertions, cloud cost and cleanup. Artemis owns optional natural-language exploration, recovery and traces. The calling agent owns scope, model selection, budget and acceptance. Read [verification.json](references/verification.json) before claiming readiness.
