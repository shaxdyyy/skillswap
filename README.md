# SkillSwap

**Teach what you know. Learn what you love. Earn while you study.**

A complete Django application connecting students from any college for free skill exchanges and paid one-to-one lessons. Built with **Python, Django, HTML, CSS, JavaScript, and relational databases**. Supports **MySQL locally**, **PostgreSQL online**, and an easy **SQLite local demo**.

**Live website:** https://skillswap-students.vercel.app/  
**GitHub:** https://github.com/shaxdyyy/skillswap  
**Source ZIP:** https://github.com/shaxdyyy/skillswap/archive/refs/heads/main.zip

## What you can demonstrate

- Registration, login, password validation, login throttling, and password reset flow.
- Public student profiles with college, skills, proficiency, language, timezone, and availability.
- Reciprocal skill recommendations with readable explanations; cross-college discovery and search.
- Exchange requests with accept, decline, and cancel actions.
- A paid lesson marketplace: student-created listings, prices in INR, duration, teaching mode, and booking requests.
- Private messages for accepted requests.
- Session proposals, partner confirmation, overlap prevention for both students, cancellation, no-show reporting, and calendar downloads.
- Completion confirmed by both students; one review per participant per completed session.
- Tutor earnings tracking based on learner-reported and tutor-confirmed direct payments.
- In-app notifications, report/block controls, staff overview, and Django administration.
- Responsive desktop and mobile layouts, keyboard focus states, labels, and reduced-motion support.

**Payments:** learners and tutors arrange payment directly. This version does not process card/UPI payments, hold money, pay out to students, or issue automatic refunds. The earnings screen is a record of confirmations, not a wallet. A payment gateway can be integrated later with proper merchant credentials and verified server-side webhooks.

## Fastest Windows setup

