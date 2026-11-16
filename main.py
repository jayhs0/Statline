import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from nba_api.stats.static import players as nba_players
from sqlalchemy import create_engine, text

from load_player import save_player

load_dotenv()
db_url = os.getenv("DATABASE_URL", "")
db_url = db_url.replace("postgresql+psycopg://", "postgresql://")
db_url = db_url.replace("postgres://", "postgresql://")
engine = create_engine(db_url)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

app = FastAPI(title="Player Stats API")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def home():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


def find_in_db(name: str):
    query = text("""
        SELECT id, full_name
        FROM players
        WHERE full_name ILIKE :pattern
        ORDER BY full_name
        LIMIT 20
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, {"pattern": f"%{name}%"}).mappings().all()
    return [dict(r) for r in rows]


@app.get("/players/search")
def search_players(name: str):
    results = find_in_db(name)
    if results:
        return results

    # Not in our database yet, so look for them in nba_api and save them
    matches = nba_players.find_players_by_full_name(name)
    if not matches:
        return []

    try:
        for match in matches[:3]:
            save_player(match)
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Could not fetch that player from the NBA data source. Try again in a moment.",
        )

    return find_in_db(name)


@app.get("/players/{player_id}/stats/seasons")
def all_seasons(player_id: int):
    query = text("""
        SELECT s.season, s.team, s.games_played,
               s.points, s.rebounds, s.assists,
               ROUND(CAST(s.points AS numeric) / NULLIF(s.games_played, 0), 1) AS ppg,
               ROUND(CAST(s.rebounds AS numeric) / NULLIF(s.games_played, 0), 1) AS rpg,
               ROUND(CAST(s.assists AS numeric) / NULLIF(s.games_played, 0), 1) AS apg
        FROM nba_season_stats s
        WHERE s.player_id = :pid
        ORDER BY s.season, s.team
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, {"pid": player_id}).mappings().all()
    if not rows:
        raise HTTPException(status_code=404, detail="No stats found for that player")
    return [dict(r) for r in rows]


@app.get("/players/{player_id}/stats/season/{season}")
def season_stats(player_id: int, season: str):
    query = text("""
        SELECT p.full_name, s.season, s.team, s.games_played,
               s.points, s.rebounds, s.assists,
               ROUND(CAST(s.points AS numeric) / NULLIF(s.games_played, 0), 1) AS ppg,
               ROUND(CAST(s.rebounds AS numeric) / NULLIF(s.games_played, 0), 1) AS rpg,
               ROUND(CAST(s.assists AS numeric) / NULLIF(s.games_played, 0), 1) AS apg
        FROM nba_season_stats s
        JOIN players p ON p.id = s.player_id
        WHERE p.id = :pid AND s.season = :season
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, {"pid": player_id, "season": season}).mappings().all()
    if not rows:
        raise HTTPException(status_code=404, detail="No stats found for that player and season")
    return [dict(r) for r in rows]


@app.get("/players/{player_id}/stats/career")
def career_stats(player_id: int):
    query = text("""
        SELECT p.full_name,
               COUNT(*) AS seasons,
               SUM(s.games_played) AS games_played,
               SUM(s.points) AS points,
               SUM(s.rebounds) AS rebounds,
               SUM(s.assists) AS assists,
               ROUND(CAST(SUM(s.points) AS numeric) / NULLIF(SUM(s.games_played), 0), 1) AS ppg,
               ROUND(CAST(SUM(s.rebounds) AS numeric) / NULLIF(SUM(s.games_played), 0), 1) AS rpg,
               ROUND(CAST(SUM(s.assists) AS numeric) / NULLIF(SUM(s.games_played), 0), 1) AS apg
        FROM nba_season_stats s
        JOIN players p ON p.id = s.player_id
        WHERE p.id = :pid
          AND (
            s.team = 'TOT'
            OR NOT EXISTS (
                SELECT 1 FROM nba_season_stats t
                WHERE t.player_id = s.player_id
                  AND t.season = s.season
                  AND t.team = 'TOT'
            )
          )
        GROUP BY p.full_name
    """)
    with engine.connect() as conn:
        row = conn.execute(query, {"pid": player_id}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="Player not found")
    return dict(row)