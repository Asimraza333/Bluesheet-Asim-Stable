
import socket, os, psycopg2, time, uuid, threading
from psycopg2.extras import DictCursor
from flask import Flask
from utils import passed_requests
from Queries import Find_Differences
from Uploads import Upload
import Queries.Compare as Compare
from flask_cors import CORS
from datetime import datetime
from logger_config import get_logger
from utils.utils import get_or_create_database_directories, save_filename_to_db, upsert_heartbeat
from utils.helper import is_file_all_null_characters, get_file_size_in_mb
from db_connection import connection_string, get_db_connection

logger = None
app = Flask(__name__)
app_lock = threading.Lock()
CORS(app)

conn = get_db_connection()


logs = {}
active_requests = {}
file_names = {}

def emit_log(log_message, client_id, function_type, log_type="debug"):
    global logs
    if log_type == "info":
        logger.info(log_message)
    elif log_type == "error":
        logger.error(log_message)
    else:
        logger.debug(log_message)
    with app_lock:
        if active_requests.get(client_id):
            log_message = f'{function_type} - {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} - {log_message}'
            if client_id not in logs:
                logs[client_id] = []
            logs[client_id].append({'message': log_message, 'log_type': log_type})


def select_and_assign_pending_record(conn2, server_name):
    """
    Selects one record in 'Pending' status from db."Files_To_Process"
    and atomically assigns it to this server by updating the status.
    """
    sql = f"""
    WITH cte AS (
        SELECT Files_To_ProcessID
        FROM db."Files_To_Process"
        WHERE Processing_Status = 'pending'
        ORDER BY Created_Date ASC
        LIMIT 1
        FOR UPDATE SKIP LOCKED
    )
    UPDATE db."Files_To_Process"
    SET Processing_Status = 'Inprogress({server_name})'
    WHERE Files_To_ProcessID IN (SELECT Files_To_ProcessID FROM cte)
    RETURNING
        Files_To_ProcessID,
        BTF_File_Path,
        BTF_Files_Name,
        B10_File_Path,
        B10_File_Name,
        email_To_Send_Notifications,
        send_Notifications,
        output_file_path,
        error_file_path,
        log_file_path
    """
    with conn2.cursor(cursor_factory=DictCursor) as cur:
        cur.execute(sql)
        row = cur.fetchone()
        conn2.commit()
    return row


def delete_data_from_tables(client_id, B10filename, RTBFfilename):
    try:
        function_type = "Delete Existing Records 1"
        request_id = str(uuid.uuid4())
        active_requests[client_id] = request_id
        
        emit_log("Delete Started", client_id, function_type)
        cur = conn.cursor()
        cur.execute('DELETE FROM db."B10_New" WHERE filename = %s', (B10filename,) )
        emit_log("Deleted B10New Records", client_id, function_type)
        cur.execute('DELETE FROM db."Options" WHERE filename = %s', (B10filename,) )
        emit_log("Deleted Options Records", client_id, function_type)
        cur.execute('DELETE FROM db."Filings" WHERE filename = %s', (RTBFfilename,) )
        emit_log("Deleted Filings Records", client_id, function_type)
        cur.execute('DELETE FROM db."Trades" WHERE filename = %s', (RTBFfilename,) ) 
        emit_log("Deleted Trades Records", client_id, function_type)
        cur.execute('DELETE FROM db."CUSIP_Mismatches" WHERE filename = %s', (B10filename,) )
        emit_log("Deleted Cusip Mismatch Records", client_id, function_type)
        cur.execute('DELETE FROM db."OPTION_Mismatches" WHERE filename = %s', (B10filename, ) )
        emit_log("Deleted Option Mismatch Records", client_id, function_type)

        cur.execute('DELETE FROM db."ACCOUNT_Mismatches" WHERE filename = %s', (B10filename, ) )
        emit_log("Deleted Account Mismatch Records", client_id, function_type)
        conn.commit()
        cur.close()
        emit_log("Delete Ended, Database Connection is Closed", client_id, function_type)
        return "Data deleted from all tables, 200"
    except Exception as e:
        emit_log(str(e), client_id, function_type, "error")
        return f"error: {str(e)}, 500"

