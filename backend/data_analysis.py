"""
data_analysis.py
All analytical computations for the Netflix dashboard.
Returns JSON-serialisable dicts consumed by the Flask API.
"""
import pandas as pd
import numpy as np
from backend.data_cleaning import split_genres, split_countries


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _safe_int(val):
    if pd.isna(val):
        return 0
    return int(val)


def _top_n(series: pd.Series, n: int = 10) -> dict:
    top = series.value_counts().head(n)
    return {'labels': list(top.index), 'values': [int(v) for v in top.values]}


# ─────────────────────────────────────────────────────────────────────────────
# 1. OVERVIEW
# ─────────────────────────────────────────────────────────────────────────────

def get_overview_kpis(df: pd.DataFrame) -> dict:
    movies = df[df['type'] == 'Movie']
    shows  = df[df['type'] == 'TV Show']

    genre_df = split_genres(df)
    top_genre = genre_df['genre'].value_counts().idxmax() if len(genre_df) else 'N/A'

    avg_duration = movies['duration_minutes'].dropna().mean()

    country_df = split_countries(df)
    total_countries = country_df['country_single'].nunique()

    return {
        'total_titles': int(len(df)),
        'total_movies': int(len(movies)),
        'total_tv_shows': int(len(shows)),
        'total_countries': int(total_countries),
        'total_genres': int(genre_df['genre'].nunique()),
        'most_common_genre': str(top_genre),
        'most_common_rating': str(df['rating'].value_counts().idxmax()),
        'avg_movie_duration': round(float(avg_duration), 1) if not np.isnan(avg_duration) else 0,
    }


def get_content_type_distribution(df: pd.DataFrame) -> dict:
    counts = df['type'].value_counts()
    return {
        'labels': list(counts.index),
        'values': [int(v) for v in counts.values],
    }


def get_releases_by_year(df: pd.DataFrame) -> dict:
    yearly = df.groupby('release_year').size().sort_index()
    return {
        'years': [int(y) for y in yearly.index],
        'counts': [int(c) for c in yearly.values],
    }


def get_top_genres(df: pd.DataFrame, n: int = 10) -> dict:
    genre_df = split_genres(df)
    return _top_n(genre_df['genre'], n)


def get_top_countries(df: pd.DataFrame, n: int = 10) -> dict:
    country_df = split_countries(df)
    return _top_n(country_df['country_single'], n)


# ─────────────────────────────────────────────────────────────────────────────
# 2. MOVIES vs TV SHOWS
# ─────────────────────────────────────────────────────────────────────────────

def get_movies_vs_shows(df: pd.DataFrame) -> dict:
    total = len(df)
    movies = df[df['type'] == 'Movie']
    shows  = df[df['type'] == 'TV Show']

    movies_pct = round(len(movies) / total * 100, 1) if total else 0
    shows_pct  = round(len(shows)  / total * 100, 1) if total else 0

    # By year
    pivot = df.groupby(['release_year', 'type']).size().unstack(fill_value=0).reset_index()
    movie_by_year = pivot.get('Movie', pd.Series(dtype=int)).tolist() if 'Movie' in pivot.columns else []
    show_by_year  = pivot.get('TV Show', pd.Series(dtype=int)).tolist() if 'TV Show' in pivot.columns else []
    years = pivot['release_year'].tolist()

    return {
        'total_movies': int(len(movies)),
        'total_shows':  int(len(shows)),
        'movies_pct':   movies_pct,
        'shows_pct':    shows_pct,
        'by_year': {
            'years':  [int(y) for y in years],
            'movies': [int(v) for v in movie_by_year],
            'shows':  [int(v) for v in show_by_year],
        }
    }


# ─────────────────────────────────────────────────────────────────────────────
# 3. GENRES
# ─────────────────────────────────────────────────────────────────────────────

