
-- table to identify which sport is being requested EX: NBA,NFL,MLB
CREATE TABLE sports (
    id SERIAL PRIMARY KEY,
    name VARCHAR(5) UNIQUE NOT NULL
);


-- Players Table, makes sure id is unique
CREATE TABLE players (
    id SERIAL PRIMARY KEY,
    sport_id INTEGER REFERENCES sports(id),
    external_id INTEGER NOT NULL,
    full_name VARCHAR(40) NOT NULL,
    UNIQUE (sport_id, external_id)
);

-- Table for NBA players stats
CREATE TABLE nba_season_stats (
    id SERIAL PRIMARY KEY,
    player_id INTEGER REFERENCES players(id),
    season VARCHAR(10) NOT NULL,
    team VARCHAR(10),
    games_played INTEGER,
    minutes REAL,
    points INTEGER,
    rebounds INTEGER,
    assists INTEGER,
    steals INTEGER,
    blocks INTEGER,
    turnovers INTEGER,
    fg_made INTEGER,
    fg_attempted INTEGER,
    three_made INTEGER,
    three_attempted INTEGER,
    ft_made INTEGER,
    ft_attempted INTEGER
);

INSERT INTO sports (name) VALUES ('NBA')

Select * from sports;