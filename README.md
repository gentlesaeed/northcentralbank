# North Central Bank — Django application

A Django conversion of the original Tkinter banking simulation. It includes customer registration and sign-in, persistent customer accounts, internal transfers, a transaction ledger, checking/savings summaries, illustrative loan and tier requests, reports, and security preferences.

> **Educational simulation only.** This project does not hold or move real money, provide financial services, assess credit, or send two-factor verification codes. Do not enter real financial or sensitive personal information. It is not production-ready banking software.

## Run locally

Requires Python 3.10 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Before running locally, copy `.env.example` to `.env`, then replace every placeholder
value. Generate a new secret key without writing it into source:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Put the generated value in `.env` as `DJANGO_SECRET_KEY`. Never commit `.env`,
private keys, database credentials, or real API credentials. Production values
should be supplied through the hosting provider's environment-variable settings.

Open <http://127.0.0.1:8000/> and create a customer account. Sign in with
the account's username or its unique email address; username/email matching is
case-insensitive when unambiguous, while passwords remain case-sensitive. Use
`python manage.py createsuperuser` to create an administrator for `/admin/`.

The local SQLite database is stored in `db.sqlite3`. For development, Django loads environment settings from `.env` and uses a random ephemeral secret only outside Vercel when no secret is configured. Before any deployment, set a private `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, and `DJANGO_ALLOWED_HOSTS`; serve behind HTTPS and set `DJANGO_SECURE_SSL_REDIRECT=1`, `DJANGO_SECURE_COOKIES=1`, and an appropriate `DJANGO_HSTS_SECONDS` value. Complete a security review before deployment. A real financial service would require a separately designed, independently reviewed security, regulatory, and payment-provider architecture.

## Deploying on Vercel

Vercel detects this Django project from `manage.py` and uses the configured ASGI application. Configure these project environment variables in Vercel for Production (and Preview if used):

- `DJANGO_SECRET_KEY` (or `SECRET_KEY`): a newly generated, private Django secret key.
- `DJANGO_DEBUG`: `0`.
- `DJANGO_ALLOWED_HOSTS`: comma-separated custom hostnames, if using a custom domain. Vercel deployment hostnames are read from Vercel's system environment variables.

The app enables HTTPS-aware secure cookies and redirects on Vercel, and Vercel collects the configured static files during build. SQLite is suitable for local development only; its filesystem is not persistent across Vercel function instances. Configure a persistent external database before relying on registration or saved banking data.

Set `DATABASE_URL` in the Vercel project settings to the connection URL for a
persistent PostgreSQL database. The app intentionally refuses to start on Vercel
without this setting rather than failing later when a request tries to write to
the deployment's ephemeral SQLite filesystem. The Vercel build command runs
`python manage.py migrate --noinput` before collecting static files, so database
migrations are applied before each deployment serves traffic. Configure a
separate persistent `DATABASE_URL` for Preview deployments; do not point
Preview deployments at the production database.

## Tests

```powershell
python manage.py test
```
