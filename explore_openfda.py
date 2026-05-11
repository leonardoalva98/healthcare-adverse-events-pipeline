"""
Exploration script for the OpenFDA Drug Adverse Events API.
Fetches a small sample and prints the available fields with example values.
"""

import json
import urllib.request
import urllib.error
from typing import Any

API_URL = "https://api.fda.gov/drug/event.json"
SAMPLE_SIZE = 5


def fetch_sample(limit: int = SAMPLE_SIZE) -> list[dict]:
    url = f"{API_URL}?limit={limit}"
    with urllib.request.urlopen(url, timeout=15) as resp:
        data = json.loads(resp.read())
    return data["results"]


def flatten_keys(obj: Any, prefix: str = "") -> dict[str, Any]:
    """Recursively collect all leaf key paths and a sample value."""
    items = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            path = f"{prefix}.{k}" if prefix else k
            items.update(flatten_keys(v, path))
    elif isinstance(obj, list):
        if obj:
            items.update(flatten_keys(obj[0], f"{prefix}[0]"))
        else:
            items[prefix] = []
    else:
        items[prefix] = obj
    return items


def summarize_fields(records: list[dict]) -> dict[str, list[Any]]:
    """Collect up to 2 distinct sample values per field across all records."""
    field_samples: dict[str, list] = {}
    for record in records:
        for path, value in flatten_keys(record).items():
            bucket = field_samples.setdefault(path, [])
            if value not in bucket and len(bucket) < 2:
                bucket.append(value)
    return field_samples


def print_report(field_samples: dict[str, list]) -> None:
    top_level_seen: set[str] = set()

    print(f"\n{'='*70}")
    print(f"  OpenFDA Drug Adverse Events — field explorer ({SAMPLE_SIZE} records)")
    print(f"{'='*70}\n")

    # Group by top-level section for readability
    sections: dict[str, list[tuple[str, list]]] = {}
    for path, samples in sorted(field_samples.items()):
        top = path.split(".")[0].split("[")[0]
        sections.setdefault(top, []).append((path, samples))

    for section, fields in sections.items():
        print(f"[{section}]")
        for path, samples in fields:
            sample_str = " | ".join(repr(s) for s in samples)
            print(f"  {path:<60}  {sample_str}")
        print()

    print(f"Total unique field paths found: {len(field_samples)}\n")


def main() -> None:
    print(f"Fetching {SAMPLE_SIZE} records from OpenFDA…")
    try:
        records = fetch_sample()
    except urllib.error.URLError as exc:
        print(f"Request failed: {exc}")
        return

    print(f"Retrieved {len(records)} record(s).\n")

    # Pretty-print the first raw record so the user can see the full structure
    print("--- Raw first record (truncated to 60 chars per value) ---")
    raw = json.dumps(records[0], indent=2)
    for line in raw.splitlines()[:80]:
        print(line[:120])
    if len(raw.splitlines()) > 80:
        print("  ... (truncated) ...")

    print("\n--- Field summary across all fetched records ---")
    field_samples = summarize_fields(records)
    print_report(field_samples)


if __name__ == "__main__":
    main()
