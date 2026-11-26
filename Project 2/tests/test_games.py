from datetime import date

import pytest

CONFLICT = {"detail": "An game with that title and setting already exists"}


def test_list_games_empty(client):
    response = client.get("/games/")
    assert response.status_code == 200
    assert response.json() == []


def test_get_seeded_game(client, seeded_db):
    response = client.get("/games/1")
    assert response.status_code == 200
    assert response.json() == {"id": 1, **seeded_db[0]}


def test_create_game(client, sample_game):
    response = client.post("/games/", json=sample_game)
    assert response.status_code == 201
    game = response.json()
    assert type(game["id"]) is int
    assert game == {"id": game["id"], **sample_game}


def test_create_game_is_saved(client, created_game):
    response = client.get(f"/games/{created_game['id']}")
    assert response.status_code == 200
    assert response.json() == created_game


def test_update_game(client, created_game, updated_game):
    url = f"/games/{created_game['id']}"
    expected = {"id": created_game["id"], **updated_game}
    response = client.put(url, json=updated_game)
    assert response.status_code == 200
    assert response.json() == expected
    saved = client.get(url)
    assert saved.status_code == 200
    assert saved.json() == expected


def test_delete_game(client, created_game):
    url = f"/games/{created_game['id']}"
    response = client.delete(url)
    assert response.status_code == 204
    assert response.content == b""
    deleted = client.get(url)
    assert deleted.status_code == 404
    assert deleted.json() == {"detail": "Game not found"}


@pytest.mark.parametrize(
    "method", ["get", "put", "delete"], ids=["get", "put", "delete"]
)
def test_game_not_found(client, sample_game, method):
    kwargs = {"json": sample_game} if method == "put" else {}
    response = client.request(method, "/games/9999", **kwargs)
    assert response.status_code == 404
    assert response.json() == {"detail": "Game not found"}


def test_non_integer_id(client):
    response = client.get("/games/invalid-id")
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["path", "game_id"]


def test_create_duplicate(client, created_game, sample_game):
    response = client.post("/games/", json=sample_game)
    assert response.status_code == 409
    assert response.json() == CONFLICT


def test_create_duplicate_ignores_case(client, created_game, sample_game):
    body = {
        **sample_game,
        "title": sample_game["title"].upper(),
        "setting": sample_game["setting"].lower(),
    }
    response = client.post("/games/", json=body)
    assert response.status_code == 409
    assert response.json() == CONFLICT


def test_update_into_duplicate(client, seeded_db):
    body = {
        **seeded_db[1],
        "title": seeded_db[0]["title"],
        "setting": seeded_db[0]["setting"],
    }
    response = client.put("/games/2", json=body)
    assert response.status_code == 409
    assert response.json() == CONFLICT
    unchanged = client.get("/games/2")
    assert unchanged.status_code == 200
    assert unchanged.json() == {"id": 2, **seeded_db[1]}


def test_update_same_title_and_setting_is_allowed(
    client, created_game, sample_game
):
    body = {**sample_game, "platforms": "PC and console"}
    url = f"/games/{created_game['id']}"
    response = client.put(url, json=body)
    assert response.status_code == 200
    assert response.json() == {"id": created_game["id"], **body}
    assert client.get(url).json() == response.json()


@pytest.mark.parametrize(
    "missing_field",
    ["title", "setting", "year", "developer", "platforms", "description"],
    ids=["title", "setting", "year", "developer", "platforms", "description"],
)
def test_create_missing_field(client, sample_game, missing_field):
    body = sample_game.copy()
    del body[missing_field]
    response = client.post("/games/", json=body)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", missing_field]


@pytest.mark.parametrize(
    "field,bad_value",
    [
        ("year", date.today().year + 1),
        ("year", "not-a-year"),
        ("title", ""),
        ("setting", ""),
    ],
    ids=["future-year", "year-not-int", "empty-title", "empty-setting"],
)
def test_create_invalid_value(client, sample_game, field, bad_value):
    response = client.post("/games/", json={**sample_game, field: bad_value})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]


@pytest.mark.parametrize(
    "params,expected_count",
    [
        ({}, 10),
        ({"limit": 3}, 3),
        ({"limit": 0}, 0),
        ({"skip": 20}, 0),
        ({"skip": 17, "limit": 3}, 1),
        ({"limit": 100}, 18),
    ],
    ids=["default", "limit-three", "zero-limit", "past-end", "last-page", "all"],
)
def test_pagination_counts(client, seeded_db, params, expected_count):
    response = client.get("/games/", params=params)
    assert response.status_code == 200
    results = response.json()
    assert len(results) == expected_count
    skip = params.get("skip", 0)
    expected = [{"id": i + 1, **item} for i, item in enumerate(seeded_db)]
    assert results == expected[skip : skip + params.get("limit", 10)]


@pytest.mark.parametrize(
    "params,field",
    [({"skip": -1}, "skip"), ({"limit": 101}, "limit"), ({"limit": -1}, "limit")],
    ids=["negative-skip", "limit-too-large", "negative-limit"],
)
def test_pagination_invalid(client, params, field):
    response = client.get("/games/", params=params)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", field]


@pytest.mark.parametrize(
    "setting,expected_titles",
    [
        ("Anywhere City", ["Grand Theft Auto 2"]),
        ("blaine", ["Grand Theft Auto V", "Grand Theft Auto Online"]),
        ("Unknown Setting", []),
    ],
    ids=["exact", "lowercase-partial", "no-match"],
)
def test_filter_by_setting(client, seeded_db, setting, expected_titles):
    response = client.get("/games/", params={"setting": setting})
    assert response.status_code == 200
    assert [game["title"] for game in response.json()] == expected_titles
