from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models import Game
from app.schemas import SteamGameResult
from app.services.game_service import search_and_add_game
from app.services.hltb_service import HLTBService
from app.services.steam_service import SteamService


@pytest.mark.asyncio
async def test_hltb_get_game_times_normalizes_values():
    fake_entry = SimpleNamespace(
        game_name="Half-Life &amp; Opposing Force",
        similarity=0.95,
        main_story=12.5,
        main_extra=0,
        completionist=-1,
    )
    mock_hltb = MagicMock()
    mock_hltb.return_value.search.return_value = [fake_entry]

    with patch("app.services.hltb_service.HowLongToBeat", mock_hltb):
        result = await HLTBService().get_game_times("Half-Life &amp; Opposing Force")

    mock_hltb.return_value.search.assert_called_once_with("Half-Life & Opposing Force")
    assert result == {"main": 12.5, "extra": None, "comp": None}


@pytest.mark.asyncio
async def test_hltb_get_game_times_no_results():
    mock_hltb = MagicMock()
    mock_hltb.return_value.search.return_value = []

    with patch("app.services.hltb_service.HowLongToBeat", mock_hltb):
        result = await HLTBService().get_game_times("Unknown Game")

    assert result == {"main": None, "extra": None, "comp": None}


@pytest.mark.asyncio
async def test_steam_search_games_parses_response():
    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {
        "items": [
            {"id": 400, "name": "Portal", "tiny_image": "https://example.com/400.jpg"}
        ]
    }

    mock_client = AsyncMock()
    mock_client.__aenter__.return_value = mock_client
    mock_client.get = AsyncMock(return_value=mock_response)

    with patch("app.services.steam_service.httpx.AsyncClient", return_value=mock_client):
        results = await SteamService().search_games("Portal")

    assert results == [
        SteamGameResult(id=400, title="Portal", icon_url="https://example.com/400.jpg")
    ]


@pytest.mark.asyncio
async def test_search_and_add_game_skips_duplicate():
    existing = Game(id=400, title="Portal")
    mock_session = AsyncMock()
    mock_session.get = AsyncMock(return_value=existing)

    search_results = [
        SteamGameResult(id=400, title="Portal", icon_url="https://example.com/400.jpg")
    ]
    with (
        patch(
            "app.services.game_service.steam_service.search_games",
            new_callable=AsyncMock,
            return_value=search_results,
        ),
        patch(
            "app.services.game_service.steam_service.get_app_details",
            new_callable=AsyncMock,
        ) as mock_details,
        patch(
            "app.services.game_service.hltb_service.get_game_times",
            new_callable=AsyncMock,
        ) as mock_hltb,
    ):
        game = await search_and_add_game(mock_session, "Portal")

    assert game is existing
    mock_details.assert_not_awaited()
    mock_hltb.assert_not_awaited()
