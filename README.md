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