def compare_process(filenameB10, filenameBTF, client_id, file_names):
    function_type = 'compare_process'
    failurescusip = Compare.comparecusip(conn, filenameB10, filenameBTF, client_id, 'Compare.comparecusip', emit_log, file_names)
    emit_log("failurescusip completed", client_id, function_type)

    failuresoption = Compare.compareoption(conn, filenameB10, filenameBTF, client_id, 'Compare.compareoption', emit_log, file_names)
    emit_log("Compare.compareoption completed", client_id, function_type)

    failuresaccount = Compare.compareaccount(conn, filenameB10, filenameBTF, client_id, 'Compare.compareaccount', emit_log, file_names)
    emit_log("Compare.compareaccount completed", client_id, function_type)
    return failurescusip, failuresoption, failuresaccount


def process_file(file_details):

    try:
        execution_start_time = time.time()
        function_type = 'process_file'
        file_names = {}

        btf_filename = file_details['btf_files_name'].rstrip()
        b10_filename = file_details['b10_file_name'].rstrip()
        b10_filename_without_extension, extension = b10_filename.rsplit('.', 1)
        log_file_path = file_details.get('log_file_path', '').rstrip()

        global logger
        logger, log_file_name = get_logger(b10_filename_without_extension, log_file_path)
        save_filename_to_db(conn, 'logfilename', log_file_name, file_details['files_to_processid'])
        client_id = uuid.uuid4()

        # b10_filepath = os.path.join(file_details['b10_file_path'].rstrip(), b10_filename) 
        # btf_filepath = os.path.join(file_details['btf_file_path'].rstrip(), btf_filename)
        # b10_filepath = "\\\\azgldbbatchjobsa.file.core.windows.net\\azshares\\Regulatory Operations\\Blue Sheets\\P3 Validation UAT Testing of New System\\NDM files\\20251111\\RPTB10.txt"
        # b10_filepath = "\\\\azgldbbatchjobsa.file.core.windows.net\\azshares\\Regulatory Operations\\Blue Sheets\\P3 Validation\\RPTB10_11112011.txt"
        b10_filepath = r"\\AZPTCODNDMv\NDM$\Download\20251208\RPTB10"
        b10_filename = r"\\AZPTCODNDMv\NDM$\Download\20251208\RPTB10"
        b10_filename_without_extension = r"\\AZPTCODNDMv\NDM$\Download\20251208\RPTB10"

        print(os.path.isfile(b10_filepath)) 
        # "\\\\AZPTCODNDMv\\NDM$\\Download\\20251208\\RPTB10.txt"
        # actual
        # b10_filepath = "\\\\azgldbbatchjobsa.file.core.windows.net\\azshares\\Regulatory Operations\\Blue Sheets\\P3 Validation\\RPTB10_04242025_1_2.txt"
        
        
        btf_filepath = "\\\\azgldbbatchjobsa.file.core.windows.net\\azshares\\Regulatory Operations\\Blue Sheets\\P3 Validation\\RPTBTF_01162025_1_7126.txt"

        # btf_filepath = "\\\\azgldbbatchjobsa.file.core.windows.net\\azshares\\Regulatory Operations\\Blue Sheets\\P3 Validation UAT Testing of New System\\NDM files\\20251111\\RPTBTF.txt"

        is_null_b10 = is_file_all_null_characters(b10_filepath)
        is_null_btf = is_file_all_null_characters(btf_filepath)

        if is_null_b10:
            return 'Null_B10_File'
        if is_null_btf:
            return 'Null_BTF_File'
        
        output_file_path = file_details['output_file_path'].rstrip()
        error_file_path = file_details['error_file_path'].rstrip()
        error_file_name = f"ErrorFile_{b10_filename_without_extension}_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.xlsx"
        error_file = os.path.join(error_file_path, error_file_name)
        failure_filename = f"FailureFile_{b10_filename_without_extension}_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.xlsx"
        failure_file = os.path.join(output_file_path, failure_filename)

        file_names[client_id] = error_file
        file_names['failure_file_path'] = failure_file

        b10_file_size_mb = get_file_size_in_mb(b10_filepath)
        btf_file_size_mb = get_file_size_in_mb(btf_filepath)

        delete_data_from_tables(client_id, b10_filename, btf_filename)

        parsing_start_time = time.time()
        filenameB10 = Upload.RPTB10_Upload(conn, b10_filepath, emit_log, client_id, 'Upload.RPTB10_Upload', file_names)
        return None
        filenameBTF= Upload.RPTBTF_Upload(conn, btf_filepath, emit_log, client_id, 'Upload.RPTBTF_Upload', file_names)
        parsing_end_time = time.time()
        parsing_elapsed_time = parsing_end_time - parsing_start_time

        compare_start_time = time.time()
        failurescusip, failuresoption, failuresaccount = compare_process(filenameB10, filenameBTF, client_id, file_names)

        failure_excel_file_path = Find_Differences.find_differences(conn, failurescusip, failuresoption, failuresaccount, filenameB10, client_id, emit_log, file_names)
        compare_end_time = time.time()
        compare_elapsed_time = compare_end_time - compare_start_time
        emit_log("Comparision completed", client_id, function_type)
        emit_log("Saving passed requests data to output path started", client_id, function_type)
        if failure_excel_file_path:
            save_filename_to_db(conn, 'failurefilename', failure_filename, file_details['files_to_processid'])
        
        passed_requests.pass_no_trades_option(conn, b10_filename)

        if passed_requests.is_all_compare_not_started(conn, b10_filename):
            passed_request_filepath, passed_request_filename = passed_requests.write_excel_passed_requests(conn, b10_filename, output_file_path)
            save_filename_to_db(conn, 'passedrequestsfilename', passed_request_filename, file_details['files_to_processid'])
            emit_log("Saving passed requests data to output path completed", client_id, function_type)

        else:
            emit_log(f"Error: Passed request not Saved", client_id, function_type)
        if os.path.exists(error_file):
            processing_status = "ErrorBy"
            has_error_file = True
            save_filename_to_db(conn, 'errorfilename', error_file_name, file_details['files_to_processid'])
        else:
            processing_status = "CompletedBy"
            has_error_file = False

        # if passed_requests.is_all_compare_not_started(conn, b10_filename):
        if passed_requests.has_pending_requests(conn, b10_filename):
            return 'Error_All_Requests_Not_Completed'
        
        execution_end_time = time.time()
        execution_elapsed_time = execution_end_time - execution_start_time
        
        stats = {
            "parsing_elapsed_time": int(parsing_elapsed_time / 60),
            "compare_elapsed_time": int(compare_elapsed_time / 60),
            "execution_elapsed_time": int(execution_elapsed_time / 60),
            "processing_status":  processing_status,
            "b10_file_size_mb": int(b10_file_size_mb),
            "btf_file_size_mb": int(btf_file_size_mb),
            "has_error_file": has_error_file
        }
        return stats

    except Exception as e:
        return str(e)


