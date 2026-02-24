import os
from psycopg2 import sql

def get_or_create_directory(path, exception_type):
    try:
        if not os.path.exists(path):
            os.makedirs(path)
        return True
    except Exception as e:
        return exception_type

def update_db_processing_status(conn2, file_id, status):
    sql = f"""
        UPDATE db."Files_To_Process"
        SET
            Processing_Status = '{status}'
        WHERE "files_to_processid" = {file_id};
        """
    try:
        with conn2.cursor() as cur:
            cur.execute(sql)
            conn2.commit()
    except Exception as e:
        print(e)

def get_or_create_database_directories(conn2, record):
    file_id = record["files_to_processid"]

    log_file_path = record.get('log_file_path', '').rstrip()
    output_file_path = record.get('output_file_path', '').rstrip()
    error_file_path = record.get('error_file_path', '').rstrip()

    paths = [
        (log_file_path, 'Log_file_path_Error'),
        (output_file_path, 'Output_file_path_Error'),
        (error_file_path, 'Error_file_path_Error')
    ]

    for path, error_type in paths:
        path_status = get_or_create_directory(path, error_type)
        if path_status != True:
            update_db_processing_status(conn2, file_id, path_status)
            return False

    return True


def save_filename_to_db(conn, column_name, filename, file_id):
    try:
        cursor = conn.cursor()
        query = sql.SQL("""UPDATE db."Files_To_Process" SET {column_name} = %s WHERE files_to_processid = %s""").format(
                column_name=sql.Identifier(column_name)
            )
        cursor.execute(query, (filename, file_id))
        conn.commit()
        print(f"Updated column {column_name} with filename {filename} for file_id {file_id}")
    except Exception as e:
        print(f"Error: {e}")
        conn.rollback()


def upsert_heartbeat(conn, computername, message):
    with conn.cursor() as cur:
        # Check if a record with the given computername exists
        cur.execute("""
            SELECT 1 FROM db."HeartBeats" WHERE computername = %s
        """, (computername,))
        
        if cur.fetchone():
            cur.execute(f"""
                UPDATE db."HeartBeats"
                SET updateddate = CURRENT_TIMESTAMP AT TIME ZONE 'UTC',
                    message = '{ message }'
                WHERE computername = %s
            """, (computername,))
        else:
            cur.execute("""
                INSERT INTO db."HeartBeats" (message, computername, updateddate)
                VALUES (%s, %s, CURRENT_TIMESTAMP AT TIME ZONE 'UTC')
            """, (message, computername))

        conn.commit()