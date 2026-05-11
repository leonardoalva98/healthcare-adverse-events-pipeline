from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    fda_api_key: str | None
    date_start: str
    date_end: str
    drug_name_filter: str | None
    page_size: int
    snowflake_account: str
    snowflake_user: str
    snowflake_password: str
    snowflake_database: str
    snowflake_schema: str
    snowflake_warehouse: str

    @classmethod
    def from_env(cls) -> "Config":
        required = {
            "SNOWFLAKE_ACCOUNT": os.getenv("SNOWFLAKE_ACCOUNT"),
            "SNOWFLAKE_USER": os.getenv("SNOWFLAKE_USER"),
            "SNOWFLAKE_PASSWORD": os.getenv("SNOWFLAKE_PASSWORD"),
            "SNOWFLAKE_DATABASE": os.getenv("SNOWFLAKE_DATABASE"),
            "SNOWFLAKE_SCHEMA": os.getenv("SNOWFLAKE_SCHEMA"),
            "SNOWFLAKE_WAREHOUSE": os.getenv("SNOWFLAKE_WAREHOUSE"),
            "DATE_START": os.getenv("DATE_START"),
            "DATE_END": os.getenv("DATE_END"),
        }
        missing = [k for k, v in required.items() if not v]
        if missing:
            raise EnvironmentError(f"Missing required env vars: {', '.join(missing)}")

        page_size = int(os.getenv("PAGE_SIZE", "100"))
        if not (1 <= page_size <= 1000):
            raise ValueError("PAGE_SIZE must be between 1 and 1000")

        return cls(
            fda_api_key=os.getenv("FDA_API_KEY") or None,
            date_start=required["DATE_START"],
            date_end=required["DATE_END"],
            drug_name_filter=os.getenv("DRUG_NAME_FILTER") or None,
            page_size=page_size,
            snowflake_account=required["SNOWFLAKE_ACCOUNT"],
            snowflake_user=required["SNOWFLAKE_USER"],
            snowflake_password=required["SNOWFLAKE_PASSWORD"],
            snowflake_database=required["SNOWFLAKE_DATABASE"],
            snowflake_schema=required["SNOWFLAKE_SCHEMA"],
            snowflake_warehouse=required["SNOWFLAKE_WAREHOUSE"],
        )
