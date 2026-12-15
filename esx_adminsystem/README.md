# Persian Vice Admin 1.1.2

این نسخه، سیستم اصلی `esx_adminsystem` و منوی `esx_adminmenu` را در یک ری‌سورس FiveM ادغام می‌کند. سیستم اصلی مبنای رتبه‌ها، دستورات و لاگ‌هاست.

## نصب

1. فقط پوشهٔ `esx_adminsystem` را در `resources` قرار دهید. نام پوشه را تغییر ندهید.
2. `oxmysql` و `ox_lib` را نصب و قبل از این ری‌سورس اجرا کنید. `es_extended` اختیاری است؛ برای شروع یا استفاده از منو و `addadmin` لازم نیست.
3. `esx_adminmenu` قدیمی را از `server.cfg` حذف کنید و نسخهٔ مستقل آن را اجرا نکنید.
4. در `server.cfg`، قبل از `ensure esx_adminsystem` این ACEها را اضافه کنید تا ری‌سورس بتواند دسترسی دستورات و گروه‌های رتبه را ثبت کند:

```cfg
add_ace resource.esx_adminsystem command.add_ace allow
add_ace resource.esx_adminsystem command.add_principal allow
add_ace resource.esx_adminsystem command.remove_principal allow
ensure oxmysql
ensure ox_lib
ensure esx_adminsystem
```

اگر پوشه را با نام `aa` نگه می‌دارید، در هر سه ACE و در `ensure` از `aa` استفاده کنید؛ دو نسخهٔ هم‌زمان اجرا نکنید. اگر ESX دارید، می‌توانید آن را قبل از `esx_adminsystem` اجرا کنید؛ حذف آن لازم نیست.

5. برای اسکرین‌شات اختیاری، `screencapture` یا `screenshot-basic` را قبل از این ری‌سورس اجرا کنید. نبود آن مانع شروع پنل نمی‌شود.
6. `addDonationCar` فقط در صورت اجرای اختیاری `h-vshop` کار می‌کند؛ اگر پلاک داده نشود و `esx_vehicleshop` موجود باشد، از آن برای تولید پلاک استفاده می‌شود.
7. ری‌سورس را ری‌استارت کنید. جداول به‌صورت خودکار ساخته می‌شوند. برای نصب دستی/جدید، `sql/adminmenu.sql` موجود است؛ برای ارتقا از نسخهٔ قدیمی، ابتدا بکاپ بگیرید.

## دستورات

- `/aa`: روشن/خاموش کردن وضعیت ادمین؛ فقط استاف می‌تواند استفاده کند. هنگام ورود، وضعیت پیش‌فرض خاموش است.
- `/amenu` یا `F9`: پنل اصلی؛ `DELETE` هم برای سازگاری حفظ شده است.
- `/amenuquick` یا `F10`: منوی سریع.
- `/adminmenu`: نام مستعار پنل اصلی.
- دسترسی پنل اصلی و منوی سریع از رتبهٔ `director` (شامل خود رتبه) به بالا است. در حالت خاموش، تگ ادمین و گادمود غیرفعال‌اند و دستورات ادمین و منو کار نمی‌کنند. استاف پایین‌تر از `director` می‌تواند `/aa` و دستورات مجاز رتبهٔ خودش را در حالت روشن استفاده کند، اما منو ندارد. دستورات عمومی مثل `/clear` بدون محدودیت باقی می‌مانند.
- دستورات سیستم اصلی مثل `/addadmin`، `/noclip`، `/goto`، `/bring`، `/heal` و سایر دستورات حفظ شده‌اند. `/fix` یا `/repair` بدون ID خودرؤ خود ادمین را تعمیر می‌کند؛ ID اختیاری برای هدف دیگر است و کنسول باید ID بدهد. `/kick ID reason` برای دلیل چندکلمه‌ای هم پشتیبانی دارد.
- در کنسول سرور (بدون `/`) برای اولین ادمین: `addadmin 3 founder`. عدد باید ID بازیکن آنلاین باشد؛ رتبه‌هایی مثل `founder`، `director` و `admin` قابل استفاده‌اند. بدون ESX، رتبه در KVP ری‌سورس بر اساس `license` یا شناسهٔ پایدار دیگر ذخیره می‌شود و پس از ری‌استارت حفظ می‌شود. رتبه‌های تنظیم‌شده در `Config.Menu.AdminIdentifiers` یا ACE هم قابل استفاده‌اند.

## تنظیمات اصلی

فقط `config.lua` را ویرایش کنید. `Config.GroupHierarchy` و `Config.AllowedSetGroups` مبنای رتبه‌ها هستند؛ `Config.Menu` برای تنظیمات منو است. رتبه‌های قدیمی مثل `developer`، `management` و `owner` به رتبه‌های اصلی نگاشت می‌شوند. اگر `Config.Menu.AdminDutyCheck` سفارشی تعریف کنید، فقط می‌تواند دسترسی منو را بیشتر محدود کند؛ نمی‌تواند وضعیت خاموش را دور بزند.

