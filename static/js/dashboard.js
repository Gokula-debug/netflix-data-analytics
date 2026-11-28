/**
 * dashboard.js — Netflix Analytics Dashboard
 * Handles navigation, API calls, filters, and Chart.js rendering
 */

'use strict';

// ═══════════════════════════════════════════════════════════════════════════
// Chart.js global defaults
// ═══════════════════════════════════════════════════════════════════════════
Chart.defaults.color           = '#808080';
Chart.defaults.borderColor     = '#2a2a2a';
Chart.defaults.font.family     = "'Segoe UI', system-ui, sans-serif";
Chart.defaults.font.size       = 12;
Chart.defaults.plugins.legend.labels.padding = 16;
Chart.defaults.plugins.legend.labels.usePointStyle = true;
Chart.defaults.plugins.tooltip.backgroundColor = '#1e1e1e';
Chart.defaults.plugins.tooltip.borderColor     = '#333';
Chart.defaults.plugins.tooltip.borderWidth     = 1;
Chart.defaults.plugins.tooltip.padding         = 10;
Chart.defaults.plugins.tooltip.titleColor      = '#fff';
Chart.defaults.plugins.tooltip.bodyColor       = '#ccc';

const NETFLIX_RED  = '#E50914';
const CHART_COLORS = [
  '#E50914','#f5c518','#4caf50','#2196f3','#9c27b0',
  '#ff9800','#00bcd4','#8bc34a','#ff5722','#607d8b',
  '#e91e63','#3f51b5','#009688','#ffc107','#795548',
];

function palette(n) {
  const out = [];
  for (let i = 0; i < n; i++) out.push(CHART_COLORS[i % CHART_COLORS.length]);
  return out;
}

// ═══════════════════════════════════════════════════════════════════════════
// Chart registry (for destruction before re-render)
// ═══════════════════════════════════════════════════════════════════════════
const charts = {};

function destroyChart(id) {
  if (charts[id]) { charts[id].destroy(); delete charts[id]; }
}

function makeChart(id, config) {
  destroyChart(id);
  const canvas = document.getElementById(id);
  if (!canvas) return;
  charts[id] = new Chart(canvas, config);
  return charts[id];
}

// ═══════════════════════════════════════════════════════════════════════════
// API helpers
// ═══════════════════════════════════════════════════════════════════════════
function getFilters() {
  const q = new URLSearchParams();
  const v = id => document.getElementById(id)?.value || '';
  const type    = v('filterType');    if (type    && type    !== 'All') q.set('type',    type);
  const genre   = v('filterGenre');   if (genre   && genre   !== 'All') q.set('genre',   genre);
  const country = v('filterCountry'); if (country && country !== 'All') q.set('country', country);
  const rating  = v('filterRating');  if (rating  && rating  !== 'All') q.set('rating',  rating);
  const yfrom   = v('filterYearFrom');if (yfrom)                        q.set('year_from', yfrom);
  const yto     = v('filterYearTo');  if (yto)                          q.set('year_to',   yto);
  return q.toString() ? '?' + q.toString() : '';
}

async function api(endpoint) {
  const qs = getFilters();
  const r  = await fetch(endpoint + qs);
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return r.json();
}

function setText(id, val) {
  const el = document.getElementById(id);
  if (el) el.textContent = val ?? '—';
}

function fmt(n) { return typeof n === 'number' ? n.toLocaleString() : (n ?? '—'); }

// ═══════════════════════════════════════════════════════════════════════════
// NAVIGATION
// ═══════════════════════════════════════════════════════════════════════════
let activePage = 'overview';

function showPage(page) {
  document.querySelectorAll('.nav-item').forEach(el => el.classList.remove('active'));
  document.querySelectorAll('.page').forEach(el => el.classList.remove('active'));

  const navEl  = document.querySelector(`.nav-item[data-page="${page}"]`);
  const pageEl = document.getElementById(`page-${page}`);

  if (navEl)  navEl.classList.add('active');
  if (pageEl) pageEl.classList.add('active');

  activePage = page;
  loadPage(page);
}

document.querySelectorAll('.nav-item[data-page]').forEach(el => {
  el.addEventListener('click', () => showPage(el.dataset.page));
});

