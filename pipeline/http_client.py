from __future__ import annotations

import time

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class ExtractionError(Exception):
    pass


class HttpClient:
    BASE_URL = "https://api.fda.gov/drug/event.json"
    _MAX_429_RETRIES = 5

    def __init__(self, api_key: str | None = None) -> None:
        self._api_key = api_key
        self._session = self._build_session()

    def _build_session(self) -> requests.Session:
        session = requests.Session()
        retry = Retry(
            total=5,
            backoff_factor=1.5,
            status_forcelist=[500, 502, 503, 504],
            allowed_methods=["GET"],
        )
        session.mount("https://", HTTPAdapter(max_retries=retry))
        return session

    def get(self, params: dict) -> dict:
        if self._api_key:
            params = {"api_key": self._api_key, **params}

        for attempt in range(self._MAX_429_RETRIES):
            resp = self._session.get(self.BASE_URL, params=params, timeout=30)

            if resp.status_code == 200:
                return resp.json()

            if resp.status_code == 404:
                # FDA returns 404 when a query has zero results
                return {"meta": {"results": {"total": 0}}, "results": []}

            if resp.status_code == 429:
                wait = int(resp.headers.get("Retry-After", 10)) * (attempt + 1)
                time.sleep(wait)
                continue

            raise ExtractionError(
                f"OpenFDA returned {resp.status_code}: {resp.text[:200]}"
            )

        raise ExtractionError("Exceeded max retries on 429 rate limit")
