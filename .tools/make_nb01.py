import json
from pathlib import Path

cells = []
def md(s): cells.append({"cell_type": "markdown", "id": f"c{len(cells):02d}", "metadata": {}, "source": s.strip("\n")})
def code(s): cells.append({"cell_type": "code", "id": f"c{len(cells):02d}", "metadata": {}, "execution_count": None, "outputs": [], "source": s.strip("\n")})

md(r"""
# 01 · How measles-ready are Illinois schools?

Measles is one of the most contagious diseases there is. Keeping it from spreading through a school takes about **95%** of students being immune. Below that line, one case can turn into an outbreak.

Every Illinois school, public and private, reports to the State Board of Education (ISBE) each fall how many students are protected against measles (two doses of MMR), and how many have a religious or medical exemption, a catch-up schedule, or no record at all. ISBE publishes it school by school.

This notebook:
1. Downloads ten school years of those reports (2016-17 to 2025-26).
2. Tracks the statewide trend: the share of students protected, religious exemptions, and how many schools fall under 95%.
3. Puts every school on the map for 2025-26, by its address.
4. Compares Chicago, the suburbs and downstate, public and private schools, and counties, and lists the schools furthest below the line.

**Things to know about the data (all checked in the notebook):**
- **Whole schools, all grades.** Counts are for PreK-12 enrollment as of October 15, not just kindergarten.
- **"Protected" means documented.** A student with no record on file counts as unprotected even if they were vaccinated somewhere. Paperwork gaps can pull a school's number down, so the notebook keeps *exemptions* (a parent's choice) separate from *no record*.
- **Counts under 10 are hidden** ("<10") to protect privacy. Totals of hidden columns are therefore *at least* figures. The protection percentage itself is always published.
- **Four years are missing schools.** The 2019-20 to 2022-23 files leave out Chicago and most of Cook County. Statewide trends use only the six complete years; a second trend follows the same schools through all ten.

**To run:** Run All with the `geo` kernel. The first run downloads about 45 MB from ISBE and geocodes about 6,000 school addresses with the Census geocoder (a few minutes).
""")

code(r"""
import csv, io, os, re, time, urllib.request, zipfile
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests

pd.set_option("display.width", 170)
pd.set_option("display.max_rows", 80)
pd.set_option("display.max_colwidth", 50)

ROOT = Path(os.environ.get("MS_ROOT", Path.home() / "measles-schools"))
RAW, OUT, FIG, RES = ROOT / "data" / "raw", ROOT / "data", ROOT / "figures", ROOT / "results"
for p in (RAW, FIG, RES):
    p.mkdir(parents=True, exist_ok=True)

# ---- settings ----
FILES = {   # school year -> ISBE "Complete Submission" workbook
    "2016-17": "Immunization-16-17.xlsx", "2017-18": "Immunization-17-18.xlsx", "2018-19": "Immunization-18-19.xlsx",
    "2019-20": "Immunization-19-20.xlsx", "2020-21": "Immunization_20-21.xlsx", "2021-22": "Immunization-2022.xlsx",
    "2022-23": "Immunization-2023.xlsx", "2023-24": "2024-Immunization-Comp-Report.xlsx",
    "2024-25": "2025-Immunization-Comp-Report.xlsx", "2025-26": "2026-Immunization-Comp-Report.xlsx"}
DIRECTORY = "2025-26-Directory-Ed-Entities.xlsx"
LATEST = "2025-26"
HERD = 95.0                 # % immune needed to stop measles spreading
MIN_ENROLL = 50             # for school lists
CHICAGOLAND = ["Cook", "DuPage", "Kane", "Lake", "McHenry", "Will"]
UTM = 26916
# ------------------
def fetch(url, name):
    f = RAW / name
    if not f.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (measles-schools-notebook/1.0)"})
        f.write_bytes(urllib.request.urlopen(req, timeout=600).read())
        print("downloaded", name)
    return f
""")

md(r"""
## 1 · Download and read ten years

The workbooks changed layout over the years (header row, column names, percentages as fractions or as percents, a totals row), so each one is read by finding the header and matching columns by name.
""")

