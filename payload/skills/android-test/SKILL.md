---
name: android-test
description: "Install, launch, test and diagnose Android APKs with agent-device, bounded Limrun devices, a managed local emulator or a Docker-Android fallback. Select optional Expo Snack previews for compatible React Native prototypes. Use for تست اندروید, Android QA, APK crashes, Persian/RTL verification, Expo/Snack preview selection, workflow tests and Android verification in an agent pipeline. Restore pinned prerequisites, check API/ABI compatibility and collect screenshots/logs."
---

# تست اندروید / Android Test

Use the included scripts to prepare the Android target and use agent-device for app interaction. Keep user-facing explanations in Persian unless asked otherwise. Distinguish environment readiness, launch smoke checks, and business workflow assertions.

## Select the execution route first

Honor an explicit user-selected route when compatible with the requested test. Inspect the available input and the test goal before allocating a device. Choose Expo Snack only for compatible React Native/Expo source prototypes and component/UI/JavaScript previews; read [expo-snack.md](references/expo-snack.md) before using that option. Choose the existing Android device route for APK/APKS/XAPK inputs, install/crash/logcat checks, native dependencies/configuration, Android-specific behavior or final Android QA. Use bounded Limrun by default for interactive device tests; use the configured local/Docker/CI alternative only after its readiness and authorization checks.

Treat Snack as an agent-selected companion workflow, not an `agent-device` CLI backend. Never pass `--backend snack` to the existing wrappers or change their default device configuration. For a task needing both prototype iteration and final APK verification, preview with Snack first and then test the built APK on a device. Explain the chosen route briefly without repeatedly asking the user to choose. If Limrun credit runs out, route APK tests to a ready approved device/CI fallback or report the blocker; do not replace the requested Android test with a web preview.

## Start and restore

For an explicitly requested Limrun task, use its official ADB bridge with a bounded owned device and explicit stop; start with the remote section of [runtime.md](references/runtime.md) and `bootstrap.py --backend limrun`. Do not boot the slow local emulator as a substitute for missing cloud authentication. The CLI prerequisite can be installed without creating an account/device; a real app test still requires authorized account or instance access.

1. Read [runtime.md](references/runtime.md) for target selection, pinned prerequisites, recovery and limitations.
2. Reuse a still-live execution session that owns the emulator. In isolated Work execution, separate `exec_command` calls can have different network/PID namespaces: emulator, ADB and agent-device must run in **one persistent shell session**. Start `bash --noprofile --norc` with `tty: true` via `exec_command`, then send commands through `write_stdin` using its returned session ID. Never infer that a device disappeared because a different execution session cannot see it. Keep the session ID in the current task state; it does not survive a workspace reset.
3. Resolve `SKILL_DIR` to this skill's actual installed directory; reconciliation can change it. Invoke `python3 "$SKILL_DIR/scripts/android_test.py" doctor` inside that shell. Do not use scratch or another skill's script.
4. If prerequisites are missing, recover the saved agent-device kit and SDK archives from Library following the Library skill. Use the exact saved identities in [saved-prerequisites.json](references/saved-prerequisites.json) when present; otherwise resolve the exact titles in runtime.md. Do not claim that a saved archive is a running emulator.
5. Run `python3 "$SKILL_DIR/scripts/bootstrap.py" --downloads-dir /absolute/local/packages --kit /absolute/local/agent-device-work-kit-0.21.20.zip --allow-software`. Omit `--kit` when agent-device and ADB are already installed. The command pins versions, verifies archives, creates the managed AVD and installs the wrappers. `--allow-software` enables slow emulation only when the user has authorized setting up local emulation without KVM; this skill's original installation includes that authorization.
6. Run `~/.local/bin/android-test prepare --timeout 600` in the **same persistent shell**, allowing the tool to yield while booting. Once booted, reuse it across app tests. Do not repeatedly restart it. Without KVM, measure boot and interaction times and report them honestly; installing software cannot expose host virtualization.
7. If bootstrap or boot fails, diagnose the actual error from the generated log. Do not silently provision a paid cloud account, fabricate credentials, or mark app tests as passed. Make the blocker concrete after completing all independent authorized work.

## Run an APK test

