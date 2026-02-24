import pandas as pd, os

def write_excel_passed_requests(conn, filename, path=None):
    # filename = 'RPTB10_11062024_1_1.txt'
    query = '''Select case_number, compare, account , cusip,beg_date, end_date, type, short_desc, recs_ext, transmit, filename From db."B10_New" WHERE transmit = 'R' and filename=%(filename)s '''
    
    df_query= pd.DataFrame()
    df_query = pd.read_sql(query, conn, params={"filename":filename})
    print(df_query )
    if path:
        b10_filename_without_extension, extension = filename.rsplit('.', 1)
        passed_request_filename = f'Passed_Requests_{b10_filename_without_extension}.xlsx'
        excel_filename = os.path.join(path, passed_request_filename)
        # excel_filename = f'{path}{b10_filename_without_extension}.xlsx'
    else:
        excel_filename = f'{filename}.xlsx'
    with pd.ExcelWriter(excel_filename, engine='openpyxl') as writer:
        df_query.to_excel(writer, sheet_name='passed_requests', index=False)
    return excel_filename, passed_request_filename
    

def has_pending_requests(conn, filename):
    query = '''Select compare, transmit From db."B10_New" WHERE filename=%(filename)s '''
    cursor = conn.cursor()
    cursor.execute(query, {'filename': filename})
    result = cursor.fetchall()
    for row in result:
        if row[0] == 'NOT STARTED' and row[1] == 'R':
            return True
    return False

def is_all_compare_not_started(conn, filename):
    query = '''Select compare From db."B10_New" WHERE transmit = 'R' and filename=%(filename)s '''
    cursor = conn.cursor()
    cursor.execute(query, {'filename': filename})
    result = cursor.fetchall()

    return  any(row[0] != 'NOT STARTED' for row in result)


def pass_no_trades_option(conn, filename):
    query = f"""
        UPDATE db."B10_New"
        SET
            compare = 'PASSED'
        WHERE recs_ext = '0' and type = 'Option' and compare = 'NOT STARTED' and filename = '{filename}' and transmit = 'R';
        """

    with conn.cursor() as cur:
        cur.execute(query)
        conn.commit()
    