code(r"""
KEYS = {"rcdts": "RCDTS", "district": "District", "facility": "Facility", "enroll": "Enrollment",
        "protected": "Protected and in compliance", "religious": "Religious", "medical": "Medical",
        "schedule": "Approved schedule", "mckinney": "McKinney", "no_record": "Unprotected and in noncompliance",
        "pct": "Protection %"}
COUNTS = ["enroll", "protected", "religious", "medical", "schedule", "mckinney", "no_record"]

def read_year(year, name):
    f = fetch(f"https://www.isbe.net/Documents/{name}", name)
    x = pd.ExcelFile(f)
    sheet = [s for s in x.sheet_names if "measles" in s.lower()][0]
    raw = pd.read_excel(x, sheet, header=None, dtype=str)
    h = next(i for i in range(10) if raw.iloc[i].astype(str).str.contains("Enrollment").any())
    d = raw.iloc[h + 1:].copy()
    d.columns = [str(c).strip() for c in raw.iloc[h]]
    out = {}
    for k, key in KEYS.items():
        match = [c for c in d.columns if key.lower() in c.lower()]
        out[k] = d[match[0]] if match else np.nan
    d = pd.DataFrame(out)
    d = d[d.rcdts.astype(str).str.strip().str.fullmatch(r"[0-9A-Z]{15}")].copy()   # drops totals and blank rows
    d["rcdts"] = d.rcdts.str.strip()
    for c in COUNTS:
        d[f"{c} hidden"] = d[c].astype(str).str.contains("<")
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["pct"] = pd.to_numeric(d.pct, errors="coerce")
    if d.pct.max() <= 1.5:
        d["pct"] *= 100
    d["year"] = year
    return d

all_years = pd.concat([read_year(y, n) for y, n in FILES.items()], ignore_index=True)
cov = all_years.groupby("year").agg(schools=("rcdts", "size"), students=("enroll", "sum"),
                                    chicago_schools=("rcdts", lambda s: s.str.startswith("150162990").sum()))
display(cov.astype(int))
FULL = cov.index[cov.chicago_schools > 0].tolist()
print("years with Chicago included (used for statewide trends):", FULL)
""")

md(r"""
## 2 · The statewide trend

For the six complete years:
- **% protected** = students with documented MMR ÷ enrollment.
- **Religious exemptions** and **medical exemptions** (at least; hidden counts under 10 aren't added).
- **Schools under 95%** and the students in them.
""")

code(r"""
def summary(d):
    e = d.enroll.sum()
    under = d.pct < HERD
    return pd.Series({"schools": len(d), "students": e,
                      "% protected": 100 * d.protected.sum() / e,
                      "religious exemptions (at least)": d.religious.sum(),
                      "religious per 1,000 students": 1000 * d.religious.sum() / e,
                      "medical exemptions (at least)": d.medical.sum(),
                      "no record (at least)": d.no_record.sum(),
                      f"schools under {HERD:.0f}%": under.sum(),
                      f"students in schools under {HERD:.0f}%": d.enroll[under].sum(),
                      "schools under 90%": (d.pct < 90).sum()})

trend = all_years[all_years.year.isin(FULL)].groupby("year").apply(summary, include_groups=False)
display(trend.round(1))
""")

md(r"""
**The same schools, every year.** Schools that appear in all ten files (mostly outside Chicago and Cook County), so the four partial years can be used too.
""")

code(r"""
n_years = all_years.groupby("rcdts").year.nunique()
panel_ids = n_years.index[n_years == len(FILES)]
panel = all_years[all_years.rcdts.isin(panel_ids)].groupby("year").apply(summary, include_groups=False)
print(f"{len(panel_ids):,} schools in all {len(FILES)} years")
display(panel[["students", "% protected", "religious per 1,000 students", f"schools under {HERD:.0f}%"]].round(2))
""")

md(r"""
## 3 · 2025-26: where the unprotected students are

Every enrolled student falls in exactly one group: protected, religious exemption, medical exemption, approved catch-up schedule, McKinney-Vento (homeless students allowed to enroll while records are found), or no record at all. Hidden counts (<10) make the groups add up to less than enrollment.
""")

