import sys
import os
import traceback
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import psycopg2
import psycopg2.extras as extras
import pandas as pd
import CUSIP_Query_2
import CUSIP_Query_Postgres
import OPTION_Query_2
import OPTION_Query_Postgres
import ACCOUNT_Query_2
import ACCOUNT_Query_Postgres
import gc
from utils.helper import write_errors_to_excel

def comparecusip(conn,filenameB10,filenameBTF, client_id, function_type, emit_log, file_names):
    #df_B10 = pd.read_sql("SELECT * FROM db.\"B10_New\" WHERE compare = 'NOT STARTED' or compare = 'FAILED'", conn)
    failurescusip = []
    error_rows = []
    try:
        emit_log("Cusip Query Started", client_id, function_type)
        querycusip = '''SELECT * FROM db.\"B10_New\" WHERE (compare = 'NOT STARTED' or compare = 'FAILED') and  type = 'Cusip' and transmit = 'R'  and filename = %(filename)s'''
        
        df_B10_cusip=pd.DataFrame()
        df_B10_cusip = pd.read_sql(querycusip, conn, params={"filename":filenameB10})
        emit_log("Cusip Query Ended", client_id, function_type)
        emit_log("Cusip Calculation Started", client_id, function_type)
        # Formatting dates for easier use
        df_B10_cusip.loc[:, 'beg_date'] = df_B10_cusip['beg_date'].str[6:10] + df_B10_cusip['beg_date'].str[0:2] + df_B10_cusip['beg_date'].str[3:5]
        df_B10_cusip.loc[:, 'end_date'] = df_B10_cusip['end_date'].str[6:10] + df_B10_cusip['end_date'].str[0:2] + df_B10_cusip['end_date'].str[3:5]
        
        for index, row in df_B10_cusip.iterrows():
            try:
                if row['type'] == 'Cusip':
                    emit_log("Records Comparison Started", client_id, function_type)
                    df_compare_cusip, FinraNum = CUSIP_compare(conn, row['beg_date'], row['end_date'], row['cusip'], row['case_number'],filenameBTF,filenameB10, emit_log, client_id, function_type, file_names)
                    emit_log("Records Comparison Ended", client_id, function_type)
                    if len(df_compare_cusip) != 0:
                        emit_log("Inserting into Cusip Mismatch Started", client_id, function_type)
                        insert_cusip_mismatches_to_db(conn, df_compare_cusip,filenameB10,FinraNum)
                        emit_log("Inserting into Cusip Mismatch Ended", client_id, function_type)
                        
                        cusip_count = failurescusip.count(FinraNum)
                        if cusip_count >= 0:
                            failurescusip.append(FinraNum)
            except Exception as ex:
                error_rows.append({
                    "Error": str(ex),
                    "Details": f"Function=Cusip, BegDate={row['beg_date']}, EndDate={row['end_date']}, CUSIP={row['cusip']}, CaseNumber={row['case_number']}, filenameBTF={filenameBTF}"
                })

        emit_log("Cusip Calculation Ended", client_id, function_type)
    except Exception as e:
        emit_log(str(e), client_id, function_type, "error")
        # logger.error(traceback.format_exc())
    
    if error_rows:
        write_errors_to_excel(sheet_name="Compare Issue", error_rows=error_rows, client_id=client_id, file_names=file_names)
    
    return failurescusip

