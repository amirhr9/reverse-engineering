# Optional Artemis specialist

## Routing contract

Keep automatic routing disabled while Artemis's device/model validation is blocked. Select it explicitly for exploratory multi-step journeys, recovery investigation, and replayable natural-language tasks only after readiness. Use agent-device for baseline APK install/launch/crash checks and deterministic regression. Use Apktool/reverse specialists for resources, smali and static analysis; Artemis does not extract all app code or formulas.

Read the independently saved `artemis-android` skill and its `references/verification.json` for the pinned runtime and actual results. This integration is a CLI delegation route, not a permanently registered ChatGPT MCP connector.

| Owner | Duties |
| --- | --- |
| Android Test | Confirm API/ABI compatibility; check current account credit/cost; create one bounded owned device; manage official ADB tunnel; install APK; baseline smoke; independently verify final app state; collect logcat/screenshots; delete only owned instance |
| Artemis | Explore the supplied goal on the explicit serial, recover from UI failures, produce traces and optional Pro checkpoints/report |
| Calling agent | Choose model and finite test budget, review evidence, report passed/failed/blocked assertions without inflating completion claims |

## Execution

1. Run `android-test artemis -- doctor`. Missing runtime: follow the specialist's pinned installer. Missing model credentials: complete secure provider setup; never request keys in chat. A ChatGPT subscription or a Limrun device key is not a model API credential.
2. Complete Android Test's normal readiness and free-credit checks. Run device allocation, tunnel, ADB, agent-device and Artemis in ONE persistent shell. Obtain the serial from this bridge's owned state only after verifying ADB `get-state`. Do not infer a serial from old evidence.
3. Install the compatible APK and verify the initial screen with agent-device. Close that controller's app session before Artemis takes over, then verify the app still runs. Avoid concurrent controllers and competing UiAutomation/helper services.
4. Use `android-test artemis -- run --serial SERIAL --goal 'CONCRETE TASK AND EXPECTED OUTCOMES' --config /absolute/verified-model-config.jsonc --out /absolute/evidence/artemis --profile pro --seconds 180`. For short routine navigation use Flash, but independently verify final outcomes. Pro uses strict verification. Ensure device time remaining exceeds deadline plus cleanup margin; under a five-minute device cap, use a shorter timeout if setup has already consumed time.
5. Artemis must not allocate another device, change the default backend, create an emulator, enable keepalive, install global agent rules, or silently switch provider. If preflight returns `blocked`, report it and use the existing ready baseline route if compatible.
6. Inspect `adapter-result.json`, task traces and final app state. `execution_completed` only means process exit zero. Record exact assertions and independent regression results; never call it a passed APK test based on tool listing, mocked tests or screenshots alone.
7. In a `finally` cleanup path, stop the adapter before `android-test stop`. That command deletes only this bridge's owned instance. Do not leave Limrun idle or rely solely on timeout. Preserve and save sanitized evidence without credentials.

## Current result

2026-10-16: pinned installation, full web build, local HTTP UI and real MCP handshake succeeded. Upstream's initial default suite had 2433 passes and 89 failures (mostly missing Gemini credential initialization plus provider mocks, and three SOCKS dependency failures). After SOCKS support and normal trace DB initialization, the focused MCP/runtime/core/provider-validation suite had 507 passes, zero failures and one skip. Seven adapter regression tests passed, including timeout/child cleanup and no false APK-pass reporting. A separate agent verified both entrypoints' blocked readiness. No live Artemis APK/model workflow has passed. Keep it an optional experimental specialist until the fixture `com.openai.androidqa` can be filled with `Work`, Verify pressed and `Hello Work` independently asserted. Update verification after an actual run rather than reusing historical Limrun-only results.