code(r"""
cur = all_years[all_years.year.eq(LATEST)].copy()
groups = cur[["protected", "religious", "medical", "schedule", "mckinney", "no_record"]].sum()
groups["hidden (under 10 at a school)"] = cur.enroll.sum() - groups.sum()
display(pd.DataFrame({"students": groups.astype(int), "%": (100 * groups / cur.enroll.sum()).round(2)}))
""")

md(r"""
## 4 · Where every school is

School addresses from ISBE's 2025-26 *Directory of Educational Entities*, matched to the immunization file by the school's ID (RCDTS), then geocoded with the Census Bureau's batch geocoder. The directory also says whether a school is public or private and, for private schools, its religious affiliation.
""")

code(r"""
dfile = fetch(f"https://www.isbe.net/Documents/{DIRECTORY}", DIRECTORY)
x = pd.ExcelFile(dfile)
parts = []
for sh in x.sheet_names[1:]:
    t = pd.read_excel(x, sh, dtype=str)
    t.columns = [re.sub(r"\s+", " ", str(c)).strip() for c in t.columns]
    rcd = [c for c in t.columns if c.startswith("Region")][0]
    t["rcdts"] = t[rcd].str.zfill(9) + t.Type.str.zfill(2) + t.School.str.zfill(4)
    t["sheet"] = sh
    parts.append(t)
directory = pd.concat(parts, ignore_index=True).drop_duplicates("rcdts")
directory["sector"] = np.where(directory.sheet.str.contains("Non Pub"), "private", "public")
cur = cur.merge(directory[["rcdts", "CountyName", "City", "Mailing Address", "Zip", "GradeServed", "sector",
                           "Affiliation", "RecType"]], on="rcdts", how="left")
print(f"{cur.CountyName.notna().sum():,} of {len(cur):,} schools found in the directory")
# county from the school ID (characters 3-5), for the schools the directory doesn't list
code2county = directory.dropna(subset=["CountyName"]).assign(c=lambda t: t.rcdts.str[2:5]).groupby("c").CountyName.agg(lambda v: v.mode()[0])
cur["CountyName"] = cur.CountyName.fillna(cur.rcdts.str[2:5].map(code2county)).str.replace("Dupage", "DuPage")

geo_file = RAW / f"geocoded_{LATEST}.csv"
if not geo_file.exists():
    # batches of 500, each saved as it finishes, so a dropped connection only costs one batch on rerun
    todo = cur[cur["Mailing Address"].notna()].reset_index(drop=True)
    (RAW / "geocode_parts").mkdir(exist_ok=True)
    for i in range(0, len(todo), 500):
        part = RAW / "geocode_parts" / f"{i:05d}.csv"
        if part.exists():
            continue
        buf = io.StringIO(); w = csv.writer(buf)
        for _, r in todo.iloc[i:i + 500].iterrows():
            w.writerow([r.rcdts, r["Mailing Address"], r.City, "IL", str(r.Zip)[:5]])
        for attempt in range(4):
            try:
                resp = requests.post("https://geocoding.geo.census.gov/geocoder/locations/addressbatch",
                                     files={"addressFile": ("a.csv", buf.getvalue())},
                                     data={"benchmark": "Public_AR_Current"}, timeout=600)
                resp.raise_for_status()
                break
            except requests.RequestException as err:
                print(f"  batch {i}: {type(err).__name__}, retrying in 30 s")
                time.sleep(30)
        else:
            raise RuntimeError("Census geocoder kept failing; run this cell again later and it will resume")
        rows = []
        for rec in csv.reader(io.StringIO(resp.text)):
            if len(rec) >= 6 and rec[2] == "Match":
                lon, lat = rec[5].split(",")
                rows.append({"rcdts": rec[0], "lon": float(lon), "lat": float(lat)})
        pd.DataFrame(rows, columns=["rcdts", "lon", "lat"]).to_csv(part, index=False)
        print(f"geocoder: {min(i + 500, len(todo)):,} of {len(todo):,} done")
    pd.concat(pd.read_csv(f, dtype={"rcdts": str}) for f in sorted((RAW / "geocode_parts").glob("*.csv"))).to_csv(geo_file, index=False)
osm_file = RAW / f"geocoded_osm_{LATEST}.csv"
if not osm_file.exists():
    # second try for addresses the Census geocoder missed: OpenStreetMap's Nominatim, one per second
    done = set(pd.read_csv(geo_file, dtype={"rcdts": str}).rcdts)
    todo = cur[cur["Mailing Address"].notna() & ~cur.rcdts.isin(done)]
    rows = []
    for k, r in enumerate(todo.itertuples()):
        addr = re.sub(r"\s*(#|\b(STE|SUITE|UNIT|RM|ROOM|BLDG|FL)\b).*$", "", str(cur.at[r.Index, "Mailing Address"]), flags=re.I)
        try:
            hit = requests.get("https://nominatim.openstreetmap.org/search", timeout=60,
                               params={"q": f"{addr}, {cur.at[r.Index, 'City']}, IL {str(cur.at[r.Index, 'Zip'])[:5]}",
                                       "countrycodes": "us", "format": "jsonv2", "limit": 1},
                               headers={"User-Agent": "measles-schools-notebook/1.0"}).json()
        except (requests.RequestException, ValueError):
            hit = []
        if hit:
            rows.append({"rcdts": r.rcdts, "lon": float(hit[0]["lon"]), "lat": float(hit[0]["lat"])})
        time.sleep(1.1)
        if (k + 1) % 100 == 0:
            print(f"OpenStreetMap: {k + 1} of {len(todo)} tried, {len(rows)} found")
    pd.DataFrame(rows, columns=["rcdts", "lon", "lat"]).to_csv(osm_file, index=False)
g = pd.concat([pd.read_csv(f, dtype={"rcdts": str}) for f in (geo_file, osm_file)]).drop_duplicates("rcdts")
cur = cur.merge(g, on="rcdts", how="left")
miss = cur.lon.isna()
print(f"located {(~miss).sum():,} of {len(cur):,} schools ({(~miss).mean():.1%}); "
      f"unlocated hold {cur.enroll[miss].sum():,.0f} of {cur.enroll.sum():,.0f} students")

cps = cur.rcdts.str.startswith("150162990")
cur["area"] = np.select([cps, cur.City.eq("Chicago"), cur.CountyName.eq("Cook"), cur.CountyName.isin(CHICAGOLAND),
                         cur.CountyName.notna()],
                        ["Chicago Public Schools", "Chicago, other schools", "suburban Cook", "collar counties", "downstate"],
                        "unknown")
cur["sector"] = cur.sector.fillna("not in directory")
print(cur.area.value_counts().to_string())
""")

