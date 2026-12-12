# How did flight reliability vary by route, airline, date, and scheduled departure time in 2025?

#### Group Members: Alexis Singh, Andrea Findley, Saakshi Philip, Neha Pillai, and Anika Chhillar

## Analysis Goal and Project Overview

Our project looked at the question: How did flight reliability vary by route, airline, date, and scheduled departure time in 2025? The goal of our project was to build an interactive dashboard to help travelers compare historical flight reliability when booking their next flight. In building our database and dashboard, we focused on airline reliability for nonstop domestic flights departing out of five major airport hubs in the United States. These origin airports included DFW (Dallas/Fort Worth), JFK (New York), LAX (Los Angeles), ATL (Atlanta), and ORD (Chicago). We focused on 2025 as it is the most recent, complete year of data (for purposes of comparison to time-relevant data).

![Flight Reliability Check main page with filters, summary cards, and destination map](images/mainpage_map.png)

## Data Sources and Data Collection

We used data from the [U.S. Bureau of Transportation Statistics](https://www.transtats.bts.gov/PREZIP/), specifically the Marketing Carrier On-Time Performance monthly datasets from 2025. Each file contained the data for scheduled domestic nonstop flights for a given month of the year. The data included route and airline information, scheduled and actual flight times, delays, cancellations, diversions, and operational details such as taxi times. We limited the origin airports to DFW, JFK, LAX, ATL, and ORD to keep our project scope manageable, but we kept all domestic destinations in our final data. The original flight data did not have airport coordinates, so we matched the respective airport to its coordinates using data from [OurAirports](https://ourairports.com/data/) as we needed the coordinates to build the destination map feature.

## Data Cleaning and Methodology

We used Python and pandas to read the monthly CSV files, keep only the columns relevant to reliability, include only our selected five origin airports, and combine the months into one 2025 file. The final file’s columns included flight dates, airport codes, airline codes, scheduled departure times, and flight outcomes. We left out columns such as taxi times and aircraft tail numbers because we wanted to focus on reliability by route, airline, date, and departure window. To finalize cleaning, we renamed the included columns, standardized the cancellation and diversion indicators, and translated cancellation codes (originally listed as A, B, C, D in the dataset) into their respective readable reasons. The resulting dataset contained 1,344,586 scheduled flights (including canceled flights). After cleaning, we matched airport codes in the BTS flight data to coordinates from OurAirports for the destination map. Then, we loaded the data into a local DuckDB database with two tables:

- **`flights`** contains one row per scheduled flight. Dates are stored as dates, cancellation and diversion indicators are stored as 0 or 1, and missing arrival delays are `NULL`.
- **`airports`** contains airport codes, names, cities, and coordinates.

The Streamlit dashboard then uses SQL queries to filter flights, join airport details, and calculate counts and rates. We used Plotly to create the charts and the map.

### Reliability Measures

- **Cancellation rate** is canceled flights divided by scheduled flights.
- **30+ minute arrival delay rate** is flights arriving at least 30 minutes after their scheduled arrival time divided by flights with a recorded arrival delay. We did not include canceled and diverted flights in this measure.
- **Departure windows** were defined by scheduled local departure time at the origin airport: overnight meant flights from 12:00 a.m. to 5:59 a.m., morning included flights from 6 a.m. to 11:59 a.m., afternoon means 12:00 p.m. to 5:59 p.m., and evening is 6 p.m. to 11:59 p.m.

## Using the Dashboard

The overview’s **Origin Airport** and **Period** controls update the map and four summary cards. The cards show scheduled flights, nonstop destinations, cancellation rate, and the 30+ minute arrival delay rate. On the map, larger dots indicate more scheduled flights, and the greener dots indicate lower delay rates relative to that origin’s overall delay rate for the selected time period. You can hover over a dot to see the stats for that respective destination, which include scheduled flight count and cancellation and delay rates.

The **Airline Reliability** tab allows you to select an origin, destination, and time period, and then compare airlines by cancellation rate or 30+ minute arrival delay rate. The table can be referenced for more in-depth stats for your origin/destination/time period selection.

On the **Time of Day** feature, you are also able to choose an origin, destination, time period, and airline to investigate 2025 delay rates and cancellation rates by time of day for your selections. The table at the bottom of this feature also allows the user to see more in-depth stats.

The **2025 Timeline & Explore a Day** tab allows for a more granular investigation into daily cancellation and delay rates. You can play around with the timeline plot, which graphs daily cancellation and delay rates on the basis of the entire year or month, and then you can hover over the chart for specific stats regarding a particular day. On the Explore a Day section, you can choose a particular date to see cancellation and delay breakdowns by airline, destination, or departure window, along with cancellation reasons and individual flight records.

Finally, the **Compare Your Flight Options** was more of a fun interactive element in which a user can choose their origin airport and enter up to three flight options they’re considering booking in the current day (so they would enter in the future date, departure time, airline, and destination of a particular future flight they’re considering booking from their origin airport). Once they hit “Compare options”, the app displays historical delay/cancellation results using the 2025 flights that were on the same route and marketing airline in the same calendar month and departure window as the respective option they entered into the feature. Note: when there are no scheduled flights or no recorded arrivals for the selected route (from the 2025 data), the corresponding rate is unavailable.

## Findings

Given our various features, there were many interesting findings depending on origin airport, destination airport, airline, time of day, day of the year, month, etc. To focus on the big picture for each of our features, we found several interesting trends for “All of 2025”.

### Airline Reliability

First, using our Airline Reliability feature, we saw that, across the five origin airports, American Airlines, Frontier, and JetBlue had the highest cancellation rates in 2025, at 2.5%, 2.4%, and 2.0% respectively across the entire year (with Delta being the next highest at 1.4%). For 30+ minute arrival delay rate, Frontier, American, and JetBlue led the rankings again, with delay rates of 24.0%, 19.3%, and 19.2%, respectively (with the next highest being United at 15.9%).

### Timeline & Explore a Day

Next, we used the Timeline feature to look for days with unusually high cancellation or delay rates across all five origin airports. In tandem with the Explore a Day feature, we found that 1,102 of 3,364 scheduled flights were canceled on January 10, giving the highest cancellation rate of the year at 32.8%. December 7th was the day with the highest 30+ minute arrival delay rate across the five origin airports, at 54.3% (1,879 delayed flights out of 3,459 recorded arrivals). We also identified the date with the highest cancellation rate for each origin, and the results are shown in the following table:

| Origin | Date in 2025 | Canceled / scheduled flights | Cancellation rate | 30+ minute delays / recorded arrivals | Delay rate |
|---|---|---:|---:|---:|---:|
| ATL | January 10 | 738 / 863 | 85.5% | 121 / 125 | 96.8% |
| DFW | January 9 | 758 / 886 | 85.6% | 104 / 126 | 82.5% |
| JFK | December 14 | 132 / 351 | 37.6% | 199 / 218 | 91.3% |
| LAX | November 9 | 44 / 571 | 7.7% | 141 / 524 | 26.9% |
| ORD | November 29 | 631 / 1,042 | 60.6% | 366 / 409 | 89.5% |

### Time of Day

From our “Time of Day” feature, we found that, for all five origin airports (pooled together), flights departing in the evening (6 p.m. to 11:59 p.m.) had the highest cancellation rate (2.5%) and highest 30+ minute arrival delay rate (22.7%) compared to other times of day. We also compared delay and cancellation rates for all of 2025 at the origin airport level, with the results in the tables below:

**Cancellation rate**

| Origin | Overnight | Morning | Afternoon | Evening |
|---|---:|---:|---:|---:|
| ATL | 1.72% | 1.33% | 1.24% | 1.91% |
| DFW | 1.74% | 2.14% | 2.79% | 3.48% |
| JFK | 1.47% | 1.29% | 2.25% | 4.33% |
| LAX | 1.01% | 0.66% | 0.75% | 0.79% |
| ORD | 2.57% | 1.10% | 1.69% | 2.66% |

**30+ minute arrival delay rate**

| Origin | Overnight | Morning | Afternoon | Evening |
|---|---:|---:|---:|---:|
| ATL | 7.34% | 9.29% | 17.28% | 21.82% |
| DFW | 6.48% | 12.79% | 21.94% | 26.27% |
| JFK | 6.50% | 10.20% | 19.18% | 25.34% |
| LAX | 4.85% | 8.99% | 14.19% | 13.17% |
| ORD | 7.55% | 12.63% | 20.55% | 24.69% |

Evening flights had the highest cancellation and delay rates at four of the five airports. LAX was the only break in the pattern, with cancellations being highest overnight, and delays being highest in the afternoon.

### Compare Your Flight Options Example: DFW → AUS

If you’re considering two American Airlines flights from Dallas/Fort Worth (DFW) to Austin (AUS) on December 15, 2026, one around 9 a.m. and the other around 2 p.m., you can enter those details into the Compare Your Flight Options tab. The dashboard then uses matching American Airlines flights from December 2025 flying from DFW to AUS and groups them by scheduled departure window. For the morning option, none of the 151 scheduled flights were canceled, and 25 of 151 recorded arrivals (16.6%) were at least 30 minutes late. For the afternoon option, again, none of the 138 scheduled flights were canceled, and 33 of 138 recorded arrivals (23.9%) were at least 30 minutes late. In that historical sample, the morning option had a lower delay rate. Certainly, this does not tell the user what will happen in 2026, but it is an interesting historical comparison.

## Limitations

The data we used only included domestic nonstop flights, so we couldn’t look at layover information or international flights. We also limited the data to five origin airports in only the year 2025 given our limitations on time, so we were unable to see if the same patterns hold for other airports or years. Additionally, factors such as weather, airport congestion, and airline scheduling could’ve contributed to the patterns we saw, but we did not account for those factors in the scope of our project. We also didn’t include flight prices, so we couldn’t investigate whether a more reliable option costs more than a less reliable option.

## Extensions

With more time in the future, we would expand this dashboard to allow a user to select any airport in the United States as their “origin” airport, rather than limiting the options to only five major hubs. We would also expand the data to include more years of historical data, as, presumably, more years of data would reveal if the patterns we found persist (or how they differ). Another dimension we would like to include is flight pricing, as it would be even more informative and interesting to include features that help a user compare flight reliability to the price they’re paying to fly on a given day, time of day, or airline, and whether mitigating reliability risks is associated with higher prices, or if lower prices are already associated with more reliable flights, etc. There are many other features we could envision including, such as embedding current-day flight data, developing and evaluating actual forecasts for future flight reliability, predictions for “missing or making your layover”, and more. It would also be ideal to include nonstop international flights from the origin airports that offer such flights.

## Reproducibility

From the project folder, install the dependencies, download the data, clean it, and build the local database:

```bash
python -m pip install -r requirements.txt
python download_flights.py
python clean_flights.py
python build_database.py
```

- `download_flights.py` downloads the 12 monthly BTS ZIP files to `data/raw/`.
- `clean_flights.py` writes the combined data to `data/clean/flights_2025.csv`.
- `build_database.py` downloads the OurAirports file to `data/raw/` and builds `data/flights.duckdb`.

The database build prints the following checks:

| Check | Expected value |
|---|---:|
| Scheduled flights | 1,344,586 |
| Origin airports | 5 |
| Months | 12 |
| Duplicate airport codes | 0 |
| Flights after joining airport data | 1,344,586 |
| Destinations missing coordinates | 0 |

### Run the App

After building the database, run:

```bash
python -m streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) if the browser does not open automatically. Press Control+C in the terminal to stop the app.
