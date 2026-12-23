---
name: medistock-context
description: بازیابی کار قطع‌شده و ثبت checkpoint، درس مستند و تحویل قابل ادامه.
---

از [تحویل](../../../docs/HANDOFF.md)، وضعیت، زمینه و `git status --short --branch` شروع کن. شاخه و SHA جاری، تغییرات ثبت‌نشده و اثر آخرین فرمان را با checkpoint مقایسه کن. عنوان یا خط مرتبط گزارش خصوصی را با `rg -n` پیدا کن و فقط همان بخش را بخوان.

پیش از وقفه یا فشرده‌سازی در مرز مرحله، هدف و محدوده، SHA، فایل‌های لمس‌شده (از جمله خصوصی)، نتیجهٔ آزمون و اولین اقدام قابل بررسی را ثبت کن. پس از بازگشت، وجود خروجی موقت، قفل یا عملیات نیمه‌کاره را بررسی کن. پیش از هر تکرارِ دارای اثر، نتیجهٔ واقعی دفعهٔ قبل را مشخص کن. نتیجهٔ وابسته به فایل تغییرکرده را دوباره بسنج.

شکست، بازبینی مستقل، تصحیح مالک یا اندازه‌گیری را طبق [قاعدهٔ ثبت درس](../../../docs/AGENT_HARNESS.md) به یک شاهد وصل کن. پس از بستهٔ مهم یک مدخل انگلیسی به PROJECT_LOG بیفزا و کار باز را در HANDOFF بگذار. تاریخچهٔ خصوصی و گفت‌وگو را به زمینهٔ عمومی منتقل نکن.

At startup, search the lesson index by topic and decision ID. Check the current backend, version and approval before applying a rule. Record significant observations privately by stable ID. At handoff include the learning disposition, open conflicts, the last verified result and the first safe check after interruption. Follow the [controlled learning workflow](../../../docs/AGENT_HARNESS.md#controlled-learning).

Follow the owner’s [Lightweight Reporting Protocol](../../../docs/AGENT_HARNESS.md#lightweight-reporting). Preserve historical entries and read the private report and project log selectively. Keep HANDOFF actionable and concise. Append one consolidated Persian report per meaningful package, usually 15–30 lines. Reference ignored local evidence under build for detailed logs, timings, audit records and screenshots. Preserve material findings and verification depth. D20, D21 and all authorization boundaries remain in force.