For optional natural-language exploration with Google Artemis, read [artemis.md](references/artemis.md). Delegate through `android-test artemis -- doctor` and the independent `artemis-android` specialist. Keep routine smoke/regression on agent-device; Artemis automatic routing remains disabled until a real device/model fixture succeeds. Android Test retains all device, compatibility, credit and cleanup responsibilities.

For Docker-Android setup or fallback after Limrun credit exhaustion, read [docker-android.md](references/docker-android.md). Use `android-test docker doctor` and the explicit `agent-device-work --backend docker` route. Default Limrun routing is retained. The current Work host cannot run Docker/KVM; prerequisite installation and configuration validation do not establish a passed app test.

For the user-selected free GitHub Actions host, follow [github-ci.md](references/github-ci.md): restore the prepared workflow kit, use an authenticated GitHub connection, verify free-only billing, deploy and run the fixture before claiming a ready backend. CI supplies a temporary Linux/KVM host and runs the existing agent-device Docker adapter inside the job; it is not an always-on interactive device in Work.

- Materialize the user-selected APK if needed. Inspect with `android-test inspect /absolute/app.apk`; it reads package/minSdk/targetSdk using apkanalyzer and inventories native ABIs.
- For a new APK smoke test, run `android-test smoke /absolute/app.apk --out /absolute/evidence-directory`, optionally adding `--package <verified-id>` or `--expect-text <expected-landmark>`. Run it inside the existing persistent shell. This installs, opens, captures UI/screenshot/logcat, checks the app process, closes the app session, and writes `result.json`. A pass covers only these checks, not all application functionality.
- For XAPK/APKS or split packages, identify the base and required ABI/density/language splits first. Install the complete matching set with ADB `install-multiple` in the same shell; do not pass the container to the standalone smoke helper, merge splits blindly, or omit needed resources. Then use the installed package ID for agent-device interactions.
- Reject minSdk/device API or native ABI mismatch as a target incompatibility; choose a suitable image/device. Never remove native libraries to make an APK install.
- Start app-driving tasks with `agent-device-android open <verified-app-id> --foreground`. For resumed sessions on a still-live target, continue without reopening; after the Limrun hard timeout, reinstall/reopen on a fresh target. This wrapper prepares the target and forwards commands to the installed official agent-device CLI, automatically selecting Android and the managed local serial.
- Follow the fresh refs returned by open/actions. Prefer semantic selectors and latest refs; use `--settle` only with supported interactions. Assert actual outcomes using `wait text`, `wait <selector>`, `is` or another appropriate command. A screenshot alone is not an assertion.
- Read version-matched `agent-device-android help workflow`, `help debugging` or `help scripting` when needed. Never invent a package ID or a ref.
- Collect screenshots, initial/final snapshots and relevant runtime logs. Preserve failed outcomes. Fix application code only within the user's project scope, then rerun the specific failed scenario.
- Close the app session with `agent-device-android close`; keep the managed emulator warm for further authorized tests. When finished, run `android-test stop`; it targets this skill's named local AVD or deletes its recorded owned Limrun instance. Limrun keeps consuming credits while running, including idle time; its default hard cap is five minutes. End the persistent shell when no further tests are needed to release its background processes.

## Integrate with an agent

Use `agent-device-android` as the Android CLI entry point. Bootstrap also connects the existing `agent-device-work` entry point to this runtime: default/Android operations prepare and reuse this managed target; explicit other platforms or custom device/serial selections continue through the official CLI. It owns preparation; the official agent-device owns UI automation. The generated `~/.local/share/android-test/mcp-config.json` starts that wrapper with `mcp` for compatible clients. Keep the MCP server, emulator and ADB in the same execution environment. This JSON does **not** install a permanent MCP plugin in ChatGPT Work. Inside Work, use the CLI through the persistent execution session.

Place this step after building a runnable APK and before delivery: inspect compatibility, install, open, exercise requested flows, assert outcomes, collect evidence, fix, and retest. For repeated journeys, author and validate `.ad` flows using the installed `help scripting`; retain explicit assertions and secret placeholders.

## Deliver results

Report what ran, device API/ABI, elapsed startup time when relevant, assertions passed/failed, screenshots/logs, and untested scope. Save requested reports and evidence through the Library skill; do not save the skill itself there. Never describe installation-only, daemon discovery or MCP tools listing as an actual APK test. Refresh bootstrap wrappers after any script update; they contain a copied runtime entry point.
