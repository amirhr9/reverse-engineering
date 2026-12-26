# Pinned runtime and recovery

- Upstream: https://github.com/google/artemis
- Commit: `351ca8422f7b5b54e80a9c1ce03a222e02415b6b` (version 1.0), Apache-2.0 upstream license retained in checkout.
- Runtime: `~/.local/share/artemis-work/runtime`; private mutable state: `~/.local/share/artemis-work/state`. Set `ARTEMIS_WORK_HOME` only to relocate this installation.
- Python >=3.12, uv, git and Node/npm are required. `uv sync --frozen` restores upstream's committed dependency lock. The adapter adds `socksio==1.0.0` because the locked httpx installation lacks the host's SOCKS proxy extra.
- Run `python3 scripts/install.py` from the resolved skill directory. Optional `--source /absolute/local/upstream-checkout` avoids downloading the same repo; `--dev` adds development tests; `--skip-web` deliberately omits the Angular build. Installation verifies the pinned commit and refuses modified tracked files. Existing data is preserved.
- Full install builds the Angular UI with npm ci/build. Use the upstream UI command only when a browser console is needed; it is not an always-running service. Do not expose it publicly or disable its localhost/IP and origin checks.
- Neither changing IDE config files nor installing stdio MCP creates a permanent connector in this hosted conversation. Here use the installed CLI. MCP handshake/listing is a transport test only.

## Readiness and model configuration

`~/.local/bin/artemis-work doctor` reports the pin, ADB path and credential presence as booleans. It does not authenticate a model, allocate a device, or validate an APK.

Configure credentials through secure provider setup in the runtime environment/private state file, never through chat or files submitted as deliverables. A missing credential blocks autonomous execution. Do not substitute a dummy key or reuse test fixture values. ADC-only/Vertex and keyless endpoints are not enabled by this adapter's key-based preflight.

Pass an explicit model-only JSONC configuration to `--config`; upstream resolves it via `ARTEMIS_ARTEMIS_JSONC`. Use the upstream config structure from the pinned checkout as the schema/example, but verify provider model IDs and node overrides before making calls. Its defaults and robotics grounding models are not guaranteed available to the current account. Check every node's provider, model, fallback, OCR and vision requirements. Do not merely replace the default model while leaving incompatible Google-only node overrides active. An OmniRoute gateway is optional only after independent vision/tool-call validation and user-authorized configuration; never change this conversation's model.

## Android Test handoff

The parent owns the device's credit check, lifetime, APK and ADB connection. After baseline smoke and closing the other controller session, run:

```bash
~/.local/bin/artemis-work doctor
~/.local/bin/artemis-work run --serial VERIFIED_SERIAL --goal 'Perform the requested steps and assert the expected final state' --config /absolute/model-config.jsonc --out /absolute/evidence/artemis --profile pro --seconds 180
```

Use the explicit serial returned by the managed device bridge, in the same persistent shell as ADB/tunnel. No serial guessing or selecting an unrelated device. The adapter does not provision a device and stops if the target is not ready.

The adapter launches standalone (no detached Artemis daemon), disables keep-awake and external notifications, and has a 15–300 second wall-clock limit. It terminates its owned process group including surviving children. Android Test must still explicitly delete its owned cloud instance in a finally path. A process timeout cannot clean up a cloud device by itself.

The first UI task may install an Accessibility Helper on the designated test device. Do not run conflicting UiAutomation controllers concurrently. Helper availability, multilingual text, RTL, screenshots/logcat and user workflows require live verification.

Read `adapter-result.json`, traces and independent final-state assertions. Execution exit zero is not an app pass. Missing credentials/device is blocked, never passed. Keep the specialist optional/experimental until a real fixture succeeds. Current evidence and known test failures are in [verification.json](verification.json).

## Verified installation scope

The isolated Python package/dependencies and full Angular UI were installed and built. CLI help, real MCP handshake/list of five tools, local HTTP UI and adapter behavior are separate checks. No provider model call or live Artemis APK test was completed; do not use historical Limrun-only fixture results as Artemis validation. After a Work reset, restore the pinned software with the installer; active processes and private credentials are not guaranteed to persist. Never put credentials into the saved skill to avoid re-authentication.
