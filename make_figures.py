"""Dark figures for the bergstromgis.com page, built from notebook 01's saved results.

Run after notebook 01:   ~/miniconda3/envs/geo/bin/python make_figures.py
Writes figures/trend_dark.png, chicago_dark.png, schools_map_dark.png and hero_dark.png (1200x630 card).
An optional argument sends the output to another folder.
"""
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.lines
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
RES, DATA = ROOT / "results", ROOT / "data"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "figures"
OUT.mkdir(parents=True, exist_ok=True)
UTM = 26916
COUNTY_ZIP = DATA / "raw" / "cb_2024_us_county_500k.zip"
PLACE_ZIP = Path.home() / "childcare-deserts" / "data" / "raw" / "cb_2024_17_place_500k.zip"
CHICAGOLAND = ["Cook", "DuPage", "Kane", "Lake", "McHenry", "Will"]
CREDIT = "Brian Bergstrom  ·  December 2026  ·  bergstromgis.com"
SOURCE = "Data: Illinois State Board of Education, Immunization School Survey Results."
YEARS = ["2016-17", "2017-18", "2018-19", "2019-20", "2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]
FULL = ["2016-17", "2017-18", "2018-19", "2023-24", "2024-25", "2025-26"]

# bergstromgis.com brand tokens
BG, TEXT, SUB, MUTED, LAND = "#120D0B", "#F1E7D6", "#D8CAB4", "#B4A28C", "#2A201B"
# risk ramp: one orange hue, lighter = further below 95% (validated as an ordinal ramp on BG)
RISK = ["#e76624", "#f5a36a", "#fbd2b0"]          # 90-95, 80-90, under 80
SAFE = "#2a5d8f"                                  # 95% or more
ORANGE, BLUE = "#e76624", "#338ced"
HALO = [pe.withStroke(linewidth=3, foreground=BG)]
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": TEXT, "axes.edgecolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.labelcolor": MUTED})

trend = pd.read_csv(RES / "statewide_trend.csv", index_col=0)
allyrs = pd.read_csv(RES / "measles_all_years.csv", dtype={"rcdts": str})


def bare(ax):
    ax.set_facecolor(BG)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.set_yticks([])
    ax.tick_params(axis="x", length=0, pad=6)


def year_bars(ax, values, color, fmt, title, highlight_last=True):
    """Ten school-year slots; the four years without Chicago are left as a labeled gap."""
    bare(ax)
    x = np.arange(len(YEARS))
    top = max(values.values())
    for i, y in enumerate(YEARS):
        if y in values:
            v = values[y]
            ax.bar(i, v, width=0.7, color=color)
            ax.text(i, v + top * 0.03, fmt(v), ha="center", va="bottom", fontsize=9.5, color=TEXT,
                    fontweight="bold" if (highlight_last and y == YEARS[-1]) or y == YEARS[0] else "normal")
    ax.axvspan(2.55, 6.45, color=LAND, lw=0)
    ax.text(4.5, top * 0.5, "Chicago and most\nof Cook County\nnot in these\nyears' reports", ha="center",
            va="center", fontsize=9, color=MUTED, linespacing=1.35)
    ax.set_xticks(x, ["'" + y[2:4] for y in YEARS], fontsize=9.5)
    ax.set_xlim(-0.6, len(YEARS) - 0.4)
    ax.set_ylim(0, top * 1.2)
    ax.set_title(title, loc="left", fontsize=12.5, color=TEXT, fontweight="bold", pad=10)


# ---- 1 · Statewide trend: two panels, same years ---------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(9, 5.4), facecolor=BG)
fig.subplots_adjust(left=0.04, right=0.98, top=0.7, bottom=0.19, wspace=0.12)
year_bars(axes[0], trend["religious per 1,000 students"].to_dict(), ORANGE, lambda v: f"{v:.1f}",
          "Religious exemptions per 1,000 students")
year_bars(axes[1], trend["schools under 95%"].to_dict(), ORANGE, lambda v: f"{v:,.0f}",
          "Schools under 95% protected")
fig.text(0.04, 0.965, "More Illinois schools are below the\nline that stops measles from spreading", fontsize=18,
         fontweight="bold", va="top", linespacing=1.2)
fig.text(0.04, 0.80, "All Illinois public and private schools, by school year (fall)", fontsize=12, color=SUB, va="top")
fig.text(0.04, 0.015, SOURCE + "\nChart by " + CREDIT, fontsize=9.5, color=MUTED, va="bottom", linespacing=1.5)
fig.savefig(OUT / "trend_dark.png", dpi=150, facecolor=BG)
plt.close(fig)
print("wrote", OUT / "trend_dark.png")

# ---- 2 · Chicago Public Schools: no record vs religious exemptions ----------------------------
cps = allyrs[allyrs.rcdts.str.startswith("150162990") & allyrs.year.isin(FULL)].groupby("year")[
    ["no_record", "religious", "protected", "enroll"]].sum()
fig, ax = plt.subplots(figsize=(9, 5.4), facecolor=BG)
fig.subplots_adjust(left=0.04, right=0.98, top=0.66, bottom=0.22)
bare(ax)
pos = {y: i for i, y in enumerate(YEARS)}
w = 0.36
top = cps.no_record.max()
for y, r in cps.iterrows():
    i = pos[y]
    ax.bar(i - w / 2 - 0.02, r.no_record, width=w, color=ORANGE)
    ax.bar(i + w / 2 + 0.02, r.religious, width=w, color=BLUE)
    ax.text(i - w / 2 - 0.02, r.no_record + top * 0.03, f"{r.no_record / 1000:.1f}k", ha="center", va="bottom",
            fontsize=9.5, color=TEXT)
    ax.text(i, -top * 0.17, f"{100 * r.protected / r.enroll:.1f}%", ha="center", va="top", fontsize=9.5,
            color=TEXT, fontweight="bold" if y in ("2023-24", "2025-26") else "normal")
ax.text(-0.75, -top * 0.17, "protected", ha="right", va="top", fontsize=9.5, color=MUTED)
ax.axvspan(2.55, 6.45, color=LAND, lw=0)
ax.text(4.5, top * 0.55, "No Chicago data\n2019-20 to 2022-23", ha="center", va="center", fontsize=9.5, color=MUTED,
        linespacing=1.35)
ax.set_xticks(range(len(YEARS)), ["'" + y[2:4] for y in YEARS], fontsize=9.5)
ax.set_xlim(-1.6, len(YEARS) - 0.4)
ax.set_ylim(0, top * 1.15)
handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (ORANGE, BLUE)]
fig.legend(handles, ["Students with no vaccination record", "Students with a religious exemption"], loc="upper left",
           frameon=False, fontsize=10.5, labelcolor=TEXT, ncol=2, bbox_to_anchor=(0.035, 0.76), handlelength=1.4)
