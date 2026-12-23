"""Build the synthetic logistics events that mock-IO test runs use.

With ``mock_io: true``, ``dev/pytest-cli.sh`` serves the parquet file written here in place of both
EarthRanger steps, ``get_events`` and ``process_events_details``, so a run never calls EarthRanger.
The events are written as ``process_events_details`` returns them: ``event_details`` keyed by the
field titles on the EarthRanger forms, with choice fields as lists of choice names, the way Mara
North's forms send them (checked in December 2026).

Everything in it is made up (seeded, so a rebuild writes the same data), from 1 July to
30 September 2026 in Nairobi time, the high season:

- ``airstrip_operations``: one event per group of clients on a flight, about 25 a day between
  07:00 and 19:00, at eight made-up camps and lodges. "Arrival or departure", "Camp/Lodge" and
  "Airline" are one-item lists; "Number of clients" is mostly 2 to 4. Busier in August.
  One event has no client count and one has no direction, as happens on the real forms: the
  workflow counts the first as 0 clients and leaves the second out of the totals.
- ``balloon_landing``: two or three landings a week by two made-up balloon companies, 6 to 16
  passengers each. "Where are clients staying?" is left empty on about a third of them, as it
  often is on the real form.
- ``airstrip_maintenance``: seven events over the three months, four maintenance types.

The thumbnail, the preview images and the screenshots in ``docs/assets`` are outputs of the
``mock`` test case. The test cases in ``test-cases.yaml`` cover these dates; change both together.

From the repo root, after compiling:

    pixi run --manifest-path ecoscope-workflows-logistics-report-workflow/pixi.toml \\
        python dev/fixtures/build_mock_fixtures.py
"""

from __future__ import annotations

import uuid
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

SEED = 20260701
MOCK_IO = Path(__file__).resolve().parent.parent / "mock-io"
EVENTS = MOCK_IO / "logistics-events.example-return.parquet"

TZ = "Africa/Nairobi"
FIRST_DAY = pd.Timestamp("2026-07-01")
LAST_DAY = pd.Timestamp("2026-09-30")

# Made-up camps, with how busy each is (relative share of airstrip clients).
CAMPS = {
    "Acacia Camp": 5,
    "Olive Tree Lodge": 4,
    "River Bend Camp": 4,
    "Hilltop Lodge": 3,
    "Fig Tree Camp": 3,
    "Escarpment Lodge": 2,
    "Plains Camp": 2,
    "Leopard Gorge Camp": 1,
}
AIRLINES = {"Air One": 5, "Savanna Air": 3, "Bush Wings": 2}
BALLOON_COMPANIES = {"Sunrise Balloons": 3, "Savanna Skies": 2}
MAINTENANCE = [
    ("2026-07-04 08:30", "Grass cutting"),
    ("2026-07-19 09:10", "Stone removal"),
    ("2026-08-02 08:05", "Grass cutting"),
    ("2026-08-14 16:40", "Repair washaway"),
    ("2026-08-30 08:20", "Grass cutting"),
    ("2026-09-11 10:15", "Stone removal"),
    ("2026-09-27 08:45", "Other (Specify in notes)"),
]
# Around the airstrip; the workflow never uses the location.
LON, LAT = 35.10, -1.33


def _pick(rng: np.random.Generator, weights: dict[str, int]) -> str:
    names = list(weights)
    p = np.array(list(weights.values()), dtype=float)
    return str(rng.choice(names, p=p / p.sum()))


def _event(rng, event_type, category, local_time, details, reporter):
    return {
        "id": str(uuid.UUID(int=int(rng.integers(0, 2**63)))),
        "time": pd.Timestamp(local_time).tz_localize(TZ).tz_convert("UTC"),
        "event_type": event_type,
        "event_category": category,
        "reported_by": {"name": reporter},
        "serial_number": 0,
        "created_at": pd.Timestamp(local_time).tz_localize(TZ).tz_convert("UTC")
        + pd.Timedelta(int(rng.integers(1, 90)), unit="min"),
        "event_details": details,
        "patrols": [],
        "lon": LON + rng.normal(0, 0.002),
        "lat": LAT + rng.normal(0, 0.002),
    }


