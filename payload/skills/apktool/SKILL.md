---
name: apktool
description: Decode, inspect, edit, and rebuild Android APK resources and smali with iBotPeaches/Apktool. Use for Apktool installation, AndroidManifest.xml inspection, resource localization, APK decoding and rebuilding, and framework dependency troubleshooting.
---

# Apktool

Use the official Apktool distribution from https://github.com/iBotPeaches/Apktool.
Treat this skill as an integration for the upstream tool, not an upstream-provided skill.

Keep this launcher as the sole Apktool provider for Reverse Skill and Reverse Orchestrator in Work. Those integrations reuse this launcher's version, release verification and JAR cache; do not create another installation for each consumer. Read their task guides for analysis decisions. Direct invocation of this skill remains supported.

## Run

Resolve this skill's directory, then invoke its bundled Python launcher:

```bash
python3 <skill-dir>/scripts/apktool.py --version
python3 <skill-dir>/scripts/apktool.py --help
python3 <skill-dir>/scripts/apktool.py d input.apk -o decoded
python3 <skill-dir>/scripts/apktool.py b decoded -o rebuilt-unsigned.apk
```

Require Python 3 and Java. Use the launcher to fetch the pinned Apktool 3.0.3 JAR
into the user cache when missing and verify its official release SHA-256 before
execution. The executable cache may disappear between Work sessions; the saved
launcher can recreate it. If downloading is blocked, report the blocker and
request an uploaded official JAR only when necessary. Never claim installation
or execution succeeded without checking the result.

## Workflow

1. Locate the supplied APK and identify the requested outcome. Work on copies
   and use a new output directory; avoid `decode --force`, which deletes it.
2. Inspect the archive without executing the Android application. Decode its
   resources and smali with an explicit output path. Use `--only-manifest` for
   manifest-only inspection or `--no-src` when source decoding is unnecessary.
3. Inspect `AndroidManifest.xml`, `res/`, `assets/`, `smali*/`, and `apktool.yml`
   as relevant. Preserve unrelated content and explain requested changes.
4. If vendor framework resources are missing, install the supplied framework
   with `if vendor-framework.apk -p <workspace-frameworks>` and use the same
   `-p` on decode and build. Avoid changing another project's framework cache.
5. Build to a new APK path. Check the exit code and archive contents. Report
   resource or smali failures directly. Consult the installed `--help` for
   version-specific flags before trying undocumented options.
6. Explain that the rebuilt APK is unsigned. Use Android SDK `zipalign` and
   `apksigner` only when signing is requested and the user's signing material
   is available. Never invent a successful signing, installation, or device test.
7. Save requested deliverables through the file-saving workflow and provide
   links. Report the tool version, changes, validation, and remaining blockers.

Use https://apktool.org/docs/install/ and https://apktool.org/docs/cli-parameters/
for official instructions when current documentation is needed. Do not equate
smali with recovered original Java/Kotlin source. Split APKs and app bundles
may require additional packaging tools and should not be treated as a complete
standalone APK by default.
