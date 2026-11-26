import os
from pathlib import Path

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

root = Path(__file__).parent
app = FastAPI(title="GTA Franchise Catalog")
app.mount("/static", StaticFiles(directory=root / "static"), name="static")
templates = Jinja2Templates(directory=root / "templates")
api_url = os.getenv("GTA_API_URL", "http://127.0.0.1:8000").rstrip("/")
fields = {
    "title": "Title", "setting": "Setting", "year": "Year",
    "developer": "Developer", "platforms": "Platforms", "description": "Description",
}


class APIError(Exception):
    def __init__(self, status, message):
        self.status = status
        self.message = message


async def api_request(method, path, **kwargs):
    try:
        async with httpx.AsyncClient(base_url=api_url, timeout=5) as client:
            response = await client.request(method, path, **kwargs)
    except httpx.RequestError as exc:
        raise APIError(503, "The game API is unavailable. Try again shortly.") from exc
    if response.is_error:
        try:
            detail = response.json().get("detail")
        except ValueError:
            detail = None
        if isinstance(detail, list):
            detail = " ".join(f"{error['loc'][-1]}: {error['msg']}" for error in detail)
        raise APIError(response.status_code, detail or "The game API could not complete the request.")
    if response.status_code != 204:
        return response.json()


def page(request, template, status=200, **context):
    return templates.TemplateResponse(request, template, context, status_code=status)


@app.exception_handler(APIError)
async def api_error(request, exc):
    return page(request, "error.html", exc.status, message=exc.message)


@app.get("/")
async def gallery(request: Request, page_number: int = 1):
    page_number = max(page_number, 1)
    page_size = 12
    records = await api_request("GET", "/games/", params={
        "skip": (page_number - 1) * page_size, "limit": page_size + 1,
    })
    return page(request, "gallery.html", games=records[:page_size],
                page_number=page_number, has_next=len(records) > page_size)


@app.get("/games/new")
async def new_game(request: Request):
    return game_form(request, {})


@app.post("/games/new")
async def create_game(request: Request):
    return await save_game(request)


@app.get("/games/{game_id}")
async def details(request: Request, game_id: int):
    game = await api_request("GET", f"/games/{game_id}")
    return page(request, "details.html", game=game)


@app.get("/games/{game_id}/edit")
async def edit_game(request: Request, game_id: int):
    game = await api_request("GET", f"/games/{game_id}")
    return game_form(request, game, game_id)


@app.post("/games/{game_id}/edit")
async def update_game(request: Request, game_id: int):
    return await save_game(request, game_id)


@app.post("/games/{game_id}/delete")
async def delete_game(game_id: int):
    await api_request("DELETE", f"/games/{game_id}")
    return RedirectResponse("/", status_code=303)


def game_form(request, values, game_id=None, error=None, status=200):
    return page(request, "form.html", status, values=values, fields=fields,
                game_id=game_id, error=error)


async def save_game(request, game_id=None):
    async with request.form() as form:
        values = {field: form.get(field, "").strip() for field in fields}
    method = "POST" if game_id is None else "PUT"
    path = "/games/" if game_id is None else f"/games/{game_id}"
    try:
        game = await api_request(method, path, json=values)
    except APIError as exc:
        return game_form(request, values, game_id, exc.message, exc.status)
    return RedirectResponse(f"/games/{game['id']}", status_code=303)
