# Persian Vice Admin

دو سورس در یک ری‌سورس FiveM ادغام شده‌اند: **`esx_adminsystem` مبنا است** و `esx_adminmenu` دیگر به‌صورت مستقل اجرا نمی‌شود.

- [فایل‌های ری‌سورس](esx_adminsystem/)
- [راهنمای نصب و تنظیمات](esx_adminsystem/README.md)
- [دانلود ZIP از همین برنچ](https://github.com/callamir56/super-duper-pancake/archive/refs/heads/arena/8a7f536c-super-duper-pancake.zip)
- [ریلیزهای GitHub](https://github.com/callamir56/super-duper-pancake/releases)

## شروع سریع

1. پوشهٔ `esx_adminsystem` را داخل `resources` قرار دهید.
2. `oxmysql` و `ox_lib` را قبل از آن اجرا کنید. `es_extended` اختیاری است؛ بدون آن هم ری‌سورس و منو اجرا می‌شوند.
3. در `server.cfg` فقط `ensure esx_adminsystem` را اضافه کنید؛ `esx_adminmenu` را حذف یا غیرفعال کنید. برای دسترسی رتبه‌ها و مدیریت گروه‌ها، ACEهای زیر را هم اضافه کنید (اگر نام پوشه را به `aa` تغییر داده‌اید، در ACEها هم `aa` بنویسید):

```cfg
add_ace resource.esx_adminsystem command.add_ace allow
add_ace resource.esx_adminsystem command.add_principal allow
add_ace resource.esx_adminsystem command.remove_principal allow
```
4. در بازی: `/aa` برای روشن/خاموش کردن وضعیت ادمین؛ سپس `F9` یا `/amenu` برای پنل اصلی و `F10` یا `/amenuquick` برای منوی سریع. دسترسی منو از رتبهٔ `director` به بالا است؛ `DELETE` هم برای سازگاری حفظ شده است.
5. برای اولین ادمین، در کنسول سرور وقتی بازیکن آنلاین است: `addadmin ID founder` (مثلاً `addadmin 3 founder`). در حالت بدون ESX، رتبه با شناسهٔ پایدار بازیکن در KVP ری‌سورس ذخیره می‌شود و پس از ری‌استارت حفظ می‌شود.

جدول‌ها و مهاجرت بن‌ها هنگام شروع ری‌سورس ساخته/به‌روز می‌شوند. قبل از ارتقا، از دیتابیس بکاپ بگیرید. برای نصب دستی، `esx_adminsystem/sql/adminmenu.sql` هم موجود است.

> امنیت: وب‌هوک‌های Discord که در تاریخچهٔ قبلی ریپو قرار داشتند باید در Discord تعویض/ابطال شوند. نسخهٔ جدید توکن را از کانفیگ نمی‌خواند؛ از convarهای `esx_adminsystem_*` استفاده می‌کند.

## Tests

```bash
python -m pip install -r tests/requirements.txt
python -m unittest discover -s tests -v
node --check esx_adminsystem/html/index.js
node --check esx_adminsystem/html/utils/postNui.js
```

Optional NUI browser/DOM smoke test:

```bash
npm install --prefix /tmp/esx-admin-tests jsdom@26
NODE_PATH=/tmp/esx-admin-tests/node_modules node tests/ui_smoke.cjs
```