fig.text(0.04, 0.965, "Chicago's dip was missing records,\nnot parents opting out", fontsize=18, fontweight="bold",
         va="top", linespacing=1.2)
fig.text(0.04, 0.82, "Chicago Public Schools students, by school year (fall)", fontsize=12, color=SUB, va="top")
fig.text(0.04, 0.015, SOURCE + "\nChart by " + CREDIT, fontsize=9.5, color=MUTED, va="bottom", linespacing=1.5)
fig.savefig(OUT / "chicago_dark.png", dpi=150, facecolor=BG)
plt.close(fig)
print("wrote", OUT / "chicago_dark.png")

# ---- 3 · Map: every school, Chicagoland plus Illinois inset ------------------------------------
pts = gpd.read_file(DATA / "schools_2025-26.gpkg").to_crs(UTM)
counties = gpd.read_file(f"zip://{COUNTY_ZIP}")
counties = counties[counties.STATEFP.eq("17")].to_crs(UTM)
metro = counties[counties.NAME.isin(CHICAGOLAND)]
state = counties.dissolve()
chicago = gpd.read_file(f"zip://{PLACE_ZIP}")
chicago = chicago[chicago.NAME.eq("Chicago")].to_crs(UTM)
BANDS = [(95, 101, SAFE), (90, 95, RISK[0]), (80, 90, RISK[1]), (0, 80, RISK[2])]


def dots(ax, area, scale):
    sub = pts[pts.within(area.union_all())]
    for lo, hi, c in BANDS:
        s = sub[(sub.pct >= lo) & (sub.pct < hi)]
        ax.scatter(s.geometry.x, s.geometry.y, s=scale * (3 + s.enroll.clip(upper=2500) / 70), color=c,
                   linewidths=0.3, edgecolors=BG, zorder=3 if lo < 95 else 2)
    return sub


