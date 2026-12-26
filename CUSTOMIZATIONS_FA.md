# نقشه و روش اعمال تمام اصلاحات مجموعه

## منبع حقیقت

فایل‌های payload snapshot واقعی فعلی‌اند. `customizations.json` اصلاحات را به مؤلفه و مسیر وصل می‌کند. در Reverse Skill، commit اصلی `cab634bd855fc287f6e420c1f36fd1a6b9245960` از Git گرفته و فایل‌به‌فایل با ۵۹۹ فایل موجود در آرشیو سفارشی مقایسه شد: دقیقاً **۱۴۳ فایل اختلاف دارند**. این شمارش مستقل با references/customization.json نصب فعلی منطبق است. before و after SHA-256 هر فایل، حالت فایل و دستهٔ تغییر در `patches/reverse-skill/delta.json` آمده است. تمام متن after و unified diff هم همراه بسته است. فایل‌های upstream که اساساً در مجموعهٔ curated نبودند، حذف تلقی نشده‌اند.

## اصلاح مجوز چه می‌کند

در نسخهٔ سفارشی، برای تحلیل ایستای فایل محلی ارائه‌شده «اجازهٔ project-license» جدا ساخته نمی‌شود. case-init ورودی واقعی و scope را ثبت می‌کند؛ case-guard و review آن را بررسی می‌کنند. authorization واقعیِ کار جاری هنگام resume حفظ می‌شود، بنابراین کاربر مجبور به تأیید دوبارهٔ همان کار نیست. برای URL، ثبت metadata از اجرای هدف شبکه جداست. نبود granted برای اجرای شبکه مانع باقی می‌ماند. denied، withdrawn، revoked و وضعیت malformed، حتی با force یا نام مرحلهٔ route/catalog/review مانع عملیات‌اند. این تفاوت در Bash، PowerShell و Python پیاده شده؛ آزمون Bash/Python تاریخی موجود است و PowerShell در میزبان مبدأ به‌علت نبود pwsh اجرا نشده است.

این اصلاحات روی اجازهٔ واقعی کار و کنترل تکراری داخل workflow است. مجوز نرم‌افزار ثالث، مالکیت فایل، محدودیت ابزار میزبان، سرویس، پرداخت، authentication یا رد صریح کاربر را خنثی نمی‌کند. متن‌های تاریخی scope یا approvals را به پروژهٔ جدید grant خودکار تبدیل نکن.

## اعمال خودکار و بدون تکرار

نصب تازه از payload قبلاً اصلاح شده است. وقتی source استخراج‌شدهٔ همین bundle را بررسی می‌کنی باید ۱۴۳ فایل after و صفر pending دیده شود. برای نصب اصلیِ قدیمی یا سورس اصلیِ موجود، ابتدا:

```bash
python3 apply_customizations.py --source-root /ABS/REVERSE_SOURCE --report /ABS/patch-plan.json
python3 apply_customizations.py --source-root /ABS/REVERSE_SOURCE --apply --report /ABS/patch-result.json
```

اسکریپت تمام before/afterها را قبل از اولین تغییر بررسی می‌کند. اگر فایل after باشد skip می‌شود؛ اگر before باشد فقط همان فایل با نسخهٔ دقیق after تعویض می‌شود؛ فایل تازه فقط در نبود مقصد اضافه می‌شود. هر اختلاف ناشناخته مانع apply است و فایل کاربر حفظ می‌شود. backup و readback انجام می‌شود. اگر کاربر نسخهٔ جدیدتری از upstream دارد، beforeهای این commit را به آن تحمیل نکن؛ diff و هدف معنایی را بررسی و merge محدود را با تست انجام بده. این کار نیازمند نصب دوبارهٔ کل اسکیل نیست.

## اصلاحات دیگر

| گروه | نقشه و رفتار |
|---|---|
| task-inputs-v1 | ورودی واقعی فایل/URL، هش، network mode و ادامهٔ پرونده؛ case-init و case-guard |
| shared-apktool-v1 | یک launcher مستقل با version/hash/cache واحد؛ حذف نصب دوم از bootstrapهای Bash/PowerShell، decode و rebuild |
| scope-policy-v2 | تغییرات بالا، جلوگیری از پوشاندن denial در resume/force/نام مرحله و حذف هدایت به تزریق سراسری قوانین |
| رهبر | تفکیک exit موفق از acceptance، حفظ full-detail، انتخاب شرطی، lock و snapshot، orphan logs/evidence و retry محدود |
| مهندسی معکوس | ورودی تغییرناپذیر، guard پیش از retry، evidence/finding جدا، reset بدون حذف سابقه و review ساختاری |
| REA | backend داخلی 6.7.0، pin JADX/JDK، Node واقعی، override خرابِ JAR پنهان نمی‌شود، ownership ps واقعی، بدون bypass، نام راهنمای بالادستی به‌گونه‌ای است که Skill دوم ثبت نشود |
| گزارش REA | هر attempt و operation جدا، failure قدیمی با موفقیت عملیات دیگر حذف نمی‌شود، help/schema فقط discovery است |
| Android Test | session پایدار مشترک، محدودیت هزینه/عمر device، bridge رسمی Limrun به ADB، رد envهای unsupported، cleanup فقط دستگاه تحت مالکیت |
| Artemis | pin source/deps، socksio لازم، مدل و serial صریح، standalone محدود، یک کنترل‌کنندهٔ UI، عدم مسیردهی خودکارِ تأییدنشده |
| Graphify | import معنایی با شاهد عینی، HTML آفلاین و MCP خواندنیِ موقت؛ تفسیر دستیار جای provider پنهان |
| Claude-Mem و Headroom | runtime مستقل، worker اختیاری، بدون hook خودکار و محافظت از دادهٔ دقیق و حالت full |
| OmniRoute | localhost، state خصوصی، خاموش‌بودن syncهای ناخواسته، authentication و inference جدا، بدون انتقال کلید/مجوز تاریخی |
| انتقال حاضر | نام معنایی به‌جای service ID، رجیستری مسیرهای موجود و نصب فقط موارد غایب؛ تنها overlay کوچک export در smoke_worker مسیر /root را به home واقعی تبدیل می‌کند |

## آزمون پس از اصلاح

`scripts/verify_workflow.py` در Reverse Skill، scopeها و strict review را بررسی می‌کند؛ `scripts/test_shared_apktool.py` provider مشترک، حفظ آرگومان و cache خراب را بررسی می‌کند. `scripts/self_check.py` در رهبر آزمون رفتار واقعی دارد و core مهندسی معکوس `scripts/self_check.py` را طبق فایل‌های همان payload اجرا کن. برای REA، فایل واقعی `backends/rea/scripts/test_rea.py` در مهندسی معکوس موجود است. فهرست فایل‌ها و نام دقیق تست‌ها در manifest ثبت شده است. از نتیجهٔ تاریخی ۳۰/۴۵/۶۳/۱۹/۹ تست، به‌جای اجرای فعلی نتیجه نساز. تست‌های بستهٔ انتقال در TEST_REPORT.json جدا ثبت شده‌اند.
