# راهنمای جداگانهٔ اسکیل‌ها
نسخهٔ این snapshot: 2026-10-20. این راهنما دربارهٔ همان کدهای داخل بسته است؛ آخرین upstream الزاماً همان نسخه نیست.

## مهندسی معکوس — reverse-orchestrator
هماهنگ‌کنندهٔ پروندهٔ تحلیل، بازسازی و تست

توانایی‌ها:
- ورودی تغییرناپذیر با SHA-256، case، timeline و شواهد
- مسیریابی به Reverse Skill، Apktool، Android Test و کاتالوگ
- اجرای REA داخلی با ثبت هر فرمان و حفظ خطاهای قبلی
- بررسی یکپارچگی، گزارش و review؛ ادامهٔ پرونده و retry

محدودیت‌ها:
- موفقیت فرمان، صحت همهٔ برنامه را اثبات نمی‌کند
- هر APK یا قالبی به همهٔ موتورهای خارجی دسترسی ندارد
- گزارش باید مراحل مسدود، ردشده و آزمایش‌نشده را نگه دارد

منبع و نسخه:
```json
{
  "origin": "authored-local",
  "repository": null,
  "public_identical_adapter_url": null,
  "recovery": "Included exact payload; no public download URL is claimed"
}
```
کد قابل‌بازیابی این اسکیل: `payload/skills/reverse-orchestrator`؛ مسیر مبدأ صرفاً برای audit در manifest ثبت شده است.

## Reverse Skill — reverse-skill
روش‌شناسی و راهنماهای تخصصی مهندسی معکوس

توانایی‌ها:
- راهنماهای APK/JADX، native/Ghidra/IDA، JS، .NET، پروتکل و دیگر قالب‌ها
- router و case-init و case-guard و strict review واقعی
- بستهٔ محلی با ۱۴۳ اختلاف دقیق نسبت به commit اصلی
- استفاده از Apktool مشترک و حفظ مجوز جاری در ادامهٔ پرونده

محدودیت‌ها:
- وجود راهنما به معنی نصب تمام ابزارهای آن نیست
- تحلیل محلی فایل ورودی نیازمند دروازهٔ جداگانهٔ project-license نیست
- رد یا لغو صریح و محدودیت واقعی میزبان قابل حذف نیست

منبع و نسخه:
```json
{
  "name": "reverse-skill",
  "repository": "https://github.com/zhaoxuya520/reverse-skill",
  "commit": "cab634bd855fc287f6e420c1f36fd1a6b9245960",
  "branch": "main",
  "source_archive_sha256": "934ec470ce8b96211ca828ecf0fa20bd912956f4dc1b9204d9c6d55b5d3bdd0e",
  "source_archive_bytes": 3763126,
  "license": "MIT",
  "retrieved_utc": "2026-10-08",
  "adapter_name": "reverse-skill",
  "entry": "skills/SKILL.md",
  "bundle_sha256": "cdc399b9019b7061ac92f4e1507642b46b75ec84201edf7bb9e377744e529ab0",
  "bundled_files": 599,
  "customization": "task-inputs-v1+shared-apktool-v1+scope-policy-v2",
  "customized_files": 143
}
```
کد قابل‌بازیابی این اسکیل: `payload/skills/reverse-skill`؛ مسیر مبدأ صرفاً برای audit در manifest ثبت شده است.

## Apktool — apktool
decode/build منابع، manifest و smali اندروید

توانایی‌ها:
- دانلود و بررسی هش JAR رسمی نسخهٔ 3.0.3 در صورت نبود cache
- decode در پوشهٔ تازه و مدیریت framework مربوط به همان case
- بازسازی APK با ثبت خروجی و خطا
- یک provider مشترک برای تمام مصرف‌کننده‌ها

محدودیت‌ها:
- بازسازی smali همان بازیابی سورس اصلی Java/Kotlin نیست
- خروجی build معمولاً بدون امضا است
- امضای production و کلید اصلی کاربر از این اسکیل به دست نمی‌آید

منبع و نسخه:
```json
{
  "repository": "https://github.com/iBotPeaches/Apktool",
  "version": "3.0.3",
  "download_url": "https://github.com/iBotPeaches/Apktool/releases/download/v3.0.3/apktool_3.0.3.jar",
  "sha256": "dbf930b076c6b9be08d57c449cacefc3bdd6b71ebd59b3066fc0e1f5b14f9423",
  "origin": "authored-adapter-for-upstream-tool"
}
```
کد قابل‌بازیابی این اسکیل: `payload/skills/apktool`؛ مسیر مبدأ صرفاً برای audit در manifest ثبت شده است.

## Android Test — android-test
نصب، اجرای واقعی و آزمون اندروید

توانایی‌ها:
- بررسی API/ABI و انتخاب APK یا مجموعهٔ split سازگار
- agent-device برای snapshot، تعامل، assertion، screenshot و logcat
- مسیر Limrun محدود، local/Docker/CI و Snack مناسب prototype
- مالکیت دستگاه، زمان، بودجه، tunnel و پاک‌سازی؛ واگذاری اختیاری به Artemis

