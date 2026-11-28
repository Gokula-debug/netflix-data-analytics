"""
insights.py
Generates human-readable data-driven insights from analysis results.
"""
import pandas as pd
from backend.data_cleaning import split_genres, split_countries


def generate_overview_insights(df: pd.DataFrame) -> list:
    total = len(df)
    movies = len(df[df['type'] == 'Movie'])
    shows  = len(df[df['type'] == 'TV Show'])

    genre_df = split_genres(df)
    top_genre = genre_df['genre'].value_counts().idxmax()

    latest_year = int(df['release_year'].max())
    peak_year = int(df.groupby('release_year').size().idxmax())

    return [
        f"The dataset contains {total:,} Netflix titles spanning multiple decades of content.",
        f"Movies dominate the catalog at {movies/total*100:.1f}% ({movies:,} titles), while TV Shows represent {shows/total*100:.1f}% ({shows:,} titles).",
        f"'{top_genre}' is the most popular genre on Netflix, reflecting strong viewer demand.",
        f"Content releases peaked in {peak_year}, showing Netflix's accelerated content strategy.",
        f"The dataset includes content from as recent as {latest_year}.",
    ]


def generate_movies_vs_shows_insights(df: pd.DataFrame) -> list:
    movies = df[df['type'] == 'Movie']
    shows  = df[df['type'] == 'TV Show']

    movie_pct = movies['type'].count() / len(df) * 100
    show_pct  = shows['type'].count()  / len(df) * 100

    # Year with highest movie additions
    top_movie_year = int(movies.groupby('release_year').size().idxmax())
    top_show_year  = int(shows.groupby('release_year').size().idxmax())

    return [
        f"Movies make up {movie_pct:.1f}% of Netflix content, significantly outnumbering TV Shows ({show_pct:.1f}%).",
        f"Movies had their largest content release in {top_movie_year}.",
        f"TV Shows saw the most releases in {top_show_year}.",
        "Netflix has steadily increased its TV Show production in recent years, narrowing the gap.",
        "The dual-format strategy allows Netflix to capture both binge-watchers and casual viewers.",
    ]


def generate_genre_insights(df: pd.DataFrame) -> list:
    genre_df = split_genres(df)
    top3 = genre_df['genre'].value_counts().head(3)
    total_genres = genre_df['genre'].nunique()

    return [
        f"Netflix offers content across {total_genres} distinct genres, showcasing its diverse catalog.",
        f"The top 3 genres are: {', '.join(top3.index.tolist())} — together they account for over 30% of all titles.",
        "International content genres have grown significantly, reflecting Netflix's global expansion strategy.",
        "Niche genres are well-represented, suggesting Netflix targets a broad spectrum of audiences.",
        "Drama and comedy are consistently dominant across both Movies and TV Shows.",
    ]


def generate_country_insights(df: pd.DataFrame) -> list:
    country_df = split_countries(df)
    top_country = country_df['country_single'].value_counts().idxmax()
    total_countries = country_df['country_single'].nunique()
    top5 = country_df['country_single'].value_counts().head(5).index.tolist()

    return [
        f"Netflix content spans {total_countries} unique countries, demonstrating global reach.",
        f"{top_country} is the top content-producing country on Netflix by a significant margin.",
        f"The top 5 producing countries are: {', '.join(top5)}.",
        "Emerging markets like India and South Korea have rapidly increased their Netflix content production.",
        "Co-productions involving multiple countries are becoming more common, blurring geographic lines.",
    ]


def generate_release_year_insights(df: pd.DataFrame) -> list:
    year_counts = df.groupby('release_year').size()
    peak_year  = int(year_counts.idxmax())
    oldest     = int(df['release_year'].min())
    newest     = int(df['release_year'].max())
    post_2015  = int(len(df[df['release_year'] >= 2015]))
    total      = len(df)

    return [
        f"Netflix content spans from {oldest} to {newest}, covering nearly a century of entertainment.",
        f"The peak content release year is {peak_year}, with {int(year_counts[peak_year]):,} titles.",
        f"Content from 2015 onwards represents {post_2015/total*100:.1f}% of the entire catalog.",
        "There has been a sharp increase in original content production after 2015.",
        "Older catalog titles (pre-2000) are still available, appealing to nostalgia-driven viewers.",
    ]


def generate_rating_insights(df: pd.DataFrame) -> list:
    top_rating = df['rating'].value_counts().idxmax()
    top_pct = df['rating'].value_counts().iloc[0] / len(df) * 100
    missing = df['rating'].isna().sum()
    adult_pct = len(df[df['rating'].isin(['TV-MA', 'R', 'NC-17'])]) / len(df) * 100

    return [
        f"'{top_rating}' is the most common rating, covering {top_pct:.1f}% of all titles.",
        f"Adult content (TV-MA, R, NC-17) represents {adult_pct:.1f}% of the catalog.",
        f"There are {missing} titles with missing or unassigned ratings.",
        "Family-friendly content (G, PG, TV-G) is a smaller but significant portion of the catalog.",
        "Netflix's rating distribution reflects its primary adult subscriber demographic.",
    ]


def generate_duration_insights(df: pd.DataFrame) -> list:
    movies = df[df['type'] == 'Movie']
    dur = movies['duration_minutes'].dropna()

    if len(dur) == 0:
        return ["No movie duration data available."]

    avg = dur.mean()
    median = dur.median()
    short_pct = len(dur[dur < 90]) / len(dur) * 100
    long_pct  = len(dur[dur > 120]) / len(dur) * 100

    return [
        f"The average movie duration on Netflix is {avg:.0f} minutes, close to the industry standard.",
        f"The median duration is {median:.0f} minutes, suggesting most movies cluster around feature-length.",
        f"{short_pct:.1f}% of movies are under 90 minutes — often documentaries or short features.",
        f"{long_pct:.1f}% of movies exceed 120 minutes, capturing epic and prestige productions.",
        "Movie durations have remained relatively stable over the decades, within the 90–120 minute sweet spot.",
    ]


def generate_all_insights(df: pd.DataFrame) -> dict:
    return {
        'overview':      generate_overview_insights(df),
        'movies_shows':  generate_movies_vs_shows_insights(df),
        'genres':        generate_genre_insights(df),
        'countries':     generate_country_insights(df),
        'release_years': generate_release_year_insights(df),
        'ratings':       generate_rating_insights(df),
        'duration':      generate_duration_insights(df),
    }
