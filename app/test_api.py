from nba_api.stats.static import players
from nba_api.stats.endpoints import playercareerstats

# find a player
results = players.find_players_by_full_name("LeBron James")
player_id = results[0]["id"]
print(results[0])

# get their stats
career = playercareerstats.PlayerCareerStats(player_id=player_id)
df = career.get_data_frames()[0]   # season-by-season rows
print(df.head())
print(df.columns.tolist())