---
name: medistock-release
description: آماده‌سازی کاندیدای انتشار، ممیزی manifest و راستی‌آزمایی پس از انتشار.
---

[فهرست نسخهٔ ۰٫۴٫۰](../../../docs/RELEASE_MANIFEST_0.4.0.txt) مبنای تاریخی ۸۸ مسیری است. برای نسخهٔ مجاز بعدی، فهرست صریح نامزد را با محتوای واقعی و نام‌های tracked/untracked بررسی کن. در `data/` تنها `.gitkeep` عمومی است. تنظیمات ماشین، کلیدها، حساب، گزارش خصوصی، cache و پشتیبان باید بیرون آرشیو بمانند. ignore جای بازرسی manifest و محتوای blob را نمی‌گیرد.

کاندیدا را در پوشهٔ خالی از همان مسیرهای بازبینی‌شده بساز. دو suite، migration و بررسی حریم خصوصی را همان‌جا اجرا کن. برای یک انتشار مجاز، tree کاندیدا، آرشیو commit و tree ادغام‌شده باید یکسان باشند. قبل از هر عملیات انتشار اختیار مشخص مالک را بررسی کن. پس از انتشار، از راه فقط‌خواندنی main، تگ peeled، وضعیت release و فهرست آرشیو را تطبیق بده. مجوز انتشار قبلی به نسخهٔ بعد منتقل نمی‌شود.

Before each future publication complete the dedicated independent audit under [decision D21](../../../docs/DECISIONS.md). Use a fresh review context with the candidate source and diff. Record severity, path, evidence, confirmed or hypothetical status and reproduction where feasible. Fix blockers, repeat affected checks and review the resulting candidate. Include ignored private lesson material in the exclusion check. Record the reviewer's independence and limitations.
