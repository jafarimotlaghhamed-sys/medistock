# Local web development

Use PowerShell with Python 3.14 in a **fresh educational checkout** containing only `data/.gitkeep` under data. If a database already exists, use the [isolated copy](#review-the-ordinary-application-on-an-empty-synthetic-database) instead. Create a virtual environment with `py -3.14 -m venv .venv` if needed. Install the pins for that environment. Keep the generated secret in the current shell. Generating a new key invalidates earlier signed sessions. Use a fictional administrator for this disposable exercise.

```powershell
.\.venv\Scripts\python.exe -m pip --require-virtualenv install -r requirements.txt
$env:MEDISTOCK_DJANGO_SECRET_KEY = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(64))"
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --insecure
```

Open http://127.0.0.1:8000/ and sign in with the locally provisioned account. Use the language selector before or after login. A same-site cookie stores the browser preference for one year. The sign-out button ends the authenticated session. Keep the development server on loopback.

The web application stores accounts, sessions, inventory and movements in `data/django-development.sqlite3`. Django tests create a uniquely named SQLite file in the system temporary directory and remove it after the run. Run `python manage.py test` with the environment active and the secret set. Run `python -m pytest -q` for the CLI suite.

## Local frontend

The local server uses the staticfiles development handler with `--insecure` because DEBUG is false. Use it on loopback. A deployment needs a separately configured static asset service. See the [Django 5.2 static files guide](https://docs.djangoproject.com/en/5.2/howto/static-files/).

### Isolated Emerald Nexus prototype

From the repository root, use a temporary key in a separate PowerShell session. No account, migration, inventory file or seed command is required.

```powershell
$env:MEDISTOCK_DJANGO_SECRET_KEY = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(64))"
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8014 --settings=prototype.settings --insecure
```

Open `http://127.0.0.1:8014/`. Follow Inventory for the paged lot register, or Receipt preview to validate synthetic input. Preferences offers the active languages and themes. The navigation toggle works at every width. Quick navigation opens a keyboard-accessible dialog. Stop the local server with Ctrl+C. The default application URLconf is independent of this review server. See the [capability matrix and design system](FRONTEND.md).

### Review the ordinary application on an empty synthetic database

From the repository root in a separate PowerShell session, copy the application code into a fresh temporary directory. The new directory becomes Django's base directory, so migration and sign-in use a separate database. Use fictional account details at the interactive prompt.

```powershell
$reviewPython = (Resolve-Path .\.venv\Scripts\python.exe).Path
$reviewDir = Join-Path ([IO.Path]::GetTempPath()) ("medistock-review-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $reviewDir -ErrorAction Stop | Out-Null
Copy-Item -LiteralPath 'manage.py','medistock_web','accounts','inventory','src','templates','locale','static' -Destination $reviewDir -Recurse -ErrorAction Stop
New-Item -ItemType Directory -Path (Join-Path $reviewDir 'data') -ErrorAction Stop | Out-Null
$env:MEDISTOCK_DJANGO_SECRET_KEY = & $reviewPython -c "import secrets; print(secrets.token_urlsafe(64))"
Set-Location -LiteralPath $reviewDir
& $reviewPython manage.py migrate --noinput
& $reviewPython manage.py createsuperuser
& $reviewPython manage.py runserver 127.0.0.1:8000 --insecure
```

Open `http://127.0.0.1:8000/`, sign in with the synthetic account and open Inventory summary. The empty table is the expected result for this fresh database. Ctrl+C stops the review server.

The isolated review procedure above also supports the real operational screens. For write workflows select the catalog, open an item, and follow the relevant lot or operation link. Use a synthetic account with the appropriate grants described below.

## Translation workflow

English is the default and source. Ten translations ship under `locale/<locale>/LC_MESSAGES/`, including `zh_Hans` for `zh-hans`. Maintain both django.po and django.mo. With GNU gettext already available, run `python manage.py makemessages -a --ignore=".venv/*" --ignore="build/*"` and review each catalog before `python manage.py compilemessages --ignore=".venv/*" --ignore="build/*"`. The [review guide](PACKAGE4_READINESS.md) includes the Windows compiler alternative and isolated checks.

The language form uses POST and CSRF. Persian and Arabic expose a second display selector. Automatic mode pairs the local calendar with Gregorian. Gregorian-only is a browser cookie, separate from the input selector. Changing preferences navigates to a GET. Finish or discard a form before switching languages. Confirmations are never automatically resubmitted.

For a new receipt, choose the input calendar explicitly. Gregorian remains the default. In Persian and Arabic use four year digits, two month digits and two day digits separated by hyphens or slashes. Check the Gregorian equivalent and blocked-stock warning before confirming. Enter whole quantities as ungrouped decimal digits, including Persian or Arabic digits. IDs and lot numbers retain their text. [Calendar limits](FRONTEND.md#calendar-scope-and-reference-checks) apply to both entry and display.

If another tab switches to a language without the chosen calendar, the form clears the old date, selects Gregorian and focuses the error summary. Enter the date again in the indicated calendar. The Windows compilation example in the review guide covers all ten translated catalogs.

## Inventory and security checkpoint

The migrate command above applies both inventory migrations. Run `python manage.py test inventory` for stock transactions, contention and synthetic migration. See the [rehearsal procedure](MIGRATION.md).

Task 08 verified CSRF tokens in both forms on the login and account pages, successful and rejected POSTs, rotation of the session identifier, inactive-user rejection, same-site redirect checks, and cookie behavior. The account page uses the existing translated title and keeps the MediStock name. The built-in LoginView retains its default behavior for signed-in visitors. SecurityMiddleware, clickjacking protection, CSRF checks, password hashing, HttpOnly session cookies and SameSite policy are present in development.

Before deployment, provision and rotate persistent secrets through a secret manager, validate trusted hosts and proxy settings, enforce HTTPS with secure session and CSRF cookies, then stage HSTS after validating HTTPS across the intended domains. Review frame, content-type and referrer headers and establish a content security policy. Define login rate limits, privacy-aware authentication audit logs and retention, provisioning and deactivation, password validation and reset procedures. Set and test idle and absolute session limits, logout and browser retention policies for shared workstations. Production controls require deployment-specific verification.

## D6 read-only integration

On the disposable database, use the Django shell to assign `inventory.view_catalogitem` to a local test user. Sign in, then open Inventory summary or visit `/inventory/summary/`. Anonymous visitors are redirected to login and authenticated visitors without permission receive HTTP 403. The page accepts GET and HEAD. It presents localized headings and quantities and isolates technical IDs left to right. Configure the business timezone with `MEDISTOCK_INVENTORY_TIME_ZONE` before starting Django. UTC is the default.

The inventory write permissions and production security requirements above apply independently of access to the summary. Before operational deployment confirm facility time policy, least-privilege grants, restricted database access and backup restoration.

An invalid business timezone fails during Django startup. Verify the configured identifier with `python manage.py check`. On Windows the pins include tzdata. For the workspace benchmark run `python -m benchmarks.workspace` with the development secret set. For recovery and ledger health checks follow the [recovery guide](MIGRATION.md).

## Operational workspace

Sign in to the separate synthetic application and start at `/`. The sidebar and Ctrl+K/Cmd+K show destinations available to that account. The command search opens the catalog with a GET filter. Escape closes the dialog and restores keyboard focus.

For a first exercise, create item `0001` with minimum 2. Open it, choose **Receive new lot** and enter lot `0007-A`, quantity 5, a future expiry and a synthetic reason. Review and confirm. Issue 3 by FEFO and check that 2 remain available and the item appears under low stock. Select **All** above a scoped batch or movement register to clear the scope and filters.

When identifying a record, a displayed `\u0020` denotes a leading, trailing or extra space. Other nonprinting characters use Unicode escapes and literal backslashes display doubled. Open the linked record to prefill the original key. The stored identifier and links retain the original characters.

| Screen or action | Required inventory permissions |
|---|---|
| Catalog, item, low-stock alerts and summary | view_catalogitem |
| Lots, batch detail and expiration alerts | view_catalogitem + view_batch |
| History, movement detail and recent dashboard movements | Both read grants above + view_stockmovement |
| Create, edit or delete catalog metadata | view_catalogitem + the matching add/change/delete_catalogitem |
| Receive a new or existing lot, issue or dispose | Both catalog and batch read grants + receive_stock, issue_stock or dispose_stock respectively |

Select an item or a lot from its register to prefill the relevant action. Enter a whole-unit quantity and reason. Review the item, lot, date, exact quantity and any warning. For FEFO read the provisional allocation, including additional pages when shown. Confirmation posts once within ten minutes. A changed allocation or balance requires a new review. When an outcome is uncertain, check the batch and movement history with an authorized reader before starting another operation. Expired, unused tickets can be removed with Django's normal session expiry maintenance.
