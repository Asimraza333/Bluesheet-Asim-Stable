import os
import time
import zipfile
import pandas as pd
from datetime import datetime
from pathlib import Path

DESTINATION_FOLDER = 'D:\\Archive'

def remove_file(file_path):
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
    except Exception as e:
        pass

def write_errors_to_excel(sheet_name, error_rows, client_id, file_names):
    """
    Writes errors to an Excel file. Appends to the specified sheet if the file already exists.
    
    Args:
        file_path (str): Path to the Excel file.
        sheet_name (str): Name of the sheet to write errors to.
        error_rows (list[dict]): List of error rows to write, each as a dictionary.
        client_id (str): ID for current user session.
    """
    file_path = file_names[client_id]
    error_df = pd.DataFrame(error_rows)

    if os.path.exists(file_path):
        with pd.ExcelWriter(file_path, mode="a", if_sheet_exists="overlay", engine="openpyxl") as writer:
            try:
                existing_df = pd.read_excel(file_path, sheet_name=sheet_name)
                combined_df = pd.concat([existing_df, error_df], ignore_index=True)
                combined_df.to_excel(writer, sheet_name=sheet_name, index=False)
            except ValueError:
                error_df.to_excel(writer, sheet_name=sheet_name, index=False)
    else:
        with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
            error_df.to_excel(writer, sheet_name=sheet_name, index=False)


def get_error_file(file_name, client):
    try:
        file_path = file_name[client]
        is_exist = os.path.exists(file_path)
        if is_exist:
            df = pd.read_excel(file_path)
            if not df.empty:
                return True, file_path
    except Exception as ex:
        pass
    
    return False, ""


def compress_failures_files(exclude_file=None):
    now = datetime.now()
    timestamp_str = now.strftime("%Y%m%d_%H%M%S")
    project_root = Path.cwd()
    destination_root = project_root / "Archive"
    destination_folder = Path(destination_root).resolve()
    destination_folder.mkdir(parents=True, exist_ok=True)

    zip_file_path = destination_folder / f"archived_failures_files_{timestamp_str}.zip"
    matching_files = [item for item in project_root.iterdir() if item.is_file() and item.suffix == ".xlsx" and 
                      item.name.startswith('failures') and (not exclude_file or item.name != exclude_file)]
    
    if not matching_files:
        print("No matching files found. Zip file will not be created.")
        return

    with zipfile.ZipFile(zip_file_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for item in project_root.iterdir():
            try:
                if item.is_file() and item.suffix == ".xlsx" and item.name.startswith('failures_2'):
                    if exclude_file and item.name == exclude_file:
                        continue

                    zipf.write(item, arcname=item.name)
                    item.unlink()
                    print(f"File Archived: {item.name}")
            except Exception as ex:
                print(f"Error occur while archiving files, Error: {ex}")
    return True


def delete_error_files():
    now = time.time()
    project_root = Path.cwd()
    document_root = project_root / "Documents"
    logs_root = project_root / "logs"
    threshold = now - 7 * 24 * 60 * 60

    for item in project_root.iterdir():
        try:
            if item.is_file() and item.suffix == ".xlsx" and item.name.startswith('failure_process'):
                file_stats = os.stat(item)
                created_time = file_stats.st_ctime
                if created_time < threshold:
                    item.unlink()
        except Exception as ex:
            print(f"Error occur while delete error files, Error: {ex}")

    for item in document_root.iterdir():
        try:
            file_stats = os.stat(item)
            created_time = file_stats.st_ctime
            if created_time < threshold:
                item.unlink()
        except Exception as ex:
            print(f"Error occur while delete B10 & RTF files, Error: {ex}")

    for item in logs_root.iterdir():
        try:
            file_stats = os.stat(item)
            created_time = file_stats.st_ctime
            if created_time < threshold:
                item.unlink()
        except Exception as ex:
            print(f"Error occur while delete logs files, Error: {ex}")
        
    return True


def is_file_all_null_characters(file_path):
    with open(file_path, 'rb') as file:
        content = file.read()  
        return content.count(b'\0') == len(content)
        

def get_file_size_in_mb(filepath):
    b10_file_size_in_bytes = os.path.getsize(filepath)
    return b10_file_size_in_bytes / (1024 * 1024)