def get_genre_analysis(df: pd.DataFrame) -> dict:
    genre_df = split_genres(df)

    top10 = genre_df['genre'].value_counts().head(10)
    bottom10 = genre_df['genre'].value_counts().tail(10)

    # Movies vs shows per genre
    genre_type = genre_df.groupby(['genre', 'type']).size().unstack(fill_value=0)
    genres_list = genre_type.index.tolist()
    movies_per_genre = [int(genre_type.get('Movie', pd.Series(dtype=int)).get(g, 0)) for g in genres_list]
    shows_per_genre  = [int(genre_type.get('TV Show', pd.Series(dtype=int)).get(g, 0)) for g in genres_list]

    # Genre trends by decade
    genre_df['decade'] = (genre_df['release_year'] // 10 * 10).astype(str) + 's'
    trend_pivot = genre_df[genre_df['genre'].isin(top10.index)].groupby(['decade', 'genre']).size().unstack(fill_value=0)

    return {
        'top10': {
            'labels': list(top10.index),
            'values': [int(v) for v in top10.values],
        },
        'bottom10': {
            'labels': list(bottom10.index),
            'values': [int(v) for v in bottom10.values],
        },
        'by_type': {
            'genres':       genres_list,
            'movies':       movies_per_genre,
            'shows':        shows_per_genre,
        },
        'total_genres': int(genre_df['genre'].nunique()),
        'trend_decades': {
            'decades': list(trend_pivot.index),
            'genres': list(trend_pivot.columns),
            'data': {str(col): [int(v) for v in trend_pivot[col].values] for col in trend_pivot.columns}
        }
    }


# ─────────────────────────────────────────────────────────────────────────────
# 4. COUNTRIES
# ─────────────────────────────────────────────────────────────────────────────

def get_country_analysis(df: pd.DataFrame) -> dict:
    country_df = split_countries(df)

    top10 = country_df['country_single'].value_counts().head(10)

    # Movies vs shows per country (top 10)
    top10_countries = top10.index.tolist()
    country_type = country_df[country_df['country_single'].isin(top10_countries)] \
                       .groupby(['country_single', 'type']).size().unstack(fill_value=0)

    movies_by_country = []
    shows_by_country  = []
    for c in top10_countries:
        movies_by_country.append(int(country_type.get('Movie', pd.Series(dtype=int)).get(c, 0)))
        shows_by_country.append(int(country_type.get('TV Show', pd.Series(dtype=int)).get(c, 0)))

    return {
        'top10': {
            'labels': top10_countries,
            'values': [int(v) for v in top10.values],
        },
        'by_type': {
            'countries': top10_countries,
            'movies':    movies_by_country,
            'shows':     shows_by_country,
        },
        'total_countries': int(country_df['country_single'].nunique()),
    }


# ─────────────────────────────────────────────────────────────────────────────
# 5. RELEASE YEAR
# ─────────────────────────────────────────────────────────────────────────────

def get_release_year_analysis(df: pd.DataFrame) -> dict:
    yearly = df.groupby('release_year').size().sort_index()

    pivot = df.groupby(['release_year', 'type']).size().unstack(fill_value=0).sort_index()
    movie_by_year = [int(v) for v in pivot.get('Movie', pd.Series(dtype=int)).values] if 'Movie' in pivot.columns else []
    show_by_year  = [int(v) for v in pivot.get('TV Show', pd.Series(dtype=int)).values] if 'TV Show' in pivot.columns else []

    # Decade analysis
    df2 = df.copy()
    df2['decade'] = (df2['release_year'] // 10 * 10)
    decade_counts = df2.groupby('decade').size().sort_index()

    max_year_row = yearly.idxmax()
    min_year_row = yearly.idxmin()

    return {
        'by_year': {
            'years':  [int(y) for y in yearly.index],
            'counts': [int(c) for c in yearly.values],
            'movies': [int(v) for v in movie_by_year],
            'shows':  [int(v) for v in show_by_year],
            'type_years': [int(y) for y in pivot.index],
        },
        'by_decade': {
            'decades': [str(d) + 's' for d in decade_counts.index],
            'counts':  [int(c) for c in decade_counts.values],
        },
        'stats': {
            'highest_year':  int(max_year_row),
            'highest_count': int(yearly[max_year_row]),
            'lowest_year':   int(min_year_row),
            'lowest_count':  int(yearly[min_year_row]),
            'year_range':    f"{int(yearly.index.min())} – {int(yearly.index.max())}",
        }
    }


# ─────────────────────────────────────────────────────────────────────────────
# 6. CONTENT RATING
# ─────────────────────────────────────────────────────────────────────────────

def get_rating_analysis(df: pd.DataFrame) -> dict:
    overall = df['rating'].value_counts()

    movies = df[df['type'] == 'Movie']['rating'].value_counts()
    shows  = df[df['type'] == 'TV Show']['rating'].value_counts()

    # Build aligned lists for comparison
    all_ratings = list(overall.index)
    movies_vals = [int(movies.get(r, 0)) for r in all_ratings]
    shows_vals  = [int(shows.get(r, 0)) for r in all_ratings]

    return {
        'overall': {
            'labels': list(overall.index),
            'values': [int(v) for v in overall.values],
            'pcts':   [round(v / len(df) * 100, 1) for v in overall.values],
        },
        'by_type': {
            'ratings': all_ratings,
            'movies':  movies_vals,
            'shows':   shows_vals,
        }
    }


# ─────────────────────────────────────────────────────────────────────────────
# 7. MOVIE DURATION
# ─────────────────────────────────────────────────────────────────────────────

def get_duration_analysis(df: pd.DataFrame) -> dict:
    movies = df[df['type'] == 'Movie'].copy()
    dur    = movies['duration_minutes'].dropna()

    if len(dur) == 0:
        return {'error': 'No movie duration data available'}

    # Histogram buckets
    bins   = list(range(0, int(dur.max()) + 30, 30))
    counts, edges = np.histogram(dur, bins=bins)
    hist_labels = [f"{int(edges[i])}–{int(edges[i+1])}" for i in range(len(counts))]

    # Duration categories
    def cat(m):
        if m < 60:   return 'Short (<60 min)'
        if m < 90:   return 'Standard (60–90 min)'
        if m < 120:  return 'Medium (90–120 min)'
        if m < 150:  return 'Long (120–150 min)'
        return 'Epic (>150 min)'

    movies['dur_cat'] = movies['duration_minutes'].dropna().apply(cat)
    cat_counts = movies['dur_cat'].value_counts()

    # Average duration by year
    dur_by_year = movies.groupby('release_year')['duration_minutes'].mean().dropna().sort_index()

    # Genre-wise avg duration
    genre_df = split_genres(movies)
    genre_dur = genre_df.groupby('genre')['duration_minutes'].mean().dropna().sort_values(ascending=False).head(10)

    # Find shortest & longest
    shortest_idx = movies['duration_minutes'].idxmin()
    longest_idx  = movies['duration_minutes'].idxmax()
    shortest = movies.loc[shortest_idx]
    longest  = movies.loc[longest_idx]

    return {
        'stats': {
            'avg':    round(float(dur.mean()), 1),
            'median': round(float(dur.median()), 1),
            'min':    round(float(dur.min()), 1),
            'max':    round(float(dur.max()), 1),
            'std':    round(float(dur.std()), 1),
            'shortest_title':    str(shortest.get('title', 'N/A')),
            'shortest_duration': round(float(shortest.get('duration_minutes', 0)), 1),
            'longest_title':     str(longest.get('title', 'N/A')),
            'longest_duration':  round(float(longest.get('duration_minutes', 0)), 1),
        },
        'histogram': {
            'labels': hist_labels[:len(counts)],
            'values': [int(c) for c in counts],
        },
        'categories': {
            'labels': list(cat_counts.index),
            'values': [int(v) for v in cat_counts.values],
        },
        'by_year': {
            'years':     [int(y) for y in dur_by_year.index],
            'avg_mins':  [round(float(v), 1) for v in dur_by_year.values],
        },
        'by_genre': {
            'genres': list(genre_dur.index),
            'avg_mins': [round(float(v), 1) for v in genre_dur.values],
        }
    }


# ─────────────────────────────────────────────────────────────────────────────
# Filter helper
# ─────────────────────────────────────────────────────────────────────────────

def apply_filters(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    """Apply dashboard filters to the DataFrame."""
    df = df.copy()

    content_type = filters.get('type', 'All')
    if content_type and content_type != 'All':
        df = df[df['type'] == content_type]

    year_from = filters.get('year_from')
    year_to   = filters.get('year_to')
    if year_from:
        df = df[df['release_year'] >= int(year_from)]
    if year_to:
        df = df[df['release_year'] <= int(year_to)]

    rating = filters.get('rating', 'All')
    if rating and rating != 'All':
        df = df[df['rating'] == rating]

    genre = filters.get('genre', 'All')
    if genre and genre != 'All':
        genre_df = split_genres(df)
        matching_ids = genre_df[genre_df['genre'] == genre]['show_id']
        df = df[df['show_id'].isin(matching_ids)]

    country = filters.get('country', 'All')
    if country and country != 'All':
        df = df[df['country'].str.contains(country, na=False)]

    return df
