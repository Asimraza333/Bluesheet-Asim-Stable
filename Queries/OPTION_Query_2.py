import pyodbc
import pandas as pd
import time

from db_connection import connection_string


def create_option_df(BegDate, EndDate, CUSIP, FinraNum, emit_log, client_id, function_type):
    attempt = 0
    retries=5
    delay=5
    while attempt < retries:
        try:
            with pyodbc.connect(connection_string, timeout=60) as connection:
                cursor = connection.cursor() 
                emit_log('Option P3_EBS_Option SP exec started', client_id, function_type) 
                emit_log(f"P3_EBS_Option started: BegDate: {BegDate}, EndDate: {EndDate}, CUSIP: {CUSIP}, FinraNum: {FinraNum} ", client_id, function_type) 
                sp_start_time = time.time()

                cursor.execute("EXEC P3_EBS_Option @BegDate=?, @EndDate=?, @CUSIP=?, @Finra_Num=?", (BegDate, EndDate, CUSIP, FinraNum))
                sp_end_time = time.time()
                elapsed_time =  sp_end_time - sp_start_time
                emit_log(f'Option P3_EBS_Option SP Execution took: {elapsed_time} seconds', client_id, function_type)

                emit_log('Option P3_EBS_Option SP exec ended', client_id, function_type) 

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
            emit_log(f"Option {FinraNum} Sql connection failed, Attempt {attempt} failed with error: {str(e)}", client_id, function_type, 'error')
            
            if attempt == retries:
                emit_log("Max retries reached. Aborting.", client_id, function_type)
                # break
            
            emit_log(f"Retrying in {delay} seconds...", client_id, function_type)
            time.sleep(delay)

    df.rename(columns={'': 'b10'}, inplace=True)

    columns_to_keep = ['b10', 'symbol', 'trade_date', 'settle_date', 'quantity', 'net_amount', 'buy_sell_code', 'price','exec_time','s_bkr','cusip','sol','acct_nbr','off_rr',
                       'state','zipcode','acct_open','short_name','tin_one','tin_2',
                       'tin_two','name_address_1', 'name_address_2', 'name_address_3','name_address_4','acct_type_id','name_address_5', 'name_address_6',
                       'avp','prmy_pty_id','cntr_pty_id','derivative_symbol','exp_date','cp','str_price_dollar','str_price_decimal']
    df_option = df[columns_to_keep].copy()
    emit_log('Options P3 EBS Option Cleaning Started', client_id, function_type) 
    dtype_dict = {'exec_time': str, 'price': str, 'str_price_decimal': str,'str_price_dollar':str,'exp_date':str  }
    df_option = df_option.astype(dtype_dict)

    df_option['symbol'] = df_option['symbol'].str.strip()
    df_option['cusip'] = df_option['cusip'].str.strip()
    df_option['price'] = df_option['price'].str[:-4]
    df_option.loc[:, 'net_amount'] = df_option['net_amount'].apply(lambda x: f"{x:.5f}")
    df_option.loc[:, 'quantity'] = df_option.loc[:, 'quantity'].apply(lambda x: f"{x:.5f}")
    df_option['prmy_pty_id'] = df_option['prmy_pty_id'].str.strip()
    df_option['cntr_pty_id'] = df_option['cntr_pty_id'].str.strip()
    df_option['str_price_dollar'] = df_option['str_price_dollar']
    df_option['str_price_decimal'] = df_option['str_price_decimal']
    #df_option.loc[:, 'exp_date'] = df_option['exp_date'].str[2:4] + '/' + df_option['exp_date'].str[4:6] + '/20' + df_option['exp_date'].str[0:2]
   
    # df_option = df_option.groupby(df_option.columns.tolist()).size().reset_index().rename(columns={0:'count'})
    emit_log('Options P3 EBS Option Cleaning Ended', client_id, function_type) 
    return df_option