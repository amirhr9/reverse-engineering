# Runtime and recovery

## Local target

- Linux x86_64; Android Emulator 37.2.12 (stable), SDK command-line tools 12.0, Android 11 / API 30 Google APIs x86_64 revision 16.
- agent-device 0.21.20 and Google ADB 37.0.1. Restore the saved `agent-device-work-kit-0.21.20.zip` if the installation was reset.
- SDK manifest URLs and official SHA-1 plus locally verified SHA-256 pins are in `sdk-packages.json`. Do not replace pins with latest automatically.
- Use `$ANDROID_TEST_HOME` to relocate runtime data; default `~/.local/share/android-test`. AVD name `Work_Android_30`, serial `emulator-5560`, screen 480×800, 2 GiB guest RAM. This is a test device, not a user's personal phone.
- Host needs working Node.js >=22.12, Python >=3.11, Java 17 for APK inspection, curl, unzip support via Python, and emulator native libraries. Python 3.11 is needed for hashlib.file_digest. On Ubuntu 24.04 the bootstrap can extract a pinned libxkbfile dependency privately without modifying global system libraries.
- SDK build-tools 35.0.0 and platform API 30 are also pinned and restored. Use their aapt for fast manifest/package/minSdk/targetSdk inspection, with apkanalyzer as fallback. A small signed, source-included `assets/test-app/android-qa-demo.apk` provides a test fixture on this managed emulator only; it has a name field and a Verify button whose expected result is `Hello <name>`.
- Preparation installs the bundled snapshot and IME helpers with a larger first-install budget, warms snapshot instrumentation, disables animations, and caches readiness in the current network namespace. These steps avoid upstream 30-second first-install failures on a slow unaccelerated host. Cached helpers do not skip future app assertions.
- Hardware acceleration uses exposed `/dev/kvm`. `--allow-software` permits TCG if unavailable; first boot can take minutes and software rendering/interaction can be slow. Do not promise performance without measurements. The low resolution and disabled Android animations reduce overhead; an already-running emulator avoids repeated cold boots.
- Google APIs image is not a Google Play Store device and does not guarantee Play Integrity, billing, ARM translation, real SIM/camera/GPS/hardware behavior, or physical-device performance. Verify `ro.product.cpu.abilist`; provide another image/physical device for ABI mismatch. Android 12+ minimum SDK applications need a newer image. Functional assertions cannot prove the correctness of an app's calculations.
- The managed emulator currently uses cold boots (`-no-snapshot`) for predictable recovery. Its data image persists locally, but no running VM or complete SDK installation is guaranteed across Work resets. Recover archives and bootstrap again.

## Persistent execution in Work

The execution service can isolate network and PID namespaces per command. Booting an emulator in one command and calling ADB in another may report no device, despite the emulator process being alive. Use a persistent `tty: true` bash shell for the whole setup/test session and `write_stdin` to run sequential commands in it. Do not use `nsenter`, disable sandbox controls, or expose an unauthenticated network listener to work around this. Native setup and Library transfers can occur in other sessions because files are shared.

Reuse that shell for `android-test prepare`, `agent-device-android open/press/fill/wait/screenshot/close` and `android-test smoke`. After final evidence collection, `android-test stop` and exiting the shell release compute resources. Cached boot data and downloaded SDK archives remain available locally.

## Saved prerequisites

Resolve exact titles (or saved IDs in `saved-prerequisites.json`) in Library and materialize into one cache directory:

- `agent-device-work-kit-0.21.20.zip`: agent-device npm tarball, ADB, recovery installer, source and prior smoke evidence.
- `emulator-linux.zip`: official pinned emulator distribution.
- `commandline-tools.zip`: Java-17-compatible SDK CLI distribution.
- `android-30-google-apis.zip`: official Android 11 Google APIs x86_64 image.
- The saved image is split into `android-30-google-apis.zip.part01` through `.part04`; materialize all parts into the cache. Bootstrap verifies and reconstructs the original ZIP automatically. An incomplete part set cannot be used as a complete image.
- `libxkbfile1-noble-amd64.deb`: Ubuntu 24.04 native dependency.
- `build-tools-35.zip` and `platform-30.zip`: APK inspection and optional test fixture build support.

Give the materialized paths to `bootstrap.py --downloads-dir ...`; filenames must match `sdk-packages.json`. Hash checks prevent accidentally reusing unrelated or incomplete archives. Bootstrap reads and verifies the archive cache, reuses extracted packages, preserves AVD user data, and refreshes wrapper scripts. It performs no application test by itself.

## Remote target, when explicitly configured