def _airstrip(rng: np.random.Generator) -> list[dict]:
    rows = []
    for day in pd.date_range(FIRST_DAY, LAST_DAY, freq="D"):
        season = 1.25 if day.month == 8 else 1.0
        for _ in range(rng.poisson(25 * season)):
            # Scheduled flights land late morning and mid afternoon.
            hour = rng.choice([10, 11, 12, 15, 16], p=[0.15, 0.3, 0.2, 0.2, 0.15])
            when = day + pd.Timedelta(
                60 * int(hour) + int(rng.integers(0, 60)), unit="min"
            )
            clients = int(rng.choice([1, 2, 2, 2, 3, 4, 4, 5, 6, 8]))
            rows.append(
                _event(
                    rng,
                    "airstrip_operations",
                    "logistics",
                    when,
                    {
                        "Date & Time": when.tz_localize(TZ).isoformat(),
                        "Attendant": ["Attendant A"],
                        "Arrival or departure": [
                            str(rng.choice(["Arrival", "Departure"]))
                        ],
                        "Airline": [_pick(rng, AIRLINES)],
                        "Aircraft Registration Number": f"5Y-{rng.choice(list('ABCDEFGH'))}"
                        f"{rng.choice(list('KLMNPQ'))}{rng.choice(list('RSTUVW'))}",
                        "Camp/Lodge": [_pick(rng, CAMPS)],
                        "Number of clients": clients,
                        "Guide": f"Guide {int(rng.integers(1, 30))}",
                    },
                    "Airstrip Attendant",
                )
            )
    # As on the real forms: one event with no client count, one with no direction.
    rows[40]["event_details"]["Number of clients"] = None
    rows[41]["event_details"]["Arrival or departure"] = []
    return rows


def _balloons(rng: np.random.Generator) -> list[dict]:
    rows = []
    for day in pd.date_range(FIRST_DAY, LAST_DAY, freq="D"):
        if rng.random() > 0.35:
            continue
        when = day + pd.Timedelta(7 * 60 + int(rng.integers(15, 55)), unit="min")
        details = {
            "Balloon Company": [_pick(rng, BALLOON_COMPANIES)],
            "Balloon registration": f"5Y-B{rng.choice(list('ABCD'))}{rng.choice(list('KLMN'))}",
            "# of passengers": int(rng.integers(6, 17)),
            "Company vehicle registration": "",
            "Tractor/trailer registration": "",
            "Ranger attending landing": f"Ranger {int(rng.integers(1, 9))}",
        }
        if rng.random() < 0.65:
            details["Where are clients staying?"] = [_pick(rng, CAMPS)]
        rows.append(
            _event(rng, "balloon_landing", "logistics", when, details, "Ranger Team")
        )
    return rows


def _maintenance(rng: np.random.Generator) -> list[dict]:
    return [
        _event(
            rng,
            "airstrip_maintenance",
            "logistics",
            pd.Timestamp(when),
            {"Maintenance type": kind},
            "Airstrip Attendant",
        )
        for when, kind in MAINTENANCE
    ]


def main() -> None:
    rng = np.random.default_rng(SEED)
    rows = _airstrip(rng) + _balloons(rng) + _maintenance(rng)
    frame = pd.DataFrame(rows).sort_values("time", ignore_index=True)
    events = gpd.GeoDataFrame(
        frame.drop(columns=["lon", "lat"]),
        geometry=gpd.points_from_xy(frame["lon"], frame["lat"]),
        crs="EPSG:4326",
    )
    MOCK_IO.mkdir(parents=True, exist_ok=True)
    events.to_parquet(EVENTS)

    counts = events.groupby("event_type").size().to_dict()
    print(
        f"Wrote {len(events)} events {counts} to {EVENTS} ({EVENTS.stat().st_size / 1e3:.0f} kB)"
    )


if __name__ == "__main__":
    main()
