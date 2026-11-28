"""Deterministic air-quality time series.

Daily readings per city and pollutant for two years, with a seasonal cycle, a
weekday effect and an occasional pollution episode. Fixed seed, so the same
commit always yields identical files and the tests can assert exact row counts.
"""

from __future__ import annotations

import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 20260401
START = date(2024, 1, 1)
DAYS = 730

CITIES = [
    ("MAD", "Madrid", "ES", "Europe", 40.4, -3.7, 42.0),
    ("BCN", "Barcelona", "ES", "Europe", 41.4, 2.2, 38.0),
    ("MEX", "Mexico City", "MX", "North America", 19.4, -99.1, 55.0),
    ("BOG", "Bogota", "CO", "South America", 4.7, -74.1, 35.0),
    ("LIM", "Lima", "PE", "South America", -12.0, -77.0, 48.0),
    ("BER", "Berlin", "DE", "Europe", 52.5, 13.4, 26.0),
]

POLLUTANTS = [
    ("PM25", "PM2.5", "ug/m3", 15.0),
    ("PM10", "PM10", "ug/m3", 30.0),
    ("NO2", "Nitrogen dioxide", "ug/m3", 38.0),
    ("O3", "Ozone", "ug/m3", 95.0),
    ("SO2", "Sulfur dioxide", "ug/m3", 18.0),
]

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def _write(path: Path, header: list[str], rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def _seasonal(day_of_year: int, phase: float) -> float:
    return math.sin((2 * math.pi * day_of_year / 365.0) + phase)


def generate(outdir: Path, source_dir: Path | None = None, seed: int = 0) -> dict:
    rng = random.Random(seed or SEED)
    outdir = Path(outdir)

    dim_city = []
    dim_pollutant = []
    dim_date = []
    readings: list[list] = []

    for index, (code, name, country, region, lat, lon, _baseline) in enumerate(CITIES, start=1):
        dim_city.append(
            [f"CI{index:02d}", code, name, country, region, f"{lat:.4f}", f"{lon:.4f}"]
        )
    for index, (code, name, unit, reference) in enumerate(POLLUTANTS, start=1):
        dim_pollutant.append([f"PO{index:02d}", code, name, unit, f"{reference:.1f}"])

    city_keys = {row[1]: row[0] for row in dim_city}
    pollutant_keys = {row[1]: row[0] for row in dim_pollutant}

    reading_id = 0
    for offset in range(DAYS):
        current = START + timedelta(days=offset)
        day_of_year = current.timetuple().tm_yday
        is_weekend = current.weekday() >= 5
        dim_date.append(
            [
                current.isoformat(),
                str(current.year),
                str((current.month - 1) // 3 + 1),
                str(current.month),
                str(current.day),
                str(current.isoweekday()),
                MONTH_NAMES[current.month - 1],
            ]
        )
        episode = rng.random() < 0.03
        for city in CITIES:
            code = city[0]
            baseline = city[6]
            for pollutant_code, _, _, reference in POLLUTANTS:
                reading_id += 1
                winter = -_seasonal(day_of_year, 0.0) * 0.35
                summer_ozone = _seasonal(day_of_year, math.pi) * (0.30 if pollutant_code == "O3" else 0.08)
                traffic = (0.88 if is_weekend else 1.0) + (0.10 if pollutant_code == "NO2" else 0.0)
                noise = rng.gauss(0, 0.12)
                spike = rng.uniform(1.4, 2.6) if episode else 1.0
                value = reference * (baseline / 40.0) * (1 + winter + summer_ozone) * traffic * spike
                value *= 1 + noise
                value = max(0.5, value)
                readings.append(
                    [
                        f"RD{reading_id:08d}",
                        current.isoformat(),
                        city_keys[code],
                        pollutant_keys[pollutant_code],
                        f"{value:.3f}",
                        "episode" if episode else "routine",
                    ]
                )

    _write(
        outdir / "stg_air_readings.csv",
        ["reading_id", "reading_date", "city_key", "pollutant_key", "value_ugm3", "reading_flag"],
        readings,
    )
    _write(
        outdir / "dim_city.csv",
        ["city_key", "city_code", "city_name", "country_code", "region_name", "latitude",
         "longitude"],
        dim_city,
    )
    _write(
        outdir / "dim_pollutant.csv",
        ["pollutant_key", "pollutant_code", "pollutant_name", "unit_name", "reference_ugm3"],
        dim_pollutant,
    )
    _write(
        outdir / "dim_date.csv",
        ["date_key", "calendar_year", "calendar_quarter", "calendar_month", "calendar_day",
         "weekday_number", "month_name"],
        dim_date,
    )
    _write(
        outdir / "fact_air_quality.csv",
        ["reading_id", "date_key", "city_key", "pollutant_key", "value_ugm3", "reading_flag"],
        readings,
    )

    return {
        "rows": len(readings) + len(dim_city) + len(dim_pollutant) + len(dim_date),
        "counts": {
            "readings": len(readings),
            "cities": len(dim_city),
            "pollutants": len(dim_pollutant),
            "dates": len(dim_date),
        },
    }
