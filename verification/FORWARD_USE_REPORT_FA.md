# نتیجهٔ استفادهٔ مستقل از بستهٔ مهندسی معکوس

نتیجه: نصب تعریف‌ها و اتصال CLI در محدودهٔ پوشهٔ آزمایش موفق شد؛ فعال‌سازی ابزار در نشست میزبان یا آزمون برنامهٔ اندروید ادعا نمی‌شود.

| وضعیت | نتیجهٔ واقعی |
|---|---|
| installed | پنج تعریف reverse-orchestrator، reverse-skill، android-test، awesome-hacking و artemis-android از payload معتبر اضافه شد. |
| reused | Apktool از existing-tools/vendor-tools با name در frontmatter شناسایی و دوباره استفاده شد. فایل SKILL.md فقط یادداشت سفارشی افزوده داشت؛ adapter دقیقاً منطبق بود. |
| repaired | صفر؛ هر ۱۴۳ اصلاح Reverse Skill از قبل در سورس bundled وجود داشت و pending/conflict صفر بود. |
| conflict | صفر؛ اختلاف توصیفی Apktool بررسی و حفظ شد. |
| blocked | تحلیل Android/JavaScript در REA طبق doctor به‌علت خطای واقعی process ownership: fatal library error, lookup self آماده نیست. Android Test نیز ADB/agent-device/backend آماده ندارد. |
| untested | route کامل و regression عمومی اورکستریتور، APK decode/build، دستگاه، Artemis+model، دانلود runtime و اتصال hosted MCP اجرا نشدند. |

کشف اسکیل‌ها فقط با --isolated و دو ریشهٔ صریح installed و existing-tools انجام شد. registry و symlink view به مسیرهای واقعی اشاره می‌کنند؛ کپی دوم Apktool ساخته نشد. تمام هش‌های فایل‌های موجود کاربر، از جمله USER_NOTES.txt و توصیف سفارشی، حفظ شدند. تمامیت bundle قبل و بعد passed بود؛ فایل‌های bundle، اسکیل‌های فعال /root و تنظیمات production تغییر نکردند.

نصب دوباره با همان گزینه‌ها واقعاً اجرا شد: installed=[] و repaired=[]؛ هش تمام فایل‌های تعریف اسکیل‌ها قبل و بعد یکسان بود. registry نصب دوباره به‌عنوان دادهٔ اتصال بازنویسی می‌شود؛ شرط عدم تغییر مربوط به فایل‌های اسکیل است.

اتصال‌های واقعی اجراشده: launch.py reverse -- doctor هر چهار فرزند اصلی را پیدا کرد؛ launch.py skill -- awesome-hacking scripts/catalog.py یک جست‌وجوی واقعی آفلاین انجام داد؛ init، triage و verify روی نمونهٔ JavaScript ساختگی محلی با launcher اصلی اجرا شدند. bridge اصلی موجود در سورس bundled، provider سفارشی Apktool را به مسیر vendor-tools/scripts/apktool.py resolve کرد. status و probe در cache خالیِ همین fixture اجرا شد؛ probe به‌درستی بدون دانلود رد شد.

آزمون‌های denied، withdrawn، revoked و malformed با guard اصلی Bash، --force و resume با --auth-granted همگی عملیات را رد کردند و scope را حفظ کردند. تغییر کپی ورودی immutable در پروندهٔ اورکستریتور verify و report را واقعاً متوقف کرد؛ پس از بازگرداندن bytes اصلی verify گذشت. در مجموع ۲۷ فرمان با انتظار اصلاح‌شدهٔ آزمون‌ها منطبق بودند. یک فرض اولیهٔ آزمون اصلاح شد و مشاهدهٔ آن در لاگ حفظ است: case-guard سطح پایین فقط scope را بررسی می‌کند و برای فایل خام hash ثبت نمی‌کند؛ hash ورودی در لایهٔ اورکستریتور/شواهد بررسی می‌شود. این مشاهده شکست سازوکار hash اورکستریتور نیست.

محدودیت دستورها: tool.py در Reverse Skill محل cache را با Path.home()/.cache/independent-skills تعیین می‌کند و XDG_CACHE_HOME یا گزینهٔ source-root برای اجرای عادی ندارد. بنابراین اجرای پیش‌فرض source/route و regressionهای متکی به آن برای حفظ جداسازی fixture انجام نشد. سورس دقیق آرشیو در extracted-reverse-source همین fixture استخراج و guard/bridge اصلی آن اجرا شد؛ این تست جداگانه جای آزمون کامل مسیر route از launcher را نمی‌گیرد. doctor نیز runtimeهای پیش‌فرض بیرون از دو ریشهٔ کشف اسکیل را به‌صورت خواندنی بررسی می‌کند؛ جداسازی --isolated به کشف تعریف اسکیل‌ها مربوط است و sandbox کامل runtime نیست. این دامنه در مستندات می‌تواند روشن‌تر شود.

Python 3.12.14، Node 24.19.0، npm 11.9.0، Java 17 و uv موجود بودند؛ javac در PATH نبود، اگرچه doctor داخلی REA compiler را از runtime موجود خود آماده گزارش کرد. وضعیت قبلی cacheها ادعای نصب تازهٔ آن‌ها نیست.

هیچ runtime دانلود، دستگاه تخصیص، سرویس راه‌اندازی یا model provider فراخوانی نشد. ماندگاری این آزمایش فقط فایل‌های همین fixture است؛ ثبت ابزار در میزبان، push اسکیل یا تغییر production در محدودهٔ کار نبود. اسکریپت verify_forward.py یک harness یک‌بارمصرف با پروژه‌های ثابت است؛ شواهد نهایی شامل ادامهٔ آزمون hash و نصب مجدد در verification-commands.json و forward-verification.json ثبت شده‌اند.

شواهد: install-plan.json، install-result.json، install-plan-after.json، repeat-result.json، preexisting-hashes.json، before-repeat-hashes.json، after-repeat-hashes.json، customization-plan.json، verification-commands.json و forward-verification.json.