def schools_map(ax, labels=True, scale=1.0):
    ax.set_facecolor(BG)
    metro.plot(ax=ax, color=LAND, edgecolor=BG, linewidth=1.2)
    chicago.boundary.plot(ax=ax, color=MUTED, linewidth=0.6, zorder=4)
    dots(ax, metro, scale)
    ax.set_axis_off()
    ax.set_aspect("equal")
    if labels:
        for name, (lon, lat) in {"McHenry": (-88.45, 42.33), "Lake": (-87.98, 42.40), "Kane": (-88.43, 41.95),
                                 "DuPage": (-88.09, 41.84), "Cook": (-87.92, 42.13), "Will": (-88.00, 41.33),
                                 "Chicago": (-87.70, 41.83)}.items():
            p = gpd.GeoSeries(gpd.points_from_xy([lon], [lat]), crs=4326).to_crs(UTM).iloc[0]
            ax.text(p.x, p.y, name, fontsize=10 if name != "Chicago" else 10.5, color=TEXT, ha="center",
                    va="center", path_effects=HALO, zorder=6, fontweight="bold" if name == "Chicago" else "normal")


fig = plt.figure(figsize=(9, 10.2), facecolor=BG)
ax = fig.add_axes([0.02, 0.07, 0.72, 0.75])
schools_map(ax)
inset = fig.add_axes([0.73, 0.33, 0.25, 0.42])
inset.set_facecolor(BG)
counties.plot(ax=inset, color=LAND, edgecolor=BG, linewidth=0.4)
dots(inset, counties, 0.25)
metro.dissolve().boundary.plot(ax=inset, color=SUB, linewidth=0.8, zorder=5)
inset.set_axis_off()
inset.set_aspect("equal")
inset.set_title("All of Illinois", fontsize=10.5, color=SUB, loc="left")
fig.text(0.04, 0.975, "Where Chicagoland schools fall\nbelow 95% protected against measles", fontsize=19,
         fontweight="bold", va="top", linespacing=1.2)
fig.text(0.04, 0.88, "Every school with an address match, 2025-26. Dot size is enrollment.", fontsize=12,
         color=SUB, va="top")
lx, ly = 0.76, 0.27
fig.text(lx, ly, "Students protected", fontsize=10.5, color=TEXT, fontweight="bold")
for i, ((lo, hi, c), lab) in enumerate(zip(BANDS, ["95% or more", "90 to 95%", "80 to 90%", "under 80%"])):
    y = ly - 0.035 - i * 0.03
    fig.lines.append(matplotlib.lines.Line2D([lx + 0.012], [y + 0.007], marker="o", markersize=10, color=c, lw=0,
                                             transform=fig.transFigure))
    fig.text(lx + 0.03, y, lab, fontsize=10, color=TEXT)
fig.text(lx, ly - 0.17, "Gray line: Chicago\ncity limits", fontsize=9, color=MUTED, linespacing=1.35)
fig.text(0.04, 0.015, SOURCE + " Addresses: ISBE directory,\nCensus geocoder, OpenStreetMap. Map by " + CREDIT,
         fontsize=9.5, color=MUTED, va="bottom", linespacing=1.5)
fig.savefig(OUT / "schools_map_dark.png", dpi=150, facecolor=BG)
plt.close(fig)
print("wrote", OUT / "schools_map_dark.png")

# ---- 4 · Hero card, 1200 x 630 -----------------------------------------------------------------
fig = plt.figure(figsize=(8, 4.2), dpi=150, facecolor=BG)
ax = fig.add_axes([0.56, 0.02, 0.42, 0.96])
schools_map(ax, labels=False, scale=0.45)
fig.text(0.05, 0.84, "How measles-ready\nare Illinois schools?", fontsize=21, fontweight="bold", color=TEXT, va="top",
         linespacing=1.15)
n_now, n_then = trend.loc["2025-26", "schools under 95%"], trend.loc["2016-17", "schools under 95%"]
fig.text(0.05, 0.53, f"{n_now:,.0f} Illinois schools are below the 95% line\nthat stops measles from spreading, "
         f"up from {n_then:,.0f}\nin 2016. Religious exemptions keep rising.", fontsize=10, color=SUB, va="top",
         linespacing=1.5)
for i, (c, l) in enumerate([(SAFE, "95% or more protected"), (RISK[0], "90 to 95%"), (RISK[2], "under 80%")]):
    y = 0.27 - i * 0.055
    fig.lines.append(matplotlib.lines.Line2D([0.061], [y + 0.017], marker="o", markersize=9, color=c, lw=0,
                                             transform=fig.transFigure))
    fig.text(0.082, y + 0.004, l, fontsize=8.5, color=TEXT)
fig.text(0.05, 0.04, "bergstromgis.com", fontsize=8, color=MUTED)
fig.savefig(OUT / "hero_dark.png", dpi=150, facecolor=BG)
plt.close(fig)
print("wrote", OUT / "hero_dark.png")
