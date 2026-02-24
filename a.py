"""
ndm_file_watcher.py

Behavior:
- Runs in a loop (5s sleep). Keeps a flag `has_ndm_files_created`.
- If flag is False and today is a weekday -> compute week_day_str (date for lookup) using rules:
    - Monday -> previous Friday
    - Tuesday-Thursday -> previous day
    - Friday -> keep Friday
- Append week_day_str to STATIC_LOOKUP_PATH to form dynamic path and check for files:
    - RPTB10
    - RPTBTF
  (source files have NO extension)
- If both exist:
    - Create new files in NEW_FILES_BASE_PATH named:
        RPTB10_<current_day>.txt
        RPTBTF_<current_day>.txt
      where current_day is mmddyyyy (e.g. 12082025)
    - Each output line is the source line with the first 6 characters removed (line[6:])
    - Call create_db_record(...) to insert a DB record
    - Set has_ndm_files_created = True
- If day rolls over, reset has_ndm_files_created to False and continue.

Adjust STATIC_LOOKUP_PATH, NEW_FILES_BASE_PATH and DB settings before running.
"""

import os
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# -----------------------------
# USER CONFIGURATION (edit)
# -----------------------------
# Base path where daily folders are present, e.g. r"\\AZPTCODNDMv\NDM$\Download\"
STATIC_LOOKUP_PATH = r"\\AZPTCODNDMv\NDM$\Download"   # no trailing slash assumed
# Where to write the new files
NEW_FILES_BASE_PATH = r"C:\Some\Output\Path"
# DB connection settings - example using pyodbc (uncomment and install pyodbc if using)
USE_DB = False  # set True if you will actually run DB insert
DB_CONN_STR = "DRIVER={ODBC Driver 17 for SQL Server};SERVER=your_server;DATABASE=your_db;UID=xxx;PWD=yyy"
# The SQL insert template (example) - adjust table/columns as needed and use parameter placeholder ? for pyodbc
INSERT_SQL = "INSERT INTO your_table (file1, file2, created_on) VALUES (?, ?, ?)"

# Filenames to check in the lookup path (no extension)
SRC_FILES = ["RPTB10", "RPTBTF"]

# How many characters to remove from each line when creating new files
CHARS_TO_REMOVE = 6

# Sleep period in seconds between checks
SLEEP_SECONDS = 5
# -----------------------------

# timezone and date-format settings
DATE_FORMAT_FOR_FILENAME = "%m%d%Y"   # example: 12082025 -> mmddyyyy

# simple DB insert helper - uses pyodbc if available
def create_db_record(file1_name: str, file2_name: str, created_on: datetime) -> bool:
    """
    Insert a record in the DB indicating files were created.
    Returns True on success, False otherwise.

    If USE_DB is False, this function will just print what it would do and return True.
    """
    if not USE_DB:
        print(f"[DB MOCK] Would insert record: file1={file1_name}, file2={file2_name}, created_on={created_on.isoformat()}")
        return True

    try:
        import pyodbc
    except Exception as e:
        print(f"[DB ERROR] pyodbc not installed or import failed: {e}")
        return False

    try:
        conn = pyodbc.connect(DB_CONN_STR, timeout=10)
        cursor = conn.cursor()
        cursor.execute(INSERT_SQL, (file1_name, file2_name, created_on))
        conn.commit()
        cursor.close()
        conn.close()
        print("[DB] Insert succeeded.")
        return True
    except Exception as ex:
        print(f"[DB ERROR] Exception while inserting: {ex}")
        return False


def is_weekday(dt: datetime) -> bool:
    """Return True for Mon-Fri."""
    return dt.weekday() < 5