def compareoption(conn,filenameB10,filenameBTF, client_id, function_type, emit_log, file_names):
    failuresoption = []
    error_rows = []
    try:
        emit_log("Options Query Started", client_id, function_type)
        queryoption = '''SELECT 
                        bn.firm_nbr,
                        bn.account,
                        bn.beg_date,
                        bn.req_date,
                        bn.prmy_pty_id,
                        bn.org_exch,
                        bn.req_via_ltid,
                        bn.req_for,
                        bn.page,
                        bn.type,
                        bn.user_id,
                        op.add_id as cusip,
                        bn.short_desc,
                        bn.end_date,
                        bn.recs_ext,
                        bn.transmit,
                        bn.status,
                        bn.case_number,
                        bn.compare,
                        bn.filename, 
                        bn."CreatedOn"
                    
                        FROM db.\"B10_New\" bn
                        INNER JOIN db.\"Options\" op
                        ON bn.filename=op.filename
                        AND bn.case_number=op.case_number
                        WHERE (bn.compare = 'NOT STARTED' or bn.compare = 'FAILED')
                        and bn.type = 'Option'
                        and bn.transmit = 'R'
                        and bn.filename = %(filename)s;'''
        df_B10_option=pd.DataFrame()
        df_B10_option = pd.read_sql(queryoption, conn, params={"filename":filenameB10})
        emit_log("Options Query Ended", client_id, function_type)
        emit_log("Options Calculation Started", client_id, function_type)
        # Formatting dates for easier use
        df_B10_option.loc[:, 'beg_date'] = df_B10_option['beg_date'].str[6:10] + df_B10_option['beg_date'].str[0:2] + df_B10_option['beg_date'].str[3:5]
        df_B10_option.loc[:, 'end_date'] = df_B10_option['end_date'].str[6:10] + df_B10_option['end_date'].str[0:2] + df_B10_option['end_date'].str[3:5]
                    
        for index, row in df_B10_option.iterrows():
            try:
                if row['type'] == 'Option':
                    emit_log("Records Comparison Started", client_id, function_type)
                    df_compare_option, FinraNum = OPTION_compare(conn, row['beg_date'], row['end_date'], row['cusip'], row['case_number'],filenameBTF,filenameB10, emit_log, client_id, function_type, file_names)
                    emit_log("Records Comparison Ended", client_id, function_type)
                    if len(df_compare_option) != 0:
                        emit_log("Inserting into Options Mismatch Started", client_id, function_type)
                        insert_option_mismatches_to_db(conn, df_compare_option,filenameB10,FinraNum)
                        emit_log("Inserting into Options Mismatch Ended", client_id, function_type)
                        option_count = failuresoption.count(FinraNum)
                        if option_count == 0:
                            failuresoption.append(FinraNum)
            except Exception as ex:
                error_rows.append({
                    "Error": str(ex),
                    "Details": f"Function=Options, BegDate={row['beg_date']}, EndDate={row['end_date']}, CUSIP={row['cusip']}, CaseNumber={row['case_number']}, filenameBTF={filenameBTF}"
                })

        emit_log("Options Calculation Ended", client_id, function_type)
    except Exception as ex:
        emit_log(str(ex), client_id, function_type, "error")
        # logger.error(traceback.format_exc())

    if error_rows:
        write_errors_to_excel(sheet_name="Compare Issue", error_rows=error_rows, client_id=client_id, file_names=file_names)

    return failuresoption

