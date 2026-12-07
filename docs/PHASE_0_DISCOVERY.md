# فاز صفر — شناسایی معماری Rubika 4.0.5

تاریخ بررسی: 2026-12-08  
مخزن: robobot-library/rubika  
شاخه‌ی این گزارش: backend/phase-0-discovery  
مبنای بررسی: شاخه‌ی main، commit bd95f659acebf22ded4854784627828094197f84  
APK: files/Rubika_4_0_5.apk

## 1) نتیجه‌ی اجرایی

مخزن فعلی هنوز بک‌اند Go یا پیاده‌سازی سرور ندارد. این مخزن یک محیط تحلیل APK است: APK روبیکا، workflow دانلود، workflow تحلیل ایستا، اسکریپت استخراج اطلاعات و گزارش خروجی.

مهم‌ترین بخش‌های قابل پیگیری در نسخه‌ی فعلی:

- ir.aaap.messengercore.model.api — تعداد 326 فایل
- ir.aaap.messengercore.model — تعداد 124 فایل
- org.rbmain.tgnet — تعداد 1229 فایل
- org.rbmain.messenger — تعداد 222 فایل
- ir.appp.rubinonew.model.api — تعداد 147 فایل

این‌ها سرنخ‌های ساختاری‌اند، نه اثبات اینکه هر کدام مستقیماً مسئول ورود هستند. کلاس‌ها و مسیرهای واقعی ورود باید از کد دیکامپایل‌شده و رفتار درخواست‌ها تأیید شوند.

**تصمیم فاز صفر:** فعلاً endpoint، نام فیلد، header یا پاسخ لاگین را حدس نمی‌زنیم. قرارداد سیمی باید از شواهد کد و تست کنترل‌شده استخراج شود.

## 2) مشخصات APK

بر اساس analysis/README.md و analysis/rubika_static_analysis.json:

| مورد | مقدار |
|---|---|
| نسخه‌ی نام‌گذاری‌شده | Rubika 4.0.5 |
| اندازه | 85,099,986 بایت |
| SHA-256 | 6bd45a77c6ed6316d1248487143250ec796f6dca35c63800e3f7af77e2aba268 |
| package | app.rbmain.a |
| ورودی‌های DEX | 6 فایل، از classes.dex تا classes6.dex |
| کتابخانه‌ی native | libtmessages.38.so برای arm64-v8a، armeabi-v7a، x86 و x86_64 |
| فایل‌های متنی اسکن‌شده | 65,722 |

در Manifest کلاس‌هایی مانند org.rbmain.ui.IntroActivity و سرویس org.rbmain.messenger.AuthenticatorService دیده می‌شوند. وجود این کلاس‌ها به‌تنهایی مسیر HTTP ورود را مشخص نمی‌کند.

## 3) نقشه‌ی اولیه‌ی ماژول‌ها

| بسته | تعداد فایل گزارش‌شده | اولویت بررسی |
|---|---:|---|
| ir.aaap.messengercore.model.api | 326 | بسیار بالا؛ مدل‌های API |
| ir.aaap.messengercore.model | 124 | بالا؛ مدل‌های داده |
| org.rbmain.tgnet | 1,229 | بالا؛ لایه‌ی شبکه/پروتکل |
| org.rbmain.messenger | 222 | بالا؛ چرخه‌ی عمر حساب و پیام‌رسان |
| ir.appp.rubinonew.model.api | 147 | متوسط؛ API بخش روبینو |
| org.rbmain.p027ui و زیرشاخه‌ها | چند صد | متوسط؛ UI و نقاط شروع جریان‌ها |

گزارش وابستگی‌ها این خانواده‌ها را هم شناسایی کرده است:

- OkHttp و Retrofit
- Protocol Buffers
- WebSocket
- gRPC
- Firebase

این ترکیب می‌تواند به معنی چند مسیر انتقال/سریال‌سازی متفاوت برای بخش‌های مختلف برنامه باشد. تا زمان بررسی کلاس‌های درخواست و پاسخ، نباید فرض کنیم تمام APIها JSON یا همگی REST هستند.

## 4) سرنخ‌های شبکه

### Base URL candidates استخراج‌شده

اسکریپت فعلی این سه مقدار را در بخش base URL candidates ثبت کرده است:

