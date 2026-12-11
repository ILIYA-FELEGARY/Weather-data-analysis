# ساخت نسخه ویندوز Weather Analysis

## نکته
این بسته برای Build روی Windows 10/11 نسخه 64-bit آماده شده است. PyInstaller کراس‌کامپایلر نیست؛ فایل EXE ویندوز باید روی ویندوز ساخته شود.

## 1) ساخت EXE
1. پوشه پروژه را روی ویندوز باز کنید.
2. Python 3.11 یا 3.12 نسخه 64-bit را روی سیستم سازنده نصب داشته باشید.
3. روی `build_windows.bat` دوبار کلیک کنید.
4. خروجی در `dist/WeatherAnalysis/WeatherAnalysis.exe` ساخته می‌شود.

## 2) ساخت Installer
1. Inno Setup را روی سیستم سازنده نصب کنید.
2. فایل `installer/WeatherAnalysis.iss` را با Inno Setup Compiler باز کنید.
3. Compile را بزنید.
4. خروجی `installer_output/WeatherAnalysis_Setup.exe` خواهد بود.

## داده‌ها و حریم‌خصوصی
داده‌های شهرها از ابتدا همراه نصب‌کننده نیستند. داده‌های جدید در `%LOCALAPPDATA%\WeatherAnalysis` ذخیره می‌شوند تا برنامه در مسیر Program Files هم اجازه ذخیره‌سازی داشته باشد.

## نیازمندی کاربر نهایی
Python و کتابخانه‌های پایتون لازم نیستند. برای پنجره اختصاصی رابط فعلی، Microsoft Edge باید روی ویندوز موجود باشد. دریافت داده‌های آب‌وهوا و جست‌وجوی شهر به اینترنت نیاز دارد.
