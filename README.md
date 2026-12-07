# To-dos Application

A small REST API for companies, users and their tasks. It uses FastAPI, SQLAlchemy, Alembic and PostgreSQL. The source assignment is in `../Wiki2/To-dos_Application.md`.

## Run locally

You need Python 3.10 or newer and PostgreSQL. Docker Compose can start the development database.

```powershell
cd Source2
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
docker compose up -d db
alembic upgrade head
python -m app.bootstrap_admin --email admin@example.com --username admin --first-name Admin --last-name User
uvicorn app.main:app --reload
```

Set a long, random `SECRET_KEY` in `.env` before starting the API. The database password in the example is for local development. On macOS or Linux, activate the environment with `source .venv/bin/activate` and copy the example file with `cp .env.example .env`.

Open `http://127.0.0.1:8000/docs` to try the routes. Log in through `/auth/token` with the admin username and password, then use the Authorize button in Swagger UI. Public registration is available at `/auth/register`; new accounts are regular users. The admin can create companies and assign users to them.

## Routes

| Method | Route | Access |
| --- | --- | --- |
| POST | `/auth/register` | Public |
| POST | `/auth/token` | Public |
| GET | `/users/me` | Signed-in user |
| GET | `/users` | Admin |
| PATCH | `/users/{user_id}/company` | Admin |
| GET | `/companies`, `/companies/{company_id}` | Signed-in user |
| POST, PATCH, DELETE | `/companies` and `/companies/{company_id}` | Admin |
| GET, POST | `/tasks` | Signed-in user |
| GET, PATCH, DELETE | `/tasks/{task_id}` | Task owner |

Task status can be `todo`, `in_progress` or `done`. Priority can be `low`, `medium` or `high`. The task list accepts `status`, `priority`, `skip` and `limit` query parameters. Password hashes stay out of API responses, and task queries are scoped to the signed-in user.