def finalize_file_processing(conn2, file_id, server_name, stats):
    """
    Marks the file as completed and populates various stats/log fields.
    """
    # if stats in ['Null_B10_File', 'Null_BTF_File', 'B10_File_Does_Not_Exists', 'BTF_File_Does_Not_Exists', 'Error_All_Requests_Not_Completed']:
    if isinstance(stats, str):
        if "\\\\"  in stats:
            stats = stats.replace("\\\\", "\\")
        stats_escaped = stats.replace("'", "''")
        sql = f"""
        UPDATE db."Files_To_Process"
        SET
            Processing_Status = 'ErrorBy{server_name}',
            Modified_By = '{server_name}',
            error_messages = '{stats_escaped}'
        WHERE "files_to_processid" = {file_id};
        """
    else:
        sql = f"""
        UPDATE db."Files_To_Process"
        SET
            Processing_Status = '{stats['processing_status']}{server_name}',
            Time_Taken_To_Process_Minutes = {stats['compare_elapsed_time']},
            Time_Taken_To_Copy_File_Minutes = {stats['parsing_elapsed_time']},
            execution_time = {stats['execution_elapsed_time']},
            b10_file_size_mb = {stats['b10_file_size_mb']},
            btf_file_size_mb = {stats['btf_file_size_mb']},
            error_messages = 'None',
            Modified_By = '{server_name}'
        WHERE "files_to_processid" = {file_id};
        """
    with conn2.cursor() as cur:
        cur.execute(sql)
        conn2.commit()

def main_loop():
    server_name = socket.gethostname()
    # conn2 = get_db_connection()
    try:
        while True:
            try:
                # break
                record = select_and_assign_pending_record(conn, server_name)
                if not record:
                    print("No pending records. Sleeping for 5 seconds...")
                    # time.sleep(5)
                    # upsert_heartbeat(conn, server_name, 'Checking for new files.')
                    continue

                file_id = record["files_to_processid"]
                status = get_or_create_database_directories(conn, record)
                
                if status:
                    upsert_heartbeat(conn, server_name, f"Processing file: {record['b10_file_name'].strip()}.")
                    stats = process_file(record)

                    print('********** After processing **********')
                    time.sleep(3)
                    finalize_file_processing(conn, file_id, server_name, stats)
                    print('after  finalize_file_processing')
                    # break
            except Exception as e:
                pass
    finally:
        conn.close()


if __name__ == "__main__":
    main_loop()