- `Config.OwnerIdentifiers`: اگر خالی باشد، تمام اعضای رتبهٔ `founder` می‌توانند `/addadmin` را اجرا کنند. برای محدودسازی، شناسه‌های مجاز را اضافه کنید.
- `Config.Menu.AdminIdentifiers`: شناسه‌های صریح برای استاف؛ مثال: `['license:...'] = 'founder'`.
- `Config.Menu.PermissionOverrides`: دسترسی‌های اختیاری برای رتبه‌های استاف موجود؛ مثال: `['helper'] = { ban = true }`. در عملیات آنلاین kick/ban/warn، استاف پایین‌تر نمی‌تواند استاف هم‌رتبه یا بالاتر را هدف بگیرد؛ رتبهٔ founder می‌تواند استاف دیگر را مدیریت کند.
- `Config.Menu.HexPermissions`: دسترسی‌های اختیاری بر اساس شناسهٔ استاف.
- `Config.Menu.EnabledSections`: نمایش یا مخفی‌کردن بخش‌های پنل.
- `Config.Menu.BanDurations`: مدت‌های بن در پنل.
- `Config.Menu.NotificationSystem`: `nui`، `esx` یا `ox_lib`.
- `Config.Menu.PlayerInfoFields`: فیلدهای پروفایل؛ `phone` و `playtime` پیش‌فرض خاموش‌اند. اگر ستون یا جدول سفارشی دارید، `PhoneNumberTable/Column` و `PlaytimeTable/Column` را تنظیم کنید.

## حالت بدون ESX

منو، رتبه‌ها، `/aa`، تگ و گادمود، لیست بازیکنان آنلاین، تلپورت، نیکلِیپ، کیک/بن/اخطار، لاگ و دستورات عمومی بدون ESX کار می‌کنند. عملیات وابسته به داده‌های ESX مثل شغل، حساب‌های پول، خودروهای ثبت‌شده در دیتابیس و مدیریت آفلاین بازیکنان ESX در حالت مستقل غیرفعال‌اند؛ اگر موجود باشد، `ox_inventory` برای عملیات موجودی قابل استفاده است.

## Discord و Steam

توکن‌ها در فایل‌ها قرار داده نشده‌اند. در `server.cfg` می‌توانید این convarها را تنظیم کنید:

```cfg
set esx_adminsystem_webhook ""
set esx_adminsystem_log_webhook ""
set esx_adminsystem_goto_webhook ""
set esx_adminsystem_bring_webhook ""
set esx_adminsystem_steam_key ""
```

برای لاگ دسته‌ای منو، `Config.Menu.CategoryWebhooks` را تنظیم کنید یا convarهای `esx_adminsystem_moderation_webhook`، `esx_adminsystem_management_webhook`، `esx_adminsystem_playerstate_webhook`، `esx_adminsystem_vehicle_webhook`، `esx_adminsystem_system_webhook` و `esx_adminsystem_spectate_webhook` را تعیین کنید. اگر مقدار آن خالی باشد، وب‌هوک اصلی استفاده می‌شود. آواتار Steam اختیاری است.

**مهم:** وب‌هوک‌های Discord موجود در تاریخچهٔ قبلی ریپو باید در Discord تعویض/ابطال شوند؛ حذف آن‌ها از نسخهٔ جدید، تاریخچهٔ قبلی را پاک نمی‌کند.

## دیتابیس و لاگ‌ها

- `admin_bans`: بن‌های منو؛ زمان انقضا Unix seconds است. مهاجرت، مقادیر قدیمی DATETIME و millisecond را تبدیل می‌کند.
- `admin_warnings`: اخطارها.
- `admin_logs`: عملیات منو.
- `prp_admin_logs`: لاگ سیستم اصلی؛ عملیات منو نیز در آن ثبت می‌شوند، اما در نمایش پنل تکرار نمی‌شوند.
- `admin_duty_sessions`: زمان واقعی روشن بودن وضعیت ادمین با `/aa`؛ بستن پنل وضعیت را خاموش نمی‌کند.

جداول قدیمی حذف نمی‌شوند. قبل از ارتقا بکاپ بگیرید. `sql/adminmenu.sql` برای نصب دستی است؛ مهاجرت جدول‌های موجود در زمان شروع انجام می‌شود.

## عیب‌یابی شروع ری‌سورس

- هشدار `already registered, overriding command`: این نسخه دستورات ادمین را مستقیماً در FiveM ثبت می‌کند و دیگر `ESX.RegisterCommand` را برای بازنویسی دستورات فراخوانی نمی‌کند. اگر هشدار برای همین نام‌ها هنوز دیده می‌شود، بررسی کنید که `aa` و `esx_adminsystem` یا یک اسکریپت ادمین دیگر هم‌زمان اجرا نشده باشند.
- هشدار `html/components/*/*.css`: مسیرهای `html/components/adminpanel/index.css` و `html/components/quickmenu/index.css` اکنون صریح ثبت شده‌اند. اگر فایل‌ها در سرور موجود نیستند، کل پوشهٔ ری‌سورس را از ZIP جدید جایگزین کنید؛ فقط `fxmanifest.lua` را کپی نکنید.
- اگر `es_extended` اختیاری ری‌استارت شود، دستورات ادمین پس از شروع دوبارهٔ آن خودکار ثبت می‌شوند. اگر ادمین را برای همیشه متوقف کردید و می‌خواهید دستورات پیش‌فرض ESX برگردند، `es_extended` را هم ری‌استارت کنید. نبود ESX باعث خطای `Framework.GetGroup` نمی‌شود.

## تست‌ها

تست‌ها در پوشهٔ `tests` در ریشهٔ ریپو قرار دارند. آن‌ها syntax Lua، رتبه‌ها، دسترسی‌ها، بن/اخطار، spectate، اسکرین‌شات، تداخل دستورات و فایل‌های NUI را بررسی می‌کنند. برای اجرای واقعی FiveM/ESX و دیتابیس، سرور بازی لازم است؛ تست‌ها جایگزین تست روی سرور نیستند.
