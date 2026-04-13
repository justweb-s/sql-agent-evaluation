from __future__ import annotations

from pathlib import Path
from urllib.request import urlretrieve

from langchain_community.utilities import SQLDatabase


def download_chinook_db(db_path: str | Path, db_url: str | None) -> Path:
    target_path = Path(db_path)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    if not target_path.exists():
        if not db_url:
            raise FileNotFoundError(f"Database file '{target_path}' does not exist and no download URL was provided.")
        urlretrieve(db_url, target_path)
    return target_path


def get_sql_database(db_path: str | Path) -> SQLDatabase:
    resolved_path = Path(db_path).resolve()
    return SQLDatabase.from_uri(f"sqlite:///{resolved_path.as_posix()}")


def prepare_database(db_path: str | Path, db_url: str | None) -> SQLDatabase:
    final_path = download_chinook_db(db_path, db_url)
    return get_sql_database(final_path)