def compareaccount(conn,filenameB10,filenameBTF, client_id, function_type, emit_log, file_names):
    #df_B10 = pd.read_sql("SELECT * FROM db.\"B10_New\" WHERE compare = 'NOT STARTED' or compare = 'FAILED'", conn)
    failuresaccount = []
    error_rows = []
    try:
        emit_log("Accounts Query Started", client_id, function_type)
        query = '''SELECT * FROM db.\"B10_New\" WHERE (compare = 'NOT STARTED' or compare = 'FAILED') and transmit = 'R'  and filename = %(filename)s'''

        df_B10_account=pd.DataFrame()
        df_B10_account = pd.read_sql(query, conn, params={"filename":filenameB10})
        emit_log("Accounts Query Ended", client_id, function_type)
        emit_log("Accounts Calculation Started", client_id, function_type)
        # Formatting dates for easier use
        df_B10_account.loc[:, 'beg_date'] = df_B10_account['beg_date'].str[6:10] + df_B10_account['beg_date'].str[0:2] + df_B10_account['beg_date'].str[3:5]
        df_B10_account.loc[:, 'end_date'] = df_B10_account['end_date'].str[6:10] + df_B10_account['end_date'].str[0:2] + df_B10_account['end_date'].str[3:5]

        for index, row in df_B10_account.iterrows():
            try:
                if row['type'] == 'Account':
                    emit_log("Records Comparison Started", client_id, function_type)
                    df_compare_account, FinraNum = ACCOUNT_compare(conn, row['beg_date'], row['end_date'], row['account'], row['case_number'],filenameBTF,filenameB10, emit_log, client_id, function_type, file_names)
                    emit_log("Records Comparison Ended", client_id, function_type)
                    if len(df_compare_account) != 0:
                        emit_log("Inserting into Account Mismatch Started", client_id, function_type)
                        insert_account_mismatches_to_db(conn, df_compare_account,filenameB10,FinraNum)
                        emit_log("Inserting into Account Mismatch Ended", client_id, function_type)
                        account_count = failuresaccount.count(FinraNum)
                        if account_count == 0:
                            failuresaccount.append(FinraNum)
            except Exception as ex:
                error_rows.append({
                    "Error": str(ex),
                    "Details": f"Function=Accounts, BegDate={row['beg_date']}, EndDate={row['end_date']}, CUSIP={row['cusip']}, CaseNumber={row['case_number']}, filenameBTF={filenameBTF}"
                })

        del df_B10_account
        gc.collect() 
        if error_rows:
            write_errors_to_excel(sheet_name="Compare Issue", error_rows=error_rows, client_id=client_id, file_names=file_names)
        emit_log("Accounts Calculation Ended", client_id, function_type)
    except Exception as ex:
        emit_log(str(ex), client_id, function_type, "error")
        # logger.error(traceback.format_exc())               
    return failuresaccount

def update_db_status(conn, FinraNum, status, filenameB10, CUSIP=None):
    cur = conn.cursor()
    #update logic
    if CUSIP:
        cur.execute(f'SELECT compare from db."B10_New" WHERE case_number = %s and filename = %s and cusip = %s', (FinraNum,filenameB10, CUSIP))
    else:
        cur.execute(f'SELECT compare from db."B10_New" WHERE case_number = %s and filename = %s', (FinraNum,filenameB10))
    result = cur.fetchone()[0]

    if(result != 'FAILED'):
        #update logic end
        if CUSIP:
            update_query = f'UPDATE db."B10_New" SET compare = %s WHERE case_number = %s and filename = %s and cusip = %s;'
            cur.execute(update_query, (status, FinraNum, filenameB10, CUSIP))
        else:
            update_query = f'UPDATE db."B10_New" SET compare = %s WHERE case_number = %s and filename = %s;'
            cur.execute(update_query, (status, FinraNum,filenameB10))
        conn.commit()
    cur.close()

