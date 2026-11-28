"""
app.py — Netflix Analytics Dashboard
Main Flask application entry point.
"""
import os
import sys
import json
import logging
import io
import csv

from flask import (Flask, render_template, request, jsonify,
                   send_from_directory, redirect, url_for, make_response)
from werkzeug.utils import secure_filename

# ── Path setup ────────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from backend.data_loader  import load_csv, validate_dataset, get_dataset_preview, get_column_info, load_default_dataset
from backend.data_cleaning import clean_dataset, save_cleaned, split_genres, split_countries
from backend.data_analysis import (
    get_overview_kpis, get_content_type_distribution, get_releases_by_year,
    get_top_genres, get_top_countries, get_movies_vs_shows,
    get_genre_analysis, get_country_analysis, get_release_year_analysis,
    get_rating_analysis, get_duration_analysis, apply_filters
)
from backend.sql_queries import init_db, get_db_path, get_all_query_results, run_query
from backend.insights     import generate_all_insights

# ── App configuration ─────────────────────────────────────────────────────────
app = Flask(__name__)
app.config['SECRET_KEY'] = 'netflix-analytics-secret-2024'
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'dataset')
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100 MB
app.config['ALLOWED_EXTENSIONS'] = {'csv'}

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)

# ── Global state (in-memory, reset on restart) ────────────────────────────────
_df_clean   = None   # cleaned pandas DataFrame
_db_path    = get_db_path(BASE_DIR)
_db_ready   = False


def _allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def _ensure_data_loaded():
    """Load + clean the default dataset if not already done."""
    global _df_clean, _db_ready
    if _df_clean is not None and _db_ready:
        return

    try:
        raw = load_default_dataset()
        _df_clean = clean_dataset(raw)
        # Save cleaned CSV
        cleaned_path = os.path.join(BASE_DIR, 'dataset', 'netflix_cleaned.csv')
        save_cleaned(_df_clean, cleaned_path)
        # Initialise SQLite
        init_db(_df_clean, _db_path)
        _db_ready = True
        logger.info(f"Default dataset loaded: {len(_df_clean)} rows")
    except Exception as exc:
        logger.error(f"Failed to load default dataset: {exc}")
        raise


# ── Startup: load data ────────────────────────────────────────────────────────
with app.app_context():
    try:
        _ensure_data_loaded()
    except Exception as e:
        logger.warning(f"Startup data load warning: {e}")


# ═════════════════════════════════════════════════════════════════════════════
# PAGE ROUTES
# ═════════════════════════════════════════════════════════════════════════════

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/upload')
def upload_page():
    return render_template('upload.html')


@app.route('/report')
def report_page():
    return render_template('report.html')


# ═════════════════════════════════════════════════════════════════════════════
# API: UPLOAD & DATASET MANAGEMENT
# ═════════════════════════════════════════════════════════════════════════════

@app.route('/api/upload', methods=['POST'])
def api_upload():
    global _df_clean, _db_ready

    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file part in request'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'}), 400

    if not _allowed_file(file.filename):
        return jsonify({'success': False, 'error': 'Only CSV files are supported'}), 400

    try:
        filename  = secure_filename(file.filename)
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        file.save(save_path)

        raw = load_csv(save_path)
        validation = validate_dataset(raw)

        _df_clean = clean_dataset(raw)
        cleaned_path = os.path.join(BASE_DIR, 'dataset', 'netflix_cleaned.csv')
        save_cleaned(_df_clean, cleaned_path)
        init_db(_df_clean, _db_path)
        _db_ready = True

        return jsonify({
            'success': True,
            'message': f'Successfully loaded {len(_df_clean)} rows from {filename}',
            'validation': validation,
            'preview': get_dataset_preview(raw, 10),
            'column_info': get_column_info(raw),
        })
    except Exception as exc:
        logger.exception("Upload error")
        return jsonify({'success': False, 'error': str(exc)}), 500


