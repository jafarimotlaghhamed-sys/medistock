---
name: medistock-verify
description: اجرای دروازه‌های کیفیت و سنجش شواهد یک کار یا تغییر مهارت.
---

پیش از ویرایش، نتیجهٔ قابل مشاهده، fixture، حالت شکست و فرمان داوری را بنویس. برای هر معیار نتیجهٔ واقعی، شناسهٔ نسخه و فرمان یا شاهد بازبینی مستقل را ثبت کن. قالب ثبت ارزیابی در [راهنمای عامل](../../../docs/AGENT_HARNESS.md) است.

هنگام ارزیابی کامل برنامه، در کپی جدا با Python محیط پروژه و کلید موقت، `python -m pytest -q` و `python manage.py test` را اجرا کن. برای بررسی انتشار از دیتابیس ساختگی خالی `migrate`، سپس `check`، `migrate --check`، `makemigrations --check --dry-run` و `python -m pip check` استفاده کن. رگرسیون مرزی و ورود از مسیر واقعی کاربر را در کنار پوشش واحد بسنج.

بر حسب اثر تغییر، شواهد مجوز/CSRF، reconciliation، مرورگر یا `python -m benchmarks.inventory` را اضافه کن. مقایسهٔ کارایی به fixture، محیط و چند تکرار یکسان نیاز دارد. نگهداشت‌پذیری، وابستگی جدید، محتوای فایل‌های جدید و خصوصی، پیوندها، `git diff --check` و diff ایندکس را مرور کن. معیار بی‌شاهد را باز بگذار. مبنای نسخهٔ ۰٫۴٫۰ برابر ۱۸۶ آزمون CLI و ۴۵ آزمون Django است.

Match gates to the change. For an ordinary documentation edit, check wording, references and diff. Run both complete application suites for a release, a baseline validation or a request that requires them. Before closing, check evidence, scope, duplicates, contradictions and owner approval in the [lesson workflow](../../../docs/AGENT_HARNESS.md#controlled-learning). Record a candidate or explain that existing knowledge covers the result.
