# Local web development

Run from the repository root in PowerShell with Python 3.14 and the project's virtual environment. Install the pinned packages into that environment. Keep the environment variable below in the shell that runs Django. Generating a new key invalidates earlier signed sessions.

```powershell
.\.venv\Scripts\python.exe -m pip --require-virtualenv install -r requirements.txt
$env:MEDISTOCK_DJANGO_SECRET_KEY = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(64))"
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Open http://127.0.0.1:8000/ and sign in with the locally provisioned account. Use the language selector before or after login. A same-site cookie stores the browser preference for one year. The sign-out button ends the authenticated session. Keep the development server on loopback.

The web application stores accounts, sessions, inventory and movements in `data/django-development.sqlite3`. Django tests create a uniquely named SQLite file in the system temporary directory and remove it after the run. Run `python manage.py test` with the environment active and the secret set. Run `python -m pytest -q` for the CLI suite.

## Translation workflow

English is the source language. Maintain German and Persian messages in `locale/<language>/LC_MESSAGES/django.po`. When editing messages with GNU gettext on PATH, run `python manage.py makemessages -l de -l fa --ignore=".venv/*"` followed by `python manage.py compilemessages -l de -l fa --ignore=".venv/*"`. Include both the edited PO and compiled MO files so the web interface works on machines without gettext.

GNU gettext was unavailable on the development machine. Its Python installation included `Tools/i18n/msgfmt.py`, used as `python PATH_TO/msgfmt.py -o locale/fa/LC_MESSAGES/django.mo locale/fa/LC_MESSAGES/django.po` (repeat for de). This compiles existing PO files. Message extraction requires GNU gettext.

## Inventory and security checkpoint

Apply inventory.0001_initial with the migrate command above. Run python manage.py test inventory for stock transactions, contention and synthetic migration. See the [rehearsal procedure](MIGRATION.md).

Task 08 verified CSRF tokens in both forms on the login and account pages, successful and rejected POSTs, rotation of the session identifier, inactive-user rejection, same-site redirect checks, and cookie behavior. The account page uses the existing translated title and keeps the MediStock name. The built-in LoginView retains its default behavior for signed-in visitors. SecurityMiddleware, clickjacking protection, CSRF checks, password hashing, HttpOnly session cookies and SameSite policy are present in development.

Before deployment, provision and rotate persistent secrets through a secret manager, validate trusted hosts and proxy settings, enforce HTTPS with secure session and CSRF cookies, then stage HSTS after validating HTTPS across the intended domains. Review frame, content-type and referrer headers and establish a content security policy. Define login rate limits, privacy-aware authentication audit logs and retention, provisioning and deactivation, password validation and reset procedures. Set and test idle and absolute session limits, logout and browser retention policies for shared workstations. Production controls require deployment-specific verification.

## D6 read-only integration

Run `python manage.py migrate` to apply the ledger migration and create permissions. Assign `inventory.view_catalogitem` to a local test user through Django account administration or the shell. Sign in, then open the Inventory summary link on the account page or visit `/inventory/summary/`. Anonymous visitors are redirected to login and authenticated visitors without permission receive HTTP 403. The page accepts GET and HEAD. It presents localized headings and quantities and isolates technical IDs left to right. Configure the business timezone with `MEDISTOCK_INVENTORY_TIME_ZONE` before starting Django. UTC is the default.

The inventory write permissions and production security requirements above apply independently of access to the summary. Before operational deployment confirm facility time policy, least-privilege grants, restricted database access and backup restoration.

Create a fresh environment with `py -3.14 -m venv .venv` if needed. Run both test suites after installation. An invalid business timezone fails during Django startup. Verify the configured identifier with `python manage.py check`. On Windows install the pinned tzdata wheel with the other requirements. For the D7 benchmark run `python -m benchmarks.inventory` with the development secret set. For recovery and ledger health checks follow the [recovery guide](MIGRATION.md).
