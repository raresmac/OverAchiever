from unittest.mock import AsyncMock, patch

from app.config import settings
from app.models import Game
from app.schemas import SteamGameResult


def test_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {
        "message": f"Welcome to the {settings.PROJECT_NAME} API!",
        "docs": "/docs",
    }


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION,
    }


def test_steam_search(client):
    fake_results = [
        SteamGameResult(id=400, title="Portal", icon_url="https://example.com/portal.jpg")
    ]
    with patch(
        "app.api.steam.steam_service.search_games",
        new_callable=AsyncMock,
        return_value=fake_results,
    ):
        response = client.get("/steam/search", params={"q": "Portal"})

    assert response.status_code == 200
    assert response.json() == {
        "results": [
            {"id": 400, "title": "Portal", "icon_url": "https://example.com/portal.jpg"}
        ]
    }


def test_list_games(client):
    fake_games = [Game(id=400, title="Portal", hltb_main=3.0)]
    with patch(
        "app.api.games.list_games",
        new_callable=AsyncMock,
        return_value=fake_games,
    ):
        response = client.get("/games/")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["id"] == 400
    assert data[0]["title"] == "Portal"
    assert data[0]["hltb_main"] == 3.0


def test_get_game_not_found(client):
    with patch(
        "app.api.games.get_game",
        new_callable=AsyncMock,
        return_value=None,
    ):
        response = client.get("/games/999999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Game not found."


def test_search_and_add_not_found(client):
    with patch(
        "app.api.games.search_and_add_game",
        new_callable=AsyncMock,
        return_value=None,
    ):
        response = client.post("/games/search-and-add", params={"q": "NonexistentGame"})

    assert response.status_code == 404


def test_search_and_add_success(client):
    fake_game = Game(
        id=292030,
        title="The Witcher 3: Wild Hunt",
        developer="CD PROJEKT RED",
        hltb_main=51.5,
        hltb_extra=103.0,
        hltb_comp=173.0,
    )
    with patch(
        "app.api.games.search_and_add_game",
        new_callable=AsyncMock,
        return_value=fake_game,
    ):
        response = client.post("/games/search-and-add", params={"q": "The Witcher 3"})

    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 292030
    assert data["title"] == "The Witcher 3: Wild Hunt"
    assert data["hltb_main"] == 51.5
