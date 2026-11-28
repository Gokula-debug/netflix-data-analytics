"""
data_cleaning.py
Cleans and prepares the raw Netflix DataFrame for analysis.
"""
import pandas as pd
import numpy as np
import os
import logging

logger = logging.getLogger(__name__)


def clean_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Full cleaning pipeline. Returns a cleaned DataFrame."""
    df = df.copy()

    # Standardize column names
    df.columns = df.columns.str.strip().str.lower()

    # Remove duplicates
    before = len(df)
    df = df.drop_duplicates(subset=['show_id'])
    df = df.drop_duplicates(subset=['title', 'type', 'release_year'])
    logger.info(f"Removed {before - len(df)} duplicate rows")

    # Strip whitespace from string columns
    str_cols = df.select_dtypes(include='object').columns
    for col in str_cols:
        df[col] = df[col].str.strip()

    # Fill missing values
    df['director'] = df['director'].fillna('Unknown')
    df['cast'] = df['cast'].fillna('Unknown')
    df['country'] = df['country'].fillna('Unknown')
    df['date_added'] = df['date_added'].fillna('Unknown')
    df['rating'] = df['rating'].fillna('Not Rated')
    df['duration'] = df['duration'].fillna('Unknown')

    # Convert release_year to int safely
    df['release_year'] = pd.to_numeric(df['release_year'], errors='coerce')
    df = df.dropna(subset=['release_year'])
    df['release_year'] = df['release_year'].astype(int)

    # Parse date_added to datetime
    df['date_added_parsed'] = pd.to_datetime(df['date_added'], errors='coerce')
    df['year_added'] = df['date_added_parsed'].dt.year
    df['month_added'] = df['date_added_parsed'].dt.month

    # Extract movie duration in minutes
    df['duration_minutes'] = df.apply(_extract_minutes, axis=1)

    # Extract TV seasons
    df['seasons'] = df.apply(_extract_seasons, axis=1)

    # Normalize type column
    df['type'] = df['type'].str.strip()

    # Drop rows missing title or type (essential fields)
    df = df.dropna(subset=['title', 'type'])

    logger.info(f"Cleaned dataset: {len(df)} rows remaining")
    return df


def _extract_minutes(row) -> float:
    """Extract integer minutes from duration column for Movie rows."""
    if str(row.get('type', '')).strip() == 'Movie':
        dur = str(row.get('duration', ''))
        if 'min' in dur.lower():
            try:
                return float(dur.lower().replace('min', '').strip())
            except ValueError:
                return np.nan
    return np.nan


def _extract_seasons(row) -> float:
    """Extract season count from duration column for TV Show rows."""
    if str(row.get('type', '')).strip() == 'TV Show':
        dur = str(row.get('duration', ''))
        if 'season' in dur.lower():
            try:
                return float(dur.lower().replace('seasons', '').replace('season', '').strip())
            except ValueError:
                return np.nan
    return np.nan


def split_genres(df: pd.DataFrame) -> pd.DataFrame:
    """
    Explode the listed_in column so each row represents a single genre.
    Returns a new DataFrame with 'genre' column.
    """
    df2 = df.copy()
    df2['genre'] = df2['listed_in'].str.split(',')
    df2 = df2.explode('genre')
    df2['genre'] = df2['genre'].str.strip()
    df2 = df2[df2['genre'].notna() & (df2['genre'] != '')]
    return df2


def split_countries(df: pd.DataFrame) -> pd.DataFrame:
    """
    Explode the country column so each row represents a single country.
    Returns a new DataFrame with individual countries.
    """
    df2 = df.copy()
    df2['country_single'] = df2['country'].str.split(',')
    df2 = df2.explode('country_single')
    df2['country_single'] = df2['country_single'].str.strip()
    df2 = df2[df2['country_single'].notna() & (df2['country_single'] != '') & (df2['country_single'] != 'Unknown')]
    return df2


def save_cleaned(df: pd.DataFrame, out_path: str) -> None:
    """Persist the cleaned DataFrame to CSV."""
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    df.to_csv(out_path, index=False)
    logger.info(f"Cleaned dataset saved to {out_path}")
