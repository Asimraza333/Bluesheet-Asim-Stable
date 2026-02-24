import psycopg2
import pandas as pd

postgres_query = """
    SELECT b10,
		symbol,
		trade_date,
		settle_date,
		quantity,
		net_amount,
		buy_sell_code,
		price,
        --'' AS exch_OG,
        --exch,
        exec_time,
        s_bkr,
		cusip,
        sol,
        acct_nbr,
        off_rr,
        state,
		zipcode,
        acct_open,
        short_name,
        tin_one,
		tin_2,
        tin_two,
        name_address_1,
        name_address_2,
        name_address_3,
        name_address_4,
        acct_type_id,
        name_address_5,
        name_address_6,
        avp,
		prmy_pty_id,
        cntr_pty_id
		--,CASE WHEN derivative_sym = '' THEN NULL
		--ELSE derivative_sym
		--END AS derivative_symbol,
        --CASE WHEN exp_date = '' THEN NULL
		--ELSE exp_date::Date
		--END	 AS exp_date,
		--CASE WHEN cp = '' THEN NULL
		--ELSE cp
		--END AS cp,
        --CASE WHEN TRIM(LEADING '0' FROM str_price_dollar) = '' THEN NULL
		--ELSE str_price_dollar
		--END AS str_price_dollar,
        --CASE WHEN TRIM(LEADING '0' FROM str_price_decimal) = '' THEN NULL
		--ELSE str_price_decimal
		--END AS str_price_decimal
    FROM db."Trades"
    WHERE 		
            trade_date::Date >= %s::Date
            AND trade_date::Date <= %s::Date
            AND acct_nbr = %s
            AND b10 = %s
            AND filename = %s;
"""

def create_postgres_df(conn, BegDate, EndDate, ACCOUNT, FinraNum,filenameBTF, emit_log, client_id, function_type):
    cur = conn.cursor()
    emit_log('Account Postgres Execution Started', client_id, function_type) 
    cur.execute(postgres_query, (BegDate, EndDate, ACCOUNT, FinraNum,filenameBTF))
    column_names = [column[0] for column in cur.description]
    result = cur.fetchall()
    cur.close()
    
    df_postgres = pd.DataFrame.from_records(result, columns=column_names)
    emit_log('Account Postgres DF Cleaning Started', client_id, function_type) 
    dtype_dict = {'exec_time': str, 'price': str}
    df_postgres = df_postgres.astype(dtype_dict)  
    df_postgres.loc[:, 'trade_date'] = df_postgres['trade_date'].str[2:4] + '/' + df_postgres['trade_date'].str[4:6] + '/20' + df_postgres['trade_date'].str[0:2]
    df_postgres.loc[:, 'settle_date'] = df_postgres['settle_date'].str[2:4] + '/' + df_postgres['settle_date'].str[4:6] + '/20' + df_postgres['settle_date'].str[0:2]

    df_postgres.loc[:, 'quantity'] = df_postgres.loc[:, 'quantity']


    df_postgres.loc[:, 'net_amount'] = df_postgres['net_amount']

    df_postgres.loc[:, 'exec_time'] = df_postgres['exec_time'].str[0:2] + ':' + df_postgres['exec_time'].str[2:4] + ':' + df_postgres['exec_time'].str[4:6]# format
    df_postgres.loc[:, 'price'] = df_postgres['price']

    df_postgres.loc[:, 'acct_open'] = df_postgres['acct_open'].str[2:4] + '/' + df_postgres['acct_open'].str[4:6] + '/20' + df_postgres['acct_open'].str[0:2]
    
    df_postgres['symbol'] = df_postgres['symbol'].str.strip()
    df_postgres['prmy_pty_id'] = df_postgres['prmy_pty_id'].str.strip()
    df_postgres['cntr_pty_id'] = df_postgres['cntr_pty_id'].str.strip()
    df_postgres['tin_one'] = df_postgres['tin_one'].str.strip()
    df_postgres['cusip'] = df_postgres['cusip'].str.strip()
    
    #df_postgres['str_price_dollar'] = df_postgres['str_price_dollar'].str.lstrip('0')
    

    #df_postgres = df_postgres.groupby(df_postgres.columns.tolist()).size().reset_index().rename(columns={0:'count'})
    emit_log('Account Postgres DF Cleaning Ended', client_id, function_type) 
    return df_postgres