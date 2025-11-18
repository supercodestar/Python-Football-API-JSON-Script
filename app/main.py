from typing import Dict, List, Optional, Tuple

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .config import settings


app = FastAPI(
    title="ValueShots Backend",
    version="1.0.0",
    description=(
        "Backend for ValueShots.\n"
        "Uses football-data.org to return last-5 shots averages "
        "for both teams of a given match."
    ),
)

ALLOWED_ORIGINS = [
    "http://localhost",
    "http://localhost:5500",
    "http://127.0.0.1:5500",
    "http://127.0.0.1:8000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_origin_regex=r".*",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ShotsResponse(BaseModel):
    homeName: str
    awayName: str
    homeShotsForAvg: float
    homeShotsAgainstAvg: float
    awayShotsForAvg: float
    awayShotsAgainstAvg: float
    line: float
    oddOver: float
    oddUnder: float


def _require_api_key() -> str:
    """Ensure the API key is present, otherwise fail fast."""
    if not settings.api_football_key:
        raise HTTPException(
            status_code=500,
            detail="API key missing. Set API_FOOTBALL_KEY in the environment.",
        )
    return settings.api_football_key


async def _get(path: str, params: Optional[Dict[str, object]] = None) -> Dict[str, object]:
    """Small helper around httpx.get for football-data.org.

    path should start with a leading slash, e.g. '/matches/1035050'.
    """
    _ = _require_api_key()
    headers = {
        "X-Auth-Token": settings.api_football_key,
    }

    url = f"{settings.api_football_base_url}{path}"

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(url, headers=headers, params=params)

    if resp.status_code == 404:
        raise HTTPException(
            status_code=404,
            detail="Resource not found in football-data.org",
        )
    if resp.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=f"Upstream error from football-data.org: {resp.status_code}",
        )

    return resp.json()


async def fetch_match(match_id: int) -> Dict[str, object]:
    """Fetch a single match with full statistics."""
    return await _get(f"/matches/{match_id}")


async def fetch_last_matches_for_team(
    team_id: int,
    competition_id: Optional[int],
    venue: Optional[str],
    limit: int = 5,
) -> List[Dict[str, object]]:
    """Fetch last finished matches for a team, optionally filtered
    by competition and venue (HOME / AWAY)."""
    params: Dict[str, object] = {"status": "FINISHED", "limit": limit}

    if competition_id is not None:
        params["competitions"] = competition_id
    if venue is not None:
        params["venue"] = venue

    data = await _get(f"/teams/{team_id}/matches", params=params)
    return data.get("matches", [])


def compute_shots_averages_for_team(
    team_id: int,
    matches: List[Dict[str, object]],
) -> Tuple[float, float]:
    """Given a list of matches, compute average shots-for and shots-against
    for the specified team.

    We look for the 'statistics.shots' field under homeTeam / awayTeam,
    and skip matches that do not contain statistics.
    """
    shots_for_total = 0.0
    shots_against_total = 0.0
    used = 0

    for match in matches:
        home = match.get("homeTeam") or {}
        away = match.get("awayTeam") or {}

        home_id = home.get("id")
        away_id = away.get("id")

        if home_id == team_id:
            team_stats = home.get("statistics") or {}
            opp_stats = away.get("statistics") or {}
        elif away_id == team_id:
            team_stats = away.get("statistics") or {}
            opp_stats = home.get("statistics") or {}
        else:
            continue

        team_shots = team_stats.get("shots")
        opp_shots = opp_stats.get("shots")

        if team_shots is None or opp_shots is None:
            continue

        shots_for_total += float(team_shots)
        shots_against_total += float(opp_shots)
        used += 1

    if used == 0:
        return 0.0, 0.0

    return shots_for_total / used, shots_against_total / used


@app.get("/health")
async def health() -> Dict[str, str]:
    """Simple health check used by Render and local testing."""
    return {"status": "ok"}


@app.get("/shots", response_model=ShotsResponse)
async def get_shots(
    match_id: int = Query(..., description="football-data.org match id"),
) -> ShotsResponse:
    """Return last-5 shots averages for both teams of the given match."""
    match = await fetch_match(match_id)

    home_team = match.get("homeTeam") or {}
    away_team = match.get("awayTeam") or {}
    competition = match.get("competition") or {}

    home_team_id = home_team.get("id")
    away_team_id = away_team.get("id")
    competition_id = competition.get("id")

    if home_team_id is None or away_team_id is None:
        raise HTTPException(
            status_code=500,
            detail="Unexpected match payload: missing team ids.",
        )

    home_matches = await fetch_last_matches_for_team(
        team_id=home_team_id,
        competition_id=competition_id,
        venue="HOME",
        limit=5,
    )

    away_matches = await fetch_last_matches_for_team(
        team_id=away_team_id,
        competition_id=competition_id,
        venue="AWAY",
        limit=5,
    )

    home_for, home_against = compute_shots_averages_for_team(home_team_id, home_matches)
    away_for, away_against = compute_shots_averages_for_team(away_team_id, away_matches)

    line = 0.0
    odd_over = 0.0
    odd_under = 0.0

    return ShotsResponse(
        homeName=home_team.get("shortName") or home_team.get("name") or "",
        awayName=away_team.get("shortName") or away_team.get("name") or "",
        homeShotsForAvg=round(home_for, 2),
        homeShotsAgainstAvg=round(home_against, 2),
        awayShotsForAvg=round(away_for, 2),
        awayShotsAgainstAvg=round(away_against, 2),
        line=line,
        oddOver=odd_over,
        oddUnder=odd_under,
    )