@app.route('/api/dataset/info')
def api_dataset_info():
    try:
        _ensure_data_loaded()
        df = _df_clean
        return jsonify({
            'rows': len(df),
            'columns': list(df.columns),
            'column_info': get_column_info(df),
            'preview': get_dataset_preview(df, 5),
        })
    except Exception as exc:
        return jsonify({'error': str(exc)}), 500


# ═════════════════════════════════════════════════════════════════════════════
# API: FILTERS
# ═════════════════════════════════════════════════════════════════════════════

@app.route('/api/filters')
def api_filters():
    try:
        _ensure_data_loaded()
        df = _df_clean
        genre_df   = split_genres(df)
        country_df = split_countries(df)
        genres     = sorted(genre_df['genre'].dropna().unique().tolist())
        countries  = sorted(country_df['country_single'].dropna().unique().tolist())
        ratings    = sorted(df['rating'].dropna().unique().tolist())
        years      = sorted(df['release_year'].dropna().unique().tolist())
        return jsonify({
            'types':     ['All', 'Movie', 'TV Show'],
            'genres':    ['All'] + genres,
            'countries': ['All'] + countries,
            'ratings':   ['All'] + ratings,
            'years':     [int(y) for y in years],
        })
    except Exception as exc:
        return jsonify({'error': str(exc)}), 500


def _get_filtered_df():
    """Extract filter params from request and apply them."""
    _ensure_data_loaded()
    filters = {
        'type':      request.args.get('type',    'All'),
        'rating':    request.args.get('rating',  'All'),
        'genre':     request.args.get('genre',   'All'),
        'country':   request.args.get('country', 'All'),
        'year_from': request.args.get('year_from'),
        'year_to':   request.args.get('year_to'),
    }
    return apply_filters(_df_clean, filters)


# ═════════════════════════════════════════════════════════════════════════════
# API: OVERVIEW
# ═════════════════════════════════════════════════════════════════════════════

@app.route('/api/overview/kpis')
def api_overview_kpis():
    try:
        df = _get_filtered_df()
        return jsonify(get_overview_kpis(df))
    except Exception as exc:
        logger.exception("KPI error")
        return jsonify({'error': str(exc)}), 500


@app.route('/api/overview/charts')
def api_overview_charts():
    try:
        df = _get_filtered_df()
        return jsonify({
            'type_distribution': get_content_type_distribution(df),
            'releases_by_year':  get_releases_by_year(df),
            'top_genres':        get_top_genres(df),
            'top_countries':     get_top_countries(df),
        })
    except Exception as exc:
        logger.exception("Overview charts error")
        return jsonify({'error': str(exc)}), 500


# ═════════════════════════════════════════════════════════════════════════════
# API: MOVIES vs TV SHOWS
# ═════════════════════════════════════════════════════════════════════════════

@app.route('/api/movies-vs-shows')
def api_movies_vs_shows():
    try:
        df = _get_filtered_df()
        return jsonify(get_movies_vs_shows(df))
    except Exception as exc:
        logger.exception("Movies vs shows error")
        return jsonify({'error': str(exc)}), 500


# ═════════════════════════════════════════════════════════════════════════════
# API: GENRE
# ═════════════════════════════════════════════════════════════════════════════

@app.route('/api/genres')
def api_genres():
    try:
        df = _get_filtered_df()
        return jsonify(get_genre_analysis(df))
    except Exception as exc:
        logger.exception("Genre error")
        return jsonify({'error': str(exc)}), 500


# ═════════════════════════════════════════════════════════════════════════════
# API: COUNTRY
# ═════════════════════════════════════════════════════════════════════════════

@app.route('/api/countries')
def api_countries():
    try:
        df = _get_filtered_df()
        return jsonify(get_country_analysis(df))
    except Exception as exc:
        logger.exception("Country error")
        return jsonify({'error': str(exc)}), 500


