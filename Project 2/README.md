# GTA Franchise Catalog

A full-stack project based on the Lab 6 Art API and its pytest suite. The FastAPI backend stores game records in SQLite through SQLAlchemy and validates requests with Pydantic. The separate FastAPI/Jinja frontend uses HTTPX to talk to the API. Only the API opens the database.

## Run locally

Use Python 3.12 or later. From the project root:

```powershell
uv venv --python 3.12
uv pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

In a second terminal at the project root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn gallery.main:app --port 8001
```

I created this GTA catalog as a full-stack project. It includes a website where you can browse games and an API that lets you add, view, edit, and delete them. The game information is saved in a SQLite database.

To try it, start the API and the gallery, then open the gallery and API documentation. The catalog includes GTA games and story expansions through GTA VI, along with the 2021 remastered trilogy. I grouped ports, bundles, and GTA Online updates with their related games.

The API fills the database when it first starts. If you already have a database with the original three games, restarting the API adds the expanded catalog while keeping your saved changes. Set GTA_API_URL before starting the gallery if your API uses a different address.

## Project layout

- `app/` contains the backend routes, database model, validation schemas, and seed data.
- `gallery/` contains the separate web app, templates, and stylesheet.
- `tests/` contains the API tests, which use an isolated in-memory SQLite database.

## API operations

| Operation | Request | Success |
| --- | --- | --- |
| Create | POST /games/ | 201 and the record with its ID |
| Read all | GET /games/ | 200 and a paginated list of records |
| Read one | GET /games/{id} | 200 and the matching record |
| Update | PUT /games/{id} | 200 and the saved record |
| Delete | DELETE /games/{id} | 204 and an empty body |

Run the test suite with `.\.venv\Scripts\python.exe -m pytest -q`.

