# Emerald Nexus · v0.5.0

The [release verification](#release-verification) covers the current application. Earlier sections retain their original scope, language counts and results.

## Release verification

On 2026-12-23 Chrome 159 passed 1,309 distinct route, locale and width combinations using the [browser matrix](#browser-and-accessibility-evidence), plus 77 sign-in checks. Edge 159 repeated the workflow and 204 combinations across 17 routes, four languages and three widths. Both browsers use Chromium. Each isolated run reconciled the seven movements, exact balances and FEFO order. Requests stayed on loopback or used embedded data. Median sampled DOMContentLoaded end was 25.9 ms in Chrome and 29.35 ms in Edge, with repeat observations on resize. Maximum sampled layout shift was zero.

The final checks included visible focus, dialog return, error and result focus, table roles, labels, reduced motion, theme changes and long localized text. The accessibility tree distinguished four previously ambiguous catalog links in English, Persian and Arabic. Crossing from a Persian receipt to English in another tab required a fresh Gregorian date. The date placeholder measured 6.28:1 in light mode and 7.79:1 in dark mode. The dashboard kept the 16-digit balance on one line in 20 targeted combinations.

Separate headless Chrome profiles at 100% and 200% browser zoom exercised five routes, four languages and two window widths. At an outer width of 1,440 the layout viewport changed from 1,424 to 712 CSS pixels, device pixel ratio from 1 to 2 and visual viewport scale stayed at 1. The dashboard preserved 27,670,116,110,564,327,421 units from three maximum-size lots without clipping. These checks cover browser zoom and reflow. Physical devices, spoken screen readers, Firefox, WebKit and native terminology require [manual review](PACKAGE4_READINESS.md#browser-reproduction-and-manual-checks).

The [same benchmark method](#package-3-measurements) on the corrected code gave these medians in milliseconds. Each size used one warm-up and seven measured requests.

| Request | 100 | 1,000 | 10,000 | SQL calls |
|---|---:|---:|---:|---:|
| Dashboard | 13.39 | 14.18 | 40.80 | 9 |
| Catalog | 17.61 | 16.15 | 54.29 | 6 |
| Batches | 12.96 | 12.24 | 16.95 | 6 |
| History | 17.90 | 14.67 | 14.49 | 6 |
| FEFO preview | 13.74 | 13.33 | 13.53 | 10 |
| FEFO confirmation | 16.32 | 15.20 | 15.43 | 21 |

At 10,000 items, literal searches took 43.29–61.76 ms, page 500 took 19.41–58.55 ms and filtered requests took 15.24–68.73 ms. All used six SELECTs. Python read peaks reached 312 KiB, excluding SQLite native memory. Seven static assets totaled 39,734 bytes. Median cold/warm costs per date in microseconds were 18.43/7.61 for English, 33.68/6.45 for Persian and 33.99/6.46 for Arabic. These are local synthetic measurements. Scans, high offsets and SQLite writer contention remain limitations.

Tasks 14A–C establish the interface contract, a synthetic review workspace and the Django foundation. The owner approved the Emerald Nexus identity and delegated detailed UI decisions on 2026-12-19. For local launch and asset handling see the [web guide](WEB_SETUP.md). [Architecture](ARCHITECTURE.md) owns the transaction and business-date contracts.

## Capability and acceptance matrix

“Service” means a trusted Python caller can use it today. Web access always needs a separately protected view. Permissions below use the `inventory.` prefix. Proposed read grants in Package 2 require review against data disclosed by each page.

| Workflow | Current backend | Web delivery / boundary | Observable acceptance |
|---|---|---|---|
| Sign in / out | Django LoginView, LogoutView, sessions | Integrated. Login form, localized error, account page and POST logout | Anonymous private GET redirects. Invalid or inactive credentials fail. Login rotates session, safe next destination wins. Missing or stale CSRF fails. |
| Dashboard and inventory health | Exact per-item inventory_summary, low_stock_alerts and expiration_alerts | Representative dashboard in isolated preview. Live cross-item dashboard composition is future integration. Historical trends would need a new reporting capability. | Dashboard labels identify sample date and units. Live work must resolve one consistent stock snapshot and date for related metrics. |
| Catalog | list/search/create/update/delete_catalog_item services, plus exact summary | Existing read-only summary requires view_catalogitem. Package 2 catalog screens require integration and add/change/delete_catalogitem separately. | Escape display names. Preserve text keys, including leading zeroes. Show empty items and exact totals. Duplicate IDs fail. Deleting any item with batches fails. |
| Batches / lots | Batch with item-scoped lot uniqueness, quantity and expiry | Sample register paginates six fixtures. Live list/detail needs a read query, explicit view_batch check and stable pagination. Arbitrary balance or expiry editing is deferred. | Same lot string on different items is distinct. Depleted batches remain traceable. Isolate technical identifiers, localize display dates. |
| Receipt | receive_new_batch or stock_in, receive_stock | Sample form validates existing fictional lot, whole units and reason. Live one-time posting is Package 2. | Reject unknown batch, blank reason, duplicate new lot, zero/fraction/overflow. Stock increment and receipt movement commit together. New lots need item and date. |
| FEFO withdrawal | stock_out_fefo, issue_stock | Future web form, quantity and reason. The server selects batches. | Exclude empty, past and same-business-date batches. Order by expiry then PK, including ties over a page boundary. Insufficient stock or later ledger failure rolls back all allocations. |
| Disposal | dispose_expired_batch, dispose_stock | Future web confirmation identifies batch, expiry, quantity and reason | Yesterday and today eligible within balance. Tomorrow ineligible. Recheck on submit and retain actor and disposal movement. |
| Immutable movement history | movement_history and protected StockMovement rows | Future read-only, scoped list using view_stockmovement. Correction workflow needs a new backend design and is deferred. | Historical unknown actor is representable. Direction and kind remain distinct. No edit/delete controls. Check ledger guards and reconciliation. |
| Expiration alerts | expiration_alerts(days), includes positive balances through inclusive cutoff | Future read-only report, proposed view_batch plus appropriate catalog access. Notifications and subscriptions are deferred. | Explicit business date and horizon, includes expired positive lots, excludes depleted stock. Negative or out-of-range horizon fails. |
| Low-stock alerts | low_stock_alerts uses exact available_stock <= min_stock | Future authorized list, proposed view_catalogitem | At threshold qualifies, blocked quantity cannot hide a shortage. Include no-batch item at zero and sums above signed 64-bit. |
| Settings | Existing language cookie, no general settings model | Preferences disclosure works before and after authentication. Account-synced or facility settings need a new backend capability and are deferred. | Reach controls by keyboard. Closing returns focus or lets focus advance. Sign-out remains accessible to signed-in users. |
| Language | LocaleMiddleware, supported list and POST language selector | en/de/fa active. Other eight deferred until catalogs and review exist. | Correct lang/dir, retained selection and safe next. Unsupported code rejected. Exact ID and localized quantities survive round-trip. |
| Theme | No server persistence needed | System/light/dark radios saved per browser origin. System follows device; blocked storage falls back to in-page choice. | Theme survives reload when storage works. Native controls follow theme. Keep error text, status, focus and brand readable in both palettes. |
| Command center / quick navigation | Existing URL names and permission checks | Keyboard-operable modal repeats available destinations; shell also exposes ordinary links. Cross-catalog search or commands that mutate stock are deferred. | Current page marked. Escape closes and focus returns. Revoked grants remove links and direct GET still gets 403. |

The approved scope excludes barcode scanning, reservations, biometric login, procurement, department transfers, AI predictions and advanced analytics. No production destination is reserved for a mock action.

## Presentation contract

| Element | Implementation and review criterion |
|---|---|
| Identity | Four original petal shapes (three emerald, one gold), two-tone wordmark and fine contour waves. Use the high-contrast pearl/gold wordmark on the deep emerald rail. All artwork and line icons are repository-authored under the [project MIT license](../LICENSE). System fonts use the user's local installation. |
| Semantic colors | `static/nexus/workspace.css` owns paired light/dark tokens. Pearl canvas, near-white surface, sage separation, ink body and muted secondary text. Deep emerald rail; accessible action green, pale mint in dark mode. Gold indicates attention with a label. Coral surfaces include textual errors. Strong edges indicate controls; low-contrast lines separate decorative panels. |
| Type and spacing | Segoe UI, Tahoma, system sans and generic sans cover supported scripts via system fallback. Monospace identifies technical text. Fluid headings, 1.5 body line height, tabular figures. Spacing steps 4/8/12/16/24/32/48 px at default root size. Rem-based controls expand with text. |
| Surfaces and components | Small control and larger panel radii, thin borders, restrained shadows. Use panel-heading, page_header, metric, icon and brand partials. One page H1, descriptive H2s. Buttons submit actions; links navigate. Icon-only controls have accessible names; decorative icons are hidden from assistive technology. |
| Tables and paging | Use scoped headers, named focusable scroll region and local horizontal scrolling. Keep identifiers and exact quantities intact. Paged prototype uses ordinary GET links and localized position, machine-readable page parameters. Production summary retains its existing read contract and ordering. |
| Navigation / overlays | Desktop rail collapses; below 56rem it expands in document flow before main. Without JavaScript ordinary navigation and language selection remain available. Native dialog provides keyboard containment and Escape. Preferences uses details/summary. No timed dismissal. |
| Feedback and states | Re-render bound fields with labels, field-specific errors and focusable summary on failure. Use a persistent inline role=status for a successful preview. A future toast may mirror a noncritical status in a polite live region, with a dismiss button and persistent page equivalent. Never use a transient toast as the sole record of a write. Empty summary spans the table with a localized sentence. Provide a reason near a disabled control. |
| Loading / writes | Pages currently navigate by normal HTTP. If a future async read needs progress, mark its region aria-busy during the request and expose localized loading/completion text in a separate polite status region. Native disabled is for temporarily unavailable actions only. A posting outcome needs a durable server-side result before a retry. |
| Focus / motion / reflow | Skip link, visible 3px focus rings and 44px main controls. Use logical padding/insets, RTL alignment and ordinary DOM focus order. Below 40rem stack metrics and compact toolbar labels. Decorative color transitions only with no motion preference. Horizontal scrolling is local to tables. |
| Error pages | Common localized 400/403/404/500 presentation; CSRF failures retain HTTP 403. Generic messages omit request paths, submitted values and exception details. Error shell renders without account, stock queries or JavaScript. |

Target [WCAG 2.2 AA](https://www.w3.org/TR/WCAG22/). The evidence in the handoff describes exercised interactions. Screen-reader and device acceptance need human review.

The compact navigation drawer expands in document flow before the main landmark. Its toggle exposes the expanded state and the controlled region. Dialogs and preference panels use an opaque reading surface with a fine inset highlight and restrained shadow. A submitted receipt preview sends keyboard focus to the persistent result. Summary row headers identify each item's exact text ID.

## Integration choices

Reuse Django templates, forms, i18n, middleware and the bundled staticfiles app. Load one local stylesheet, one deferred script and same-origin SVG assets. Native form submissions keep CSRF, redirects and server validation on existing paths. A client framework would add a second rendering model and a build pipeline for three existing pages. No package or database migration was introduced.

Production URL names, service calls and session policy remain stable. The preview has its own settings, URLconf, fixtures and template directory. Its database engine is Django's dummy backend and its middleware has no authentication or session dependency. Every rendered demo operation page identifies synthetic data. A receipt response renders the validated lot, reason and Python integer. It never writes to the database, browser storage or a session. Only the appearance choice uses localStorage.

English is the source and default fallback. German and Persian ship PO and MO files. The planned French, Spanish, Italian, Portuguese, Arabic, Turkish, Simplified Chinese and Russian locales share this template path. Persian and future Arabic use Django bidi metadata and CSS logical properties. Keep SKU/lot identifiers as text in technical_value, including zeroes. Use date objects and Django locale display with ISO machine dates. Keep quantities as Python integers through rendering and text inputs through POST. Changing locale never changes the inventory timezone.

## Historical verification before Task 14C.1

The clean synthetic application copy passed 186 CLI tests and 54 Django tests, including nine workspace and prototype integration tests. Both settings modules passed Django checks. Fresh migrations, migration consistency, model drift and dependency checks passed. Both compiled catalogs reproduced byte for byte and covered all 61 project messages.

Chrome 159 exercised the preview overview in en/de/fa at 1440, 768, 390 and 320 CSS pixels in light and dark mode. System appearance followed emulated OS changes. Keyboard checks covered the skip target, focus ring, quick dialog and focus return, preference disclosure, validation and receipt confirmation, and scrolling a named table. Other checks covered a long navigation label, reduced motion, pagination, a 200% root text size and the browser accessibility tree. A second local server exercised sign-in and the ordinary protected summary using an isolated account and the exact quantity 9,007,199,254,740,993. Seven review captures were saved locally. Physical devices, spoken screen-reader output and full WCAG conformance remain unverified.

Across ten foreground/background token pairs, the lowest measured text contrast was 5.01:1 in light mode and 6.48:1 in dark mode. A separate local comparison used an ordinary authorized reader, 100 synthetic items with one lot each and seven warm summary requests. Both versions performed five SELECTs per request. Median server response time was 8.42 ms at baseline and 9.25 ms with the shared shell. HTML grew from 15,663 to 19,642 bytes. These measurements cover this fixture and exclude browser rendering.

## Task 14C.1 final review · 2026-12-20

Sign-in has its own responsive layout. It retains the Django form, CSRF token and redirect field, with language and appearance preferences available before login. The labeled password toggle preserves the input value and exposes its state to assistive technology. The desktop design pairs the three-emerald, one-gold petal mark and original medical supply illustration with a translucent form card. Mobile places the brand above the form. The sample dashboard uses the same artwork, a compact emerald rail and three metrics computed from the labeled synthetic fixture. The reference's charts and additional authentication actions have no corresponding product contract.

On narrow screens each lot groups its expiry, quantity, status and isolated ID under its row header. The ordinary summary retains its named, keyboard-scrollable table for large values. Moving focus to the main landmark underlines its heading. Controls retain their focus rings. Persian uses a locally available Vazirmatn, Segoe UI or Tahoma font.

| Final verification | Observed result |
|---|---|
| Browser | Chrome 159 on Windows exited **0** after its last assertion. Both sign-in and the sample dashboard passed all 42 combinations per page: en/de/fa, light/dark, and widths of 320, 360, 390, 768, 1024, 1280 and 1440 CSS pixels. Language and theme survived navigation. The mobile menu displayed one brand. All three fixture KPI values occupied one line within their cards at 320 px. |
| Keyboard, precision and zoom | The skip link moved focus to the main heading's landmark. Closing the dialog and preferences returned visible focus to their openers. Form validation focused its error summary. The German tablet displayed total and available as **9.007.199.254.740.993** without horizontal scrolling. Checks after the last capture included table accessibility roles, 2× visual viewport zoom with keyboard controls, 200% root text, and arrow-key table scrolling at 320 px. |
| Locales and contrast | Both compiled catalogs reproduced byte for byte. All 63 source messages and their format placeholders were covered. Across 14 sampled text/background pairs, the minimum ratio was 5.01:1 light and 5.23:1 dark. Across four focus/control pairs it was 3.84:1 and 4.48:1 respectively. |
| Regression | The isolated final application copy passed 186 CLI and 55 Django tests. A separate run passed all 10 frontend tests included in the 55. Both Django configurations, fresh synthetic migration, applied migrations, model drift and dependency checks passed. |

The seven local assets total 27,755 raw bytes (previously 16,573). The 11,182-byte increase comprises 5,443 bytes of responsive and authentication CSS, 3,741 for the supply illustration, 849 for the ribbon, 659 for the mark and icons, and 490 for JavaScript. The contour wave is unchanged. The stylesheet reuses the illustrations across surfaces and the deferred script handles native controls. All seven files have distinct content. Their individually gzipped sizes sum to 8,625 bytes, up from 5,200. These sums describe the asset set, not a measured network transfer. The browser observed only loopback page requests and zero layout shift without recent input in the sampled initial login and overview loads.

In 15 warm local Django test-client requests per page and version, median overview time changed from 2.114 to 2.209 ms and HTML from 6,687 to 7,851 bytes. Login changed from 2.028 to 1.732 ms and from 4,418 to 3,675 bytes. Both views issued zero queries on the measured anonymous requests. These fixture measurements exclude network and device rendering time.

**Engineering verdict: PASS WITH LIMITATIONS.** Thirteen refreshed captures in `build/nexus-review/refinement/` cover both desktop themes, German tablet inventory and summary, Persian mobile screens, validation, navigation and preferences. Comparison with both original references confirmed the split login composition, medical artwork, emerald navigation, gold details and card hierarchy. Spoken screen-reader output, other browser engines and physical devices still need review. The owner has the final visual decision.

## Package 2 sequence

### Package 2 capability matrix

| Area | Existing authority | Integration and additions | Boundary |
|---|---|---|---|
| Dashboard, alerts and catalog | Exact StockSum, per-item summary, threshold and expiration queries | Authorized totals on one business date, filtered pages, metadata CRUD | No forecasts or department scope |
| Lots and history | Immutable ledger, item-scoped lot identity, actor and balance | Paged registers, drill-down, business-zone display, keyboard search | No direct balance edit, reversal or reassignment |
| Receipt and disposal | receive_new_batch, stock_in, dispose_expired_batch | Server-side preview, actor/session-bound single-use confirmation, stale balance checks | No unattended retry |
| Issue | stock_out_fefo, ordered eligible lots, guarded decrements | Share the allocation planner between preview and transactional revalidation | No manual allocation |

1. Review the synthetic dashboard, lots and validation flow with the owner. Confirm per-screen read grants, date labels, expected catalog size and pagination before integrating live views.
2. Connect read-only catalog, batches, inventory health, history and alerts. Reuse trusted services, add explicit authorization, bounded queries and deterministic pagination. Test no batches, depleted lots, same-day expiry, threshold equality, ties and oversized totals in en/de/fa.
3. Design operational forms for receipt, FEFO and disposal around the existing transaction-time permission checks. Specify a durable duplicate-submission/unknown-outcome protocol; seek separate approval for any required schema change. Define conflict and lock-timeout recovery without automatic replay.
4. Verify with synthetic end-to-end sessions, contention and rollback tests, screen-reader/zoom and device review. Keep deployment hardening, facility scoping, unsupported languages and the independent D21 release audit on their own tracks.

## Package 2 operational review

The ordinary signed-in application reads inventory from the Django database. The isolated prototype remains available through its own settings. The [permission table](WEB_SETUP.md#operational-workspace) and [indicator definitions](ARCHITECTURE.md#package-2-operational-reads-and-confirmation) describe what the user sees and may change.

| Delivered area | Acceptance evidence |
|---|---|
| Dashboard, catalog and details | An empty authorized dashboard, restricted account, exact totals above signed 64-bit, threshold alerts, Unicode search, escaped names, deterministic paging and links scoped to grants. |
| Lots, history and alerts | Available, overdue, due today and depleted lots have distinct states. Registers link to the associated item and history. Movements expose kind, direction, business-zone timestamp, reason and recorded or unknown actor. |
| Catalog and stock changes | The ordinary forms create, edit and safely delete unused items. Both receipt paths, provisional multi-lot FEFO, stale review rejection and partial disposal ran through a browser. Django also checked full disposal, rollback, duplicate confirmation and reconciliation. |
| Presentation and access | The command dialog supports Ctrl+K/Cmd+K, authorized catalog search and Escape focus return. Operational counts use exact Persian digits and grouping in fa. Item/lot identifiers retain their original text. The existing summary keeps its established localization contract. |

Headless Chrome 159.0.8154.110 exited 0 on an isolated loopback application. Nine read pages and seven forms each fit widths 320, 360, 390, 768, 1024, 1280 and 1440 CSS pixels (112 page/width checks). Locales and themes rotated across the routes. System colors followed emulated light and dark preferences. A 320px Persian validation error retained its reason. The command search handled focus, Escape and a German exact quantity. At 320px the driver also tested 200% root text size and 2× visual-viewport magnification with keyboard interaction. Sampled layout shifts peaked at 0. Page requests used embedded data and same-origin HTTP.

A second tab changed stock between preview and confirmation. The original issue was refused. A fresh issue drew three units from the earlier lot and one from the later lot. A separate process verified final balances of 9,007,199,254,740,994, zero and two, all seven attributed movements, deletion of the unused item and a clean reconciliation. The local review folder holds 43 captures. Examples include `dashboard.png`, `catalog.png`, `item.png`, `issue-preview.png`, `issue-stale.png`, `fa-disposal-error-320.png` and `command-search.png` under `build/nexus-review/package2/`. Physical devices, other browser engines and spoken screen-reader output remain for Package 3. D21 remains the independent pre-release audit.

### Request measurements

Run `python -m benchmarks.workspace` from the repository root in the project environment. It creates a disposable SQLite database with 100 items, 100 lots and 100 receipts, including 25 overdue lots. An ordinary authorized reader fetches each HTML response once to warm it and seven more times for timing. Times include Django, SQL and template rendering. Browser paint and network latency are outside the timing interval.

| First page | Median ms (min–max) | SQL / SELECT | HTML bytes |
|---|---:|---:|---:|
| Dashboard | 10.93 (10.43–37.88) | 9 / 7 | 14,971 |
| Catalog | 11.49 (11.37–11.77) | 6 / 6 | 26,712 |
| Lots | 11.49 (11.36–13.09) | 6 / 6 | 27,172 |
| History | 14.08 (13.90–14.20) | 6 / 6 | 33,263 |
| Inventory summary | 6.97 (6.85–7.26) | 6 / 6 | 9,897 |

Each register used six queries for one matching row, a full 20-row page and page five. The isolated accepted Package 1 snapshot on the same fixture returned the unpaged summary in 9.88 ms, five SELECTs and 20,044 bytes. Its account home took 3.47 ms and four SELECTs with 4,624 bytes. That home had no inventory indicators. The catalog, lot register and movement register had no equivalent live baseline. Substring scans and exact aggregates still depend on dataset size.

The seven local static files total 29,695 uncompressed bytes, including 18,318 bytes of CSS and 3,186 bytes of JavaScript. The same assets totalled 27,755 bytes in Package 1 (16,937 CSS and 2,627 JS). All five SVGs are unchanged. Measurements used Python 3.14.6, Django 5.2.20 and SQLite 3.53.2.

## Package 3 operational review

The accepted login layout and mark remain. The live workspace now groups catalog, operations and monitoring links by permission. The command dialog reuses those links and focuses catalog search when available. Dashboard cards link to their underlying registers. On a stock form, the selected item or lot has a separate summary. Editing the key hides the original summary. Server-side review reconstructs the operation using the submitted key. A stale refusal retains the authorized inputs and identifies the need for another review. The previous token cannot be reused. FEFO shows the quantity taken and the remaining balance per lot. Each page contains at most 20 rows. A single confirmation covers the entire reviewed plan.

All eleven languages use the same views. English is the default source. German, Persian, French, Spanish, Italian, Portuguese, Arabic, Turkish, Simplified Chinese and Russian have compiled catalogs. Each catalog covers 157 project messages, including the prototype. Message placeholders match. Plural selectors were compared with installed Django catalogs at 0, 1, 2, 3, 7, 11, 101 and 1,000,000. Current project counts use labels and separate values. No project sentence has a count-dependent grammatical form. Django supplies framework validation and authentication text. The [catalog tests](../accounts/test_catalogs.py) exercise localized validation, errors and message coverage. The [workflow tests](../inventory/test_localization.py) cover RTL, date input, exact counts, locale persistence and inventory decisions. Native terminology and spoken output need human review.

### Calendar scope and reference checks

The server formats a single Gregorian day as a semantic time element with an ISO machine value. Display labels use the selected language. Persian and Arabic give the local day first, then the same day in Gregorian, each with a calendar label. A Gregorian-only preference is available. Operational timestamps use the established business zone before formatting. Dates without a time never undergo timezone conversion. Cache entries are bounded to 1,024 date, language and display combinations. Input calendar selection is explicit. Gregorian is the default. Localized digits map to integer year, month and day. Invalid dates and values outside the selected domain cannot produce a ticket. Out-of-range stored dates retain Gregorian display with an explanation.

| Calendar | Inclusive range | Evidence and constraints |
|---|---|---|
| Solar Hijri | 1300–1499 SH, 1921-03-21 through 2121-03-20 | The installed [PersianCalendar](https://learn.microsoft.com/en-us/dotnet/api/system.globalization.persiancalendar) supplied year boundaries. Chrome 159 Intl with the Persian calendar agreed on 2,400 month starts. The [1404 calendar](https://kargozin.com/wp-content/uploads/2025/03/Calendar-1404.pdf) and [Nowruz example](https://calendar.rooy.dad/en/1404/01/01) independently locate the leap-day transition on 2025-03-20/21. |
| Hijri, Umm al-Qura | 1402–1500 AH, 1981-10-28 through 2077-11-16 | The installed [UmAlQuraCalendar](https://learn.microsoft.com/en-us/dotnet/api/system.globalization.umalquracalendar) supplied month lengths. All 1,188 starts and the exclusive end matched the [independent calendar data](https://github.com/dralshehri/hijridate/blob/main/src/hijridate/ummalqura.py). [Source history](https://hijridate.readthedocs.io/en/stable/background.html) and an [independent 1982 fixture](https://hijridate.readthedocs.io/en/stable/usage.html) document the convention. The Saudi civil calendar can differ from a local moon sighting. |

The initial comparison started at AH 1356. Of 1,740 month starts, the browser differed from the system on 838, including dates after 2029. The independent historical table differed from the system at 216 starts, last at AH 1401-01. The shipped lunar interval begins with the next complete year and uses only agreed month boundaries. A browser fallback to an arithmetic lunar calendar would silently change some expiry labels. The application uses the same server table in both directions. No reference package was installed and the application makes no calendar network calls.

To reproduce the month fingerprints in [CalendarTests](../inventory/test_localization.py), use the two named System.Globalization calendars, enumerate each supported year and month, and call ToDateTime(year, month, 1, 0, 0, 0, 0). Append the day following the final month. Concatenate ISO dates without separators between dates and compute SHA-256 over ASCII. The [month facts](../inventory/calendar_data.py) encode leap years and lunar month lengths. The [conversion code](../inventory/calendars.py) uses ordinal boundaries and binary search. Recheck independent sources and both ends before updating the range.

### Browser and accessibility evidence

On a disposable loopback application, Chrome 159 exercised each language at 320, 360, 390, 768, 1024, 1280 and 1440 CSS pixels. Seventeen routes included the dashboard, catalog, item, batches, batch, movement history, movement, both alerts, summary and all seven operation forms. Theme rotated by route, locale and width. The 1,309 combinations included 436 light, 437 dark and 436 system selections. Sign-in received another 77 width and locale checks. OS light and dark media preferences were emulated. The browser exercised two tabs, metadata changes, new and existing receipts, expiry warnings, FEFO, stale rejection, disposal, restricted access and exact integers above 2⁵³. The seven recorded movements reconciled, including the issue split of three and one.

The driver checked document reflow, one main heading, control labels, table header scopes, keyboard skip, visible focus, preference and dialog return, reduced motion, error/status focus, table scrolling, and accessibility-tree roles. At narrow widths the content reorganizes while the legacy summary preserves a named horizontal scroll region. Tests used 200% root text, a half-width layout and 2× visual viewport magnification. This is browser emulation. Native zoom, spoken output, physical devices, Firefox and WebKit remain manual checks in the [readiness guide](PACKAGE4_READINESS.md). The target is WCAG 2.2 AA. This exercise cannot establish certification.

Sampled color tokens covered 20 text pairs and eight UI/focus pairs per palette. Minimum text contrast was 5.01 light and 5.23 dark. Minimum UI contrast was 3.36 light and 3.47 dark. These checks cover named solid colors. Inspect gradients, forced colors and actual device rendering separately.

### Package 3 measurements

Run `python -m benchmarks.workspace` from the project environment. On Python 3.14.6, Django 5.2.20 and SQLite 3.53.2, the script grew a separate database through three sizes. Each item had one lot and one receipt, a threshold of three and a quantity of its index plus one. Each fourth lot expired in 2000, the rest in 2035. A normal reader fetched 20-row pages. Each timing covers a Django test-client request with query capture, one warm-up and seven measured repetitions. Separate tracemalloc reads exclude SQLite native memory. A synthetic writer issued 23 from three lots of ten under a fresh baseline for each preview/confirmation pair. All balances reconciled.

| Request | Median ms at 100 / 1,000 / 10,000 | Range ms at 10,000 | SQL calls | HTML bytes at 10,000 | Python peak KiB at 10,000 |
|---|---|---|---:|---:|---:|
| Dashboard | 16.53 / 17.59 / 41.54 | 40.68–49.98 | 9 (7 SELECT) | 18,244 | 140 |
| Catalog | 15.87 / 18.26 / 52.70 | 52.38–55.17 | 6 | 30,773 | 239 |
| Summary | 10.46 / 14.12 / 53.67 | 49.12–83.19 | 6 | 10,574 | 103 |
| Batches | 15.39 / 15.27 / 16.04 | 15.29–17.45 | 6 | 31,183 | 233 |
| Movement history | 17.69 / 16.21 / 15.97 | 15.40–22.54 | 6 | 38,322 | 304 |
| FEFO preview | 15.20 / 17.37 / 13.80 | 13.42–16.25 | 10 | 13,012 | Unmeasured |
| FEFO confirm | 17.77 / 20.37 / 15.41 | 15.00–19.82 | 21 | 12,663 | Unmeasured |

At 10,000, catalog/batches/history one-match substring searches took 46.82/52.30/64.27 ms. Page 500 took 58.85/24.61/19.36 ms. Filtering for low stock, blocked lots and receipts took 70.30/16.85/16.97 ms. All nine used six SELECTs each. The unchanged query count across row counts is evidence against per-row queries on these paths. Casefold scans, group aggregation and late offsets still scale with input size. The dashboard snapshot occupies SQLite's writer boundary during its reads. No production throughput or PostgreSQL conclusion follows.

Across 365 distinct dates, median cold/warm formatting cost in microseconds per value was 21.37/8.39 for English, 36.51/6.93 for Persian and 45.56/7.18 for Arabic. The seven static assets total 39,411 bytes, including 26,773 CSS and 3,774 JS. Independently gzipped at level nine they total 10,914 bytes. These are asset sizes. The 1,309 page/width observations had a maximum sampled layout shift of zero and median DOMContentLoaded end of 26.8 ms from navigation start. Resizing reuses a document, so these navigation samples repeat. Local execution, other machine activity and small samples limit comparisons with the historical Package 2 timings.
