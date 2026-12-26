# Optional Expo Snack companion

## Decide from input and required evidence

| Input or goal | Route |
| --- | --- |
| React Native/Expo source; quick screen, form, component or JavaScript prototype; compatible dependencies | Snack preview |
| Source requiring custom native modules, config plugins, manifest changes or unsupported Expo Go dependencies | Build an appropriate app/development build, then use an Android device |
| APK, APKS, XAPK, rebuilt APK, Kotlin/Java/Flutter app | Existing Android device workflow |
| Android crash, installation, permissions, background behavior, deep links, native RTL behavior or release QA | Android device, even if a Snack prototype exists |
| Prototype plus final runnable APK test | Snack for iteration, device for APK validation |
| Empty Limrun credits with an APK to test | Approved ready local/Docker/GitHub CI fallback; otherwise blocked |

Inspect package.json, entry files and relevant dependencies before classifying source; do not classify by the project name alone. Check current Expo SDK and Expo Go compatibility in official docs. If input is unclear, inspect the supplied files first and ask only for essential missing scope. Preserve explicitly requested native coverage even when web preview is easier.

## Prepare and use a preview

1. Read the official URL parameters or Snack SDK documentation below. Use the hosted service at https://snack.expo.dev; do not install the entire Snack website or provision a local emulator for a browser preview.
2. Prepare a minimal compatible App.js/App.tsx and needed source/assets/dependencies from the authorized project. Keep native project/build files in the real project; do not translate smali or arbitrary APKs into a Snack and claim equivalence.
3. For a small non-sensitive prototype, construct a URL using the documented `code` or URL-encoded JSON `files`, `dependencies`, `platform=web` and `preview=true` parameters. Use a real URL encoder. For larger projects or repeated updates, use the official `snack-sdk` methods `updateFiles`, `updateDependencies`, `saveAsync` and the ZIP download method after verifying the current API. Install the SDK only when needed in an isolated project directory; no Snack SDK/runtime is preinstalled by this skill update.
4. Respect task authorization and the platform's connector/browser rules when interacting with Snack. Do not probe an Expo session or request secrets. Keep private project code and credentials out of publicly shareable preview URLs; obtain an appropriate authorized sharing scope if publication is needed. A URL or saved Snack alone is preparation, not successful execution.
5. Run the preview through an available authorized browser surface or Expo Go target. Assert the requested interactions and capture actual results. Label browser results `web-preview`; distinguish hosted Android/iOS preview and physical-device Expo Go results. Web preview uses react-native-web and does not establish Android installation, native compatibility, process survival or absence of Android crashes.
6. If a dependency is incompatible, use a development build and the normal device route when authorized. Do not drop required native functionality merely to get a green preview. For a user-requested final APK, build/sign through the project workflow and perform the APK tests in SKILL.md.
7. Save requested source/evidence through the usual project or Library workflow. Record route, SDK, platform, assertions, failures and remaining native tests. Never report unexecuted preview actions as passed.

## Cost, automation and readiness

Do not create a Limrun instance merely to prepare or run a web preview. Do not promise unlimited free Android/iOS preview: hosted native previews use Appetize, and current availability/limits must be checked when used. EAS Build is a separate service; this companion does not automatically purchase it or authorize paid builds. Honor the user's free-only constraint.

Use Snack's SDK for source management and preview requests. Do not infer that it supplies the ADB endpoint or complete tap/selector/logcat control expected by agent-device. Keep the official agent-device binary and existing CLI wrappers unchanged. To control Expo Go or a development build with agent-device, run it on a separately available Android device; that device still follows its provider's lifecycle/cost rules.

Validated in Work on 2026-10-06: hosted Snack accepted an automatically encoded App.js URL, loaded Expo SDK 54.0.0 in Web preview, and rendered the React Native fixture. Browser automation clicked Verify with an empty input and observed `Name required`, typed `Work`, clicked Verify and observed `Hello Work`. The page displayed `No errors` and one connected preview device. No Expo login, SDK installation, Limrun allocation, EAS build or native Android/iOS preview was used. This establishes browser-based web-preview interaction only; it does not establish SDK-based automation or an ADB connection.

