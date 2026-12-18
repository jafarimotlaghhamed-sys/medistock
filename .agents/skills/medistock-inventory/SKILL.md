---
name: medistock-inventory
description: بررسی تغییر در تخصیص FEFO، ماندهٔ بچ و دفتر گردش موجودی.
---

[معماری](../../../docs/ARCHITECTURE.md) و مسیر فراخوانی در `inventory/services.py` یا `src/database.py` را با آزمون همان مسیر تطبیق بده. قلم شامل شناسه، نام و حداقل است. مانده و انقضا متعلق به بچ است و یکتایی lot درون هر قلم تعریف می‌شود.

روی دادهٔ ساختگی، دیروز، امروز و فردای تاریخ کسب‌وکار را جدا کن. امروز برداشت مسدود و امحا مجاز است. برای FEFO ترتیب انقضا سپس شناسهٔ بچ، تساوی تاریخ و عبور از صفحهٔ ۱۲۸تایی را بسنج. قلم بدون بچ، مرز حداقل و مجموع چند بچ فراتر از ۲⁶³−۱ را با عدد صحیح دقیق در یک تصویر سازگار بررسی کن.

Retrieve INV-02 and INV-03 in the harness guide. A failed second ledger post rolls back the entire allocation. With two competing six-unit issues against ten valid units, one commits, the other is refused and four units remain. SQLite serializes writers at the outer IMMEDIATE transaction. برای وب، مجوز و actor جاری را داخل تراکنش بررسی کن. پس از بازگشایی، ماندهٔ نهایی و غیرمنفی‌بودن مانده‌های میانی را با دفتر تطبیق بده. پوشش جلوگیری از UPDATE، DELETE و جایگزینی هویت گردش را در [آزمون حسابرسی](../../../inventory/test_audit.py) پیدا کن.