def compute_week_day_for_lookup(today: datetime) -> datetime:
    """
    Given today's date (aware datetime), return the date used for lookup (week_day_str).
    Updated rules:
      - Monday -> previous Friday (today - 3 days)
      - Tuesday-Friday -> previous day (today - 1 day)
      - Saturday -> previous Friday (today - 1 day)
      - Sunday -> previous Friday (today - 2 days)
    Handles month/year boundaries automatically via timedelta.
    """
    wd = today.weekday()  # Mon=0 .. Sun=6
    if wd == 0:  # Monday
        return (today - timedelta(days=3)).replace(hour=0, minute=0, second=0, microsecond=0)
    elif 1 <= wd <= 4:  # Tue-Fri -> previous day
        return (today - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    elif wd == 5:  # Saturday -> previous Friday
        return (today - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    else:  # Sunday -> previous Friday (2 days back)
        return (today - timedelta(days=2)).replace(hour=0, minute=0, second=0, microsecond=0)



def make_path_with_date(base_path: str, day_dt: datetime) -> str:
    """
    Append the date string (mmddyyyy) to base_path as a folder name.
    If base_path already ends with a slash/backslash, it will be ignored.
    """
    ds = day_dt.strftime(DATE_FORMAT_FOR_FILENAME)
    return os.path.join(base_path, ds)


def source_file_path(lookup_folder: str, src_filename: str) -> str:
    """
    Source files have NO extension per user's note.
    """
    return os.path.join(lookup_folder, src_filename)


def create_new_file_from_source(src_path: str, dest_path: str, chars_to_remove: int) -> None:
    """
    Read src_path (text file) and write to dest_path, removing first `chars_to_remove` characters from each line.
    If src file doesn't exist, raises FileNotFoundError.
    """
    if not os.path.isfile(src_path):
        raise FileNotFoundError(f"Source file not found: {src_path}")

    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    with open(src_path, "r", encoding="utf-8", errors="ignore") as fin, \
         open(dest_path, "w", encoding="utf-8", newline="\n") as fout:
        for line in fin:
            # preserve line endings by writing stripped remainder and newline
            stripped = line[chars_to_remove:] if len(line) > chars_to_remove else ""
            # ensure we don't double-add newlines if stripped already contains newline
            if stripped.endswith("\n"):
                fout.write(stripped)
            else:
                fout.write(stripped + "\n")


def main_loop():
    has_ndm_files_created = False
    # Keep track of the date for resetting the flag when day changes
    current_date_for_reset = datetime.now().date()

    print("[START] NDM file watcher starting. Ctrl+C to stop.")
    try:
        while True:
            now = datetime.now()
            today_date = now.date()

            # Reset flag if day changed
            if today_date != current_date_for_reset:
                print(f"[DAY CHANGE] Date changed from {current_date_for_reset} to {today_date}. Resetting flag.")
                has_ndm_files_created = False
                current_date_for_reset = today_date

            if not has_ndm_files_created:
                # check if it's a weekday
                if is_weekday(now):
                    # compute week_day for lookup
                    lookup_dt = compute_week_day_for_lookup(now)
                    week_day_str = lookup_dt.strftime(DATE_FORMAT_FOR_FILENAME)
                    print(f"[CHECK] Today {now.strftime('%Y-%m-%d')} is weekday. Using lookup date {week_day_str} (from {lookup_dt.date()}).")

                    # build lookup folder path
                    lookup_folder = make_path_with_date(STATIC_LOOKUP_PATH, lookup_dt)
                    print(f"[PATH] Looking in: {lookup_folder}")

                    if os.path.isdir(lookup_folder):
                        print("[PATH] Lookup folder exists.")
                        # check source files existence
                        src_paths = {name: source_file_path(lookup_folder, name) for name in SRC_FILES}
                        exist_status = {name: os.path.isfile(path) for name, path in src_paths.items()}
                        print(f"[FILES] Existence: {exist_status}")

                        # proceed only if both files exist
                        if all(exist_status.values()):
                            # make new filenames with current day (not lookup day)
                            current_day_str = now.strftime(DATE_FORMAT_FOR_FILENAME)
                            new_filenames = {
                                "RPTB10": f"RPTB10_{current_day_str}.txt",
                                "RPTBTF": f"RPTBTF_{current_day_str}.txt",
                            }
                            dest_paths = {k: os.path.join(NEW_FILES_BASE_PATH, v) for k, v in new_filenames.items()}

                            # create destination directory if needed
                            os.makedirs(NEW_FILES_BASE_PATH, exist_ok=True)

                            # create new files by excluding first CHARS_TO_REMOVE characters from each line
                            try:
                                for key in SRC_FILES:
                                    src = src_paths[key]
                                    dst = dest_paths[key]
                                    print(f"[CREATE] Creating {dst} from {src} (removing first {CHARS_TO_REMOVE} chars per line).")
                                    create_new_file_from_source(src, dst, CHARS_TO_REMOVE)

                                # After successful creation, call DB function
                                db_ok = create_db_record(
                                    file1_name=new_filenames["RPTB10"],
                                    file2_name=new_filenames["RPTBTF"],
                                    created_on=now
                                )

                                if db_ok:
                                    has_ndm_files_created = True
                                    print(f"[SUCCESS] New files created and DB updated. Flag set to True.")
                                else:
                                    print("[WARN] DB insert failed; will try again on next loop (flag remains False).")
                            except Exception as e:
                                print(f"[ERROR] Exception while creating new files or DB call: {e}")
                        else:
                            print("[INFO] Required source files not both present. Will check again later.")
                    else:
                        print("[INFO] Lookup folder does not exist. Will check again later.")
                else:
                    print(f"[SKIP] Today {now.strftime('%Y-%m-%d')} is weekend (or non-workday). No action.")
            else:
                # already created for today
                print("[IDLE] Files already created for today; waiting. (has_ndm_files_created = True)")

            # Sleep then loop
            time.sleep(SLEEP_SECONDS)

    except KeyboardInterrupt:
        print("\n[STOP] User interrupted. Exiting.")


if __name__ == "__main__":
    main_loop()