# ═════════════════════════════════════════════════════════════════════════════
# API: RELEASE YEAR
# ═════════════════════════════════════════════════════════════════════════════

@app.route('/api/release-years')
def api_release_years():
    try:
        df = _get_filtered_df()
        return jsonify(get_release_year_analysis(df))
    except Exception as exc:
        logger.exception("Release year error")
        return jsonify({'error': str(exc)}), 500


# ═════════════════════════════════════════════════════════════════════════════
# API: RATINGS
# ═════════════════════════════════════════════════════════════════════════════

@app.route('/api/ratings')
def api_ratings():
    try:
        df = _get_filtered_df()
        return jsonify(get_rating_analysis(df))
    except Exception as exc:
        logger.exception("Rating error")
        return jsonify({'error': str(exc)}), 500


# ═════════════════════════════════════════════════════════════════════════════
# API: DURATION
# ═════════════════════════════════════════════════════════════════════════════

@app.route('/api/duration')
def api_duration():
    try:
        df = _get_filtered_df()
        return jsonify(get_duration_analysis(df))
    except Exception as exc:
        logger.exception("Duration error")
        return jsonify({'error': str(exc)}), 500


# ═════════════════════════════════════════════════════════════════════════════
# API: INSIGHTS
# ═════════════════════════════════════════════════════════════════════════════

@app.route('/api/insights')
def api_insights():
    try:
        df = _get_filtered_df()
        return jsonify(generate_all_insights(df))
    except Exception as exc:
        logger.exception("Insights error")
        return jsonify({'error': str(exc)}), 500


# ═════════════════════════════════════════════════════════════════════════════
# API: SQL QUERIES
# ═════════════════════════════════════════════════════════════════════════════

@app.route('/api/sql/queries')
def api_sql_queries():
    try:
        results = get_all_query_results(_db_path)
        return jsonify(results)
    except Exception as exc:
        logger.exception("SQL queries error")
        return jsonify({'error': str(exc)}), 500


# ═════════════════════════════════════════════════════════════════════════════
# API: EXPORTS
# ═════════════════════════════════════════════════════════════════════════════

@app.route('/api/export/csv')
def api_export_csv():
    try:
        _ensure_data_loaded()
        df = _df_clean.copy()

        # Build CSV in memory
        output = io.StringIO()
        df.to_csv(output, index=False)
        output.seek(0)

        response = make_response(output.getvalue())
        response.headers['Content-Disposition'] = 'attachment; filename=netflix_analysis.csv'
        response.headers['Content-Type'] = 'text/csv'
        return response
    except Exception as exc:
        return jsonify({'error': str(exc)}), 500


@app.route('/api/export/report')
def api_export_report():
    """Return a JSON analytics report for download."""
    try:
        _ensure_data_loaded()
        df = _df_clean

        report = {
            'kpis':         get_overview_kpis(df),
            'movies_shows': get_movies_vs_shows(df),
            'genres':       get_genre_analysis(df),
            'countries':    get_country_analysis(df),
            'release_years': get_release_year_analysis(df),
            'ratings':      get_rating_analysis(df),
            'duration':     get_duration_analysis(df),
            'insights':     generate_all_insights(df),
        }

        response = make_response(json.dumps(report, indent=2))
        response.headers['Content-Disposition'] = 'attachment; filename=netflix_analytics_report.json'
        response.headers['Content-Type'] = 'application/json'
        return response
    except Exception as exc:
        return jsonify({'error': str(exc)}), 500


# ═════════════════════════════════════════════════════════════════════════════
# STATIC FILES
# ═════════════════════════════════════════════════════════════════════════════

@app.route('/outputs/<path:filename>')
def serve_output(filename):
    return send_from_directory(os.path.join(BASE_DIR, 'outputs'), filename)


# ═════════════════════════════════════════════════════════════════════════════
# ENTRY POINT
# ═════════════════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
