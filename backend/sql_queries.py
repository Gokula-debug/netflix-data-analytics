"""
sql_queries.py
Manages SQLite database creation, population, and analytical SQL queries.
"""
import sqlite3
import os
import pandas as pd
import logging

logger = logging.getLogger(__name__)


def get_db_path(base_dir: str = None) -> str:
    if base_dir is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, 'database', 'netflix.db')


def get_connection(db_path: str) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(df: pd.DataFrame, db_path: str) -> None:
    """Create schema and load the cleaned DataFrame into SQLite."""
    conn = get_connection(db_path)
    try:
        # Read schema
        schema_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                   'sql', 'schema.sql')
        with open(schema_path, 'r', encoding='utf-8') as f:
            schema_sql = f.read()

        conn.executescript(schema_sql)
        conn.commit()

        # Map DataFrame to table columns
        db_cols = [
            'show_id', 'type', 'title', 'director', 'cast',
            'country', 'date_added', 'release_year', 'rating',
            'duration', 'listed_in', 'description',
            'duration_minutes', 'seasons', 'year_added', 'month_added'
        ]
        insert_cols = [c for c in db_cols if c in df.columns]
        df_insert = df[insert_cols].copy()

        # Ensure numeric types
        for col in ['release_year', 'year_added', 'month_added']:
            if col in df_insert.columns:
                df_insert[col] = pd.to_numeric(df_insert[col], errors='coerce')

        df_insert.to_sql('netflix_titles', conn, if_exists='replace', index=False)
        logger.info(f"Loaded {len(df_insert)} rows into SQLite at {db_path}")
        conn.commit()
    finally:
        conn.close()


def run_query(db_path: str, sql: str, params: tuple = ()) -> list:
    """Execute a SELECT query and return rows as list of dicts."""
    conn = get_connection(db_path)
    try:
        cursor = conn.execute(sql, params)
        rows = [dict(row) for row in cursor.fetchall()]
        return rows
    finally:
        conn.close()


# ─────────────────────────────────────────────────────────────────────────────
# Named analytical queries (returned as JSON for the API)
# ─────────────────────────────────────────────────────────────────────────────

QUERIES = {

    'kpi_overview': """
        SELECT
            COUNT(*)                                            AS total_titles,
            SUM(CASE WHEN type = 'Movie'   THEN 1 ELSE 0 END)  AS total_movies,
            SUM(CASE WHEN type = 'TV Show' THEN 1 ELSE 0 END)  AS total_shows,
            MIN(release_year)                                   AS earliest_year,
            MAX(release_year)                                   AS latest_year
        FROM netflix_titles
    """,

    'type_distribution': """
        SELECT type, COUNT(*) AS cnt
        FROM   netflix_titles
        GROUP  BY type
        ORDER  BY cnt DESC
    """,

    'releases_by_year': """
        SELECT release_year, COUNT(*) AS cnt
        FROM   netflix_titles
        GROUP  BY release_year
        ORDER  BY release_year
    """,

    'top_ratings': """
        SELECT rating, COUNT(*) AS cnt,
               ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM netflix_titles), 2) AS pct
        FROM   netflix_titles
        GROUP  BY rating
        ORDER  BY cnt DESC
        LIMIT  15
    """,

    'movies_by_year': """
        SELECT release_year,
               SUM(CASE WHEN type = 'Movie'   THEN 1 ELSE 0 END) AS movies,
               SUM(CASE WHEN type = 'TV Show' THEN 1 ELSE 0 END) AS tv_shows
        FROM   netflix_titles
        GROUP  BY release_year
        ORDER  BY release_year
    """,

    'duration_stats': """
        SELECT
            ROUND(AVG(duration_minutes), 1)    AS avg_minutes,
            ROUND(MIN(duration_minutes), 1)    AS min_minutes,
            ROUND(MAX(duration_minutes), 1)    AS max_minutes
        FROM netflix_titles
        WHERE type = 'Movie' AND duration_minutes IS NOT NULL
    """,

    'top_directors': """
        SELECT director, COUNT(*) AS cnt
        FROM   netflix_titles
        WHERE  director != 'Unknown'
        GROUP  BY director
        ORDER  BY cnt DESC
        LIMIT  10
    """,

    'content_added_per_year': """
        SELECT year_added, COUNT(*) AS cnt
        FROM   netflix_titles
        WHERE  year_added IS NOT NULL
        GROUP  BY year_added
        ORDER  BY year_added
    """,

    'rating_by_type': """
        SELECT rating, type, COUNT(*) AS cnt
        FROM   netflix_titles
        GROUP  BY rating, type
        ORDER  BY cnt DESC
    """,

    'decade_distribution': """
        SELECT
            (release_year / 10 * 10) || 's'          AS decade,
            COUNT(*)                                  AS total,
            SUM(CASE WHEN type='Movie'   THEN 1 ELSE 0 END) AS movies,
            SUM(CASE WHEN type='TV Show' THEN 1 ELSE 0 END) AS tv_shows
        FROM   netflix_titles
        GROUP  BY decade
        ORDER  BY decade
    """,

    'avg_duration_by_year': """
        SELECT release_year, ROUND(AVG(duration_minutes), 1) AS avg_minutes
        FROM   netflix_titles
        WHERE  type = 'Movie' AND duration_minutes IS NOT NULL
        GROUP  BY release_year
        HAVING COUNT(*) >= 3
        ORDER  BY release_year
    """,
}


def execute_named_query(db_path: str, query_name: str) -> list:
    """Run a named query from the QUERIES dict."""
    if query_name not in QUERIES:
        raise ValueError(f"Unknown query: {query_name}")
    return run_query(db_path, QUERIES[query_name])


def get_all_query_results(db_path: str) -> dict:
    """Run all named queries and return a combined dict."""
    results = {}
    for name in QUERIES:
        try:
            results[name] = execute_named_query(db_path, name)
        except Exception as e:
            results[name] = {'error': str(e)}
    return results