1. Install **Python 3.12–3.14** from [python.org](https://www.python.org/downloads/). Enable **Add Python to PATH**.
2. Download this repository using **Code → Download ZIP** and extract it completely.
3. Double-click **START_SKILLSWAP.bat**.
4. First run creates an isolated environment, installs dependencies, prepares a local demo database, and opens **http://127.0.0.1:8020/**.
5. Keep its terminal window open while using the local website. Press **Ctrl+C** to stop.

The shared local handoff package can include a `wheelhouse/` folder for offline installation on **64-bit Windows with Python 3.14**. A normal GitHub download installs dependencies from PyPI on the first run. Python itself must already be installed. Subsequent runs do not need to reinstall unchanged dependencies.

No Node.js build, paid AI API, or cloud account is needed to run the local demo. To use MySQL for your academic submission, follow the next section.

### Local sample accounts

The launcher enables these **only for a local database in demo mode**:

| Username | Password | Can teach | Wants to learn |
| --- | --- | --- | --- |
| `demo_arjun` | `LearnTogether!2026` | Python | Graphic Design |
| `demo_sara` | `LearnTogether!2026` | Graphic Design | Python |

All sample profiles and colleges are labelled demonstrations. They are not verified students or university affiliations. Online sample accounts start with unusable passwords; register your own account to use the live app. The online build never enables shared demo passwords.

## MySQL setup

Use MySQL **8.0.11+** or **8.4 LTS**. Create a database and an application user from your MySQL administrator console:

```sql
CREATE DATABASE skillswap CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'skillswap'@'localhost' IDENTIFIED BY 'replace-with-your-own-strong-password';
GRANT ALL PRIVILEGES ON skillswap.* TO 'skillswap'@'localhost';
```

After initial launcher setup, edit your private `.env`:

```dotenv
DB_ENGINE=mysql
MYSQL_DATABASE=skillswap
MYSQL_USER=skillswap
MYSQL_PASSWORD=your-own-strong-password
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
DATABASE_URL=
DEMO_MODE=True
```

Run `START_SKILLSWAP.bat` again. Migrations and sample data are applied to MySQL. Switching databases does not move existing SQLite data; it starts the selected database with its own records. Keep `.env` out of Git.

Optional Docker setup is provided in `docker-compose.yml`. Set `MYSQL_PASSWORD` and `MYSQL_ROOT_PASSWORD` in `.env`, then run `docker compose up -d`. If connecting to Docker's published port, use `MYSQL_HOST=127.0.0.1`. Install Docker separately; it is not required for the normal launcher.

The MySQL adapter uses PyMySQL for a compiler-free Windows setup. `skills/mysql_backend/base.py` documents its compatibility adapter. MySQL transactions and foreign keys are required; use InnoDB. Review the automated MySQL CI job on the repository's Actions page for current test results.

## Manual setup on Windows, macOS, or Linux

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
# Copy .env.example to .env and set a random SECRET_KEY.
python manage.py migrate
python manage.py seed_demo --with-logins
python manage.py collectstatic --noinput
python scripts/local_server.py
```

For development with automatic reload, set `DEBUG=True` in `.env` and run `python manage.py runserver 127.0.0.1:8020`. Do not expose the development server publicly.

## Administrator access

Run **CREATE_ADMIN.bat**, or:

```bash
python manage.py createsuperuser
```

Choose your own credentials. There is no hard-coded administrator password. Sign in and open `/manage/` for the staff overview or `/admin/` for full record management, skill catalogue editing, user suspension, listing moderation, and report resolution.

## Online hosting

The app supports Vercel's Django runtime with a persistent **Neon PostgreSQL** database. The database is a separate service; local SQLite files are never used as online storage.

1. Import the GitHub repository into Vercel using the Django framework preset.
2. Create/connect a Neon database from Vercel Marketplace. Select a free plan if it meets your needs. The integration supplies `DATABASE_URL`.
3. Set encrypted/sensitive environment variables:

| Variable | Value |
| --- | --- |
| `SECRET_KEY` | A long random secret unique to the deployment |
| `DEBUG` | `False` |
| `ALLOWED_HOSTS` | Exact deployed hostnames, comma-separated |
| `CSRF_TRUSTED_ORIGINS` | Exact `https://` origins, comma-separated |
| `DEMO_MODE` | `True` for the labelled project demonstration |
| `SEED_SAMPLE_DATA` | `True` for labelled sample profiles, `False` for catalogue only |
| `DATABASE_URL` | Provider-supplied pooled PostgreSQL URL with SSL |

4. Use the tracked `vercel.json` build configuration. It runs checks, migrations, idempotent seeding, and static collection at build time.
5. Set the Vercel function region near the database. The included configuration uses `iad1`.
6. Deploy, check `/health/`, create a real test account, and exercise requests and scheduling.

Use separate databases for previews if previews are enabled. Do not point untrusted preview deployments at production data. Migrations currently run during the production build; larger deployments should use a controlled release migration step to coordinate concurrent releases. Never commit a connection URL, database password, live user data, `.runtime/`, or `.env`.

Free hosting plans have quotas and provider policies that can change. No paid plan is required by the application code. Email delivery and integrated payments require separate configuration.

## Test the application

```bash
python manage.py test --settings=config.test_settings
python manage.py makemigrations --check --dry-run
python manage.py check
```

The test settings use an isolated SQLite database by default and never mutate the normal application database. For a separate MySQL test server, set `TEST_USE_CONFIGURED_DB=1` and the MySQL variables. The test database user needs permission to create and remove Django's `test_skillswap` database; do not use production credentials for tests.

GitHub Actions includes both SQLite and MySQL 8.4 jobs. See [docs/VALIDATION.md](docs/VALIDATION.md) for observed validation and known limits.

## How matching works

Student A teaches Python and wants Graphic Design. Student B teaches Graphic Design and wants Python. Both directions match, so B is recommended to A.

Ranking points = `10 × (number of skills A can learn from B + number B can learn from A) + 3 if their preferred language matches`. Higher points rank first; student ID breaks ties. Ratings do not bury new students. Self, inactive, blocked, and one-way-only profiles are excluded from mutual recommendations. No AI API call or invented confidence percentage is involved. Availability is shown to users; session times are explicitly proposed and confirmed rather than inferred from free text.

## Project documentation

- [Project report, data model, and architecture](docs/PROJECT_REPORT.md)
- [Showcase walkthrough and viva preparation](docs/DEMO_GUIDE.md)
- [Validation and known limitations](docs/VALIDATION.md)

The main implementation is in `skills/models.py`, `skills/services.py`, `skills/forms.py`, and `skills/views.py`. `config/` contains Django configuration; `templates/` and `static/` contain the frontend. The initial migration is tracked under `skills/migrations/`.

## Forward it to your friend

Share **https://github.com/shaxdyyy/skillswap**. Your friend can download the source, follow the Windows setup, create their own administrator account, and use the demonstration guide. Their local data and credentials remain separate from the online site. For showcasing, explain the implementation and credit any assistance or libraries according to your institution's rules.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Python is not found | Install Python and enable Add Python to PATH; reopen the terminal |
| First install cannot reach PyPI | Check connectivity, or use the supplied offline wheelhouse with Windows/Python 3.14 |
| An old project opens on localhost | Use `http://127.0.0.1:8020/`; SkillSwap does not use GIA's ports |
| Port 8020 is already in use | Stop the earlier SkillSwap terminal with Ctrl+C; the launcher detects a healthy existing instance |
| MySQL access denied | Check the user, password, host grant, and whether MySQL is running |
| No mutual matches | Add both teaching and learning skills that match another student in both directions |
| Session does not complete yet | Wait until its end time, then both students confirm completion |
| Password reset email is absent | Configure SMTP; local console reset links are printed to the server terminal |
| New static changes are missing | Run `python manage.py collectstatic --noinput` and restart the local server |

Version **1.0.0**. This is a functional academic project and starter application; it is not an audited commercial payment marketplace.
