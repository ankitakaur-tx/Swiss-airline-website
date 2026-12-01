"""The travel database, set up as in the tutorial's "Populate the database" step.

The pristine copy (114 MB, too big for GitHub) is downloaded once into data/. Every start copies
it to data/travel2.sqlite and shifts the dates to now, so each start begins from a clean state.
"""

import shutil
import sqlite3
from pathlib import Path

import pandas as pd
import requests

DATA = Path(__file__).resolve().parent.parent / "data"
DB_URL = "https://storage.googleapis.com/benchmarks-artifacts/travel-db/travel2.sqlite"
backup_file = DATA / "travel2.backup.sqlite"
local_file = DATA / "travel2.sqlite"


def _download() -> None:
    DATA.mkdir(exist_ok=True)
    part = backup_file.with_suffix(".part")
    with requests.get(DB_URL, stream=True, timeout=60) as response:
        response.raise_for_status()
        with open(part, "wb") as f:
            for chunk in response.iter_content(1 << 20):
                f.write(chunk)
    part.replace(backup_file)  # only a complete download becomes the backup


# Convert the flights to present time (unchanged from the tutorial)
def update_dates(file):
    shutil.copy(backup_file, file)
    conn = sqlite3.connect(file)

    tables = pd.read_sql(
        "SELECT name FROM sqlite_master WHERE type='table';", conn
    ).name.tolist()
    tdf = {}
    for t in tables:
        tdf[t] = pd.read_sql(f"SELECT * from {t}", conn)

    example_time = pd.to_datetime(
        tdf["flights"]["actual_departure"].replace("\\N", pd.NaT)
    ).max()
    current_time = pd.to_datetime("now").tz_localize(example_time.tz)
    time_diff = current_time - example_time

    tdf["bookings"]["book_date"] = (
        pd.to_datetime(tdf["bookings"]["book_date"].replace("\\N", pd.NaT), utc=True)
        + time_diff
    )

    datetime_columns = [
        "scheduled_departure",
        "scheduled_arrival",
        "actual_departure",
        "actual_arrival",
    ]
    for column in datetime_columns:
        tdf["flights"][column] = (
            pd.to_datetime(tdf["flights"][column].replace("\\N", pd.NaT)) + time_diff
        )

    for table_name, df in tdf.items():
        df.to_sql(table_name, conn, if_exists="replace", index=False)
    conn.commit()
    conn.close()

    return str(file)


if not backup_file.exists():
    _download()
db = update_dates(local_file)
