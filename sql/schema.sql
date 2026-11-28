-- schema.sql
-- SQLite schema for Netflix Analytics application

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS netflix_titles;

CREATE TABLE IF NOT EXISTS netflix_titles (
    show_id          TEXT PRIMARY KEY,
    type             TEXT,
    title            TEXT NOT NULL,
    director         TEXT,
    cast             TEXT,
    country          TEXT,
    date_added       TEXT,
    release_year     INTEGER,
    rating           TEXT,
    duration         TEXT,
    listed_in        TEXT,
    description      TEXT,
    duration_minutes REAL,
    seasons          REAL,
    year_added       INTEGER,
    month_added      INTEGER
);

CREATE INDEX IF NOT EXISTS idx_type         ON netflix_titles(type);
CREATE INDEX IF NOT EXISTS idx_release_year ON netflix_titles(release_year);
CREATE INDEX IF NOT EXISTS idx_rating       ON netflix_titles(rating);
CREATE INDEX IF NOT EXISTS idx_year_added   ON netflix_titles(year_added);
