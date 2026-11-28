"""
data_loader.py
Handles loading and validating CSV datasets into the application.
"""
import pandas as pd
import os
import logging

logger = logging.getLogger(__name__)

EXPECTED_COLUMNS = {
    'show_id', 'type', 'title', 'director', 'cast',
    'country', 'date_added', 'release_year', 'rating',
    'duration', 'listed_in', 'description'
}


def load_csv(filepath: str) -> pd.DataFrame:
    """Load a CSV file and return a DataFrame."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Dataset not found at: {filepath}")

    df = pd.read_csv(filepath, encoding='utf-8', low_memory=False)
    logger.info(f"Loaded dataset: {len(df)} rows, {len(df.columns)} columns from {filepath}")
    return df


def validate_dataset(df: pd.DataFrame) -> dict:
    """Validate the dataset and return a report."""
    missing_cols = EXPECTED_COLUMNS - set(df.columns)
    extra_cols = set(df.columns) - EXPECTED_COLUMNS

    report = {
        'total_rows': int(len(df)),
        'total_columns': int(len(df.columns)),
        'columns': list(df.columns),
        'dtypes': {col: str(dtype) for col, dtype in df.dtypes.items()},
        'missing_columns': list(missing_cols),
        'extra_columns': list(extra_cols),
        'missing_values': {col: int(df[col].isna().sum()) for col in df.columns},
        'duplicate_rows': int(df.duplicated().sum()),
        'is_valid': len(missing_cols) == 0
    }
    return report


def get_dataset_preview(df: pd.DataFrame, n: int = 10) -> list:
    """Return first n rows as a list of dicts."""
    return df.head(n).fillna('').to_dict(orient='records')


def get_column_info(df: pd.DataFrame) -> list:
    """Return column info including type, non-null count, missing count."""
    info = []
    for col in df.columns:
        info.append({
            'column': col,
            'dtype': str(df[col].dtype),
            'non_null': int(df[col].notna().sum()),
            'null_count': int(df[col].isna().sum()),
            'null_pct': round(df[col].isna().mean() * 100, 2),
            'unique_values': int(df[col].nunique())
        })
    return info


def load_default_dataset() -> pd.DataFrame:
    """Load the default Netflix dataset shipped with the app."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    paths = [
        os.path.join(base_dir, 'dataset', 'netflix_cleaned.csv'),
        os.path.join(base_dir, 'dataset', 'netflix_titles.csv'),
    ]
    for p in paths:
        if os.path.exists(p):
            return load_csv(p)
    raise FileNotFoundError("No default dataset found. Please upload a dataset.")
