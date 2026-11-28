# Netflix Data Analytics Dashboard

A fully functional, interactive web application for analysing Netflix content data — built with **Flask**, **Python (Pandas / NumPy)**, **SQLite**, and **Chart.js**.

## 🚀 Quick Start

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Start the application
python app.py

# 3. Open in browser
http://127.0.0.1:5000
```

The default dataset (`dataset/netflix_titles.csv`) is loaded automatically on first run.

---

## 📂 Project Structure

```
netflix-analytics/
├── app.py                      # Flask application entry point
├── requirements.txt
├── README.md
│
├── backend/
│   ├── data_loader.py          # CSV loading & validation
│   ├── data_cleaning.py        # Data cleaning pipeline
│   ├── data_analysis.py        # Analytical computations (Pandas/NumPy)
│   ├── sql_queries.py          # SQLite management & SQL queries
│   └── insights.py             # Auto-generated data-driven insights
│
├── database/
│   └── netflix.db              # SQLite database (auto-created)
│
├── dataset/
│   ├── netflix_titles.csv      # Raw dataset
│   └── netflix_cleaned.csv     # Cleaned dataset (auto-generated)
│
├── sql/
│   ├── schema.sql              # Database schema
│   └── analysis_queries.sql    # Reference SQL analytical queries
│
├── static/
│   ├── css/style.css
│   └── js/dashboard.js
│
└── templates/
    ├── index.html              # Main dashboard
    ├── upload.html             # Dataset upload page
    └── report.html             # Analytics report page
```

---

## 📊 Dashboard Sections

| Section | Description |
|---------|-------------|
| **Overview** | KPI cards, type distribution, yearly releases, top genres, top countries |
| **Movies vs TV Shows** | Distribution, comparison by year, percentages |
| **Genre Analysis** | Top/least genres, genre-by-type, trends |
| **Country Analysis** | Top countries, movies vs shows per country |
| **Release Year Analysis** | Annual trends, stacked bar, decade distribution |
| **Content Rating** | Rating distribution, by type, donut charts |
| **Movie Duration** | Stats, histogram, categories, trends, by genre |

---

## ⚙️ Features

- **Netflix dark theme** UI with Chart.js interactive charts
- **Global filter bar** — filter by type, genre, country, rating, year range
- **Dataset upload** — drag & drop CSV upload with live preview and validation
- **SQLite database** — auto-populated with analytical SQL queries
- **Data-driven insights** — auto-generated per section
- **Export** — download cleaned CSV or JSON analytics report
- **Responsive layout** — works on tablet and desktop

---

## 🛠️ Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | HTML5, CSS3, JavaScript, Chart.js 4 |
| Backend | Python 3.10+, Flask 3 |
| Data Analysis | Pandas 2, NumPy |
| Database | SQLite (via Python `sqlite3`) |
| Data Source | Netflix Titles CSV dataset |

---

## 📤 Uploading a Custom Dataset

Navigate to `/upload` and drag & drop any compatible Netflix CSV file.

**Expected columns:**
`show_id`, `type`, `title`, `director`, `cast`, `country`, `date_added`, `release_year`, `rating`, `duration`, `listed_in`, `description`

---

## 📋 SQL Analytical Queries

Reference queries are located in [`sql/analysis_queries.sql`](sql/analysis_queries.sql).  
They cover: KPIs, type distribution, ratings, decade analysis, duration stats, window functions, CTEs, and more.

---

## 📄 License

MIT — free to use, modify, and distribute.
