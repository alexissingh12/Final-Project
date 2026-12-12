# Final Project

Analysis of 2025 U.S. flight reliability.





## Reproducibility

### Download the flight data

From the project folder, run:

```bash
python -m pip install -r requirements.txt
python download_flights.py
```

The script downloads all 12 monthly 2025 ZIP files from the
[BTS Marketing Carrier archive](https://www.transtats.bts.gov/PREZIP/)
into `data/raw/`. Rerunning it skips ZIPs that already pass the download check.


### Build the database (Alexis)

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

### Run the app (Alexis)

Before running the app, make sure you've done the steps above: installed the requirements, downloaded the data, cleaned it, and built the database. The app reads from `data/flights.duckdb`, so it won't work until that file exists.

Then, from the project folder, run:

```bash
streamlit run app.py
```

This starts the app on your computer, and it should open in your browser at `http://localhost:8501`. If it doesn't open on its own, copy that link into your browser.

If you get `streamlit: command not found`, try this instead:

```bash
python -m streamlit run app.py
```

To stop the app, go back to the terminal and press Control + C.

### Compare Options tests

After completing the download and database setup steps above, run these commands from the project folder:

```bash
python -m unittest test_compare_options.py
python -m unittest test_compare_options_view.py
```

The query tests check examples with historical matches and with no matches. The view test checks how proposed departure times are assigned to departure windows.


## Using the dashboard (Alexis)

The dashboard is for someone deciding which flight to book. It answers questions like: how often do flights from Dallas get canceled? Which routes from Chicago are usually late? Is a morning flight better than an evening one?

It's built with [Streamlit](https://streamlit.io/), which turns a Python script into a web page, and the charts are made with Plotly. When you change a filter, the app runs a SQL query on the DuckDB database and updates the numbers.

#### A few terms

- **Origin:** the airport the flight leaves from. Our data covers five big hubs: ATL (Atlanta), DFW (Dallas/Fort Worth), JFK (New York), LAX (Los Angeles), and ORD (Chicago O'Hare).
- **Destination:** the airport the flight goes to.
- **Period:** the time range you're looking at, either all of 2025 or one month.
- **Scheduled flights:** every flight that was planned, including ones that ended up canceled.
- **30+ minute delay:** a flight that arrived at least 30 minutes after its scheduled arrival time.
- **Recorded arrival:** a flight that actually landed at its destination and has an arrival delay in the data. Canceled and diverted flights don't have one.
- **Departure window:** the part of the day the flight was scheduled to leave: overnight (before 6 a.m.), morning (6 a.m. to noon), afternoon (noon to 6 p.m.), or evening (6 p.m. onward).

#### Filters and summary

At the top left, pick an origin airport and a period. The app starts on DFW in January.

The four cards under the filters show:

- how many flights were scheduled from that origin
- how many destinations it had nonstop flights to
- the percentage of scheduled flights that were canceled
- the percentage of flights with a recorded arrival that were at least 30 minutes late

Hovering over the ? on a card explains how that number is calculated.

#### Destination map (Alexis)

The map shows where you can fly nonstop from the chosen origin. Each dot is one destination.

- **Size:** bigger dots mean more scheduled flights on that route.
- **Color:** green means the route's 30+ minute delay rate was below the origin's overall rate for the selected period. Red means it was above, and orange is close to it. The colors only stretch 10 percentage points above and below the overall rate, so one really bad route doesn't make every other dot look green.
- **Hover:** shows the airport code and city, the number of scheduled flights, the cancellation rate, and the 30+ minute arrival delay rate.

Some destinations don't show up on the map:

- If a route had no recorded arrivals in the period (for example, every flight was canceled), there's no delay rate to color it, so it's left off. A note under the map says how many.
- The U.S. map doesn't include Puerto Rico or the U.S. Virgin Islands, so those routes only show up in the cards, the dropdown, and the tabs.

#### Looking at one route

Under the map, "Look closer at one route" has a destination dropdown. It lists every airport the origin had flights to in 2025, in alphabetical order. For example, if DFW is your origin and you select DEN, the tabs that use the destination filter show only flights from DFW to DEN. If you leave it blank, they show all flights from the origin. Changing the origin clears your destination selection, but changing the period keeps it.

There are four tabs. Some teammates describe their tabs in more detail in the Analysis section below.

- **Time of Day:** were flights at certain times of day canceled or delayed more often?
- **2025 Timeline & Explore a Day:** which days were the worst, and what happened to each flight on a given day?
- **Compare Your Flight Options:** how did flights like the ones you're choosing between do in 2025?
- **Airline Reliability:** how do airlines compare to each other?

The Time of Day and Timeline tabs use the origin, destination, and period from above. Compare Your Flight Options uses the origin and destination, and Airline Reliability has its own filters.

#### Time of Day (Saakshi)

The Time of Day tab allows users to compare flight reliability across four scheduled departure windows: overnight, morning, afternoon, and evening. 

The tab uses the selected origin, destination, and period from the main dashboard. Users can further narrow their selection using the airline dropdown or select "All Airlines" to examine overall reliability. 

- **Cancellation Rate**: displays the percentage of scheduled flights that were cancelled in each departure window. 
- **Long-Delay Rate**: displays the percentage of flights with recorded arrivals that arrived at least 30 minutes late. 
- **Underlying Flight Statistics**: displays the flight counts used to calculate each rate, allowing users to consider sample sizes when comparing departure windows. 

The bar chart updates whenever the selected filters or reliability metric change. Missing rates indicate that there is insufficient data to calculate the selected metric, rather than a 0% cancellation or delay rate. 

#### How the rates are calculated

Every part of the app uses the same rules, so the numbers match across tabs:

- **Cancellation rate** = canceled flights ÷ all scheduled flights.
- **30+ minute delay rate** = flights that arrived 30+ minutes late ÷ flights with a recorded arrival. Canceled and diverted flights are left out, because they never arrived and can't be on time or late.

For example, if a route had 100 scheduled flights and 4 were canceled, the cancellation rate is 4 ÷ 100 = 4%. Of the 96 that arrived, if 12 were 30+ minutes late, the delay rate is 12 ÷ 96 = 12.5%.

If there aren't any flights to calculate a rate from, the app shows "No data" instead of 0%, because 0% would wrongly suggest the flights were perfect.

These numbers describe what happened in 2025. They aren't predictions for future flights.

#### Example

1. Pick **ORD** and **December**.
2. Look for a red dot. That route had a higher 30+ minute delay rate than ORD overall that month.
3. Pick that destination in the dropdown.
4. Open **Time of Day** to see whether morning flights on that route did better than evening ones.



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


### Time-of-Day Reliability (Saakshi)

The time-of-day analysis examines whether flights scheduled earlier in the day are generally more reliable than flights scheduled later in the day. Using DuckDB, we grouped flights by their scheduled departure windows and calculated cancellation and long-delay rates for each group. 

We first compared morning and evening flights across all five origin airports in 2025. We then examined a specific route and airline to determine whether similar patterns could be observed when holding these two factors constant. 

### Findings (Saakshi)

The table below compares morning and evening flight reliability across all five origin airports, including all destinations and marketing airlines in 2025. 

| Origin | Morning Cancellation Rate | Evening Cancellation Rate | Morning Long-delay rate | Evening Long-delay rate |
|---|---:|---:|---:|---:|
| ATL | 1.33% | 1.91% | 9.29% | 21.82% |
| DFW | 2.14% | 3.48% | 12.79% | 26.27% | 
| JFK | 1.29% | 4.33% | 10.20% | 25.34% |
| LAX | 0.66% | 0.79% | 8.99% | 13.17% | 
| ORD | 1.10% | 2.66% | 12.63% | 24.69% | 

Across all five airports, evening flights had higher cancellation and long-delay rates than morning flights. JFK had the largest difference in long-delay rates between morning and evening flights, at approximately 15.14 percentage points, while LAX had the smallest difference.

However, reliability did not consistently decrease throughout the day at every airport. For example, LAX had a higher long-delay rate in the afternoon than in the evening. 

**Comparing American Airlines flights on DFW --> DEN**

To account for some of the differences in airline operations and routes, we examines American Airlines flights from DFW to DEN across departure windows in 2025. 

| Departure window | Scheduled flights | Cancellations | 30+ minute arrival delays |
|---|---:|---:|---:|
| Morning | 1,020 | 26 of 1,020 (2.55%) | 153 of 992 (15.42%) |
| Afternoon | 1,065 | 30 of 1,065 (2.82%) | 276 of 1,030 (26.80%) |
| Evening | 945 | 33 of 945 (3.49%) | 374 of 908 (41.19%) |

There were no scheduled overnight flights for this particular route and airline combination. 

Even when holding the route and airline constant, both cancellation and long-delay rates increased across the three observed departure windows. The evening long-delay rate was approximately 25.77% higher than the morning rate. 

One possible explanation is that disruptions accumulate throughout the day, as delays on earlier flights may affect subsequent flights. However, further analysis would be needed to determine whether this explains the observed pattern. 

From a consumer's perspective, these observations would suggest that departure time may be an important consideration when comparing flight options, alongside factors such as price and airline. 

### Limitations (Saakshi)

These results describe historical patterns and do not establish a causal relationship between departure time and flight reliability. Other factors, such as weather conditions, airport congestion, and airline scheduling, may contribute to the differences observed. The number of scheduled flights also varies across departure windows, so comparisons involving smaller sample sizes should be interpreted with caution. In addition, this analysis is limited to five origin airports and one year of flight data, so the results for American Airlines on DFW --> DEN may not necessarily apply to other routes or airlines.

### Future (Saakshi)

Future analysis could incorporate weather conditions, airport congestion, layovers/connecting flight delays, and aircraft rotation data to better understand why flight reliability varies throughout the day. 