Run bootstrap with `--backend limrun` only when the user has selected that service or supplied access for this purpose. It installs the official `lim` CLI pinned at 0.35.1 using npm (Node.js 20+ per vendor guidance; the agent-device host already requires >=22.12). `lim version` and `lim android create --help` are prerequisite checks, not cloud tests. PyYAML is needed to read an official CLI login saved in the private `~/.lim/config.yaml` file; without it, use environment credentials.

Provide `LIM_API_KEY` or `LIMRUN_API_KEY` securely, or reuse the private official `lim login` config. Never place secrets in arguments, chat, skill files, project `.env` files or evidence. Browser login alone does not authenticate the CLI. Use secure browser authentication/user handoff for account creation, new credentials or CLI approval when required. Check credit and cost before allocating; do not buy plans without authorization.

The pinned npm agent-device 0.21.20 does **not** implement the direct-instance environment variables described in newer online docs. It can silently create a different provider instance. This skill therefore uses the official `lim android connect` ADB tunnel and runs ordinary agent-device Android commands against its verified loopback serial in isolated `limrun-adb-agent-state`. Reject externally supplied `LIM_ANDROID_INSTANCE_*` variables on this managed path rather than pretending they work. Do not use raw `agent-device connect limrun` in this skill's state directory.

`android-test doctor` reports prerequisites; `android-test prepare` verifies account access read-only and allocates no device. The first `agent-device-android`/`agent-device-work` app operation creates one Android 15 instance with a **5-minute hard timeout** and **2-minute inactivity timeout**, starts the official ADB tunnel, and caches only its owned ID, tunnel PID, serial and network namespace. No instance tokens or signed stream URLs are persisted by the bridge. Reuse the target while alive; commands after expiry create a fresh bounded device and require reinstall/reopen. `limrun_hard_seconds` in private runtime config can change the cap within 60–1800 seconds for an explicitly budgeted longer test. No keep-alive pings run.

Use one persistent shell for the tunnel, ADB and agent-device. Run `install <verified-package> <apk>`, `open <package> --activity <verified-component> --relaunch`, snapshot, fresh-ref interactions and `wait text "expected text" 15000`. Wait's timeout is a positional value in this pinned version; it does not support `--timeout`. Capture the final screenshot and assertion. `close` closes the app session; **always run `android-test stop` at the end**, which deletes only this bridge's recorded owned instance and terminates its tunnel. The hard timeout bounds usage if the shell disappears. Never delete unrelated instances or choose the CLI's implicit last instance. MCP configuration is not a permanent Work plugin and does not independently create this cloud target: first open/install through the CLI in the same execution environment.

On 2026-10-05 the signed fixture was installed, opened, filled with `Work`, clicked at Verify, asserted as `Hello Work`, and screenshot-verified on Limrun Android 15 / API 35 using the final `agent-device-work` entry point. Open took 5.29 seconds; first snapshot 3.71 seconds; subsequent snapshots 0.72–0.84 seconds. Explicit stop returned `instance_deleted: true`. The final smoke helper also passed install, launch, initial text assertion, snapshot, screenshot and running-process checks, collected logcat, reported API 35 with x86_64/arm64-v8a, and deleted its own device. This covers the fixture workflow, not an unseen project APK, Persian Unicode/RTL, physical hardware or all business logic. SDK account analytics for an earlier two-minute Android instance recorded two credits and zero cash cost; verify current account rates rather than assuming future pricing.

Official sources: https://docs.limrun.com/docs/android/run-emulator , https://docs.limrun.com/docs/reference/cli , https://docs.limrun.com/docs/reference/instances , https://docs.limrun.com/docs/reference/sdk . Consult installed `agent-device help` before adapting newer online examples.

## Observed installation check

The original software-only host booted API 30 in 220.9 seconds. The signed demo APK installed and its Activity was confirmed in the foreground using ADB. First snapshot-helper installation took about 126 seconds. agent-device opened Settings but a full snapshot/workflow pass was not established: helper capture and daemon startup reached deadlines or returned incomplete accessibility roots. An explicit-activity, no-test-IME agent-device launch succeeded in 65.7 seconds; a subsequent snapshot took 54.2 seconds and correctly identified a SystemUI ANR dialog covering the demo. agent-device refused the app press while that dialog blocked the target. Do not present these readiness checks as passing workflow assertions. On this host prefer explicit launch activity, a larger startup budget and `--no-test-ime` when standard ASCII input is enough; enable the test IME for Unicode only after validating it. If semantic capture remains unreliable, preserve the failed evidence and use a host with exposed KVM or a user-provided remote/physical device for full automation.
