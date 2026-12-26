# رفع اشکال و محدودیت‌های واقعی

| نشانه | تشخیص و اقدام |
|---|---|
| اسم اسکیل هست ولی runtime اجرا نمی‌شود | source/adapter/runtime/feature readiness را جدا بررسی کن؛ فقط cache مفقود را restore کن |
| مسیر skill-ID عوض شده | نام frontmatter و registry را دوباره پیدا کن؛ ID نصب مبدأ ثابت نیست |
| دو Apktool | provider واحد را صریح bind کن؛ نسخهٔ دوم نساز و نصب کاربر را حذف نکن |
| نصب تکراری | snapshot/hash و runtime version را بررسی کن؛ exact موجود باید reuse شود |
| فایل نصب‌شده با بسته فرق دارد | حفظ، diff و merge انتخابی؛ --allow-reviewed-existing فقط پس از بررسی رابط |
| JADX JAR موجود اما تحلیل مسدود | full JDK و jdk.compiler، pin JAR، Node و process ownership واقعی را بررسی کن |
| ps / PID / procfs ناسازگار | محدودیت محیط است؛ ps ساختگی یا حذف ownership راه‌حل نیست؛ builtins قابل‌اجرا را ادامه بده |
| JavaScript worker ناموفق | لاگ و دلیل actual process ownership/heap/dependency را بخوان؛ نتیجهٔ partial را کامل ننام |
| Flutter شناسایی شد | به معنی بازسازی کامل کلاس‌ها و سورس Dart نیست |
| apkanalyzer/ADB/SDK پیدا نشد | از SDK manifest و route مناسب استفاده کن؛ خود Skill دستگاه و SDK آماده ایجاد نمی‌کند |
| emulator یا ADB در shell دیگر دیده نمی‌شود | session/namespace را بررسی و همان PTY مالک را ادامه بده؛ دستگاه جدید نساز |
| Limrun وصل نیست یا اعتبار کم است | احراز هویت امن و هزینهٔ جاری را بررسی؛ حساب یا بودجهٔ فرضی نساز؛ فقط دستگاه متعلق به این task را حذف کن |
| Artemis مدل ندارد | مدل همین چت credential خارجی نیست؛ کار static یا agent-device آماده را ادامه بده |
| Ghidra/IDA/Hopper/JEB نیست | همان provider موردنیاز را با نصب و entitlement واقعی بررسی کن؛ REA core آن را نصب نکرده است |
| Headroom هزینهٔ همین چت را کم نکرد | این adapter فقط روی برنامهٔ خارجیِ متعلق به کاربر عمل می‌کند |
| OmniRoute health خوب و inference بد | provider auth، expiry و model permission را جدا بررسی کن؛ paid fallback یا spoof ممنوع |
| MCP ابزارها در چت دیده نمی‌شوند | یک فایل config یا handshake محلی به‌معنی ثبت ابزار در نشست hosted نیست؛ CLI یا اتصال پشتیبانی‌شده را آزمون کن |
| push خطای 422 aggregate می‌دهد | هر push فقط یک Skill را تغییر دهد |
| push خطای 409 busy یا 503 می‌دهد | refs را بخوان؛ وضعیت نامطمئن را saved ننام؛ force/duplicate creation انجام نده |

ثبت اسکیل یا prompt آن را daemon دائمی نمی‌کند. دسترسی شبکه، GPU، KVM، سخت‌افزار، حساب و مدل واقعی باید در میزبان مقصد برقرار باشد. تست‌های تاریخی در payload منبع شناخت محدودیت‌اند. TEST_REPORT.json فقط آزمون‌های بستهٔ انتقال را گواهی می‌کند؛ نه آزمون تمام برنامه‌های کاربر و نه تمام ابزارهای external.