md(r"""
## 5 · Who's below the line

Students and schools under 95%, by area, by public or private, and for private schools by affiliation. Each table: schools, students, % protected overall, religious exemptions per 1,000 students, and the share of students who attend a school under 95%.
""")

code(r"""
def compare(d, by):
    def f(g):
        e = g.enroll.sum()
        return pd.Series({"schools": len(g), "students": e, "% protected": 100 * g.protected.sum() / e,
                          "religious per 1,000": 1000 * g.religious.sum() / e,
                          f"% of students in a school under {HERD:.0f}%": 100 * g.enroll[g.pct < HERD].sum() / e})
    return d.groupby(by).apply(f, include_groups=False).sort_values("students", ascending=False)

print("By area"); display(compare(cur, "area").round(1))
print("Public vs private"); display(compare(cur, "sector").round(1))
print("Private schools by affiliation (10+ schools)")
aff = compare(cur[cur.sector.eq("private")], "Affiliation")
display(aff[aff.schools >= 10].round(1))
""")

code(r"""
cty = compare(cur, "CountyName")
cty = cty[cty.students >= 2000]
print("Counties with 2,000+ students, sorted by share of students in a school under 95%")
display(cty.sort_values(f"% of students in a school under {HERD:.0f}%", ascending=False).head(25).round(1))
""")

md(r"""
## 6 · Is it exemptions or missing records?

For schools under 95%: what's the biggest gap, religious exemptions or students with no record? A school with many religious exemptions is unprotected by choice; one with mostly missing records may be a paperwork problem as much as a vaccination one.
""")

