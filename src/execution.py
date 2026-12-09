"""Exécution d'une requête sur la base en lecture seule, avec délai maximal."""
import sqlite3
import time
from pathlib import Path

import pandas as pd

from src import config


class DelaiDepasse(Exception):
    pass


def executer(sql: str, chemin_db: Path, delai_s: float = config.DELAI_S) -> pd.DataFrame:
    con = sqlite3.connect(Path(chemin_db).resolve().as_uri() + "?mode=ro", uri=True)
    limite = time.monotonic() + delai_s
    con.set_progress_handler(lambda: 1 if time.monotonic() > limite else 0, 10_000)
    try:
        return pd.read_sql_query(sql, con)
    except sqlite3.OperationalError as e:
        if "interrupted" in str(e).lower():
            raise DelaiDepasse(f"La requête a dépassé {delai_s:g} s.") from e
        raise
    except pd.errors.DatabaseError as e:
        if "interrupted" in str(e).lower():
            raise DelaiDepasse(f"La requête a dépassé {delai_s:g} s.") from e
        cause = e.__cause__ if isinstance(e.__cause__, sqlite3.Error) else None
        raise (cause or sqlite3.OperationalError(str(e))) from e
    finally:
        con.close()
