# Smart Study Manager

Smart Study Manager is a full-stack study task management application built with **Python, Django, HTML, CSS, and JavaScript**. It helps students turn a busy workload into a clear plan: organize tasks by subject, set priorities and deadlines, estimate study time, and track progress in one private dashboard.

**Live demo:** https://smart-study-manager.onrender.com/  
**Source code:** https://github.com/bhargav20-ui/smart-study-manager

## Features

### Authentication and privacy
- Registration, sign-in, and sign-out with Django's authentication system.
- Secure password hashing, Django password validation, and session-based authentication.
- CSRF-protected task mutations and sign-out.
- Per-user task isolation: users can only view, edit, complete, or delete their own tasks.
- Login failure throttling by username and client IP pair.
- Activity history for account and task actions.

### Study planning
- Create, view, update, complete, reopen, and delete tasks.
- Organize tasks with a subject or course label.
- Assign low, medium, or high priority.
- Add an optional estimated study duration in minutes.
- Set deadlines and identify overdue or upcoming work.
- Search by title, subject, or description.
- Filter by status, priority, and subject; sort by due date, priority, or creation date.
- Dashboard cards for total tasks, completed tasks, tasks due within seven days, and overdue tasks.
- Progress percentage, remaining planned minutes, and weekly completion count.
- Built-in 25-minute and 50-minute focus sprints with start, pause, resume, and reset controls.
- Save completed focus sessions against a task or as a general study session.
- Weekly focus totals, all-time study minutes, and recent session history.

### Export and profile
- Export the signed-in user's tasks to CSV for spreadsheet use.
- CSV export protects against common spreadsheet formula injection.
- Profile page with account details, personal task totals, progress, focus totals, and recent activity.
- Database-backed /health/ endpoint for deployment health checks.

### Interface
- Responsive desktop, tablet, and mobile layouts.
- Custom HTML templates and CSS styling.
- JavaScript interactions for password visibility, password strength feedback, form submission feedback, and delete confirmation.
- Accessible labels, status indicators, progress semantics, and helpful empty states.

## Tech stack

| Area | Technologies |
|---|---|
| Backend | Python, Django |
| Frontend | HTML5, CSS3, JavaScript |
| Authentication | Django Authentication and Sessions |
| Database | PostgreSQL in production, SQLite locally |
| Static files | WhiteNoise |
| Deployment | Render, Gunicorn |
| Version control | Git, GitHub |
| Automated tests | Django TestCase, GitHub Actions |

## Project structure

\`\`\`text
smart-study-manager/
├── .github/
│   └── workflows/
│       └── tests.yml
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── core/
│   ├── migrations/
│   ├── admin.py
│   ├── forms.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── static/
│   └── style.css
├── templates/
│   ├── base.html
│   ├── landing.html
│   ├── home.html
│   ├── login.html
│   ├── register.html
│   ├── add_task.html
│   ├── edit_task.html
│   └── profile.html
├── .env.example
├── .gitignore
├── manage.py
├── render.yaml
└── requirements.txt
\`\`\`

## Run locally

### 1. Clone the repository

\`\`\`bash
git clone https://github.com/bhargav20-ui/smart-study-manager.git
cd smart-study-manager
\`\`\`

### 2. Create and activate a virtual environment

Windows:

\`\`\`powershell
python -m venv venv
venv\\Scripts\\activate
\`\`\`

macOS / Linux:

\`\`\`bash
python3 -m venv venv
source venv/bin/activate
\`\`\`

### 3. Install dependencies and configure environment

\`\`\`bash
pip install -r requirements.txt
\`\`\`

Copy \`.env.example\` to \`.env\` and adjust values for your local setup. Load those variables in your terminal or IDE before starting Django. For local development, the application uses SQLite and Django debug mode by default.

### 4. Apply migrations and start the server

\`\`\`bash
python manage.py migrate
python manage.py runserver
\`\`\`

Open http://127.0.0.1:8000/ in your browser.

### 5. Create an administrator (optional)

\`\`\`bash
python manage.py createsuperuser
\`\`\`

## Automated checks

Run the local test suite:

\`\`\`bash
python manage.py test core
\`\`\`

Run Django's deployment checks:

\`\`\`bash
python manage.py check
python manage.py check --deploy
python manage.py makemigrations --check --dry-run
\`\`\`

GitHub Actions runs the test suite and checks for unapplied model changes on pushes and pull requests to \`main\`.

The tests cover authentication, per-user visibility, task ownership, subject and priority filters, planning field validation, CSV privacy and formula safety, login throttling, focus-session ownership and validation, and the health endpoint.

## Deployment (Render)

A Render Blueprint configuration is included in \`render.yaml\`. Review the service settings before applying it to an existing Render account. The existing live service is not changed merely by adding this file to GitHub.

Configure these environment variables in the Render service:

| Variable | Purpose |
|---|---|
| \`DJANGO_DEBUG\` | Set to \`False\` |
| \`DJANGO_SECRET_KEY\` | Unique generated secret; never commit it |
| \`DJANGO_ALLOWED_HOSTS\` | Your Render hostname |
| \`DJANGO_CSRF_TRUSTED_ORIGINS\` | Your HTTPS Render origin |
| \`SQLITE_DATABASE_PATH\` | Optional absolute path on a mounted persistent disk |

Build command:

\`\`\`bash
pip install -r requirements.txt && python manage.py collectstatic --noinput
\`\`\`

Start command:

\`\`\`bash
python manage.py migrate && gunicorn --bind 0.0.0.0:$PORT config.wsgi:application
\`\`\`

The /health/ endpoint checks database connectivity and can be used as the Render health check path.



## Keeping accounts across restarts

Use a durable PostgreSQL database in production. Save its TLS connection string as DATABASE_URL in the service environment. Render startup refuses to use the temporary filesystem for accounts. For a single-instance disk installation, SQLITE_DATABASE_PATH must point directly inside a mounted persistent directory. Keep DJANGO_SECRET_KEY stable and private.

Before replacing a live SQLite service, obtain a private verified backup including users and tasks. Pause writes while moving the data. Run migrations on the destination and transfer records with original identifiers and password hashes. Never upload a dump to GitHub. Verify user, task and focus counts and log in with a test account after a full restart. Keep the source backup until verified. An empty destination cannot restore previously erased accounts.

Sign in with a username or an unambiguous email address. Username capitalization is flexible for unique matches. The optional 14-day sign-in applies only to this device. Session expiry does not erase accounts.

## Author

**Bhargav**  
GitHub: https://github.com/bhargav20-ui
