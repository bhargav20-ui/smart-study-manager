# Smart Study Manager

Smart Study Manager is a full-stack study task management web application built with **Python, Django, HTML, CSS, and JavaScript**. It helps students create a personal study plan, manage deadlines, and track completed work through an authenticated dashboard.

**Live demo:** https://smart-study-manager.onrender.com/  
**Source code:** https://github.com/bhargav20-ui/smart-study-manager

## Features

### Account authentication
- User registration, sign-in, and sign-out using Django's authentication system.
- Secure password hashing and Django password validation.
- Session-based authentication and CSRF protection.
- Activity history for important account and task actions.

### Personal task management
- Create, view, update, complete, reopen, and delete study tasks.
- Add an optional task description and a due date.
- Each task is associated with its owner through a Django foreign key.
- Dashboard queries and task detail actions are restricted to the signed-in user.
- Task state changes and deletion use POST requests with CSRF tokens.

### Dashboard and productivity
- Summary cards for total, completed, pending, and overdue tasks.
- Completion percentage and visual progress indicator.
- Search tasks by title or description.
- Filter tasks by all, pending, completed, or overdue status.
- Profile page with personal statistics and recent activity.

### Interface
- Responsive layouts for desktop, tablet, and mobile.
- Custom HTML templates and CSS styling.
- JavaScript interactions for password visibility, password strength feedback, form submission feedback, and delete confirmation.
- Accessible form labels, button states, and empty-state guidance.

## Tech stack

| Area | Technologies |
|---|---|
| Backend | Python, Django |
| Frontend | HTML5, CSS3, JavaScript |
| Authentication | Django Authentication and Sessions |
| Database | SQLite |
| Static files | WhiteNoise |
| Deployment | Render, Gunicorn |
| Version control | Git, GitHub |

## Project structure

\`\`\`text
smart-study-manager/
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
├── manage.py
├── requirements.txt
└── README.md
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

### 3. Install dependencies and prepare the database

\`\`\`bash
pip install -r requirements.txt
python manage.py migrate
\`\`\`

### 4. Create an administrator (optional)

\`\`\`bash
python manage.py createsuperuser
\`\`\`

### 5. Start the development server

\`\`\`bash
python manage.py runserver
\`\`\`

Open http://127.0.0.1:8000/ in your browser.

## Run tests

\`\`\`bash
python manage.py test core
\`\`\`

The test suite covers authentication, per-user task visibility, ownership checks, task creation, and POST-only task actions.

## Deployment notes

The repository is configured for Render with Gunicorn and WhiteNoise. Set these environment variables in the deployment service:

| Variable | Example / purpose |
|---|---|
| \`DJANGO_DEBUG\` | \`False\` in production |
| \`DJANGO_SECRET_KEY\` | A unique, private Django secret |
| \`DJANGO_ALLOWED_HOSTS\` | Your Render hostname, e.g. \`smart-study-manager.onrender.com\` |
| \`DJANGO_CSRF_TRUSTED_ORIGINS\` | Your HTTPS Render origin, e.g. \`https://smart-study-manager.onrender.com\` |

Build command:

\`\`\`bash
pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate
\`\`\`

Start command:

\`\`\`bash
gunicorn config.wsgi:application
\`\`\`

**Database note:** SQLite is retained to keep the existing deployment simple. A SQLite database on an ephemeral hosting filesystem can be lost when the service is replaced or redeployed. Use a persistent disk or migrate to PostgreSQL before relying on the live deployment for long-term task data or multiple application instances.

## Author

**Bhargav**  
GitHub: https://github.com/bhargav20-ui
