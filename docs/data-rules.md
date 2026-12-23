# Data rules

Every raw record passes through `verify_row()` in `src/ingestion.py` before it can reach the star schema. A record that fails any rule goes to `data/quarantine/quarantined_usda.csv` with every reason it failed, joined by ` | `.

| Rule | Fails when | Reason written | Why it matters |
|---|---|---|---|
| BR-001 | `region` is blank or only spaces | Missing Critical Data Element: Region | The EPA factor and the regional manager's view both key on region. |
| BR-002 | `head_count` is zero or negative | Invalid Integrity Check: Negative/Zero Head Count | Emissions are head count times a factor, so a negative count reports negative emissions. |
| BR-002 | `head_count` is blank, missing or not a whole number | Invalid Integrity Check: Non-integer Head Count | Same calculation; `12.5` animals is a data-entry error. |

Each case has a test in `tests/test_pipeline.py`, and CI fails if a rerun changes any output file.

## What is not checked

- **Producer ID and livestock type.** Neither is validated on the way in. A missing livestock type surfaces later: `src/transformation_star_schema.py` stops with an error if a region and livestock pair has no EPA factor.
- **Duplicates.** Two rows for the same producer, year and livestock type both load.

## Handling quarantined rows

The quarantine file is meant to be worked by region: each regional manager reviews the rows for their region, fixes them at the source, and the next run picks them up. Nothing in the repo automates that loop; the pipeline only writes the file.
