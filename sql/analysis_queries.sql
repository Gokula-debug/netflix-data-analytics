-- analysis_queries.sql
-- Analytical SQL queries for Netflix Analytics Dashboard
-- These queries are used for reference and reporting

-- ============================================================
-- 1. OVERVIEW KPIs
-- ============================================================

-- Total content by type
SELECT type, COUNT(*) AS total,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM netflix_titles), 2) AS percentage
FROM netflix_titles
GROUP BY type
ORDER BY total DESC;

-- Platform-wide summary
SELECT
    COUNT(*)                                            AS total_titles,
    SUM(CASE WHEN type = 'Movie'   THEN 1 ELSE 0 END)  AS total_movies,
    SUM(CASE WHEN type = 'TV Show' THEN 1 ELSE 0 END)  AS total_shows,
    COUNT(DISTINCT rating)                              AS unique_ratings,
    MIN(release_year)                                   AS earliest_year,
    MAX(release_year)                                   AS latest_year,
    ROUND(AVG(CASE WHEN type='Movie' THEN duration_minutes END), 1) AS avg_movie_minutes
FROM netflix_titles;

-- ============================================================
-- 2. CONTENT TYPE ANALYSIS
-- ============================================================

-- Content by year and type
SELECT release_year,
       SUM(CASE WHEN type = 'Movie'   THEN 1 ELSE 0 END) AS movies,
       SUM(CASE WHEN type = 'TV Show' THEN 1 ELSE 0 END) AS tv_shows,
       COUNT(*) AS total
FROM netflix_titles
GROUP BY release_year
ORDER BY release_year;

-- Growth rate by type (year-over-year)
WITH yearly AS (
    SELECT release_year AS yr,
           SUM(CASE WHEN type='Movie'   THEN 1 ELSE 0 END) AS movies,
           SUM(CASE WHEN type='TV Show' THEN 1 ELSE 0 END) AS shows
    FROM netflix_titles
    GROUP BY release_year
)
SELECT yr,
       movies,
       shows,
       movies - LAG(movies) OVER (ORDER BY yr) AS movie_growth,
       shows  - LAG(shows)  OVER (ORDER BY yr) AS show_growth
FROM yearly
ORDER BY yr;

-- ============================================================
-- 3. RATING ANALYSIS
-- ============================================================

-- Rating distribution overall
SELECT rating,
       COUNT(*) AS total,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM netflix_titles), 2) AS pct
FROM netflix_titles
GROUP BY rating
ORDER BY total DESC;

-- Rating distribution by content type
SELECT rating, type, COUNT(*) AS total
FROM netflix_titles
GROUP BY rating, type
ORDER BY total DESC;

-- Audience segment classification
SELECT
    CASE
        WHEN rating IN ('TV-Y', 'TV-Y7', 'G', 'TV-G')           THEN 'Kids (All Ages)'
        WHEN rating IN ('PG', 'TV-PG', 'TV-Y7-FV')              THEN 'Family (Parental Guidance)'
        WHEN rating IN ('PG-13', 'TV-14')                        THEN 'Teens (13+/14+)'
        WHEN rating IN ('R', 'TV-MA', 'NC-17')                   THEN 'Adults (Mature)'
        ELSE 'Unclassified / Not Rated'
    END AS audience_segment,
    COUNT(*) AS total,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM netflix_titles), 2) AS pct
FROM netflix_titles
GROUP BY audience_segment
ORDER BY total DESC;

-- ============================================================
-- 4. RELEASE YEAR ANALYSIS
-- ============================================================

-- Content by release decade
SELECT
    (release_year / 10 * 10) || 's' AS decade,
    COUNT(*) AS total,
    SUM(CASE WHEN type='Movie'   THEN 1 ELSE 0 END) AS movies,
    SUM(CASE WHEN type='TV Show' THEN 1 ELSE 0 END) AS tv_shows
FROM netflix_titles
GROUP BY decade
ORDER BY decade;

-- Top 10 most productive release years
SELECT release_year, COUNT(*) AS total
FROM netflix_titles
GROUP BY release_year
ORDER BY total DESC
LIMIT 10;

-- ============================================================
-- 5. MOVIE DURATION ANALYSIS
-- ============================================================

-- Duration statistics for movies
SELECT
    ROUND(AVG(duration_minutes), 1)                          AS avg_minutes,
    ROUND(MIN(duration_minutes), 1)                          AS min_minutes,
    ROUND(MAX(duration_minutes), 1)                          AS max_minutes,
    COUNT(*)                                                 AS total_movies
FROM netflix_titles
WHERE type = 'Movie' AND duration_minutes IS NOT NULL;

-- Shortest movies
SELECT title, duration, duration_minutes
FROM netflix_titles
WHERE type = 'Movie' AND duration_minutes IS NOT NULL
ORDER BY duration_minutes ASC
LIMIT 10;

-- Longest movies
SELECT title, duration, duration_minutes
FROM netflix_titles
WHERE type = 'Movie' AND duration_minutes IS NOT NULL
ORDER BY duration_minutes DESC
LIMIT 10;

-- Duration bucket distribution
SELECT
    CASE
        WHEN duration_minutes < 60              THEN 'Short (< 60 min)'
        WHEN duration_minutes BETWEEN 60 AND 90 THEN 'Standard (60-90 min)'
        WHEN duration_minutes BETWEEN 91 AND 120 THEN 'Medium (91-120 min)'
        WHEN duration_minutes BETWEEN 121 AND 150 THEN 'Long (121-150 min)'
        ELSE 'Epic (> 150 min)'
    END AS duration_category,
    COUNT(*) AS total
FROM netflix_titles
WHERE type = 'Movie' AND duration_minutes IS NOT NULL
GROUP BY duration_category
ORDER BY MIN(duration_minutes);

-- Average duration trend over release years
SELECT release_year, ROUND(AVG(duration_minutes), 1) AS avg_minutes, COUNT(*) AS sample_size
FROM netflix_titles
WHERE type = 'Movie' AND duration_minutes IS NOT NULL
GROUP BY release_year
HAVING COUNT(*) >= 3
ORDER BY release_year;

-- ============================================================
-- 6. CONTENT ADDED TRENDS
-- ============================================================

-- Content added per year
SELECT year_added,
       COUNT(*) AS total,
       SUM(CASE WHEN type='Movie'   THEN 1 ELSE 0 END) AS movies,
       SUM(CASE WHEN type='TV Show' THEN 1 ELSE 0 END) AS shows
FROM netflix_titles
WHERE year_added IS NOT NULL
GROUP BY year_added
ORDER BY year_added;

-- Top directors (excluding unknown)
SELECT director, COUNT(*) AS titles,
       SUM(CASE WHEN type='Movie'   THEN 1 ELSE 0 END) AS movies,
       SUM(CASE WHEN type='TV Show' THEN 1 ELSE 0 END) AS shows
FROM netflix_titles
WHERE director != 'Unknown'
GROUP BY director
ORDER BY titles DESC
LIMIT 20;

-- ============================================================
-- 7. WINDOW FUNCTION EXAMPLES
-- ============================================================

-- Running total of content added per year
SELECT year_added,
       COUNT(*) AS added_this_year,
       SUM(COUNT(*)) OVER (ORDER BY year_added) AS running_total
FROM netflix_titles
WHERE year_added IS NOT NULL
GROUP BY year_added
ORDER BY year_added;

-- Rank of movies by duration
SELECT title, duration_minutes,
       RANK() OVER (ORDER BY duration_minutes DESC) AS duration_rank
FROM netflix_titles
WHERE type = 'Movie' AND duration_minutes IS NOT NULL
LIMIT 20;