- https://messenger.rbmain.org/
- https://messenger.rubika.ir/
- https://rubika.ir/embed

در بخش URL references همچنین میزبان‌هایی مانند موارد زیر دیده شده‌اند:

- messengerg2c1.iranlms.ir و messengerg2c3.iranlms.ir تا messengerg2c10.iranlms.ir
- home1.iranlms.ir تا home4.iranlms.ir
- servicesbase*.iranlms.ir
- as.iranlms.ir/api/v1.0/
- میزبان‌های جداگانه‌ی Rubino، VOD، کیف پول، پرداخت و IPTV

این‌ها فقط رشته‌ها و ارجاع‌های استاتیک در APK هستند. گزارش ثابت نمی‌کند که همه‌ی آن‌ها در هر اجرا فعال‌اند، برای ورود مصرف می‌شوند یا مقصد نهایی درخواست‌اند. همچنین ممکن است بعضی میزبان‌ها مربوط به رسانه، تبلیغات، وب‌نما یا قابلیت‌های جانبی باشند.

### annotationهای متد HTTP که اسکریپت فعلی تشخیص داده

- POST ./
- POST getClubInfo
- POST getEPGListTV
- POST getEPGPageTV
- POST getList
- POST getObject
- POST getStreamUrlV
- POST viewStream

این فهرست برای تعیین قرارداد ورود کافی نیست و تعدادی از مسیرهای شناسایی‌شده ظاهراً به قابلیت‌های محتوایی/VOD مربوط‌اند. احتمالاً بخشی از پروتکل پیام‌رسان از طریق سازوکارهایی غیر از annotationهای Retrofit ساخته می‌شود.

## 5) وضعیت GitHub Actions

### دانلود APK

فایل .github/workflows/download-rubika.yml APK را از CDN دریافت می‌کند، اعتبار ZIP/APK را بررسی می‌کند، آن را در مخزن قرار می‌دهد و Release خصوصی rubika-4.0.5 می‌سازد.

آخرین اجرای مشاهده‌شده در 2026-12-06 با run number 9 موفق بوده است:
https://github.com/robobot-library/rubika/actions/runs/47710143467

### تحلیل استاتیک

فایل .github/workflows/analyze-rubika.yml با Java 17، JADX و Apktool فایل را باز و کد را دیکامپایل می‌کند؛ سپس tools/analyze_rubika.py را اجرا کرده و دو گزارش را منتشر می‌کند.

آخرین اجرای مشاهده‌شده در 2026-12-06 با run number 4 موفق گزارش شده است:
https://github.com/robobot-library/rubika/actions/runs/47710143449

در لاگ همین اجرا چند ایراد کیفیت/CI وجود دارد:

1. فایل JSON تحلیل حدود 50.07 MB شده و از حد پیشنهادی 50 MB برای فایل‌های GitHub عبور کرده است.
2. README تحلیل حدود 7 MB است و append کامل آن به GITHUB_STEP_SUMMARY از سقف 1 MB عبور کرده؛ لاگ خطای summary ثبت کرده، با این حال job و artifact در نهایت موفق/آپلود شده‌اند.
3. artifact فعلی فقط پوشه‌ی analysis/ را نگه می‌دارد؛ سورس دیکامپایل‌شده‌ی JADX در artifact ذخیره نشده است. در نتیجه از گزارش فعلی می‌توان مسیر فایل‌ها را شناخت، اما متن کلاس‌های ورود و مدل‌های request/response در دسترس artifact نیست.
4. نسخه‌ی JADX و Apktool در هر اجرا از release آخر دریافت می‌شود؛ برای بازتولیدپذیری باید نسخه‌ها pin و checksum آن‌ها ثبت شود.
5. workflow دانلود SHA-256 را چاپ می‌کند، اما مقدار مورد انتظار ثابتی را برای نسخه‌ی موردنظر مقایسه نمی‌کند.

## 6) محدودیت مهم گزارش فعلی

در tools/analyze_rubika.py الگوی DOMAIN_RE روی متن تمام فایل‌های Java/Kotlin/XML و غیره اجرا می‌شود. در نتیجه مقادیر بی‌ربطی مثل 0.addfromallstickers و viewobjectattr.button به‌عنوان hostname ثبت شده‌اند. README خروجی حدود 221 هزار خط دارد و بخش بزرگی از آن نویز است.