def CUSIP_compare(conn, BegDate, EndDate, CUSIP, FinraNum,filenameBTF,filenameB10, emit_log, client_id, function_type, file_names):
    error_rows = []
    try:
        df_cusip=pd.DataFrame()
        df_cusip = CUSIP_Query_2.create_cusip_df(BegDate, EndDate, CUSIP, FinraNum, emit_log, client_id, function_type)
        
        df_postgres=pd.DataFrame()
        df_postgres = CUSIP_Query_Postgres.create_postgres_df(conn, BegDate, EndDate, CUSIP, FinraNum,filenameBTF, emit_log, client_id, function_type)
        gc.collect()
        df_compare_cusip=pd.DataFrame()
        df_compare_cusip = df_postgres.merge(df_cusip, indicator=True, how='outer')
        
        del df_postgres
        del df_cusip
        gc.collect() 
        emit_log("Compare DF Cleaning Started", client_id, function_type)
        df_compare_cusip = df_compare_cusip.loc[lambda x: x['_merge'] != 'both']
        
        df_compare_cusip['_merge'] = df_compare_cusip['_merge'].replace('left_only', 'Not in ebs')
        df_compare_cusip['_merge'] = df_compare_cusip['_merge'].replace('right_only', 'Not in Postgres')
        df_compare_cusip.rename(columns={'_merge': 'fault'}, inplace=True)
        emit_log("Compare DF cleaning ended", client_id, function_type)
        
        if len(df_compare_cusip) != 0:
            emit_log('Updating DB status for Cusip Failure', client_id, function_type)
            update_db_status(conn, FinraNum, "FAILED", filenameB10, CUSIP)
            return (df_compare_cusip, FinraNum)
        emit_log('Updating Db status for Cusip Passed', client_id, function_type)
        update_db_status(conn, FinraNum, "PASSED", filenameB10, CUSIP)
        
        return (df_compare_cusip, FinraNum)
    except Exception as ex:
        error_rows.append({
            "Error": str(ex),
            "Details": f"Function=Cusip, BegDate={BegDate}, EndDate={EndDate}, CUSIP={CUSIP}, FinraNum={FinraNum}, filenameBTF={filenameBTF}"
        })
        write_errors_to_excel(sheet_name="Compare Issue", error_rows=error_rows, client_id=client_id, file_names=file_names)
        return ([], FinraNum)

       
def OPTION_compare(conn, BegDate, EndDate, CUSIP, FinraNum,filenameBTF,filenameB10,emit_log, client_id, function_type, file_names):
    error_rows = []
    try:
        df_option=pd.DataFrame()
        df_option = OPTION_Query_2.create_option_df(BegDate, EndDate, CUSIP, FinraNum, emit_log, client_id, function_type)

        df_postgres=pd.DataFrame()
        df_postgres = OPTION_Query_Postgres.create_postgres_df(conn, BegDate, EndDate, CUSIP, FinraNum,filenameBTF, emit_log, client_id, function_type)
        gc.collect()
        df_compare_option=pd.DataFrame()
        df_compare_option = df_postgres.merge(df_option, indicator=True, how='outer')
        del df_postgres
        del df_option
        gc.collect() 
        emit_log('Options Compare Started', client_id, function_type)    
        df_compare_option = df_compare_option.loc[lambda x: x['_merge'] != 'both']
        
        df_compare_option['_merge'] = df_compare_option['_merge'].replace('left_only', 'Not in ebs')
        df_compare_option['_merge'] = df_compare_option['_merge'].replace('right_only', 'Not in Postgres')
        df_compare_option.rename(columns={'_merge': 'fault'}, inplace=True)
        
        if len(df_compare_option) != 0:
            emit_log('Options Comparison DB update for failure records', client_id, function_type) 
            update_db_status(conn, FinraNum, "FAILED", filenameB10)
            return (df_compare_option, FinraNum)
        emit_log('Options Comparison DB update for passed records ', client_id, function_type)
        update_db_status(conn, FinraNum, "PASSED", filenameB10)
        return (df_compare_option, FinraNum)
    except Exception as ex:
        error_rows.append({
                    "Error": "place2",
                    "Details": str(traceback.format_exc())
                })
        error_rows.append({
            "Error": str(ex),
            "Details": f"Function=Options, BegDate={BegDate}, EndDate={EndDate}, CUSIP={CUSIP}, FinraNum={FinraNum}, filenameBTF={filenameBTF}"
        })
        write_errors_to_excel(sheet_name="Compare Issue", error_rows=error_rows, client_id=client_id, file_names=file_names)
        return ([], FinraNum)