// ═══════════════════════════════════════════════════════════════════════════
// FILTERS
// ═══════════════════════════════════════════════════════════════════════════
async function populateFilters() {
  try {
    const data = await fetch('/api/filters').then(r => r.json());

    fillSelect('filterType',    data.types    || []);
    fillSelect('filterGenre',   data.genres   || []);
    fillSelect('filterCountry', data.countries|| []);
    fillSelect('filterRating',  data.ratings  || []);

    // Year selects
    const yfrom = document.getElementById('filterYearFrom');
    const yto   = document.getElementById('filterYearTo');
    if (yfrom && data.years) {
      yfrom.innerHTML = '<option value="">From Year</option>' +
        data.years.map(y => `<option value="${y}">${y}</option>`).join('');
    }
    if (yto && data.years) {
      yto.innerHTML = '<option value="">To Year</option>' +
        [...data.years].reverse().map(y => `<option value="${y}">${y}</option>`).join('');
    }
  } catch (e) {
    console.warn('Could not load filter options:', e.message);
  }
}

function fillSelect(id, options) {
  const el = document.getElementById(id);
  if (!el) return;
  const current = el.value;
  el.innerHTML = options.map(o => `<option value="${o}">${o}</option>`).join('');
  if (current && options.includes(current)) el.value = current;
}

document.getElementById('btnApplyFilter')?.addEventListener('click', () => {
  loadPage(activePage, true);
});

document.getElementById('btnResetFilter')?.addEventListener('click', () => {
  ['filterType','filterGenre','filterCountry','filterRating'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.value = el.options[0]?.value || 'All';
  });
  document.getElementById('filterYearFrom').value = '';
  document.getElementById('filterYearTo').value   = '';
  loadPage(activePage, true);
});

// ═══════════════════════════════════════════════════════════════════════════
// PAGE LOADER DISPATCH
// ═══════════════════════════════════════════════════════════════════════════
const pageLoaders = {
  'overview':      loadOverview,
  'movies-shows':  loadMoviesShows,
  'genres':        loadGenres,
  'countries':     loadCountries,
  'release-years': loadReleaseYears,
  'ratings':       loadRatings,
  'duration':      loadDuration,
};

function loadPage(page, forceReload = false) {
  const fn = pageLoaders[page];
  if (fn) fn();
}

