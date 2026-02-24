import psycopg2
import pandas as pd


postgres_query = """
    SELECT 
        b10,
		symbol, 
		trade_date,
		settle_date,
		quantity,
		net_amount,
		buy_sell_code,
		price,
        exec_time,
        s_bkr,
        cusip,
        -- exch,
        sol,
        acct_nbr,
        off_rr,
       -- broker_dealer_code,
        state,
        zipcode,
        acct_open,
        short_name,
        -- employer_name,
        --tin_1,
        tin_2,
        tin_one,
        tin_two,
        name_address_1,
        name_address_2,
        name_address_3,
        name_address_4,
        acct_type_id,
        name_address_5,
        name_address_6,
        --prime_bkr,
       avp,
       --did,
        prmy_pty_id,
        cntr_pty_id
    FROM db."Trades"
    WHERE 		TO_DATE(trade_date, 'YYMMDD') >= TO_DATE(%s, 'YYYYMMDD')
            AND TO_DATE(trade_date, 'YYMMDD') <= TO_DATE(%s, 'YYYYMMDD')
            AND cusip = %s
            AND b10 = %s
            AND filename = %s;
"""

def create_postgres_df(conn, BegDate, EndDate, CUSIP, FinraNum,filenameBTF, emit_log, client_id, function_type):
  
    cur = conn.cursor()
    emit_log(f'CUSIP Postgres Query Started', client_id, function_type),
    cur.execute(postgres_query, (BegDate, EndDate, CUSIP, FinraNum,filenameBTF))
    column_names = [column[0] for column in cur.description]
    result = cur.fetchall()
    cur.close()
    
    emit_log('CUSIP Postgres DF Creation Started', client_id, function_type)
    df_postgres = pd.DataFrame.from_records(result, columns=column_names)
    emit_log("CUSIP DF cleaning started", client_id, function_type)
    dtype_dict = {'exec_time': str, 'price': str}
    df_postgres = df_postgres.astype(dtype_dict)
    df_postgres.loc[:, 'trade_date'] = df_postgres['trade_date'].str[2:4] + '/' + df_postgres['trade_date'].str[4:6] + '/20' + df_postgres['trade_date'].str[0:2]
    df_postgres.loc[:, 'settle_date'] = df_postgres['settle_date'].str[2:4] + '/' + df_postgres['settle_date'].str[4:6] + '/20' + df_postgres['settle_date'].str[0:2]

    #df_postgres.loc[:, 'quantity'] = f"{df_postgres.loc[:, 'quantity'],'.5f'}"
    #df_postgres.loc[:, 'net_amount'] = f"{df_postgres['net_amount'],'.5f'}"

    df_postgres.loc[:, 'net_amount'] = df_postgres['net_amount'].apply(lambda x: f"{x:.5f}")
    df_postgres.loc[:, 'quantity'] = df_postgres.loc[:, 'quantity'].apply(lambda x: f"{x:.5f}")

    df_postgres.loc[:, 'exec_time'] = df_postgres['exec_time'].str[0:2] + ':' + df_postgres['exec_time'].str[2:4] + ':' + df_postgres['exec_time'].str[4:6]# format
    df_postgres.loc[:, 'acct_open'] = df_postgres['acct_open'].str[2:4] + '/' + df_postgres['acct_open'].str[4:6] + '/20' + df_postgres['acct_open'].str[0:2]
     
    df_postgres['prmy_pty_id'] = df_postgres['prmy_pty_id'].str.strip()
    df_postgres['cntr_pty_id'] = df_postgres['cntr_pty_id'].str.strip()
    
    emit_log("Cusip DF Cleaning Ended", client_id, function_type)
    #df_postgres = df_postgres.groupby(df_postgres.columns.tolist()).size().reset_index().rename(columns={0:'count'})
   
    return df_postgres