code(r"""
low = cur[(cur.pct < HERD) & (cur.enroll >= MIN_ENROLL)].copy()
low["gap"] = low.enroll - low.protected
low["main reason"] = np.select(
    [low.religious.fillna(0) >= 0.5 * low.gap, low.no_record.fillna(0) >= 0.5 * low.gap],
    ["mostly religious exemptions", "mostly no record"], "mixed or hidden")
print(f"{len(low):,} schools with {MIN_ENROLL}+ students under {HERD:.0f}%")
display(pd.crosstab(low.area, low["main reason"], margins=True))
""")

md(r"""
## 7 · Map

Every located school in 2025-26, colored by the share of students protected against measles. Dot size is enrollment. All of Illinois, and Chicagoland up close. A quick look; the figures for the write-up come later.
""")

code(r"""
counties = gpd.read_file(fetch("https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_500k.zip",
                               "cb_2024_us_county_500k.zip"))
counties = counties[counties.STATEFP.eq("17")].to_crs(UTM)
pts = gpd.GeoDataFrame(cur[~miss], geometry=gpd.points_from_xy(cur.lon[~miss], cur.lat[~miss]), crs=4326).to_crs(UTM)
BANDS = [(HERD, 101, "95% or more", "#c6dbef"), (90, HERD, "90-95%", "#fdae6b"),
         (80, 90, "80-90%", "#e6550d"), (0, 80, "under 80%", "#7f2704")]

def draw(ax, area):
    area.plot(ax=ax, color="#f2f2f2", edgecolor="white", linewidth=0.6)
    sub = pts[pts.within(area.union_all())]
    for lo, hi, lab, colr in BANDS:
        s = sub[(sub.pct >= lo) & (sub.pct < hi)]
        s.plot(ax=ax, color=colr, markersize=2 + s.enroll.clip(upper=3000) / 60, linewidth=0, label=f"{lab} ({len(s):,})")
    ax.set_axis_off()

fig, axes = plt.subplots(1, 2, figsize=(15, 10), gridspec_kw={"width_ratios": [0.8, 1.2]})
draw(axes[0], counties); axes[0].set_title("Illinois", loc="left")
draw(axes[1], counties[counties.NAME.isin(CHICAGOLAND)]); axes[1].set_title("Chicagoland", loc="left")
axes[1].legend(loc="lower left", frameon=False, title=f"Students protected, {LATEST}")
fig.savefig(FIG / f"schools_map_{LATEST}.png", dpi=150, bbox_inches="tight")
plt.show()
""")

md(r"""
## 8 · Schools furthest below the line

Schools with at least 50 students, lowest protection first, with the reason. Numbers shown as blank were hidden by ISBE (under 10).
""")

code(r"""
show = ["facility", "City", "CountyName", "sector", "Affiliation", "enroll", "pct", "religious", "medical", "no_record", "main reason"]
display(low.sort_values("pct")[show].head(40).round(1))
print("Most religious exemptions at one school")
display(cur.sort_values("religious", ascending=False)[show[:-1]].head(20).round(1))
""")

md(r"""
## 9 · Save
""")

code(r"""
all_years.to_csv(RES / "measles_all_years.csv", index=False)
trend.to_csv(RES / "statewide_trend.csv")
panel.to_csv(RES / "same_schools_trend.csv")
compare(cur, "area").to_csv(RES / f"by_area_{LATEST}.csv")
compare(cur, "sector").to_csv(RES / f"by_sector_{LATEST}.csv")
cty.to_csv(RES / f"by_county_{LATEST}.csv")
low.sort_values("pct")[show].to_csv(RES / f"schools_under_{HERD:.0f}_{LATEST}.csv", index=False)
pts.drop(columns=[c for c in pts.columns if c.endswith(" hidden")]).to_file(OUT / f"schools_{LATEST}.gpkg")
print("saved to", RES.name, "and", OUT.name)
""")

nb = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3 (geo)", "language": "python", "name": "python3"}},
      "nbformat": 4, "nbformat_minor": 5}
out = Path(__file__).resolve().parents[1] / "notebooks" / "01-measles-schools.ipynb"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(nb, indent=1))
print("wrote", out)
