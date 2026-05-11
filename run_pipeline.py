"""
Entry point for the OpenFDA → Snowflake adverse events pipeline.

Usage:
    python run_pipeline.py
    python run_pipeline.py --date-start 20240101 --date-end 20240331
"""

from __future__ import annotations

import argparse
import logging
import sys

from pipeline.config import Config
from pipeline.extractor import Extractor
from pipeline.http_client import HttpClient
from pipeline.loader import Loader
from pipeline.transformer import transform_adverse_events, transform_drugs, transform_reactions

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("pipeline")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="OpenFDA → Snowflake ETL pipeline")
    p.add_argument("--date-start", help="Override DATE_START env var (YYYYMMDD)")
    p.add_argument("--date-end", help="Override DATE_END env var (YYYYMMDD)")
    return p.parse_args()


def main() -> int:
    args = parse_args()

    try:
        config = Config.from_env()
    except (EnvironmentError, ValueError) as exc:
        log.error("Configuration error: %s", exc)
        return 1

    # CLI args override env vars
    if args.date_start or args.date_end:
        config = Config(
            **{
                **config.__dict__,
                "date_start": args.date_start or config.date_start,
                "date_end": args.date_end or config.date_end,
            }
        )

    log.info(
        "Starting pipeline: %s → %s%s",
        config.date_start,
        config.date_end,
        f" (drug filter: {config.drug_name_filter})" if config.drug_name_filter else "",
    )

    client = HttpClient(api_key=config.fda_api_key)
    extractor = Extractor(config, client)
    loader = Loader(config)

    total_events = total_reactions = total_drugs = 0

    try:
        for page_num, records in enumerate(extractor.fetch_pages(), start=1):
            events_df = transform_adverse_events(records)
            reactions_df = transform_reactions(records)
            drugs_df = transform_drugs(records)

            loader.upsert_page(events_df, reactions_df, drugs_df)

            total_events += len(events_df)
            total_reactions += len(reactions_df)
            total_drugs += len(drugs_df)

            log.info(
                "Page %d done — cumulative: %d events, %d reactions, %d drugs",
                page_num,
                total_events,
                total_reactions,
                total_drugs,
            )
    except Exception as exc:
        log.error("Pipeline failed: %s", exc, exc_info=True)
        return 1
    finally:
        loader.close()

    log.info(
        "Pipeline complete. Loaded %d events, %d reactions, %d drugs.",
        total_events,
        total_reactions,
        total_drugs,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
