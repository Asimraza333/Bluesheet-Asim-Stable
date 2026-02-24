import os
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# ---------------------- CONFIG ----------------------
STATIC_LOOKUP_PATH = r"\\AZPTCODNDMv\NDM$\Download"
# \\azgldbbatchjobsa.file.core.windows.net\azshares\Regulatory Operations\Blue Sheets\P3 Validation
SRC_FILES = ["RPTB10", "RPTBTF"]
CHARS_TO_REMOVE = 6
SLEEP_SECONDS = 5

#    mmddyyyy format (12082025)
from environment_variables import input_files_path, output_file_path, error_file_path, log_file_path
NEW_FILES_BASE_PATH = input_files_path

USE_DB = True
DB_CONN_STR = "YOUR_CONNECTION_STRING"
# INSERT_SQL = "INSERT INTO your_table(file1, file2, created_on) VALUES (?, ?, ?)"
def get_insert_sql_query(b10_filename, btf_filename):
    INSERT_SQL = f"""
        INSERT INTO db."Files_To_Process" (
            btf_file_path,
            b10_file_path,
            btf_files_name,
            b10_file_name,
            output_file_path,
            error_file_path,
            log_file_path,
            processing_status,
            created_date
        )
        VALUES (
            '{input_files_path}',
            '{input_files_path}',
            '{btf_filename}',
            '{b10_filename}',
            '{output_file_path}',
            '{error_file_path}',
            '{log_file_path}',
            'pending',
            CURRENT_TIMESTAMP
        );
    """
    return INSERT_SQL
# ----------------------------------------------------


# ========== DATE FUNCTIONS ==========

def get_today():
    return datetime.now()

def is_weekday(dt: datetime) -> bool:
    return dt.weekday() < 5  # Mon–Fri

def compute_lookup_date(today: datetime) -> datetime:
    """
    Rules:
      - Monday -> previous Friday (today -3 days)
      - Tuesday-Friday -> previous day
      - Saturday -> Friday (yesterday)
      - Sunday -> Friday (2 days back)
    """
    wd = today.weekday()

    if wd == 0:      # Monday
        delta = 3
    elif 1 <= wd <= 4:   # Tue-Fri
        delta = 1
        # delta = 2
    elif wd == 5:    # Saturday
        delta = 2
    else:            # Sunday
        delta = 2

    lookup = today - timedelta(days=delta)
    return lookup.replace(hour=0, minute=0, second=0, microsecond=0)

def format_date(dt: datetime, DATE_FORMAT = "%m%d%Y") -> str:
    return dt.strftime(DATE_FORMAT)

def build_lookup_path(lookup_dt: datetime) -> str:
    return os.path.join(STATIC_LOOKUP_PATH, format_date(lookup_dt, "%Y%m%d")) 


# ========== FILE FUNCTIONS ==========

def check_required_files(folder_path: str):
    """
    Returns dict of file -> full_path if exists, else None.
    """
    results = {}
    for name in SRC_FILES:
        full_path = os.path.join(folder_path, name)
        results[name] = full_path if os.path.isfile(full_path) else None
    return results

def create_new_file(src: str, dest: str, chars_to_remove: int):
    os.makedirs(os.path.dirname(dest), exist_ok=True)

    with open(src, "r", encoding="utf-8", errors="ignore") as fin, \
        open(dest, "w", encoding="utf-8") as fout:
        for line in fin:
            fout.write(line[chars_to_remove:] + ("\n" if not line.endswith("\n") else ""))

def create_processed_files(src_paths: dict, current_day_str: str) -> dict:
    """
    Creates RPTB10_<date>.txt and RPTBTF_<date>.txt
    Returns dict {key: dest_path}
    """
    dest_paths = {}
    for key in SRC_FILES:
        dest_name = f"{key}_{current_day_str}.txt"
        dest_path = os.path.join(NEW_FILES_BASE_PATH, dest_name)
        # dest_path = os.path.join("Files", dest_name)
        create_new_file(src_paths[key], dest_path, CHARS_TO_REMOVE)
        dest_paths[key] = dest_path
    return dest_paths


# ========== DATABASE FUNCTION ==========
from db_connection import get_db_connection
conn = get_db_connection()
# conn, 
def insert_db_record(file1: str, file2: str, created_on: datetime) -> bool:
    if not USE_DB:
        print("[MOCK DB] Insert:", file1, file2, created_on)
        return True

    try:
        # import pyodbc
        # conn = pyodbc.connect(DB_CONN_STR, timeout=10)
        # cur = conn.cursor()
        # cur.execute(INSERT_SQL, (file1, file2, created_on))
        # conn.commit()
        # cur.close()
        # conn.close()
        with conn.cursor() as cur:
            INSERT_SQL = get_insert_sql_query(file1, file2)
            cur.execute(INSERT_SQL)
            conn.commit()
        return True
    except Exception as ex:
        print("[DB ERROR]", ex)
        return False


# ========== TASK PROCESSOR ==========

def process_for_today():
    now = get_today()

    # Skip weekend logic
    # if not is_weekday(now):
    #     print("[INFO] Weekend. Skipping.")
    #     return False

    lookup_dt = compute_lookup_date(now)
    lookup_folder = build_lookup_path(lookup_dt)

    # week_day_str = format_date(lookup_dt)
    current_day_str = format_date(now)

    print(f"[INFO] Lookup date: {lookup_dt.date()}, folder: {lookup_folder}")

    # Check folder
    if not os.path.isdir(lookup_folder):
        print("[INFO] Folder not found:", lookup_folder)
        return False

    # Check files
    src_files = check_required_files(lookup_folder)
    if any(path is None for path in src_files.values()):
        print("[INFO] Required files missing:", src_files)
        return False

    # Create new processed files
    dest_paths = create_processed_files(src_files, current_day_str)

    # Insert DB record
    db_ok = insert_db_record(
        os.path.basename(dest_paths["RPTB10"]),
        os.path.basename(dest_paths["RPTBTF"]),
        now
    )
    return db_ok


# ========== MAIN LOOP ==========

def main_loop():
    has_ndm_files_created = False
    last_day = get_today().date()

    print("[START] NDM Watcher running...")

    while True:
        now = get_today()

        # Reset flag on new day
        if now.date() != last_day:
            print(f"[DAY CHANGE] {last_day} -> {now.date()}. Resetting flag.")
            has_ndm_files_created = False
            last_day = now.date()

        # Run process only if flag false
        if not has_ndm_files_created:
            success = process_for_today()
            if success:
                has_ndm_files_created = True
                print("[SUCCESS] Files created + DB updated.")
        else:
            print("[IDLE] Already processed today.")

        time.sleep(SLEEP_SECONDS)


if __name__ == "__main__":
    main_loop()
