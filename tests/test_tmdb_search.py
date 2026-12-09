# ruff: noqa: S101

from unittest.mock import AsyncMock

import httpx
import pytest

from src import tmdb

SPECIAL = "Neon.Breakwater.Patrol.S00E08.Christmas.Special.2025.2160p.WEB-DL.DDP2.0.H.265-EXAMPLE.mkv"
SERIES = {"id": 90000101, "name": "Neon Breakwater Patrol", "first_air_date": "2011-10-25"}
UNRELATED_MOVIE = {"id": 90000102, "title": "The Copper Quay Riddle", "release_date": "2024-03-21"}


@pytest.mark.asyncio
@pytest.mark.parametrize("episode_results", [[SERIES], [SERIES, {"id": 90000103, "name": "Breakwater Clinic", "first_air_date": "2025-02-01"}], []])
async def test_episode_search_uses_episode_air_year_and_skips_movie_fallback(monkeypatch, episode_results):
    requests = []

    def search(request):
        requests.append(request.url)
        if request.url.path.endswith("/search/movie"):
            results = [UNRELATED_MOVIE]
        elif request.url.params.get("year") == "2025":
            results = episode_results
        else:
            results = []
        return httpx.Response(200, json={"results": results})

    manager = tmdb.TmdbManager({"DEFAULT": {"tmdb_api": "test-key"}})
    async_client = httpx.AsyncClient
    monkeypatch.setattr(tmdb.httpx, "AsyncClient", lambda: async_client(transport=httpx.MockTransport(search)))
    monkeypatch.setattr(tmdb.asyncio, "sleep", AsyncMock())
    monkeypatch.setattr(tmdb, "prompt_in_thread", AsyncMock(return_value=""))

    result = await manager.get_tmdb_id(SERIES["name"], 2025, "TV", SPECIAL, unattended=True)

    assert result == (SERIES["id"] if episode_results else 0, "TV")
    assert any(url.params.get("year") == "2025" for url in requests)
    assert all(url.path.endswith("/search/tv") for url in requests)
