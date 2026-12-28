"""How sticky is US inflation compared with the past? Four charts from FRED data.

Usage:
    python sticky_inflation.py          # download the data and save the charts in charts/
    python sticky_inflation.py --show   # also open the charts in windows

Full citations for every series and claim are in SOURCES.md.
"""
# The "# %%" lines split the file into cells, so VS Code can run it piece by piece.

# %% Setup
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

CHART_DIR = Path(__file__).parent / "charts"

SERIES = {
    "CPIAUCNS": "cpi",                    # index, not seasonally adjusted
    "PCEPILFE": "core_pce",               # index, seasonally adjusted
    "CORESTICKM159SFRBATL": "sticky",     # already a 12-month % change
    "FLEXCPIM159SFRBATL": "flexible",     # already a 12-month % change
}

BLUE, ORANGE, GREEN = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID = "#191919", "#666666", "#c2c2c2"

plt.rcParams.update({
    "figure.dpi": 110,
    "savefig.dpi": 200,
    "font.size": 11,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.titlecolor": INK,
    "axes.labelcolor": MUTED,
    "axes.edgecolor": GRID,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "text.color": INK,
})


# %% Data
def load():
    """Download the series from FRED as one DataFrame of 12-month % changes."""
    # FRED accepts several ids in one request and lines the series up by date
    url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + ",".join(SERIES)
    df = pd.read_csv(url, index_col=0, parse_dates=True).rename(columns=SERIES)

    # Indexes need converting to 12-month changes; the Atlanta Fed series arrive that way.
    # fill_method=None leaves a gap where a month is missing instead of guessing a value.
    indexes = ["cpi", "core_pce"]
    df[indexes] = df[indexes].pct_change(12, fill_method=None) * 100
    return df


def save(fig, name, source):
    """Add the source line under the chart and write it to charts/."""
    fig.text(0.01, 0.01, source, fontsize=8.5, color=MUTED, va="bottom")
    fig.tight_layout(rect=(0, 0.03 + 0.03 * source.count("\n"), 1, 1))
    CHART_DIR.mkdir(exist_ok=True)
    fig.savefig(CHART_DIR / name)


df = load()


# %% Chart 1: longest runs of CPI inflation above 2%
def runs_above(series, threshold):
    """Find every unbroken stretch above the threshold, longest first."""
    s = series.dropna()
    above = s > threshold
    # `above` flips between True and False. Each flip bumps the running total by one,
    # so every unbroken stretch ends up sharing its own id.
    run_id = (above != above.shift()).cumsum()
    dates = s.index.to_series()[above]
    runs = dates.groupby(run_id[above]).agg(start="min", end="max")
    # Count calendar months, so a month with no published CPI doesn't shorten a run
    runs["months"] = (
        (runs["end"].dt.year - runs["start"].dt.year) * 12
        + (runs["end"].dt.month - runs["start"].dt.month)
        + 1
    )
    return runs.sort_values("months", ascending=False)


top = runs_above(df["cpi"], 2).head(7).iloc[::-1]  # reversed, because barh draws upward
ongoing = top["end"] == df["cpi"].last_valid_index()
labels = [f"{r.start:%b %Y} to {r.end:%b %Y}" for r in top.itertuples()]

fig, ax = plt.subplots(figsize=(9, 5))
bars = ax.barh(labels, top["months"], height=0.55, color=ongoing.map({True: BLUE, False: GRID}))
ax.bar_label(bars, padding=5)
ax.set_title("Longest runs of CPI inflation above 2%, in months")
ax.set_xticks([])
ax.spines["bottom"].set_visible(False)
ax.tick_params(axis="y", length=0)
save(fig, "chart1_longest_runs.png",
     "12-month change in headline CPI, from 1914. Blue = still going. October 2025 and October 2026 have no 12-month\n"
     "rate because of the 2025 government shutdown; both are counted as part of the current run.\n"
     "Source: U.S. Bureau of Labor Statistics via FRED (CPIAUCNS); author's calculations.")


# %% Chart 2: core PCE inflation after each peak near 5%
PEAKS = {"1971-07": ORANGE, "1989-02": GREEN, "2022-09": BLUE}

