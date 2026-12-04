# Final Project

Analysis of 2025 U.S. flight reliability.





## Reproducability

### Download the flight data

From the project folder, run:

```bash
python -m pip install -r requirements.txt
python download_flights.py
```

The script downloads all 12 monthly 2025 ZIP files from the
[BTS Marketing Carrier archive](https://www.transtats.bts.gov/PREZIP/)
into `data/raw/`. Rerunning it skips ZIPs that already pass the download check.


### Build the database

We use [DuckDB](https://duckdb.org/) as our database. It's a single file in the project folder, so there's no server or password to set up. Python connects to it directly, runs the SQL, and sends the results to the Streamlit app.

After downloading the flight data, in bash run:

```
python clean_flights.py
python build_database.py
```

`clean_flights.py` combines the 12 monthly files into `data/clean/flights_2025.csv`. `build_database.py` loads that CSV into `data/flights.duckdb`. Running it again rebuilds the database, so you always get the same result.

#### Tables

`flights` has one row per scheduled flight from ATL, DFW, JFK, LAX, or ORD in 2025 (1,344,586 rows), including canceled flights. `flight_date` is stored as a date, and `was_cancelled` and `was_diverted` are stored as 1 or 0. Missing arrival delays are left as NULL instead of 0, so they don't get counted as on time.

`airports` has one row per airport in the flight data, with the airport code, name, city, latitude, and longitude. The flight data doesn't have coordinates, so the map uses this table to place each destination.

#### Airport data

The coordinates come from [OurAirports](https://ourairports.com/data/). The script downloads their `airports.csv` into `data/raw/` the first time it runs.

We only keep airports with scheduled passenger service, because some closed airports share a code with an active one and would create duplicates. Also, OurAirports lists Palm Beach International as DJT, but the BTS data uses PBI, so we changed it to PBI to match.

#### Checks

The script prints these checks every time it runs:

| Check | Expected |
|---|---|
| Flights | 1,344,586 |
| Origin airports | 5 |
| Months | 12 |
| Duplicate airport codes | 0 |
| Flights after joining airports | 1,344,586 |
| Destinations missing coordinates | 0 |

### Compare Options tests

After completing the download and database setup steps above, run these commands from the project folder:

```bash
python -m unittest test_compare_options.py
python -m unittest test_compare_options_view.py
```

The query tests check examples with historical matches and with no matches. The view test checks how proposed departure times are assigned to departure windows.
## Analysis

### Comparing airlines on ORD → LGA

For each option, the comparison matches flights by route, marketing airline, the proposed date’s month in 2025, and the scheduled departure window. Cancellation rates use all scheduled flights. The 30+ minute arrival-delay rate uses only flights with a recorded arrival delay.

For a proposed ORD → LGA flight on October 15 at 8:00 a.m., the comparison uses October 2025 flights in the 6 a.m. to before-noon window:

| Airline | Scheduled flights | Cancellations | 30+ minute arrival delays |
|---|---:|---:|---:|
| United (UA) | 182 | 0 of 182 (0.00%) | 24 of 182 (13.19%) |
| American (AA) | 145 | 2 of 145 (1.38%) | 26 of 142 (18.31%) |
| Delta (DL) | 108 | 3 of 108 (2.78%) | 9 of 104 (8.65%) |

In this sample, United had the lowest cancellation rate, while Delta had the lowest 30+ minute delay rate. Delta’s delay rate was 4.53 percentage points lower than United’s, but its cancellation rate was 2.78 points higher. No airline had the lowest rate on both measures.

These are historical results, not a prediction or guarantee for a future flight. The airlines also have different sample sizes, and this comparison does not account for factors such as day-specific weather or schedule differences.
Future analysis could repeat this comparison across more routes and months and add daily weather data to see whether the differences persist after accounting for weather. 


### Daily Disruptions  (Anika)
The timeline examines how cancellations and long arrival-delay rates changed across dates in 2025. 'Explore a Day' dashboard lets users select a date and inspect its totals, breakdowns, cancellation reasons and the flight details. 

We calculated both rates in DuckDB using the selected origin, date, and optional destination and airline filters. The following rates were calculated: 

- Cancellation rate: cancelled flights divided by all scheduled flights 
- Long-delay rate: arrivals delayed at least 30 minutes divided by flights with a recorded arrival delay 

Rates are expressed as percentages. Missing arrival delays are excluded from the delay denominator. A zero denominator produces "No data," rather than 0%. 

### Findings (Anika)

For each origin, we identified the date with the highest cancellation rates in 2025. The delay rates below describes the same dates. 

| Origin | Date | Cancelled / scheduled flights | Cancellation rate | Long delays / recorded arrivals | Long-delay rate |
|---|---|---:|---:|---:|---:|
| ATL | January 10 | 738 / 863 | 85.5% | 121 / 125 | 96.8% |
| DFW | January 9 | 758 / 886 | 85.6% | 104 / 126 | 82.5% |
| JFK | December 14 | 132 / 351 | 37.6% | 199 / 218 | 91.3% |
| LAX | November 9 | 44 / 571 | 7.7% | 141 / 524 | 26.9% |
| ORD | November 29 | 631 / 1,042 | 60.6% | 366 / 409 | 89.5% |

The highest daily cancellation rates varied substantially across origins. ATL and DFW each had a day when ~86^ of scheduled flights were cancelled. LAX's highest daily cancellation rate was 7.7%. 

On the peak cancellation dates for ATL, DFW, JFK, and ORD, more than 80% of flights with recorded arrival delays arrived within 30 minutes late. These delay rates describe recorded arrivals, while cancellation rates describe all scheduled flights. 

### Limitations (Anika)

These are the peak cancellation days, not annual averages or the dates with the highest delay rates. They occured on different dates and do not establish which airport is generally most reliable. 

The analysis covers only five origin airports during 2025. Missing arrival delays are excluded from delay rates. Cancellation reasons are available, but reasons for arrival delays are not included in the cleaned dataset. These results describe historical outcomes and do not establish causes or predict future performance. 

### Future (Anika)

Future analysis could compare annual and monthly rates, include more airports and years, and add weather data to investigate factors associated with daily disruptions. 



