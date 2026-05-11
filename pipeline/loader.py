from __future__ import annotations

import logging
import os
from pathlib import Path

import pandas as pd
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas

from .config import Config

log = logging.getLogger(__name__)

_SQL_DIR = Path(__file__).parent.parent / "sql"


class Loader:
    def __init__(self, config: Config) -> None:
        self._config = config
        self._conn = snowflake.connector.connect(
            account=config.snowflake_account,
            user=config.snowflake_user,
            password=config.snowflake_password,
            database=config.snowflake_database,
            schema=config.snowflake_schema,
            warehouse=config.snowflake_warehouse,
        )
        self._merges = self._load_merge_sql()

    def _load_merge_sql(self) -> dict[str, str]:
        sql = (_SQL_DIR / "merge_statements.sql").read_text()
        # Split on the delimiter comment lines: -- [TABLE_NAME]
        blocks: dict[str, str] = {}
        current_key: str | None = None
        current_lines: list[str] = []
        for line in sql.splitlines():
            if line.startswith("-- [") and line.endswith("]"):
                if current_key:
                    blocks[current_key] = "\n".join(current_lines).strip()
                current_key = line[4:-1]
                current_lines = []
            else:
                current_lines.append(line)
        if current_key:
            blocks[current_key] = "\n".join(current_lines).strip()
        return blocks

    def upsert_page(
        self,
        events: pd.DataFrame,
        reactions: pd.DataFrame,
        drugs: pd.DataFrame,
    ) -> None:
        cur = self._conn.cursor()
        try:
            for df, stage_table, merge_key in [
                (events, "ADVERSE_EVENTS_STAGE", "ADVERSE_EVENTS"),
                (reactions, "REACTIONS_STAGE", "REACTIONS"),
                (drugs, "DRUGS_STAGE", "DRUGS"),
            ]:
                if df.empty:
                    continue

                cur.execute(f"TRUNCATE TABLE IF EXISTS {stage_table}")
                write_pandas(self._conn, df, stage_table, auto_create_table=False)

                merge_sql = self._merges.get(merge_key)
                if merge_sql:
                    cur.execute(merge_sql)
                    log.info(
                        "Merged %d rows into %s (stage had %d rows)",
                        cur.rowcount,
                        merge_key,
                        len(df),
                    )

            self._conn.commit()
        except Exception:
            self._conn.rollback()
            raise
        finally:
            cur.close()

    def close(self) -> None:
        self._conn.close()
