import pyodbc
import pandas as pd
import time
from db_connection import connection_string


def create_account_df(BegDate, EndDate, ACCOUNT, FinraNum, emit_log, client_id, function_type):
    attempt = 0
    retries=5
    delay=5

    while attempt < retries:
        try:
            with pyodbc.connect(connection_string, timeout=60) as connection:
                cursor = connection.cursor()
                emit_log('Account P3_EBS_ACCOUNT SP exec started', client_id, function_type)
                emit_log(f"P3_EBS_ACCOUNT  started: BegDate: {BegDate}, EndDate: {EndDate}, ACCOUNT: {ACCOUNT}, FinraNum: {FinraNum}", client_id, function_type)  
                sp_start_time = time.time()
                cursor.execute("EXEC P3_EBS_ACCOUNT @BegDate=?, @EndDate=?, @ACCT=?, @Finra_Num=?", (BegDate, EndDate, ACCOUNT, FinraNum))
                sp_end_time = time.time()
                elapsed_time =  sp_end_time - sp_start_time
                emit_log(f'Account P3_EBS_ACCOUNT SP Execution took: {elapsed_time} seconds', client_id, function_type)

                emit_log('Account P3_EBS_ACCOUNT SP exec ended', client_id, function_type)
                all_column_names=[]
                result=[]
                while True:
                    column_names = [column[0] for column in cursor.description]
                    all_column_names.append(column_names)
                    result = cursor.fetchall()
                    
                    if cursor.nextset() is False:
                        break
                
                for i, column_names in enumerate(all_column_names):
                    df = pd.DataFrame.from_records(result, columns=column_names)
            time.sleep(3)

            cursor.close()
            break
        except Exception as e:
            attempt += 1
            emit_log(f"Account {FinraNum} Sql connection failed, Attempt {attempt} failed with error: {str(e)}", client_id, function_type, 'error')
            
            if attempt == retries:
                emit_log("Max retries reached. Aborting.", client_id, function_type)
                # raise e
                # break
            
            emit_log(f"Retrying in {delay} seconds...", client_id, function_type)
            time.sleep(delay)

    df.rename(columns={'': 'b10'}, inplace=True)
   
    columns_to_keep = ['b10', 'symbol', 'trade_date', 'settle_date', 'quantity','net_amount','buy_sell_code','price','exec_time','s_bkr','cusip','sol','acct_nbr','off_rr',
                       'state','zipcode','acct_open','short_name','tin_one','tin_2',
                       'tin_two','name_address_1','name_address_2','name_address_3','name_address_4','acct_type_id','name_address_5',
                       'name_address_6','avp','prmy_pty_id','cntr_pty_id']
    df_account = df[columns_to_keep].copy()
    emit_log('Account p3 EBS DF Clearning Started', client_id, function_type)
    dtype_dict = {'exec_time': str, 'price': str}
    df_account = df_account.astype(dtype_dict)

    df_account['symbol'] = df_account['symbol'].str.strip()
    df_account['cusip'] = df_account['cusip'].str.strip()
    df_account['price'] = df_account['price'].str[:-4]
    df_account.loc[:, 'net_amount'] = df_account['net_amount']
    df_account.loc[:, 'quantity'] = df_account.loc[:, 'quantity']
    df_account['prmy_pty_id'] = df_account['prmy_pty_id'].str.strip()
    df_account['cntr_pty_id'] = df_account['cntr_pty_id'].str.strip()
    df_account['tin_one'] = df_account['tin_one'].str.strip()
    
    #df_account = df_account.groupby(df_account.columns.tolist()).size().reset_index().rename(columns={0:'count'})
    emit_log('Account p3 EBS DF Cleaning Ended', client_id, function_type)
    return df_account