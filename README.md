# Healthcare Adverse Events Pipeline

An end-to-end ETL pipeline that extracts drug adverse event reports from the FDA's public API and loads them into Snowflake for analysis.

## What it does

1. **Extract** — fetches adverse drug event reports from the [OpenFDA API](https://open.fda.gov/apis/drug/event/)
2. **Transform** — cleans and reshapes the raw nested JSON into three structured tables
3. **Load** — upserts the data into Snowflake using idempotent MERGE statements (safe to re-run)

## Data

Source: [FDA Adverse Event Reporting System (FAERS)](https://www.fda.gov/drugs/questions-and-answers-fdas-adverse-event-reporting-system-faers/fda-adverse-event-reporting-system-faers-public-dashboard)

The pipeline loads into three Snowflake tables:

| Table | Description |
|---|---|
| `ADVERSE_EVENTS` | One row per safety report — dates, seriousness flags, country |
| `REACTIONS` | One row per reaction per report — MedDRA reaction terms |
| `DRUGS` | One row per drug per report — brand name, generic name, manufacturer |

## Setup

**1. Install dependencies**
```bash
pip3 install -r requirements.txt
```

**2. Configure credentials**
```bash
cp .env.example .env
```
Edit `.env` and fill in your Snowflake credentials and FDA API key (optional).

**3. Create Snowflake tables**

Run `sql/create_tables.sql` in a Snowflake worksheet.

**4. Run the pipeline**
```bash
# Full year
python3 run_pipeline.py

# Custom date range
python3 run_pipeline.py --date-start 20240101 --date-end 20240331
```

## Project structure

```
pipeline/
  config.py       # loads credentials from .env
  http_client.py  # HTTP requests with retry/backoff
  extractor.py    # paginated OpenFDA fetcher
  transformer.py  # flattens raw JSON into DataFrames
  loader.py       # Snowflake upsert via MERGE
sql/
  create_tables.sql   # DDL for all tables
  merge_statements.sql
run_pipeline.py       # entry point
explore_openfda.py    # API exploration script
```

## Tech stack

- **Python** — pipeline logic
- **Snowflake** — cloud data warehouse
- **OpenFDA API** — public FDA data source
- **pandas** — data transformation
- **snowflake-connector-python** — Snowflake integration
