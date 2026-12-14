# How Measles-Ready Are Illinois Schools?

To keep measles from spreading through a school, about 95% of students need to be immune. Every Illinois school, public and private, reports to the Illinois State Board of Education (ISBE) each fall how many students are protected against measles, and how many have a religious or medical exemption, a catch-up schedule, or no record at all. This project reads ten years of those reports (2016-17 to 2025-26), maps every school, and looks at where and why schools fall below the line.

Write-up: https://bergstromgis.com/work/measles-schools.html

| Finding | |
|---|---|
| Schools under 95% protected, 2016-17 / 2025-26 | 439 / 1,106 |
| Students in those schools, 2025-26 | about 321,000 |
| Religious exemptions per 1,000 students, 2016-17 / 2025-26 | 3.1 / 11.7 |
| Same 2,665 schools in all ten years, religious exemptions per 1,000 | 4.0 / 14.1 |
| Chicago Public Schools students protected, 2018-19 / 2023-24 / 2025-26 | 97.8% / 92.6% / 95.9% |
| CPS students with no record on file, 2018-19 / 2023-24 / 2025-26 | 2,944 / 16,271 / 7,380 |
| Religious exemptions per 1,000, CPS / collar counties / McHenry County | 3.2 / 18.0 / 32.8 |
| Students protected, public / private schools | 97.0% / 94.1% |

## Data

- **Immunization reports:** ISBE, *Immunization School Survey Results: Complete Submission*, 2016-17 to 2025-26 (the Measles sheet). Counts are for all enrolled students, preschool through 12th grade, as of October 15. Counts under 10 are hidden by ISBE, so totals of those columns are minimums.
- **School addresses and types:** ISBE *Directory of Educational Entities*, 2025-26, matched by RCDTS code.
- **Locations:** U.S. Census Bureau batch geocoder, with OpenStreetMap's Nominatim for addresses it missed (91% of schools located).
- **Counties:** Census 2024 cartographic boundary files.

The downloads aren't in this repo; the notebook fetches them.

## How it works

1. `notebooks/01-measles-schools.ipynb` downloads and reads the ten workbooks (their layouts differ by year), builds the statewide trend from the six years that include Chicago and a same-schools trend across all ten, geocodes the 2025-26 schools, compares areas, sectors, affiliations and counties, and sorts each school under 95% by whether the gap is mostly religious exemptions or mostly missing records. The first run takes 15-20 minutes, mostly geocoding.
2. `make_figures.py` draws the dark figures for the write-up from the saved results.

`.tools/` holds the script that generates the notebook, and `site/` holds the scripts that build the page on bergstromgis.com.

## Caveats

The 2019-20 to 2022-23 reports leave out Chicago and most of Cook County. "Protected" means documented: a vaccinated student whose records never reached the school counts as unprotected. These are whole-school figures, not kindergarten only. Homeschooled children aren't included.

Analysis by Brian Bergstrom.