def ACCOUNT_compare(conn, BegDate, EndDate, ACCOUNT, FinraNum,filenameBTF, filenameB10, emit_log, client_id,function_type, file_names):
    error_rows = []
    try:
        df_account=pd.DataFrame()
        df_account = ACCOUNT_Query_2.create_account_df(BegDate, EndDate, ACCOUNT, FinraNum, emit_log, client_id, function_type)
        
        df_postgres=pd.DataFrame()
        df_postgres = ACCOUNT_Query_Postgres.create_postgres_df(conn, BegDate, EndDate, ACCOUNT, FinraNum,filenameBTF, emit_log, client_id, function_type)
        gc.collect()
        df_compare_account=pd.DataFrame()
        df_compare_account = df_postgres.merge(df_account, indicator=True, how='outer')
        del df_postgres
        del df_account
        gc.collect() 
        emit_log('Account Comparison DF Cleaning Started', client_id, function_type) 
        df_compare_account = df_compare_account.loc[lambda x: x['_merge'] != 'both']
        
        df_compare_account['_merge'] = df_compare_account['_merge'].replace('left_only', 'Not in ebs')
        df_compare_account['_merge'] = df_compare_account['_merge'].replace('right_only', 'Not in Postgres')
        df_compare_account.rename(columns={'_merge': 'fault'}, inplace=True)
        
        if len(df_compare_account) != 0:
            emit_log('Account Comparison DB status Update for Failure Records Started', client_id, function_type) 
            update_db_status(conn, FinraNum, "FAILED",filenameB10)
            return (df_compare_account, FinraNum)
        emit_log('Account Comparison DB status Update for Passed Records Started', client_id, function_type)
        update_db_status(conn, FinraNum, "PASSED",filenameB10)
        return (df_compare_account, FinraNum)
    except Exception as ex:
        error_rows.append({
            "Error": str(ex),
            "Details": f"Function=Accounts, BegDate={BegDate}, EndDate={EndDate}, ACCOUNT={ACCOUNT}, FinraNum={FinraNum}, filenameBTF={filenameBTF}"
        })
        write_errors_to_excel(sheet_name="Compare Issue", error_rows=error_rows, client_id=client_id, file_names=file_names)
        return ([], FinraNum)

        
def insert_cusip_mismatches_to_db(conn, df_compare_cusip,filenameB10,FinraNum):
    cur = conn.cursor()
    df_compare_cusip = df_compare_cusip.assign(filename=filenameB10) 
    tuples = [tuple(x) for x in df_compare_cusip.to_numpy()]
    cols = ','.join(list(df_compare_cusip.columns))
    query = "INSERT INTO %s(%s) VALUES %%s" % ('db."CUSIP_Mismatches"', cols)
    extras.execute_values(cur, query, tuples)
   # update_query = f'UPDATE db."CUSIP_Mismatches" SET filename = %s WHERE b10 = %s;'
   # cur.execute(update_query, (filenameB10, FinraNum))
    conn.commit()
    cur.close()
    
def insert_option_mismatches_to_db(conn, df_compare_option,filenameB10,FinraNum):
    cur = conn.cursor()
    df_compare_option = df_compare_option.assign(filename=filenameB10) 
    tuples = [tuple(x) for x in df_compare_option.to_numpy()]
    cols = ','.join(list(df_compare_option.columns))
    query = "INSERT INTO %s(%s) VALUES %%s" % ('db."OPTION_Mismatches"', cols)
    extras.execute_values(cur, query, tuples)
    #update_query = f'UPDATE db."OPTION_Mismatches" SET filename = %s WHERE b10 = %s;'
    #cur.execute(update_query, (filenameB10, FinraNum))
    conn.commit()
    cur.close()
       
def insert_account_mismatches_to_db(conn, df_compare_account, filenameB10, FinraNum):
    cur = conn.cursor()
    df_compare_account = df_compare_account.assign(filename=filenameB10) 
    tuples = [tuple(x) for x in df_compare_account.to_numpy()]
    cols = ','.join(list(df_compare_account.columns))
    query = "INSERT INTO %s(%s) VALUES %%s" % ('db."ACCOUNT_Mismatches"', cols)
    extras.execute_values(cur, query, tuples)
    #update_query = f'UPDATE db."ACCOUNT_Mismatches" SET filename = %s WHERE b10 = %s;'
    #cur.execute(update_query, (filenameB10, FinraNum))
    conn.commit()
    cur.close()