بنابراین:
- بخش URLهای کامل و base URL candidates ارزش بررسی اولیه دارد، اما هنوز نیاز به تأیید کد/ترافیک دارد.
- فهرست Server domains and hostnames فعلی نباید به‌عنوان فهرست دامنه‌های معتبر تلقی شود.
- تعداد annotationهای API معیار کاملی برای پوشش پروتکل نیست.

## 7) برنامه‌ی مرحله‌ی بعد: استخراج دقیق قرارداد ورود

قبل از نوشتن endpointهای ورود، اجرای تحلیل هدفمند روی این محدوده‌ها لازم است:

1. کلاس‌های آغاز جریان حساب در org.rbmain.ui و org.rbmain.messenger.
2. request/response modelهای مرتبط در ir.aaap.messengercore.model.api و ir.aaap.messengercore.model.
3. کد ارسال و دریافت درخواست در org.rbmain.tgnet و هر transport اختصاصی دیگر.
4. serializerها، enumهای خطا، headerها و مسیریابی سرور.

خروجی مرحله‌ی بررسی باید برای هر عملیات ورود یک جدول قابل آزمایش بسازد:

| مرحله | مواردی که باید ثبت/تأیید شوند |
|---|---|
| درخواست کد | method، path، content-type، headerها، فیلدهای ورودی و پاسخ |
| تأیید کد | مدل درخواست، پاسخ، error codeها و شرایط انقضا |
| ایجاد session | شناسه‌ها و ساختار session؛ بدون ثبت مقدار واقعی token |
| بازیابی session | نیازمندی‌های دستگاه، refresh و رفتار خطا |
| خطاها | قالب خطا، retry، محدودیت نرخ و پیام قابل نمایش به کلاینت |

تست عملی باید با دستگاه/کلاینت آزمایشی و حسابی که مجاز به استفاده از آن هستیم انجام شود. نمونه‌های ذخیره‌شده باید شماره تلفن، کد یک‌بارمصرف، token، cookie و شناسه‌های خصوصی را حذف یا ماسک کنند.

## 8) معماری پیشنهادی Go پس از تأیید قرارداد

    backend/
      go.mod
      cmd/server/main.go
      internal/config/
      internal/httpapi/
      internal/auth/
      internal/protocol/
      internal/session/
      internal/store/
      internal/observability/
      tests/fixtures/
      tests/contract/

تقسیم مسئولیت:

- httpapi: پذیرش دقیق routeها، status codeها و headerهای مورد انتظار کلاینت.
- protocol: encode/decode و سازگاری JSON/Protobuf یا قالب واقعی تأییدشده.
- auth: state machine ورود، تأیید و پایان session.
- session: ساختار و چرخه‌ی عمر session.
- store: ذخیره‌سازی امن داده‌های حساب و session.
- tests/contract: fixtureهای پاک‌سازی‌شده برای تطبیق byte-level و schema-level.

هیچ path یا schemaای تا زمان مشاهده‌ی شواهد قطعی در این ساختار hard-code نمی‌شود.

## 9) محدوده‌ی سازگاری و امنیت

هدف پیاده‌سازی، یک سرویس مستقل برای کلاینتی است که مالک آن هستیم یا مجوز تغییر و اتصالش را داریم. جریان ورود باید برای حساب‌های آزمایشی/مجاز و روی backend تحت کنترل خودمان طراحی شود. لاگ‌کردن یا جمع‌آوری کدهای یک‌بارمصرف، tokenها یا cookieهای کاربران دیگر، یا جعل سرویس رسمی برای دریافت اعتبارنامه‌ها، بخشی از این پروژه نیست.

## 10) معیار پایان فاز صفر

- [x] تعیین مخزن، شاخه‌ی مبنا و وضعیت دسترسی
- [x] شناسایی APK و package اصلی
- [x] ترسیم بسته‌های اصلی و کتابخانه‌های شبکه
- [x] استخراج سرنخ‌های URL و API annotationها
- [x] بررسی دو workflow و آخرین runهای GitHub Actions
- [x] ثبت محدودیت‌ها و ایرادهای گزارش فعلی
- [ ] استخراج کلاس‌های واقعی ورود و مدل‌های request/response — مرحله‌ی بعد
- [ ] تأیید پروتکل با fixture و کلاینت آزمایشی — مرحله‌ی بعد
