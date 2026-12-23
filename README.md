# MNC Logistics Report

![Airstrip clients over time (made-up test data)](resources/thumbnail.png)

*Airstrip clients arriving and departing each week at eight made-up camps, July to September 2026:
the workflow's mock test case. Every image in this repository is made from that
synthetic data, not from Mara North Conservancy's events.*

Airstrip clients, balloon landings and airstrip maintenance at Mara North Conservancy, from the
events recorded in EarthRanger. It totals the clients arriving and departing through the airstrip
for each camp and lodge, lists balloon landings with their passengers, logs airstrip maintenance,
and draws a chart over time and a chart per camp or lodge for each.

Documentation: **[wildlife-dynamics.github.io/mnc-logistics-report](https://wildlife-dynamics.github.io/mnc-logistics-report/)**
(User Guide and Troubleshooting).

## What it produces

The dashboard has a section per event type, each a table and its charts:

| Section | Table | Charts |
|---|---|---|
| Airstrip operations | **Airstrip Client Totals**: per camp or lodge, clients who arrived, departed, and the total, with a Total row | **Airstrip Clients Over Time** (arrivals and departures per period) and **Airstrip Clients by Camp or Lodge** (stacked bars) |
| Balloon landings | **Balloon Landings**: one row per landing with date, balloon company, where the clients are staying and passengers | **Balloon Passengers Over Time** (stacked by company) and **Balloon Passengers by Lodge** |
| Airstrip maintenance | **Airstrip Maintenance Log**: one row per event with date and maintenance type | **Airstrip Maintenance Over Time** (stacked by type) |

The charts over time group the events by the period on the form. **Auto**, the default, picks it
from the span the events cover, first to last, within the time range: up to 2 months by day, up to
6 months by week, up to 5 years by month, longer by year. A six-year time range on data that starts
last September is charted by month, not by year. Or choose day, week, month, quarter or year. The dates along each chart's bottom
are spaced so there are never more than 16. Dates are counted in the time zone chosen on the form (Africa/Nairobi
for Mara North).

**Downloads.** Each table has a download button in its widget, and the dashboard's Files list
offers every table as a CSV (starting with the camp or lodge, or the date) and every chart as a PNG
(2560 × 1440):

| File | Contents |
|---|---|
| `airstrip_client_totals.csv` | Airstrip Client Totals |
| `balloon_landings.csv` | Balloon Landings |
| `airstrip_maintenance_log.csv` | Airstrip Maintenance Log |
| `airstrip_clients_over_time.png` | Airstrip Clients Over Time |
| `airstrip_clients_by_camp.png` | Airstrip Clients by Camp or Lodge |
| `balloon_passengers_over_time.png` | Balloon Passengers Over Time |
| `balloon_passengers_by_lodge.png` | Balloon Passengers by Lodge |
| `airstrip_maintenance_over_time.png` | Airstrip Maintenance Over Time |

The results folder (`ECOSCOPE_WORKFLOWS_RESULTS`) also holds each chart as interactive HTML. An
event type with no events in the period leaves its section empty and its files out of the list;
the rest of the report still runs.

![The dashboard's charts (made-up test data)](resources/preview-overview.png)

## Requirements

- An EarthRanger data source for Mara North Conservancy, with read access to events.
- Events of the types `airstrip_operations`, `balloon_landing` and `airstrip_maintenance`. The
  types are fixed in the workflow; they are not on the form.

## Quick start

1. In Ecoscope, add this repository as a workflow template:
   `https://github.com/wildlife-dynamics/mnc-logistics-report.git`
2. Open **MNC Logistics Report** and fill in the form:

   | Card | Field | What to enter |
   |---|---|---|
   | Workflow Details | Workflow Name *(required)* | A name for this run, e.g. `Logistics, October 2026` |
   | | Workflow Description | Optional notes |
   | Time Range | Since, Until *(required)* | The first and last day to report on |
   | | Timezone | Africa/Nairobi. Dates are counted in this time zone; left empty, in UTC |
   | | Time Format *(advanced)* | How dates are written in the dashboard header. Leave the default |
   | Connect to EarthRanger | Data Source *(required)* | Your Mara North EarthRanger data source |
   | Time Period for Charts | Time Frequency | Auto (default: from the span of the events), or Day, Week, Month, Quarter or Year |

3. Click **Submit**. A three-month report takes a few minutes; most of it is fetching the events
   and turning the charts into PNGs.

The [User Guide](https://wildlife-dynamics.github.io/mnc-logistics-report/user-guide.html) has each
step in detail and explains every table and chart.

## How the numbers are worked out

1. Fetch every `airstrip_operations`, `balloon_landing` and `airstrip_maintenance` event in the
   time range, in any state, with or without a location.
2. Show each event's details with the field titles and choice names of its EarthRanger form
   (`process_events_details`), all three types in one step.
3. Convert each event's time to the time zone chosen on the form and take its date. The event's
   time (when it was recorded) is used, not the *Date & Time* typed on the airstrip form, which is
   often entered later or in the wrong time zone.
4. Split the events by type. Choice fields come from EarthRanger as one-item lists
   (`["Arrival"]`) and are unpacked to their value.
5. **Airstrip operations:** `Number of clients` as a whole number (missing or unreadable counts as
   0), then summed per camp or lodge and direction, with totals (`crosstab_summary`). An event with
   no arrival or departure chosen is left out.
6. **Balloon landings:** one row per landing, sorted by date; an empty *Where are clients
   staying?* becomes `Not recorded`. Passengers are whole numbers; a landing with no count stays
   blank rather than 0.
7. **Airstrip maintenance:** one row per event, sorted by date; counted per period on the chart.
8. **Time Frequency** (`resolve_time_frequency`): Auto picks the period from the span of the
   events within the time range (`time_range_from_data`); the tick spacing (`resolve_tick_frequency`) and core's interval for the maintenance chart
   (`time_interval_from_frequency`) follow from it.

## Development

The workflow package (`ecoscope-workflows-logistics-report-workflow/`) is generated from
[`spec.yaml`](spec.yaml). After editing the spec, recompile and commit the result:

```bash
pixi run --manifest-path pixi.toml --locked bash -c "./dev/recompile.sh --update"
```

It runs on `ecoscope-platform` 2.52.0 and `ecoscope-workflows-ext-custom` 0.4.2 (time-series and
bar charts, the Auto time frequency, colours, the cross-tab and the PNG export). `pydeck` is listed in the spec only so that
ext-custom's copy comes from conda-forge.

### Test cases

[`test-cases.yaml`](test-cases.yaml) has three:

- **`mock`**: offline, no EarthRanger. It replays made-up events from `dev/mock-io/`, written by
  [`dev/fixtures/build_mock_fixtures.py`](dev/fixtures/build_mock_fixtures.py) (seeded; eight
  camps, two balloon companies, July to September 2026), charts by Auto (a quarter: by week).
- **`mock-utc`**: the same events with no time zone (UTC dates) and charts by month.
- **`mnc-live`**: the real events, through a data source named `mnc`. For checks on your own
  machine only.

CI runs the two mock cases on Linux, macOS and Windows.

```bash
./dev/pytest-cli.sh logistics_report --all --mock-only
# rebuild the made-up events
pixi run --manifest-path ecoscope-workflows-logistics-report-workflow/pixi.toml \
    python dev/fixtures/build_mock_fixtures.py
```

The thumbnail (`resources/thumbnail.png`), the catalog preview images (`resources/preview-*.png`,
listed under `metadata.preview_images` in the spec) and the screenshots in `docs/assets/` are
outputs of the `mock` case.

## License

[BSD 3-Clause](LICENSE)
