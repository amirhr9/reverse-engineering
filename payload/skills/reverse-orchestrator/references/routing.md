# Target and backend routing

| Input / goal | Initial work | Specialist extensions | Limits |
|---|---|---|---|
| Standalone Android APK | Manifest/API/ABI, resources and smali via Android Test + Apktool | REA JADX class/method/reference analysis; Reverse Skill guide; selected native/Frida tools | Decompilation does not recover original source; specialized executables may need installation |
| APK edit / rebuild | Decode working tree, requested edit, build, debug sign, device smoke and workflow tests | Signature-dependent behavior, native/library compatibility, differential analysis | New signature changes identity; cannot reproduce original production signature without its key |
| APKS / XAPK | Inspect archive metadata; identify complete compatible base + split set | Android Test install-multiple with matching ABI/density/language | Do not blindly merge splits or treat outer archive as an APK |
| AAB | Analyze modules; select official bundletool procedure if conversion requested | Generate device-compatible APK set, then Android Test | Bundletool is optional, not preinstalled by this orchestrator |
| DEX / smali | Reverse Skill bytecode workflow | Selected DEX/JADX tool or smali analysis | No resource rebuild unless a complete APK/framework input exists |
| ELF / .so | file/readelf/objdump, format and architecture | Native Reverse Skill guide, selected Ghidra/radare2/debugger | Check actual executable availability; embedded hardware may require a user device |
| PE / .NET / Mach-O | File-format triage and relevant guide | Windows/.NET/macOS-specific tools on compatible host | Linux host is not a Windows/iOS execution environment |
| JS / source / archive | File triage, selected source/obfuscation guide | Relevant parser, static graph, bounded execution in a suitable project runtime | Archive formats do not imply an APK; never execute unknown content merely to classify it |
| Firmware / captures / protocol | Record file metadata and guide | Selected extraction/disassembly/Wireshark tools | Network capture/live interaction is a separate task with explicit scope and endpoints |
| URL target | Record concrete endpoint; no request during init | Follow selected guide and requested network task | URL case cannot use local-file decode/build/smoke |

Use catalogue results to select relevant tools, then browse their current official repositories/documentation for installation and compatibility. Keep tools isolated and pin reproducible downloads where possible. Catalogue searches do not install their results.

Use optional REA for Flutter build/AOT triage, builtin .NET metadata/CIL, JS/Electron application relationships and selected native providers. Read [rea.md](rea.md) and the embedded REA backend guide before execution. REA provides analysis, while shared Apktool and Android Test retain build/device ownership. A ready REA core does not establish native-engine readiness or complete Dart recovery.

For manifest-only APKs, Apktool can omit framework metadata or decode a framework reference without its namespace. If rebuild reports missing Android attributes/styles, compare the original `aapt dump xmltree INPUT.apk AndroidManifest.xml` with the decoded XML and case-local framework. Repair only confirmed metadata/reference issues and record before/after evidence; never delete manifest attributes simply to obtain a passing build. Apktool 3 uses indented list items in `usesFramework: / ids: / - 1`; respect the parser's generated layout.

## Android choice

1. Use a ready configured local emulator or Docker-Android host when suitable. Docker requires a real working Docker daemon and KVM-capable Linux for practical acceleration; naming a backend does not provide them.
2. Use bounded Limrun through Android Test when interactive APK testing is needed and its credentials/budget are configured. Use the official Lim ADB connection via the existing helper; retain its hard timeout, inactivity timeout and owned-device cleanup.
3. Use Expo Snack only for compatible Expo/React Native JavaScript prototypes, using Android Test's Snack reference. It provides a prototype preview and is not an ADB transport or APK-testing backend. Native modules/custom builds need a real Android route.
4. If no suitable device is available, complete static work and report the dynamic stage as blocked. Do not mark it passed or replace actual device testing with a screenshot mockup.

For a supported workflow test, collect fresh agent-device snapshots, assert the visible target, act using current refs, verify the postcondition and preserve screenshots/logcat. For a rebuilt APK, check its package, version, certificate, ABI and API before installing; handle signature conflicts on a disposable test device according to the explicit test scope.
