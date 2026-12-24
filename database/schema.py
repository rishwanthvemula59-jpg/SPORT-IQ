"""Normalized SQLite schema for SportIQ."""
from database.connection import db_transaction

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS datasets (
    dataset_id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_name TEXT NOT NULL,
    source_url TEXT NOT NULL,
    download_date TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    matches_count INTEGER NOT NULL,
    deliveries_count INTEGER NOT NULL,
    players_count INTEGER NOT NULL,
    seasons_count INTEGER NOT NULL,
    venues_count INTEGER NOT NULL,
    teams_count INTEGER NOT NULL,
    earliest_match TEXT,
    latest_match TEXT,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS players (
    player_id TEXT PRIMARY KEY,
    player_name TEXT NOT NULL,
    role TEXT DEFAULT 'Unknown',
    nationality TEXT DEFAULT 'Unknown',
    batting_style TEXT DEFAULT 'Unknown',
    bowling_style TEXT DEFAULT 'Unknown',
    is_overseas INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS player_aliases (
    alias_name TEXT PRIMARY KEY,
    player_id TEXT NOT NULL,
    FOREIGN KEY (player_id) REFERENCES players(player_id)
);

CREATE TABLE IF NOT EXISTS teams (
    team_id INTEGER PRIMARY KEY AUTOINCREMENT,
    team_name TEXT UNIQUE NOT NULL,
    short_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS team_aliases (
    alias_name TEXT PRIMARY KEY,
    team_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS seasons (
    season_id TEXT PRIMARY KEY,
    year INTEGER NOT NULL,
    matches_count INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS venues (
    venue_id INTEGER PRIMARY KEY AUTOINCREMENT,
    venue_name TEXT UNIQUE NOT NULL,
    city TEXT DEFAULT 'Unknown',
    latitude REAL,
    longitude REAL
);

CREATE TABLE IF NOT EXISTS matches (
    match_id TEXT PRIMARY KEY,
    season_id TEXT NOT NULL,
    match_date TEXT NOT NULL,
    venue_name TEXT NOT NULL,
    city TEXT,
    team1 TEXT NOT NULL,
    team2 TEXT NOT NULL,
    toss_winner TEXT,
    toss_decision TEXT,
    winner TEXT,
    win_by_runs INTEGER DEFAULT 0,
    win_by_wickets INTEGER DEFAULT 0,
    result TEXT DEFAULT 'normal',
    player_of_match TEXT,
    overs_limit INTEGER DEFAULT 20,
    FOREIGN KEY (season_id) REFERENCES seasons(season_id)
);

CREATE TABLE IF NOT EXISTS innings (
    innings_id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id TEXT NOT NULL,
    innings_number INTEGER NOT NULL,
    batting_team TEXT NOT NULL,
    bowling_team TEXT NOT NULL,
    total_runs INTEGER NOT NULL,
    total_wickets INTEGER NOT NULL,
    legal_balls INTEGER NOT NULL,
    target_runs INTEGER,
    UNIQUE (match_id, innings_number),
    FOREIGN KEY (match_id) REFERENCES matches(match_id)
);

CREATE TABLE IF NOT EXISTS deliveries (
    delivery_id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id TEXT NOT NULL,
    innings_number INTEGER NOT NULL,
    over_number INTEGER NOT NULL,
    ball_number INTEGER NOT NULL,
    legal_ball_number INTEGER NOT NULL,
    batter_id TEXT NOT NULL,
    bowler_id TEXT NOT NULL,
    non_striker_id TEXT NOT NULL,
    runs_batter INTEGER NOT NULL,
    runs_extras INTEGER NOT NULL,
    runs_total INTEGER NOT NULL,
    wides INTEGER DEFAULT 0,
    noballs INTEGER DEFAULT 0,
    byes INTEGER DEFAULT 0,
    legbyes INTEGER DEFAULT 0,
    is_wicket INTEGER DEFAULT 0,
    wicket_kind TEXT,
    player_out_id TEXT,
    FOREIGN KEY (match_id) REFERENCES matches(match_id)
);

CREATE TABLE IF NOT EXISTS dismissals (
    dismissal_id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id TEXT NOT NULL,
    innings_number INTEGER NOT NULL,
    over_number INTEGER NOT NULL,
    ball_number INTEGER NOT NULL,
    player_out_id TEXT NOT NULL,
    bowler_id TEXT NOT NULL,
    wicket_kind TEXT NOT NULL,
    FOREIGN KEY (match_id) REFERENCES matches(match_id)
);

CREATE TABLE IF NOT EXISTS match_players (
    match_id TEXT NOT NULL,
    team_name TEXT NOT NULL,
    player_id TEXT NOT NULL,
    PRIMARY KEY (match_id, player_id),
    FOREIGN KEY (match_id) REFERENCES matches(match_id),
    FOREIGN KEY (player_id) REFERENCES players(player_id)
);

CREATE TABLE IF NOT EXISTS player_match_stats (
    match_id TEXT NOT NULL,
    season_id TEXT NOT NULL,
    match_date TEXT NOT NULL,
    player_id TEXT NOT NULL,
    team_name TEXT NOT NULL,
    opponent TEXT NOT NULL,
    venue_name TEXT NOT NULL,
    runs_scored INTEGER DEFAULT 0,
    balls_faced INTEGER DEFAULT 0,
    fours INTEGER DEFAULT 0,
    sixes INTEGER DEFAULT 0,
    dismissed INTEGER DEFAULT 0,
    balls_bowled INTEGER DEFAULT 0,
    runs_conceded INTEGER DEFAULT 0,
    wickets_taken INTEGER DEFAULT 0,
    PRIMARY KEY (match_id, player_id)
);

CREATE TABLE IF NOT EXISTS player_season_stats (
    season_id TEXT NOT NULL,
    player_id TEXT NOT NULL,
    team_name TEXT NOT NULL,
    matches INTEGER DEFAULT 0,
    innings_batted INTEGER DEFAULT 0,
    runs INTEGER DEFAULT 0,
    balls_faced INTEGER DEFAULT 0,
    dismissals INTEGER DEFAULT 0,
    highest_score INTEGER DEFAULT 0,
    fours INTEGER DEFAULT 0,
    sixes INTEGER DEFAULT 0,
    batting_avg REAL,
    strike_rate REAL,
    balls_bowled INTEGER DEFAULT 0,
    runs_conceded INTEGER DEFAULT 0,
    wickets INTEGER DEFAULT 0,
    bowling_avg REAL,
    bowling_sr REAL,
    economy REAL,
    PRIMARY KEY (season_id, player_id, team_name)
);

CREATE TABLE IF NOT EXISTS player_features (
    player_id TEXT PRIMARY KEY,
    matches INTEGER DEFAULT 0,
    runs INTEGER DEFAULT 0,
    batting_avg REAL,
    strike_rate REAL,
    boundary_pct REAL,
    dot_ball_pct REAL,
    score_std REAL,
    recent_form REAL,
    wickets INTEGER DEFAULT 0,
    economy REAL,
    bowling_avg REAL,
    bowling_sr REAL,
    cluster_id INTEGER,
    cluster_label TEXT
);

CREATE TABLE IF NOT EXISTS player_prices (
    season_id TEXT NOT NULL,
    player_id TEXT NOT NULL,
    price_inr_lakhs REAL NOT NULL,
    source TEXT NOT NULL,
    PRIMARY KEY (season_id, player_id)
);

CREATE TABLE IF NOT EXISTS team_squads (
    season_id TEXT NOT NULL,
    team_name TEXT NOT NULL,
    player_id TEXT NOT NULL,
    PRIMARY KEY (season_id, team_name, player_id)
);

CREATE TABLE IF NOT EXISTS model_versions (
    model_id TEXT PRIMARY KEY,
    task_type TEXT NOT NULL,
    algorithm TEXT NOT NULL,
    dataset_version TEXT NOT NULL,
    feature_list TEXT NOT NULL,
    trained_at TEXT NOT NULL,
    artifact_path TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS model_metrics (
    metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
    model_id TEXT NOT NULL,
    split_name TEXT NOT NULL,
    metric_name TEXT NOT NULL,
    metric_value REAL NOT NULL,
    FOREIGN KEY (model_id) REFERENCES model_versions(model_id)
);

CREATE TABLE IF NOT EXISTS predictions (
    prediction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    model_id TEXT NOT NULL,
    match_id TEXT,
    player_id TEXT,
    predicted_value REAL NOT NULL,
    actual_value REAL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS recommendations (
    rec_id INTEGER PRIMARY KEY AUTOINCREMENT,
    season_id TEXT NOT NULL,
    team_name TEXT NOT NULL,
    opponent TEXT,
    venue_name TEXT,
    player_id TEXT NOT NULL,
    score REAL NOT NULL,
    explanation TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS generated_teams (
    gen_team_id INTEGER PRIMARY KEY AUTOINCREMENT,
    season_id TEXT NOT NULL,
    mode TEXT NOT NULL,
    total_score REAL NOT NULL,
    total_cost REAL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS generated_team_players (
    gen_team_id INTEGER NOT NULL,
    player_id TEXT NOT NULL,
    role TEXT NOT NULL,
    suitability_score REAL NOT NULL,
    PRIMARY KEY (gen_team_id, player_id),
    FOREIGN KEY (gen_team_id) REFERENCES generated_teams(gen_team_id)
);

CREATE TABLE IF NOT EXISTS data_quality_reports (
    report_id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    total_files INTEGER NOT NULL,
    valid_matches INTEGER NOT NULL,
    invalid_files INTEGER NOT NULL,
    unsupported_formats INTEGER NOT NULL,
    duplicate_deliveries INTEGER NOT NULL,
    missing_values_handled INTEGER NOT NULL,
    report_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_matches_season ON matches(season_id);
CREATE INDEX IF NOT EXISTS idx_matches_date ON matches(match_date);
CREATE INDEX IF NOT EXISTS idx_pms_player ON player_match_stats(player_id);
CREATE INDEX IF NOT EXISTS idx_pms_season ON player_match_stats(season_id);
CREATE INDEX IF NOT EXISTS idx_pss_season ON player_season_stats(season_id);
"""


def init_database() -> None:
    """Create all normalized tables and indexes."""
    with db_transaction() as conn:
        conn.executescript(SCHEMA_SQL)
