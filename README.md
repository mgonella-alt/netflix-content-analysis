# Netflix Catalogue Analysis

*Entertainment analytics · Streaming*

6,232 Netflix titles across five linked tables (titles, countries, categories, cast, directors): catalogue growth, where content comes from, and what it looks like.

**[Open the interactive dashboard](https://mgonella-alt.github.io/netflix-content-analysis/)** · [Findings deck (PDF)](deck/netflix-content-analysis-findings.pdf) · [PowerPoint](deck/netflix-content-analysis-findings.pptx)

![Dashboard screenshot](images/dashboard.png)

## At a glance

| Titles | Countries | Added 2019 | Median release year |
|---|---|---|---|
| **6,232** | **113** | **2,349** | **2016** |

## Key findings

- The catalogue grew fast: 2,349 titles were added in 2019, 5.2× the 456 added in 2016.
- Movies are 68% of titles; TV shows were about a third of 2019 additions, up from roughly a quarter in 2014.
- The US is linked to 42% of titles; India is a clear second (838 titles).
- 41% of titles carry adult ratings (TV-MA, R or NC-17), so the catalogue skews to mature audiences.
- 67% of TV shows have only one season, which fits Netflix commissioning many new series and renewing few.

## Data & method

- Joined the titles table to its country, category and cast bridge tables on show_id (one-to-many).
- Dropped 4 malformed row(s) whose columns had shifted (type and duration fields held IDs).
- Coerced duration_minutes, duration_seasons and release_year to numeric; parsed date_added.
- Type filter recomputes every chart; running-time and season charts appear only for the relevant type.

**Source:** netflix_titles.xlsx (5 sheets)

## Dashboard features

- KPI cards, 8 charts and a **type filter** that recomputes everything
- Hover tooltips, a table view for every chart, light/dark mode
- Colour-blind-safe palette, no dual axes, values formatted for reading

## Repository contents

```
index.html                 interactive dashboard (self-contained, Chart.js)
data/                      raw data used
analysis/                  Python: cleaning, metrics and dashboard build
deck/                      findings deck (.pptx and .pdf)
images/dashboard.png       screenshot
```

## Reproduce

```bash
pip install -r analysis/requirements.txt
python analysis/build.py      # rebuilds index.html from data/
```

## Tools

Python (pandas, NumPy) · Chart.js · PowerPoint (native, editable charts) · GitHub Pages

---
Michael Gonella · Data Analytics Portfolio