Repeat the tested route with [the fixture](../assets/snack-qa/App.js): URL-encode its contents as `code` with `name`, `platform=web` and `preview=true`, then navigate through the authorized browser surface. Snack may remove the source query parameters after loading; keep the original source/constructed URL for replay instead of assuming the resulting short URL retains the app. Click the visible Web control if the preview is still blank, then use fresh accessibility state to locate the input and Verify button and assert the expected text after each action. Do not reuse stale accessibility indices. Capture the final view with surrounding editor/SDK/platform context. Recheck current compatibility when executing again.

If no permitted browser/client surface is available, deliver the prepared source/link and report preview execution as untested. Do not claim that this passing fixture covers every project or future SDK.

Android/ADB follow-up (2026-10-06): selected Android and launched the hosted Pixel 9 Pro preview. The Android stream and Expo Go home were visible. The fixture remained at the Snack splash screen after a Restart Snack action and reopening its Recent entry; the form never rendered, so Android application assertions did not pass. Returned to Web to dispose the hosted preview frame. No Limrun device was created.

The observed Snack UI supplied no ADB toggle, endpoint or SSH connection command. The official Snack AppetizeFrame source uses provider-side adbShellCommand for its built-in controls but does not set enableAdb; these controls do not establish a local ADB connection. Appetize itself documents an optional enableAdb/adbConnection SSH tunnel at https://docs.appetize.io/features/advanced-features/android/adb-tunnel. Treat that separate capability as conditional: obtain a legitimately available session connection through a supported authorized interface before attempting ADB. Do not claim the underlying provider cannot support ADB, alter the shared Expo-owned embed to widen access, or invent connection credentials. No direct ADB connection to the Snack device was established or tested successfully. Keep hosted native preview as attempted/unready, and retain Limrun/approved device routing for Android QA.

Further inspection on 2026-10-06: Snack SDK 55 preview reached the Expo Go first-use developer-menu guide, but the fixture form was not verified. The official Appetize app page for the observed Expo Go 55.0.7 build exposed an `ADB Tunnel` On/Off control. After the user explicitly approved temporary free-only ADB testing, enabling the toggle and launching returned `You must be logged in to an authorized account in order to create an ADB tunnel`. Google sign-in subsequently succeeded, verified by the Appetize Apps page and Logout control. The account displayed `Free plan 0 / 30` and `30 minutes left`. A fresh launch with ADB enabled still returned the same authorization error; no SSH command or ADB endpoint was issued. Login alone therefore did not authorize ADB for this shared Expo build. Do not infer whether the missing entitlement is build ownership, organization permission or plan eligibility from this generic error; stop without repeated launch attempts, paid upgrades or bypassing access checks. The ADB toggle was returned to Off and no device stream was running. This provider app page is separate from the original Snack embed. Keep this route blocked for ADB and unverified for native fixture assertions; retain the passed web-preview route and the existing approved device routes for Android QA. No paid service was activated.

ADB prerequisites were recovered from the saved agent-device work kit: Google platform-tools archive SHA256 `d230f13842f60f782a8645f9c813f8f845bf36089ea7289f28c48f17979313f1` verified and `/root/.local/share/agent-device-work/android/platform-tools/adb version` passed with 37.0.1-15733141. Runtime files remain recoverable rather than permanently running. After an authorized tunnel is enabled and the provider returns real session-specific SSH instructions, run them in a bounded persistent shell, verify the resulting serial with ADB and `getprop ro.build.version.sdk`, and then test the app. Keep connection secrets out of reports, target only the owned session, and close the tunnel/provider session afterward. Do not claim this pending path has passed.

## Official references

- Overview: https://docs.expo.dev/develop/tools/
- URL parameters: https://github.com/expo/snack/blob/main/docs/url-query-parameters.md
- SDK: https://github.com/expo/snack/blob/main/docs/snack-sdk.md
- Hosted native preview integration: https://github.com/expo/snack/blob/main/docs/embedding-snacks.md
- Dependency compatibility: https://docs.expo.dev/workflow/using-libraries/
- Development builds: https://docs.expo.dev/develop/development-builds/introduction/

Recheck version-sensitive compatibility and service limits at use time; do not hard-code an assumed latest SDK or free quota.