محدودیت‌ها:
- Snippet وب و Snack جانشین آزمون APK نیستند
- دستگاه، KVM یا حساب ابری را یک فایل Skill ایجاد نمی‌کند
- کیت agent-device/SDK و احراز هویت یا زیرساخت مقصد جدا هستند

منبع و نسخه:
```json
{
  "origin": "authored-local",
  "repository": null,
  "related_sources": [
    "https://github.com/callstack/agent-device",
    "https://developer.android.com/tools",
    "https://docs.limrun.com/docs/reference/cli",
    "https://github.com/budtmo/docker-android",
    "https://github.com/expo/snack"
  ],
  "agent_device_version": "0.21.20",
  "limrun_cli_version": "0.35.1",
  "public_identical_adapter_url": null
}
```
کد قابل‌بازیابی این اسکیل: `payload/skills/android-test`؛ مسیر مبدأ صرفاً برای audit در manifest ثبت شده است.

## Awesome Hacking — awesome-hacking
کاتالوگ انتخاب ابزار و منابع امنیتی

توانایی‌ها:
- جست‌وجوی محلی در فهرست پین‌شده با نگاشت موضوعات فارسی
- پیداکردن منابع مرتبط Android، reversing و تحلیل
- راهنمای انتخاب محدود ابزار متناسب با پرونده
- بررسی منبع رسمی ابزار انتخاب‌شده قبل از نصب

محدودیت‌ها:
- تمام ابزارهای لینک‌شده نصب نشده‌اند
- محتوای همهٔ مخزن‌های لینک‌شده آفلاین نیست
- هر ابزار وابستگی و مجوز مستقل خودش را دارد

منبع و نسخه:
```json
{
  "repository": "https://github.com/Hack-with-Github/Awesome-Hacking",
  "branch": "master",
  "commit": "b2bb13aa69b4f568a1bab0cbb17b7a00a350dc36",
  "commit_date": "2026-07-26T08:59:02+05:30",
  "reviewed_on": "2026-10-04",
  "license": "CC0-1.0",
  "scope": "Top-level catalogue snapshot only; linked repositories and their tools are not bundled or installed."
}
```
کد قابل‌بازیابی این اسکیل: `payload/skills/awesome-hacking`؛ مسیر مبدأ صرفاً برای audit در manifest ثبت شده است.

## Artemis Android — artemis-android
کاوش اختیاری UI اندروید با دستور زبان طبیعی

توانایی‌ها:
- اجرای محدود Flash/Pro و trace/diagnostics
- runtime پین‌شده و UI قابل‌بازیابی با uv و npm
- استفاده از serial تأییدشدهٔ Android Test و یک کنترل‌کنندهٔ UI
- ثبت execution_completed جدا از assertion و app pass

محدودیت‌ها:
- به دستگاه ADB و مدل/credential معتبر جداگانه نیاز دارد
- دستگاه ابری تأمین یا حذف نمی‌کند؛ مالکیت زیرساخت با Android Test است
- اتصال خودکار تا آزمون واقعی device+model تأیید نشده باقی می‌ماند

منبع و نسخه:
```json
{
  "repository": "https://github.com/google/artemis",
  "commit": "351ca8422f7b5b54e80a9c1ce03a222e02415b6b",
  "origin": "authored-adapter-for-upstream-tool",
  "python": ">=3.12"
}
```
کد قابل‌بازیابی این اسکیل: `payload/skills/artemis-android`؛ مسیر مبدأ صرفاً برای audit در manifest ثبت شده است.

## REA — ابزار داخلی، نه اسکیل مستقل
REA 6.7.0 و JADX 0.7.1 در backends/rea داخل مهندسی معکوس قرار دارند. CLI و MCP محلی، شواهد ساختاریافته، تحلیل APK/JADX، شناسایی Flutter و بررسی جزئی AOT، metadata/CIL در .NET، گراف JavaScript/Electron و اتصال انتخابی به موتور native را فراهم می‌کنند. Java/JDK و موتورهای جدا باید واقعاً آماده باشند. Ghidra/IDA/Hopper/JEB/Frida با نصب core خودکار نصب نمی‌شوند. بازیابی کامل Dart، سورس اصلی و رفتار اجرا تضمین نیست. محدودیت PID/procfs می‌تواند workerهای JADX/JS را متوقف کند؛ این مرز را با ps ساختگی یا حذف کنترل مالکیت دور نزن.

منبع: https://github.com/morluto/rea ؛ package: https://www.npmjs.com/package/rea-agents/v/6.7.0 ؛ هش و URL دقیق در manifest.tools.rea.

## افزونه و منابع خارجی
Limrun Cloud افزونه/حساب خارجی است؛ کد Skill یا registry این بسته مجوز و اتصال آن حساب را منتقل نمی‌کند. agent-device و Android SDK نرم‌افزارند. ابزارهای اسنپ‌شات سیستم، ساخت Word/PDF/اسلاید و templateهای میزبان وابستگی این دو اورکستریتور نیستند و در این بسته بازتوزیع نشده‌اند. فهرست ۱۵ اسکیل سفارشی خانواده در inventory_all_custom_skills.json آمده است.
