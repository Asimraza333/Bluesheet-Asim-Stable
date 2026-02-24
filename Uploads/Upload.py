import os
import Parsers.RPTBTF_Parser as RPTBTF_Parser
import Parsers.RPTB10_Parser as RPTB10_Parser
import pandas as pd
import psycopg2
import psycopg2.extras as extras

script_dir = os.path.dirname(__file__)

def RPTB10_Upload(conn, filename, emit_log, client_id, function_type, file_names):
    file_path = filename#os.path.abspath(file_path)
    print("Filename is: " + filename)
    filename = filename.split('\\')
    print("Filename is: " + filename[len(filename)-1])
    emit_log("Select B10_New Query Started", client_id, function_type)
    cur = conn.cursor()
    cur.execute('SELECT COUNT(*) from db."B10_New" WHERE filename = %s', (filename[len(filename)-1],))    
    emit_log("Select B10_New Query Ended", client_id, function_type)
    result = cur.fetchone()[0]

    if result == 0:        
        emit_log("RPTB10 Parser Function Started", client_id, function_type)
        print("Filename is: " + file_path)
        data = RPTB10_Parser.RPTB10_parser(file_path, client_id, file_names, emit_log)
        print(data)
        emit_log("RPTB10 Parser Function Ended", client_id, function_type)
        if data:
            df_b10_options = pd.DataFrame.from_dict(data['ID']).transpose()
            if not df_b10_options.empty:
                df_b10_options['case_number'] = df_b10_options.index.str.split("_").str[0]
                df_b10_options = df_b10_options.reset_index(drop=True)
            
                df_options = separate_options(df_b10_options,filename[len(filename)-1])        
                df_b10 = df_b10_options.drop(columns='ADD_CUSIP')
                emit_log("Inserting into B10_New Table", client_id, function_type)
                insert_data(conn, df_b10, 'db."B10_New"')
                emit_log("Insertion into B10_New Table Ended", client_id, function_type)
                emit_log("Inserting into Options Table", client_id, function_type)
                insert_data(conn, df_options, 'db."Options"')
                emit_log("Inserting into Options Table Ended", client_id, function_type)
                return filename[len(filename)-1]
            else:
                emit_log("Option DF is empty", client_id, function_type, "error")
                return "Empty"
        else:
            return "NonExist"
    else:
        return "File already uploaded"


def RPTBTF_Upload(conn, filename, emit_log, client_id, function_type, file_names):
    emit_log("Reading RPTBTF File Started", client_id, function_type)
    file_path = filename#os.path.abspath(file_path)
    print("Filename is: " + filename)
    filename = filename.split('\\')
    print("Filename is: " + filename[len(filename)-1])
    emit_log("Reading RPTBTF File Ended", client_id, function_type)
    emit_log("Trades Query Started", client_id, function_type)
    cur = conn.cursor()    
    cur.execute('SELECT COUNT(*) from db."Trades" WHERE filename = %s', (filename[len(filename)-1],))
    result = cur.fetchone()[0]
    emit_log("Trades Query Ended", client_id, function_type)
    if result == 0:        
        emit_log("RPTBTF Parser Function Started", client_id, function_type)
        print("Filename is: " + file_path)
        data = RPTBTF_Parser.RPTBTF_parser(file_path, client_id, file_names, emit_log)
        emit_log("RPTBTF Parser Function Ended", client_id, function_type)
        form_records = [{"form_id": key, "form_info": value["FORM"]} for key, value in data.items()]

        df_filings = pd.DataFrame(form_records)
        df_trades = separate_trades(data)
        # try:
        if not df_filings.empty:
            df_filings['B10'] = df_filings['form_id'].apply(lambda x: x[-15:] if x[-15:-12] in ['SEC', 'FBS'] else x[-13:])
            df_filings = df_filings.assign(filename=filename[len(filename)-1])
        # except Exception as e:
        emit_log("Inserting into Filings Table Started", client_id, function_type)
        insert_data(conn, df_filings, 'db."Filings"')        
        emit_log("Inserting into Filings Tabled Ended", client_id, function_type)
        
        emit_log("Inserting into Trades Table Started", client_id, function_type)
        insert_data(conn, df_trades, 'db."Trades"')
        emit_log("Inserting into Trades Table Ended", client_id, function_type)
        return filename[len(filename)-1]
    else:
        print("File already uploaded")
        return None

# Function to separate out the options into a separate DataFrame
def separate_options(df_b10_options,filename):
    options_data = []
    index_list = []
    
    for idx, row in df_b10_options.iterrows():
        if row['ADD_CUSIP']:  # Simplified check
            for key, value in row['ADD_CUSIP'].items():
                record = {
                    'NUM_ID': value.get('NUM_ID'),
                    'LETTER_ID': value.get('LETTER_ID'),
                    'SUB_AMOUNT': value.get('SUB_AMOUNT'),
                    'case_number': value.get('CASE_NUMBER'),
                    'filename': filename                   
                }
                options_data.append(record)
                index_list.append(key)
    
    df_options = pd.DataFrame(options_data, index=index_list)
    df_options['add_id'] = df_options.index
    df_options.reset_index(drop=True, inplace=True)
    
    return df_options


def separate_trades(data):
    trade_records = []

    for form_id, content in data.items():
        try:
            for trade_id, trade_data in content["TRADES"].items():
                if form_id[-15:-12] in ['SEC', 'FBS']:
                    trade_data["B10"] = form_id[-15:]  # Adding a foreign key reference
                else:
                    trade_data["B10"] = form_id[-13:] 

                trade_data["trade_id"] = trade_id
                trade_records.append(trade_data)
        except Exception as ex:
            pass

    return pd.DataFrame(trade_records)


def insert_data(conn, df, table):
    # Preparing the data and SQL insert_query
    data_tuples = [tuple(x) for x in df.to_numpy()]
    cols = ','.join(list(df.columns))
    insert_query = f"INSERT INTO {table}({cols}) VALUES %s"
  
    cursor = conn.cursor()
    try:
        extras.execute_values(cursor, insert_query, data_tuples)
        conn.commit()
    except (Exception, psycopg2.DatabaseError) as error:
        print(f"Error: {error}")
        conn.rollback()
    finally:
        cursor.close()
    
    print(f"The df is inserted into: {table}")