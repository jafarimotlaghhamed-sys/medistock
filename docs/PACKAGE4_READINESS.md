# v0.5.0 release candidate and verification

The independent D21 assessment and remediation are complete. See the [release decision](#release-decision), [release notes](RELEASE_NOTES_0.5.0.md) and [publication procedure](#publication-procedure). The application is for synthetic educational use. This document grants no authority to publish.

## First independent action

Read [D21 through D26](DECISIONS.md), then obtain the actual working tree on `feature/v0.5.0-emerald-nexus` based on `fd033192e070bd2fd3ada46ddc553ec9631512ee`. The branch alone lacks the working changes. Run the following in a fresh review context before reading implementation conclusions.

```powershell
git branch --show-current
git rev-parse HEAD
git status --short --untracked-files=all
git diff --cached --stat
git diff v0.4.0 --
git diff HEAD -- inventory accounts medistock_web templates locale
git ls-files --others --exclude-standard
git diff --check
git diff --cached --check
```

Open the new files themselves, starting with [operations.py](../inventory/operations.py), [workspace.py](../inventory/workspace.py), [calendar code](../inventory/calendars.py) and [operational templates](../templates/operations/operation.html). Git diff omits untracked additions. Compare the union of tracked and non-ignored untracked paths to the 169-path [public allowlist](CANDIDATE_0.5.0.txt). Check files for local modifications between inspection and verification. Generate a new SHA-256 list and compare the candidate byte for byte. For a reviewable changed-file inventory, combine `git diff --name-status v0.4.0` with `git ls-files --others --exclude-standard` before staging. After a commit use `git diff --name-status v0.4.0 <candidate>`. All 88 original release paths remain present.

For each finding record severity, file and line, trigger, affected guarantee, reproduction with synthetic data, confirmed or hypothetical status, impact and retest. Check architecture, authorization, contention, accessibility, localization, maintainability, performance, test gaps, evidence and release privacy independently. Resolve confirmed blockers and repeat affected gates on the resulting source. Record reviewer independence and limitations. A new session using the same model supplies context independence only.

## Capability and traceability matrix

The owner designated the unified instruction as the authority for 14F, 14G and the design and calendar addendum. Section numbers below refer to that instruction. Earlier decisions remain effective in their documented scope.

| Requirement | Delivered capability and code to inspect | Recheck and boundary |
|---|---|---|
| §§1–2, 13 | [Recovery checkpoints](HANDOFF.md), current candidate path set, retained Package 1 prototype and Package 2 implementation | Verify SHA, index, non-ignored additions and protected digest set. Original prompt wording was unavailable. The owner resolved the baseline. |
| §3, identity and access | [Login](../templates/login.html), local SVG artwork, [workspace shell](../templates/base.html), grouped navigation, command dialog, preferences and themes | accounts.test_frontend, accounts.test_security, browser focus and restricted account. No remote assets or reserved future actions. |
| §3, inventory reads | Dashboard totals and targeted links, exact paged summary, catalog and details, lot and movement registers and detail, shortage and expiry alerts | inventory.test_audit, test_summary and test_workspace. Check empty, overdue, same-day, depleted, oversized, mixed-script and filtered rows. |
| §3, operations | Create/edit/delete unused items, receipt to new or existing lot, FEFO issue, disposal, stale rejection and posted result | inventory.test_workspace and the two-tab browser sequence below. Deleting any item with batches stays forbidden. |
| §4 | English and ten translated catalogs, localized validation, native labels, calendars, RTL, preserved IDs and exact quantities | accounts.test_catalogs, accounts.tests, inventory.test_localization. Recompile all ten catalogs and review native terminology separately. |
| §5 | Explicit Solar Hijri and Umm al-Qura receipt entry, normalized Gregorian storage, automatic dual display and Gregorian-only cookie | [Calendar evidence](FRONTEND.md#calendar-scope-and-reference-checks), CalendarTests and LocalizedWorkflowTests. Test both supported endpoints and fallback. |
| §§6–7 | Authenticated operations with transactional grants, single-use tickets, exact balances, immutable movement history, rollback and reconciliation | See transaction checks below. Exercise session expiration, permission loss, contention, duplicate and failed posting. |
| §8, §12 | Responsive operational UI, server validation, keyboard interactions, status announcements, theme controls and screenshot review | [Browser evidence](FRONTEND.md#release-verification) and 12 local review images. Headless browser zoom passed. Physical devices, non-Chromium engines and spoken assistive technology remain open. |
| §9 | Indexed FEFO order, 128-lot paging, 20-row registers, exact aggregation, bounded day cache | [Measured workload](FRONTEND.md#release-verification). Repeat searches, filters, late pages and issue pairs at all three sizes. |
| §10 | Local CLI, Django, migration, recovery, catalog, dependency and file checks | 186 CLI + 89 Django unique cases. See reproduction below. No production migration. |
| §§11, 14–15 | Working candidate, documentation, release checklist, ownership and private boundaries | Check the manifest against actual files and independent evidence. Release authorization is absent. |

The retained CLI includes catalog CRUD, batch tracking, specific-lot issue, FEFO, disposal, alerts, history, CSV migration and versioned SQLite checks. The web backend also includes historical import, append-only auditing, synthetic snapshot and restoration tools. Review [the migration guide](MIGRATION.md) and [historical v0.4.0 notes](RELEASE_NOTES_0.4.0.md) before judging compatibility. The isolated prototype uses a dummy backend. Facility roles, department transfers, historical corrections, external notifications, AI, barcode scanning and deployment remain outside this candidate.

## Security paths and invariants

| Boundary | Review target and invariant |
|---|---|
| HTTP and identity | medistock_web/settings.py and urls.py, accounts/views.py, login and preference forms. Django login rotates session, logout and language changes require CSRF-protected POST, redirects stay on origin, calendar choice is allowlisted. Inspect cookie scope and error templates. |
| Authorization | inventory/urls.py, views.py, workspace.py, operations.py and services.py. Enforce [cumulative read grants](WEB_SETUP.md#operational-workspace) on direct URLs and operation-specific write grants inside the transaction. Recheck active actor, session lifetime and current permissions. |
| Input and presentation | inventory/calendars.py, calendar_data.py, templatetags/stock_display.py, operations.py, templates/technical_value.html, static/nexus/workspace.js. Check escaped names and reasons, isolated text identifiers, whole decimal units, valid local month boundaries and a Gregorian preview. |
| Confirmation | Signed server-side session rows last ten minutes. Bind the token to actor, login and operation. Compare business day, item identity, balance and the entire ordered FEFO plan, including rows outside the visible page. Rejection invalidates stale intent. Successful consumption shares the stock transaction. Separate tickets are separate intents. |
| Stock and audit | services.py, aggregates.py, models.py and inventory/migrations/0002_ledger_audit.py. SQLite IMMEDIATE serializes writers. Guard increments and decrements, attribute every operational movement, and roll back all changes on failure. No automatic retry of an uncertain outcome. Three triggers guard historical changes. Direct file access remains a trust boundary. |
| Dates and exactness | Apply D16 once per decision snapshot, compare with the service day at posting and reject midnight changes. Expiry today blocks issue and permits disposal. FEFO orders by expiry then primary key. Oversized grouped totals remain exact, including threshold comparison and ordering. Never use a float or a JavaScript number for stock. |
| Recovery | inventory/legacy_import.py, snapshot.py and rehearse.py, src/prepare_migration.py. Use disposable files only. Recheck committed WAL data, schema, constraints, grants, actor, triggers and reconciliation in import, recovery and migration suites. |

## Isolated reproduction

Use PowerShell with the existing project environment. Read the candidate list first. This example creates a new scratch directory below build, verifies copied bytes and keeps migrations inside the scratch application. A mismatch or nonzero exit stops the sequence.

```powershell
$root = (Get-Location).Path
$python = Join-Path $root '.venv/Scripts/python.exe'
$files = Get-Content -Encoding UTF8 docs/CANDIDATE_0.5.0.txt
$actual = git ls-files --cached --others --exclude-standard
if ($LASTEXITCODE -or (Compare-Object $files $actual)) { throw 'Review the path differences first' }
$work = Join-Path $root ('build/review-' + [guid]::NewGuid().ToString('N'))
$app = Join-Path $work 'candidate'
New-Item -ItemType Directory -Path $app -ErrorAction Stop | Out-Null
foreach ($file in $files) {
    if ($file -match '(^/|:|\\|(^|/)\.\.(/|$))' -or ($file -like 'data/*' -and $file -ne 'data/.gitkeep')) { throw $file }
    $target = Join-Path $app $file
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target)) | Out-Null
    Copy-Item -LiteralPath $file -Destination $target -ErrorAction Stop
    if ((Get-FileHash -LiteralPath $file).Hash -ne (Get-FileHash -LiteralPath $target).Hash) { throw $file }
}
$env:TEMP = $work
$env:TMP = $work
$env:TMPDIR = $work
$env:PYTHONUTF8 = '1'
$env:MEDISTOCK_DJANGO_SECRET_KEY = & $python -c "import secrets; print(secrets.token_urlsafe(64))"
function Invoke-MediStockGate { & $python @args; if ($LASTEXITCODE) { throw 'Verification failed' } }
Push-Location $app
try {
    Invoke-MediStockGate -m pytest -q -vv --basetemp (Join-Path $work 'cli')
    Invoke-MediStockGate manage.py test --verbosity 2
    Invoke-MediStockGate manage.py check
    Invoke-MediStockGate manage.py check --settings=prototype.settings
    Invoke-MediStockGate manage.py migrate --noinput
    Invoke-MediStockGate manage.py migrate --check
    Invoke-MediStockGate manage.py makemigrations --check --dry-run
    Invoke-MediStockGate -m pip check
    Invoke-MediStockGate -m benchmarks.workspace
    $compiler = & $python -c "import sys, pathlib; print(pathlib.Path(sys.base_prefix) / 'Tools/i18n/msgfmt.py')"
    foreach ($lang in 'de','fa','fr','es','it','pt','ar','tr','zh_Hans','ru') {
        $base = "locale/$lang/LC_MESSAGES/django"
        $rebuilt = Join-Path $work "$lang.mo"
        Invoke-MediStockGate $compiler -o $rebuilt "$base.po"
        if ((Get-FileHash $rebuilt).Hash -ne (Get-FileHash "$base.mo").Hash) { throw $lang }
    }
} finally { Pop-Location }
```

Use a dedicated shell so temporary environment values end with the shell. The compiler example uses the Python 3.14 Windows distribution used here. If unavailable, compile with an existing GNU gettext tool and compare messages, placeholders and plural behavior. Different compilers may encode equivalent catalogs differently. Count test identifiers once per runner. In an authorized local workspace compare the six protected hashes against the original private baseline before and after the checks. Never open those files as application inputs.

## Browser reproduction and manual checks

Use a fresh disposable copy and the [operational permission table](WEB_SETUP.md#operational-workspace). The [final browser results](FRONTEND.md#release-verification) used isolated synthetic accounts and a loopback server. Keep screenshots, browser profiles, database fixtures and all credentials private.

1. Sign in with an authorized synthetic account. Create and delete an unused item. Create 0001, edit its category and receive 9,007,199,254,740,993 units into 0007-A expiring 2034-01-01. In tab A preview an issue of one. In tab B receive two more. Confirm A and require a 409, retained inputs and no issue. Check the balance before creating a new preview.
2. Receive three units into 0006-A dated 2032-01-01. Issue four and verify the split of three and one. Receive four expired units into 0008-B dated 2000-01-01, reject disposal of five and dispose of two. Expect creation-order balances of 9,007,199,254,740,994, zero and two. Compare all seven attributed rows, empty reconciliation, SQLite integrity, foreign keys and three triggers. Use a second account without inventory grants to check denial.
3. Switch all eleven locales. Verify technical identifiers, quantities, Gregorian equivalents and localized errors, including 1446-09-30 AH. Check solar leap day and Tehran midnight. Exercise system/light/dark, seven widths, Tab, Shift+Tab, Enter, Escape, Ctrl/Cmd+K, focus return and table scrolling. Inspect both inline error links and the durable result. Compare on Firefox and WebKit in an authorized environment.
4. On a physical phone use portrait and landscape, large text, touch entry and a hardware or virtual keyboard. In a desktop browser use native 200% zoom and narrow reflow. With NVDA/Firefox or VoiceOver/Safari, inspect headings, action names, keyboard order, visible focus, modal containment, row and column associations, bilingual dates, error focus and status announcement. Record device, engine, AT version, locale and any clipped values or missed speech. Native speakers should review terms for issue, blocked units, disposal and expiry and validate the RTL reading order.

## Dependencies, boundaries and remaining risk

The pinned requirements were unchanged. Local distribution metadata and license files identify the following inventory.

| Role | Installed dependency and license |
|---|---|
| Web runtime | Django 5.2.20, asgiref 3.14.0 and sqlparse 0.6.1 under BSD-3-Clause. Windows tzdata 2026.6 under Apache-2.0 with IANA timezone data. |
| Tests | pytest 9.2.0, pluggy 1.7.0 and iniconfig 2.3.1 under MIT. colorama 0.4.6 under BSD-3-Clause. Pygments 2.21.0 under BSD-2-Clause. packaging 26.4 under Apache-2.0 OR BSD-2-Clause. |
| Environment | Python 3.14.6 under PSF terms, SQLite 3.53.2 public domain, pip 26.1.2 under MIT. Local browser, system calendar APIs and reference checks are verification tooling. No new runtime dependency. |
| Project assets | Project MIT code and local SVGs. System fonts stay on the device. Retain the [ECC notice](ECC_LICENSE.txt) for the documented workflow provenance. Check [calendar provenance](FRONTEND.md#calendar-scope-and-reference-checks) when reviewing data redistribution. |

On 2026-12-23 the [PyPI release-specific JSON API](https://docs.pypi.org/api/json/) returned no active advisories for the ten installed pins. For each requirement query `https://pypi.org/pypi/{name}/{version}/json`, verify the returned version and inspect non-withdrawn entries in `vulnerabilities`. Recheck before publication if the data or pins change. pip check validates compatibility only. The project environment had no pip-audit command. Advisory databases cannot establish absence of vulnerabilities.

Public candidates include the explicitly listed source, tests, static assets, ten PO/MO pairs, eight portable skills, documentation and only data/.gitkeep under data. Exclude all other data and backups, machine instructions, private notes and lesson records, design references, browser outputs, environment files, private settings and credentials. Inspect names and contents, including decoded MO messages. Ignore rules alone cannot verify the final release archive.

## Release decision

**PASS WITH LIMITATIONS · CONDITIONAL GO** for a local educational release. The owner must accept the open manual evidence gaps and explicitly authorize publication. There are no outstanding confirmed product blockers. Unreviewed changes, private material, a failed gate or a different Git tree block publication.

| Task 14H scope | Final evidence and disposition |
|---|---|
| §§1–2, 9 | A fresh same-model reviewer completed the interrupted independent review against the preserved 166-file source and the changes since v0.4.0. Independence is limited to context. The initial result was FAIL with two High, seven Medium and one Low finding. Four supplementary observations overlapped the ten findings. |
| §§3–4 | Both High findings are resolved. An invalidated login cannot post after a lock wait. Distinct keys remain distinguishable in visible and accessible text while the original keys drive links and operations. See [release regressions](../inventory/test_release.py), [ticket tests](../inventory/test_workspace.py) and [audit coverage](../inventory/test_audit.py). |
| §§5–8, 11 | The Medium findings on calendar recovery, scoped registers, contention, quantity wrapping, edit context, long search and placeholder contrast are resolved. The Low finding on numeric selectors is resolved. See [final browser and performance results](FRONTEND.md#release-verification). |
| §10 | A byte-checked synthetic copy passed 275 unique tests, both settings checks, fresh migration, migration and model drift checks, pip check, SQLite integrity, foreign keys, three ledger triggers and reconciliation. All ten translated catalogs reproduced, with 157 messages each. Calendar checks covered 73,049 solar and 35,084 lunar days. Six protected file hashes matched. |
| §§12–15 | The allowlist, documentation links, decoded translations, privacy exclusions and local archive were inspected. Git integration, remote checks and publication are pending authority. |

**Owner acceptance required.** Native terminology review, spoken assistive technology, physical devices, Firefox and WebKit remain unverified. Chrome and Edge share Chromium. The [manual procedure](#browser-reproduction-and-manual-checks) describes how to close these gaps. No WCAG or translation certification is claimed. SQLite contention, finite calendar ranges, linear searches and the need to reconcile uncertain outcomes are operating limits. Decorative refinements and further search tuning are deferred. The old three-language skill note is superseded for this candidate by the [active language guidance](AGENT_HARNESS.md#workflow-and-memory).

## Release checklist

- [x] Preserve the initial independent findings, fix confirmed defects and review the resulting source changes.
- [x] Verify isolated CLI, Django, migration, restoration, concurrency, security, translation and calendar behavior.
- [x] Verify operations, exact values, accessibility samples, zoom, performance and a local visual selection.
- [x] Check dependency and license inventory, public paths and contents, local archive, protected hashes and links.
- [ ] Obtain explicit owner acceptance of the stated limitations and authority for the intended Git and publication steps.
- [ ] Compare the eventual commit, merged tree, tag and downloaded release archive with the reviewed candidate.

## Proposed publication text

**Commit subject** `Complete Emerald Nexus inventory workflows and localized review safeguards`

**Commit body** Connect permission-scoped registers and atomic receipt, FEFO and disposal confirmations. Preserve exact stock, session revocation and ledger invariants. Add eleven-language presentation, dual calendars, regression coverage and release documentation.

**Pull request title** “Prepare MediStock v0.5.0 — Emerald Nexus”

**Pull request description** Review the operational Django workspace and the [release notes](RELEASE_NOTES_0.5.0.md). The CLI, schema and dependency pins are unchanged. Independent review identified ten confirmed findings, all resolved. The synthetic candidate passed 186 CLI and 89 Django tests. Review the [remaining manual gaps](#release-decision) and confirm the exact allowlisted tree before merge.

**GitHub release title** “MediStock v0.5.0 — Emerald Nexus”

**GitHub release description** Use the [versioned release notes](RELEASE_NOTES_0.5.0.md) beginning with the educational scope. Resolve relative links against the approved tag on GitHub so setup, recovery and limitations remain accessible.

## Publication procedure

These are future steps for an authorized maintainer. Record the approved branch, base, remote and exact actions before proceeding.

1. Recheck the branch, base SHA, empty index and path union with the [independent review commands](#first-independent-action). Verify each working file against the reviewed SHA-256 list. The local review ZIP contains the original working bytes. Also calculate expected Git blob IDs with `git hash-object --path=<path> -- <path>` for each allowlisted file to account for checkout line endings. Stop on any unreviewed content or file mode change.
2. After explicit authorization, add only the paths in `docs/CANDIDATE_0.5.0.txt` using `git --literal-pathspecs add --pathspec-from-file=docs/CANDIDATE_0.5.0.txt`. Check `git diff --cached --check`, the full staged diff and `git ls-files --stage` against the approved path, mode and blob list. Commit the reviewed tree with the proposed text. Compare `git ls-tree -r HEAD` to that same list. Inspect `git archive --format=zip HEAD` in a fresh directory, comparing every member with the corresponding Git blob. Repeat affected tests on any byte difference before proceeding.
3. Push only the approved feature branch and open a PR against main. Verify checks and review the proposed merge tree. Stop for another review if main has diverged or the tree changes. Merge only with explicit authority. Fetch main and compare the resulting tree with the reviewed commit using `git diff --exit-code <candidate> <merged>` and the saved blob inventory.
4. Confirm the tag and release name are unused. With release authority, create an annotated `v0.5.0` tag at the verified merge commit, push that tag explicitly and publish the approved GitHub release text. Keep local evidence, profiles, credentials and review archives private.
5. Verify the remote main SHA, peeled tag and release target, title and publication state. Download the source archive, strip only its top-level directory and compare the complete file set and bytes with the reviewed Git archive. Record the result. If anything differs, halt distribution and notify the owner before changing any published reference.
