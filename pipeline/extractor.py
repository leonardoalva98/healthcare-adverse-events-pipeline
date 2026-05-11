from __future__ import annotations

import logging
from collections.abc import Generator

from .config import Config
from .http_client import HttpClient

log = logging.getLogger(__name__)


class Extractor:
    def __init__(self, config: Config, client: HttpClient) -> None:
        self._config = config
        self._client = client

    def _build_search(self) -> str:
        parts = [
            f"receivedate:[{self._config.date_start} TO {self._config.date_end}]"
        ]
        if self._config.drug_name_filter:
            escaped = self._config.drug_name_filter.replace('"', '\\"')
            parts.append(f'patient.drug.medicinalproduct:"{escaped}"')
        return " AND ".join(parts)

    def fetch_pages(self) -> Generator[list[dict], None, None]:
        search = self._build_search()
        page_size = self._config.page_size
        skip = 0
        total: int | None = None

        while True:
            params = {"search": search, "limit": page_size, "skip": skip}
            data = self._client.get(params)

            records = data.get("results", [])
            if not records:
                break

            if total is None:
                total = data["meta"]["results"]["total"]
                log.info("Total records available: %d", total)

            log.info("Fetched records %d–%d of %d", skip + 1, skip + len(records), total)
            yield records

            skip += len(records)
            # FDA caps skip at 26,000; stop gracefully if we hit it
            if skip >= min(total, 26_000):
                if total > 26_000:
                    log.warning(
                        "OpenFDA limits pagination to 26,000 records. "
                        "%d records were not fetched. Narrow your date range to get all data.",
                        total - 26_000,
                    )
                break