// ═══════════════════════════════════════════════════════════════════════════
// INSIGHTS HELPER
// ═══════════════════════════════════════════════════════════════════════════
function renderInsights(containerId, items) {
  const el = document.getElementById(containerId);
  if (!el) return;
  if (!items || !items.length) { el.style.display = 'none'; return; }
  el.style.display = '';
  el.innerHTML = '<h3>💡 Key Insights</h3><ul>' +
    items.map(i => `<li>${i}</li>`).join('') + '</ul>';
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE 1: OVERVIEW
// ═══════════════════════════════════════════════════════════════════════════
async function loadOverview() {
  try {
    const [kpis, charts_data, insights_data] = await Promise.all([
      api('/api/overview/kpis'),
      api('/api/overview/charts'),
      api('/api/insights'),
    ]);

    // KPIs
    setText('kpiTotal',     fmt(kpis.total_titles));
    setText('kpiMovies',    fmt(kpis.total_movies));
    setText('kpiShows',     fmt(kpis.total_tv_shows));
    setText('kpiCountries', fmt(kpis.total_countries));
    setText('kpiGenres',    fmt(kpis.total_genres));
    setText('kpiTopGenre',  kpis.most_common_genre);
    setText('kpiTopRating', kpis.most_common_rating);
    setText('kpiAvgDur',    kpis.avg_movie_duration);

    // Donut — type distribution
    const td = charts_data.type_distribution;
    makeChart('chartTypeDist', {
      type: 'doughnut',
      data: {
        labels:   td.labels,
        datasets: [{ data: td.values, backgroundColor: [NETFLIX_RED, '#2196f3'], borderWidth: 0, hoverOffset: 8 }]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { position: 'bottom' } },
        cutout: '62%',
      }
    });

    // Line — releases by year
    const ry = charts_data.releases_by_year;
    makeChart('chartReleaseYear', {
      type: 'line',
      data: {
        labels:   ry.years,
        datasets: [{
          label: 'Titles Released',
          data: ry.counts,
          borderColor: NETFLIX_RED,
          backgroundColor: 'rgba(229,9,20,0.08)',
          fill: true, tension: 0.3,
          pointRadius: 2, pointHoverRadius: 5
        }]
      },
      options: lineOpts('Number of Titles')
    });

    // Bar — top genres
    const tg = charts_data.top_genres;
    makeChart('chartTopGenres', {
      type: 'bar',
      data: {
        labels: tg.labels,
        datasets: [{ label: 'Titles', data: tg.values, backgroundColor: palette(tg.labels.length), borderRadius: 4 }]
      },
      options: barOpts('Titles')
    });

    // Horizontal bar — top countries
    const tc = charts_data.top_countries;
    makeChart('chartTopCountries', {
      type: 'bar',
      data: {
        labels: tc.labels,
        datasets: [{ label: 'Titles', data: tc.values, backgroundColor: palette(tc.labels.length), borderRadius: 4 }]
      },
      options: { ...barOpts('Titles'), indexAxis: 'y' }
    });

    renderInsights('insightsOverview', insights_data.overview);

  } catch (e) {
    console.error('Overview load error:', e);
  }
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE 2: MOVIES vs TV SHOWS
// ═══════════════════════════════════════════════════════════════════════════
async function loadMoviesShows() {
  try {
    const [data, insights_data] = await Promise.all([
      api('/api/movies-vs-shows'),
      api('/api/insights'),
    ]);

    setText('mvtMovies',   fmt(data.total_movies));
    setText('mvtShows',    fmt(data.total_shows));
    setText('mvtMoviePct', (data.movies_pct ?? 0) + '%');
    setText('mvtShowPct',  (data.shows_pct  ?? 0) + '%');

    // Donut
    makeChart('chartMvtDonut', {
      type: 'doughnut',
      data: {
        labels:   ['Movies', 'TV Shows'],
        datasets: [{ data: [data.total_movies, data.total_shows], backgroundColor: [NETFLIX_RED, '#2196f3'], borderWidth: 0 }]
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } }, cutout: '60%' }
    });

    // Stacked bar by year
    const by = data.by_year;
    makeChart('chartMvtByYear', {
      type: 'bar',
      data: {
        labels: by.years,
        datasets: [
          { label: 'Movies',   data: by.movies, backgroundColor: 'rgba(229,9,20,0.75)',  stack: 's', borderRadius: 2 },
          { label: 'TV Shows', data: by.shows,  backgroundColor: 'rgba(33,150,243,0.75)', stack: 's', borderRadius: 2 },
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { position: 'top' } },
        scales: {
          x: { stacked: true, grid: { color: '#1f1f1f' } },
          y: { stacked: true, grid: { color: '#1f1f1f' }, title: { display: true, text: 'Titles' } }
        }
      }
    });

    renderInsights('insightsMvt', insights_data.movies_shows);

  } catch (e) { console.error('Movies/Shows error:', e); }
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE 3: GENRES
// ═══════════════════════════════════════════════════════════════════════════
async function loadGenres() {
  try {
    const [data, insights_data] = await Promise.all([
      api('/api/genres'),
      api('/api/insights'),
    ]);

    setText('genreTotal', fmt(data.total_genres));

    // Top 10 bar
    makeChart('chartGenreTop10', {
      type: 'bar',
      data: {
        labels: data.top10.labels,
        datasets: [{ label: 'Titles', data: data.top10.values, backgroundColor: palette(data.top10.labels.length), borderRadius: 4 }]
      },
      options: barOpts('Titles')
    });

    // By type grouped bar (top genres)
    const bt = data.by_type;
    const topN = bt.genres.slice(0, 15);
    const topM = bt.movies.slice(0, 15);
    const topS = bt.shows.slice(0, 15);
    makeChart('chartGenreByType', {
      type: 'bar',
      data: {
        labels: topN,
        datasets: [
          { label: 'Movies',   data: topM, backgroundColor: 'rgba(229,9,20,0.75)',   borderRadius: 2 },
          { label: 'TV Shows', data: topS, backgroundColor: 'rgba(33,150,243,0.75)', borderRadius: 2 },
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { position: 'top' } },
        scales: {
          x: { grid: { color: '#1f1f1f' } },
          y: { grid: { color: '#1f1f1f' }, title: { display: true, text: 'Titles' } }
        }
      }
    });

    // Least represented genres
    makeChart('chartGenreBottom10', {
      type: 'bar',
      data: {
        labels: data.bottom10.labels,
        datasets: [{ label: 'Titles', data: data.bottom10.values, backgroundColor: '#607d8b', borderRadius: 4 }]
      },
      options: barOpts('Titles')
    });

    renderInsights('insightsGenres', insights_data.genres);

  } catch (e) { console.error('Genres error:', e); }
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE 4: COUNTRIES
// ═══════════════════════════════════════════════════════════════════════════
async function loadCountries() {
  try {
    const [data, insights_data] = await Promise.all([
      api('/api/countries'),
      api('/api/insights'),
    ]);

    setText('countryTotal', fmt(data.total_countries));

    // Horizontal bar
    makeChart('chartCountryTop10', {
      type: 'bar',
      data: {
        labels: data.top10.labels,
        datasets: [{ label: 'Titles', data: data.top10.values, backgroundColor: palette(data.top10.labels.length), borderRadius: 4 }]
      },
      options: { ...barOpts('Titles'), indexAxis: 'y' }
    });

    // Movies vs TV Shows per country
    const bt = data.by_type;
    makeChart('chartCountryByType', {
      type: 'bar',
      data: {
        labels: bt.countries,
        datasets: [
          { label: 'Movies',   data: bt.movies, backgroundColor: 'rgba(229,9,20,0.75)',   borderRadius: 2 },
          { label: 'TV Shows', data: bt.shows,  backgroundColor: 'rgba(33,150,243,0.75)', borderRadius: 2 },
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { position: 'top' } },
        scales: {
          x: { grid: { color: '#1f1f1f' } },
          y: { grid: { color: '#1f1f1f' }, title: { display: true, text: 'Titles' } }
        }
      }
    });

    renderInsights('insightsCountries', insights_data.countries);

  } catch (e) { console.error('Countries error:', e); }
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE 5: RELEASE YEARS
// ═══════════════════════════════════════════════════════════════════════════
async function loadReleaseYears() {
  try {
    const [data, insights_data] = await Promise.all([
      api('/api/release-years'),
      api('/api/insights'),
    ]);

    const s = data.stats;
    setText('yearPeak',   s.highest_year);
    setText('yearOldest', s.lowest_year);
    setText('yearNewest', s.highest_year);  // show peak year as newest context
    setText('yearRange',  s.year_range);

    // Line chart
    makeChart('chartYearLine', {
      type: 'line',
      data: {
        labels: data.by_year.years,
        datasets: [{
          label: 'All Titles',
          data:  data.by_year.counts,
          borderColor: NETFLIX_RED,
          backgroundColor: 'rgba(229,9,20,0.07)',
          fill: true, tension: 0.3,
          pointRadius: 2, pointHoverRadius: 5
        }]
      },
      options: lineOpts('Number of Titles')
    });

    // Stacked bar
    makeChart('chartYearStacked', {
      type: 'bar',
      data: {
        labels: data.by_year.type_years,
        datasets: [
          { label: 'Movies',   data: data.by_year.movies, backgroundColor: 'rgba(229,9,20,0.75)',   stack: 's', borderRadius: 1 },
          { label: 'TV Shows', data: data.by_year.shows,  backgroundColor: 'rgba(33,150,243,0.75)', stack: 's', borderRadius: 1 },
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { position: 'top' } },
        scales: {
          x: { stacked: true, grid: { color: '#1f1f1f' } },
          y: { stacked: true, grid: { color: '#1f1f1f' } }
        }
      }
    });

    // Decade bar
    makeChart('chartDecade', {
      type: 'bar',
      data: {
        labels: data.by_decade.decades,
        datasets: [{ label: 'Titles', data: data.by_decade.counts, backgroundColor: palette(data.by_decade.decades.length), borderRadius: 4 }]
      },
      options: barOpts('Titles')
    });

    renderInsights('insightsYears', insights_data.release_years);

  } catch (e) { console.error('Release years error:', e); }
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE 6: RATINGS
// ═══════════════════════════════════════════════════════════════════════════
async function loadRatings() {
  try {
    const [data, insights_data] = await Promise.all([
      api('/api/ratings'),
      api('/api/insights'),
    ]);

    // Bar
    makeChart('chartRatingBar', {
      type: 'bar',
      data: {
        labels: data.overall.labels,
        datasets: [{ label: 'Titles', data: data.overall.values, backgroundColor: palette(data.overall.labels.length), borderRadius: 4 }]
      },
      options: barOpts('Titles')
    });

    // Donut
    makeChart('chartRatingDonut', {
      type: 'doughnut',
      data: {
        labels:   data.overall.labels,
        datasets: [{ data: data.overall.values, backgroundColor: palette(data.overall.labels.length), borderWidth: 0 }]
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'right' } }, cutout: '55%' }
    });

    // Grouped bar — by type
    const bt = data.by_type;
    makeChart('chartRatingByType', {
      type: 'bar',
      data: {
        labels: bt.ratings,
        datasets: [
          { label: 'Movies',   data: bt.movies, backgroundColor: 'rgba(229,9,20,0.75)',   borderRadius: 2 },
          { label: 'TV Shows', data: bt.shows,  backgroundColor: 'rgba(33,150,243,0.75)', borderRadius: 2 },
        ]
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        plugins: { legend: { position: 'top' } },
        scales: {
          x: { grid: { color: '#1f1f1f' } },
          y: { grid: { color: '#1f1f1f' }, title: { display: true, text: 'Titles' } }
        }
      }
    });

    renderInsights('insightsRatings', insights_data.ratings);

  } catch (e) { console.error('Ratings error:', e); }
}

// ═══════════════════════════════════════════════════════════════════════════
// PAGE 7: DURATION
// ═══════════════════════════════════════════════════════════════════════════
async function loadDuration() {
  try {
    const [data, insights_data] = await Promise.all([
      api('/api/duration'),
      api('/api/insights'),
    ]);

    if (data.error) { console.warn('Duration data error:', data.error); return; }

    const s = data.stats;
    setText('durAvg',    s.avg);
    setText('durMedian', s.median);
    setText('durMin',    s.min);
    setText('durMax',    s.max);

    // Show extremes
    const extremes = document.getElementById('durExtremes');
    if (extremes) {
      extremes.innerHTML = `
        <div class="extreme-card">
          <div class="label">Shortest Movie</div>
          <div class="title">${s.shortest_title}</div>
          <div class="dur">${s.shortest_duration} min</div>
        </div>
        <div class="extreme-card">
          <div class="label">Longest Movie</div>
          <div class="title">${s.longest_title}</div>
          <div class="dur">${s.longest_duration} min</div>
        </div>`;
    }

    // Histogram
    makeChart('chartDurHist', {
      type: 'bar',
      data: {
        labels: data.histogram.labels,
        datasets: [{ label: 'Movies', data: data.histogram.values, backgroundColor: NETFLIX_RED, borderRadius: 2 }]
      },
      options: barOpts('Movies')
    });

    // Categories
    makeChart('chartDurCat', {
      type: 'doughnut',
      data: {
        labels:   data.categories.labels,
        datasets: [{ data: data.categories.values, backgroundColor: palette(data.categories.labels.length), borderWidth: 0 }]
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'right' } }, cutout: '50%' }
    });

    // Avg duration by year
    makeChart('chartDurByYear', {
      type: 'line',
      data: {
        labels: data.by_year.years,
        datasets: [{
          label: 'Avg Duration (min)',
          data: data.by_year.avg_mins,
          borderColor: '#f5c518',
          backgroundColor: 'rgba(245,197,24,0.08)',
          fill: true, tension: 0.3,
          pointRadius: 2, pointHoverRadius: 5
        }]
      },
      options: lineOpts('Minutes')
    });

    // By genre
    makeChart('chartDurByGenre', {
      type: 'bar',
      data: {
        labels: data.by_genre.genres,
        datasets: [{ label: 'Avg Duration (min)', data: data.by_genre.avg_mins, backgroundColor: palette(data.by_genre.genres.length), borderRadius: 4 }]
      },
      options: { ...barOpts('Avg Minutes'), indexAxis: 'y' }
    });

    renderInsights('insightsDuration', insights_data.duration);

  } catch (e) { console.error('Duration error:', e); }
}

// ═══════════════════════════════════════════════════════════════════════════
// CHART OPTION PRESETS
// ═══════════════════════════════════════════════════════════════════════════
function barOpts(yLabel = '') {
  return {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: {
      x: { grid: { color: '#1f1f1f' } },
      y: { grid: { color: '#1f1f1f' }, title: { display: !!yLabel, text: yLabel, color: '#666' } }
    }
  };
}

function lineOpts(yLabel = '') {
  return {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: {
      x: { grid: { color: '#1f1f1f' } },
      y: { grid: { color: '#1f1f1f' }, title: { display: !!yLabel, text: yLabel, color: '#666' } }
    }
  };
}

// ═══════════════════════════════════════════════════════════════════════════
// INIT
// ═══════════════════════════════════════════════════════════════════════════
(async function init() {
  await populateFilters();
  loadPage('overview');
})();
