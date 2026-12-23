# Project status

## 2026-12-23 · v0.5.0 local release candidate

**PASS WITH LIMITATIONS · CONDITIONAL GO.** The independent D21 review and remediation are complete. All ten confirmed findings were resolved. The final implementation passed 186 CLI and 89 Django tests. The [release checklist](PACKAGE4_READINESS.md#release-decision) records remaining owner decisions. [Browser evidence](FRONTEND.md#release-verification) includes both Chromium browsers and a separate 200% zoom check. The candidate is local and v0.4.0 remains the published baseline.

## 2026-12-22 · Package 3 ready for owner review

Engineering verdict **PASS WITH LIMITATIONS**. The owner accepted Packages 1 and 2 with limitations and designated the unified instruction as the Package 3 baseline. The application now supports eleven languages, bounded Solar Hijri and Umm al-Qura dates, explicit local receipt entry and an updated operational workspace. The isolated application passed 186 CLI and 80 Django tests, 266 distinct cases. Chrome covered 1,309 route, language and width combinations plus 77 sign-in checks. All seven synthetic movements reconciled and six protected hashes matched.

The [implementation evidence](FRONTEND.md#package-3-operational-review) records calendar boundaries, timings and browser limitations. Native terminology, spoken assistive technology, physical devices, native browser zoom, Firefox and WebKit remain open. The [Package 4 handoff](PACKAGE4_READINESS.md) prepares a fresh review. Owner disposition and separate D21 review are pending. The published version remains v0.4.0.

## 2026-12-21 · Package 2 ready for owner review

Engineering verdict **PASS WITH LIMITATIONS**. Task 14D and 14E now cover the database-backed workspace and authorized operational writes. The final isolated candidate passed 186 CLI and 68 Django tests (254 total, 13 additional Django tests since Package 1). Chrome completed the two-tab workflow, 112 layout checks and database reconciliation with exit 0. Six protected file hashes matched the original baseline. The [operational review](FRONTEND.md#package-2-operational-review) records measurements and scope. The next decision is owner review of Package 2 and authorization of Package 3. The published version is v0.4.0.

## 2026-12-20 · Task 14C.1

The visual refinement is ready for owner review with an engineering verdict of **PASS WITH LIMITATIONS**. Final verification passed 186 CLI and 55 Django tests and 84 browser combinations across login and dashboard. The [frontend review](FRONTEND.md#task-14c1-final-review--2026-12-20) records precision, accessibility, performance and device limits. The published version remains v0.4.0. Package 2 awaits a separate owner decision.

## ۲۰۲۶-۱۲-۱۹ · v0.5.0 Package 1

ماتریس نیازمندی‌ها، نمونهٔ تعاملی با دادهٔ ساختگی و زیرساخت Django برای بازبینی مالک آماده‌اند. نتیجهٔ 14A–C **PASS WITH LIMITATIONS** است. [تحویل جاری](HANDOFF.md) شواهد، محدودیت‌ها و اقدام بعدی را ثبت می‌کند. نسخهٔ منتشرشده v0.4.0 است.

## Task 12H · ۲۰۲۶-۱۲-۱۹

Task 12 با ادغام PR #11 و رأی مالک **PASS WITH LIMITATIONS** بسته شد. نسخهٔ منتشرشده همچنان v0.4.0 است. محدودیت‌های اثبات‌نشده و نقطهٔ شروع برنامه‌ریزی Task 14 در [تحویل جلسه](HANDOFF.md) آمده‌اند. تصمیم ممیزی v0.5.0 در [D21](DECISIONS.md) ثبت شده است.

The v0.3.0 CLI is released. D1–D7 are complete for the v0.4.0 development-stage release. Local Windows validation covered empty setup, schema upgrade, synthetic backup restoration, authorization and exact stock reports. The owner authorized the GitHub release workflow in Task 11. See the [release notes](RELEASE_NOTES_0.4.0.md) and [handoff](HANDOFF.md).

## Task 12G · 2026-12-18

The owner accepted the documented Task 12F limitations for Git integration. See the [handoff](HANDOFF.md) for the four owner-reported outcomes and scope of approval. REV-02 has dated owner approval under D20. Isolation checks in 12F passed 186 CLI and 45 Django tests.


## ۲۰۲۶-۱۲-۱۹ · اختیار توسعه

پروتکل [D23](DECISIONS.md) در دستورهای پروژه ثبت شد. Package 1 در انتظار بازبینی مالک است. تنظیم پایدار بررسی خودکار در سطح پروژه به اقدام اختیاری مالک وابسته است.
