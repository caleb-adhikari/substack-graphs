# Substack Graphs

The code and charts behind my Substack articles on economics and finance. Each article has its own folder with the script, the charts and a full list of sources.

| Article | Code | Sources |
|---|---|---|
| 1. How sticky is inflation? | [sticky_inflation.py](01-sticky-inflation/sticky_inflation.py) | [SOURCES.md](01-sticky-inflation/SOURCES.md) |

## Running the code

You need Python 3.10 or newer.

```
pip install -r requirements.txt
python 01-sticky-inflation/sticky_inflation.py
```

The script downloads current data from [FRED](https://fred.stlouisfed.org) and saves the charts in `01-sticky-inflation/charts/`. No API key is needed. Agencies revise their data, so a later run can give slightly different numbers from the published charts.

The data files are not in this repo because [FRED's terms](https://fred.stlouisfed.org/legal/terms/) restrict storing and redistributing its content.

This product uses data from FRED® but is not endorsed or certified by the Federal Reserve Bank of St. Louis.
