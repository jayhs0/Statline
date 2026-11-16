import os
import sys

import pandas as pd
from dotenv import load_dotenv
from nba_api.stats.endpoints import playercareerstats
from nba_api.stats.static import players
from sqlalchemy import create_engine, text

load_dotenv()
db_url = os.getenv("DATABASE_URL", "")
db_url = db_url.replace("postgresql+psycopg://", "postgresql://")
db_url = db_url.replace("postgres://", "postgresql://")
engine = create_engine(db_url)

def clean(value):
    """Turn pandas/numpy values into plain Python values."""
    if pd.isna(value):
        return None
    return value.item() if hasattr(value, "item") else value


def save_player(player):
    """Asks API for the player and stats, saves the values into the database ."""
    
    print(f"Saving: {player['full_name']} (id {player['id']})")

    career = playercareerstats.PlayerCareerStats(player_id=player["id"])
    df = career.get_data_frames()[0]

    with engine.begin() as conn:
        sport_id = conn.execute(
            text("SELECT id FROM sports WHERE name = 'NBA'")
        ).scalar()

        player_db_id = conn.execute(
            text("""
                INSERT INTO players (sport_id, external_id, full_name)
                VALUES (:sport_id, :external_id, :full_name)
                ON CONFLICT (sport_id, external_id)
                DO UPDATE SET full_name = EXCLUDED.full_name
                RETURNING id
            """),
            {
                "sport_id": sport_id,
                "external_id": player["id"],
                "full_name": player["full_name"],
            },
        ).scalar()

        conn.execute(
            text("DELETE FROM nba_season_stats WHERE player_id = :pid"),
            {"pid": player_db_id},
        )

        for _, row in df.iterrows():
            conn.execute(
                text("""
                    INSERT INTO nba_season_stats (
                        player_id, season, team, games_played, minutes,
                        points, rebounds, assists, steals, blocks, turnovers,
                        fg_made, fg_attempted, three_made, three_attempted,
                        ft_made, ft_attempted
                    ) VALUES (
                        :player_id, :season, :team, :gp, :minutes,
                        :pts, :reb, :ast, :stl, :blk, :tov,
                        :fgm, :fga, :fg3m, :fg3a,
                        :ftm, :fta
                    )
                """),
                {
                    "player_id": player_db_id,
                    "season": clean(row["SEASON_ID"]),
                    "team": clean(row["TEAM_ABBREVIATION"]),
                    "gp": clean(row["GP"]),
                    "minutes": clean(row["MIN"]),
                    "pts": clean(row["PTS"]),
                    "reb": clean(row["REB"]),
                    "ast": clean(row["AST"]),
                    "stl": clean(row["STL"]),
                    "blk": clean(row["BLK"]),
                    "tov": clean(row["TOV"]),
                    "fgm": clean(row["FGM"]),
                    "fga": clean(row["FGA"]),
                    "fg3m": clean(row["FG3M"]),
                    "fg3a": clean(row["FG3A"]),
                    "ftm": clean(row["FTM"]),
                    "fta": clean(row["FTA"]),
                },
            )

    print(f"Saved {len(df)} season rows for {player['full_name']}")


def load_player(name):
    """Finds the player in the API, if player not found it says not found, if found it saves"""
    matches = players.find_players_by_full_name(name)
    if not matches:
        print(f"No player found for '{name}'")
        return
    save_player(matches[0])


if __name__ == "__main__":
    name = " ".join(sys.argv[1:]) or "LeBron James"
    load_player(name)