fig, ax = plt.subplots(figsize=(9, 5.4))
for peak, color in PEAKS.items():
    # .to_numpy() drops the dates, so all three lines share one x-axis: months since the peak
    path = df.loc[peak:, "core_pce"].dropna().iloc[:61].to_numpy()
    last = len(path) - 1
    ax.plot(path, color=color, lw=2)
    ax.plot(last, path[-1], "o", color=color, ms=7)
    ax.text(last + 1, path[-1], f"{peak[:4]} peak: {path[-1]:.1f}%", va="center")
ax.axhline(2, color=MUTED, lw=1.2, ls="--")
ax.text(0.5, 1.5, "Fed target today: 2%", color=MUTED, fontsize=10)
ax.set(xlim=(0, 74), ylim=(0, 11), xticks=range(0, 61, 12), xlabel="Months after the peak",
       title="Core PCE inflation after each peak near 5% (12-month change, %)")
save(fig, "chart2_after_the_peak.png",
     "Peaks: July 1971, February 1989, September 2022. The peaks near 10% in 1975 and 1980 are left out.\n"
     "Source: U.S. Bureau of Economic Analysis via FRED (PCEPILFE); author's calculations.")


# %% Chart 3: flexible and sticky prices
PANELS = {
    "flexible": ("Flexible-price CPI (12-month change, %)", ORANGE),
    "sticky": ("Sticky-price CPI, less food and energy (12-month change, %)", BLUE),
}

fig, axes = plt.subplots(2, 1, figsize=(9, 6.8), sharex=True)
for ax, (column, (title, color)) in zip(axes, PANELS.items()):
    s = df.loc["2018":, column].dropna()
    ax.plot(s, color=color, lw=2)
    ax.axhline(0, color=GRID, lw=1)
    ax.set_title(title, pad=14)
    for date in (s.idxmax(), s.index[-1]):  # label the peak and the latest month
        ax.plot(date, s[date], "o", color=INK, ms=5)
        ax.annotate(f"{date:%b %Y}: {s[date]:.1f}%", (date, s[date]),
                    xytext=(8, 4), textcoords="offset points", fontsize=10)
axes[-1].set_xlim(pd.Timestamp("2018-01-01"), s.index[-1] + pd.DateOffset(months=16))
save(fig, "chart3_sticky_vs_flexible.png",
     "The two panels use different scales.\n"
     "Source: Federal Reserve Bank of Atlanta via FRED (FLEXCPIM159SFRBATL, CORESTICKM159SFRBATL).")


# %% Chart 4: do flexible prices lead sticky prices?
PERIODS = {
    "1968–1985": (slice("1968", "1985"), ORANGE),
    "1986–2019": (slice("1986", "2019"), GREEN),
    "2020–now": (slice("2020", None), BLUE),
}
leads = range(25)

fig, ax = plt.subplots(figsize=(9, 5.4))
for name, (period, color) in PERIODS.items():
    sticky = df.loc[period, "sticky"]
    # Shift first and let corr() match the dates, so each window can use the months just before it
    corr = pd.Series({k: df["flexible"].shift(k).corr(sticky) for k in leads})
    ax.plot(corr, color=color, lw=2)
    ax.plot(corr.idxmax(), corr.max(), "o", color=color, ms=8)
    ax.text(24.5, corr.iloc[-1], name, va="center")
    print(f"{name}: strongest at a lead of {corr.idxmax()} months (correlation {corr.max():.2f})")
ax.set(xlim=(0, 29), ylim=(0, 1), xticks=range(0, 25, 6), xlabel="Months that flexible prices are ahead",
       title="Correlation of flexible-price inflation with later sticky-price inflation")
save(fig, "chart4_flexible_leads_sticky.png",
     "Dots mark the strongest lead. Both series are 12-month changes; sticky prices exclude food and energy.\n"
     "Source: Federal Reserve Bank of Atlanta via FRED (FLEXCPIM159SFRBATL, CORESTICKM159SFRBATL); author's calculations.")

# %% Open the charts in windows if asked
if "--show" in sys.argv:
    plt.show()
