import os
import shutil
#from flask import Response
import pandas as pd
import psycopg2
from openpyxl import Workbook
from openpyxl.styles import PatternFill
from openpyxl.styles import Font
# from openpyxl.writer.excel import save_virtual_workbook
from datetime import datetime
import gc
import traceback
from utils.helper import write_errors_to_excel, delete_error_files, compress_failures_files

script_dir = os.path.dirname(__file__)

yellow_fill = PatternFill(start_color='FFFF00', end_color='FFFF00', fill_type='solid')
bold_font = Font(bold=True)
# failuresaccount,,failuresoption,failuresaccount

def find_differences(conn, failurescusip, failuresoption, failuresaccount, filenameB10, client_id, emit_log, file_names):
    try:
        function_type = 'find_differences'
        emit_log("Differences Compare Started", client_id, function_type)
        
        error_rows = []
        excel_filename = ""
        cur = conn.cursor()
        emit_log("Difference Function Started", client_id, function_type)
        now = datetime.now()
        timestamp_str = now.strftime("%Y%m%d_%H%M%S")

        b10_filename_without_extension, extension = filenameB10.rsplit('.', 1)


        if not failurescusip and not failuresoption and not failuresaccount:
            return excel_filename

        excel_filename = file_names['failure_file_path']
        # excel_filename = f"failures_{b10_filename_without_extension}_{timestamp_str}.xlsx"
        # try:
        #     compress_failures_files(exclude_file=excel_filename)
        # except:
        #     pass
        
        # try:
        #     delete_error_files()
        # except:
        #     pass

        with pd.ExcelWriter(excel_filename, engine='openpyxl') as writer:
            try:
                if failurescusip:
                    failurescusip = list(set(failurescusip))
                    for failure in failurescusip:
                        try:
                            print(f"{'*' * 15} Processing failure: {failure} {'*' * 15}")
                            emit_log(f"Processing Failure Cusip: {failure}", client_id, function_type)

                            workbook  = writer.book
                            emit_log("Query Cusip Postgres Started", client_id, function_type)          
                            query_cusip_postgres = f"SELECT * FROM db.\"CUSIP_Mismatches\" WHERE b10 = '{failure}' and fault = 'Not in Postgres' and filename = %s ORDER BY trade_date, acct_nbr, quantity,buy_sell_code,net_amount,cntr_pty_id;"
                            cur.execute(query_cusip_postgres, [filenameB10])
                            rows_cusip_postgres = cur.fetchall()
                            col_names_cusip_postgres = [desc[0] for desc in cur.description][:-2]  
                            emit_log("Query Cusip Postgres Ended", client_id, function_type) 

                            emit_log("Query Cusip EBS Started", client_id, function_type)            
                            query_cusip_ebs = f"SELECT * FROM db.\"CUSIP_Mismatches\" WHERE b10 = '{failure}' and fault = 'Not in ebs' and filename = %s ORDER BY trade_date, acct_nbr, quantity,buy_sell_code,net_amount,cntr_pty_id;"
                            cur.execute(query_cusip_ebs, [filenameB10])
                            rows_cusip_ebs = cur.fetchall()
                            emit_log("Query Cusip EBS Ended", client_id, function_type)     

                            if len(rows_cusip_postgres) != len(rows_cusip_ebs):
                                worksheet = workbook.create_sheet(title=failure)
                                emit_log("Cusip Different Row Number Function Started", client_id, function_type)
                                different_row_num(worksheet, len(rows_cusip_ebs), len(rows_cusip_postgres))
                                emit_log("Cusip Different Row Number Function Ended", client_id, function_type)
                            
                            else:
                                ebs_df = pd.DataFrame(rows_cusip_ebs)
                                cusip_list = ebs_df.iloc[:, 10].unique().tolist()
                                if len(cusip_list) > 1:
                                    count = 0
                                    for each in cusip_list:
                                        try:
                                            failure_value = failure if not count else failure+str(count)
                                            worksheet = workbook.create_sheet(title=failure_value)
                                            write_sheet_cols(worksheet, col_names_cusip_postgres)

                                            postgres_data = [tup for tup in rows_cusip_postgres if tup[10] == each]
                                            ebs_data =  [tup for tup in rows_cusip_ebs if tup[10] == each]
                                            count += 1

                                            emit_log("Cusip Highlight Differences Function started", client_id, function_type)
                                            highlight_differences(worksheet, postgres_data, ebs_data, failure_value, col_names_cusip_postgres, client_id, emit_log)
                                            emit_log("Cusip Highlight Differences Function Ended", client_id, function_type)
                                        except Exception as ex:
                                            emit_log("Error Occur while highlighting Differences", client_id, function_type, "error")
                                else: 
                                    worksheet = workbook.create_sheet(title=failure)
                                    write_sheet_cols(worksheet, col_names_cusip_postgres)

                                    emit_log("Cusip Highlight Differences Function started", client_id, function_type)
                                    highlight_differences(worksheet, rows_cusip_postgres, rows_cusip_ebs, failure, col_names_cusip_postgres, client_id, emit_log)
                                    emit_log("Cusip Highlight Differences Function Ended", client_id, function_type)
                        except Exception as ex:
                            error_rows.append(
                                {
                                    "Error": str(ex),
                                    "Details": f"Function: Cusip Failure Processing, Failure: {failure}, Error: {str(ex)}"
                                }
                            )
                            continue
                for failure in failuresoption:
                    try:
                        print(f"{'*' * 15} Processing failure: {failure} {'*' * 15}")
                        emit_log(f"Processing Failure Options: {failure}", client_id, function_type)

                        workbook  = writer.book
                        worksheet = workbook.create_sheet(title=failure) 

                        emit_log("Query Option Postgres Started", client_id, function_type)            
                        query_option_postgres = f"SELECT * FROM db.\"OPTION_Mismatches\" WHERE b10 = '{failure}' and fault = 'Not in Postgres' and filename = %s ORDER BY trade_date, acct_nbr, quantity,buy_sell_code,net_amount,cntr_pty_id,derivative_symbol,exp_date,cp,str_price_dollar,str_price_decimal;"
                        cur.execute(query_option_postgres, [filenameB10])
                        rows_option_postgres = cur.fetchall() 
                        col_names_option_postgres = [desc[0] for desc in cur.description][:-2]
                        emit_log("Query Option Postgres Ended", client_id, function_type)
                        
                        emit_log("Query Option EBS Started", client_id, function_type)
                        query_option_ebs = f"SELECT * FROM db.\"OPTION_Mismatches\" WHERE b10 = '{failure}' and fault = 'Not in ebs' and filename = %s ORDER BY trade_date, acct_nbr, quantity,buy_sell_code,net_amount,cntr_pty_id,derivative_symbol,exp_date,cp,str_price_dollar,str_price_decimal;"
                        cur.execute(query_option_ebs, [filenameB10])
                        rows_option_ebs = cur.fetchall()
                        emit_log("Query Option EBS Ended", client_id, function_type)
                        
                        if len(rows_option_postgres) != len(rows_option_ebs):                
                            emit_log('Options Different Row Number Function Started', client_id, function_type)
                            different_row_num(worksheet, len(rows_option_ebs), len(rows_option_postgres))
                            emit_log("Options Different Row Number Function Ended", client_id, function_type)  
                        else:
                            write_sheet_cols(worksheet, col_names_option_postgres)

                            emit_log('Options Highlight Differences Function Started', client_id, function_type)
                            highlight_differences(worksheet, rows_option_postgres, rows_option_ebs, failure, col_names_option_postgres, client_id, emit_log)                
                            emit_log('Option Highlight Differences Function Ended', client_id, function_type)
                    except Exception as ex:
                            error_rows.append(
                                {
                                    "Error": str(ex),
                                    "Details": f"Function: Options Failure Processing, Failure: {failure}, Error: {str(ex)}"
                                }
                            )
                            continue
                            
                for failure in failuresaccount:
                    try:
                        print(f"{'*' * 15} Processing failure: {failure} {'*' * 15}")
                        emit_log(f"Processing Failure Account: {failure}", client_id, function_type)

                        workbook  = writer.book
                        worksheet = workbook.create_sheet(title=failure) 

                        emit_log("Query Account Postgres Started", client_id, function_type)                         
                        query_account_postgres = f"SELECT * FROM db.\"ACCOUNT_Mismatches\" WHERE b10 = '{failure}' and fault = 'Not in Postgres' and filename = %s ORDER BY trade_date, exec_time, acct_nbr, quantity,buy_sell_code,net_amount,cntr_pty_id;"
                        cur.execute(query_account_postgres, [filenameB10])
                        rows_account_postgres = cur.fetchall() 
                        col_names_account_postgres = [desc[0] for desc in cur.description][:-2]
                        emit_log("Query Account Postgres Ended", client_id, function_type) 
                        
                        emit_log("Query Account EBS Started", client_id, function_type)              
                        query_account_ebs = f"SELECT * FROM db.\"ACCOUNT_Mismatches\" WHERE b10 = '{failure}' and fault = 'Not in ebs' and filename = %s ORDER BY trade_date, exec_time, acct_nbr, quantity,buy_sell_code,net_amount,cntr_pty_id;"
                        cur.execute(query_account_ebs, [filenameB10])
                        rows_account_ebs = cur.fetchall()
                        emit_log("Query Account EBS Ended", client_id, function_type)  

                        if len(rows_account_postgres) != len(rows_account_ebs):     
                            emit_log("Accounts Different Row Number Function Started", client_id, function_type)               
                            different_row_num(worksheet, len(rows_account_ebs), len(rows_account_postgres))          
                            emit_log("Accounts Different Row Number Function Ended", client_id, function_type) 
                        
                        else:

                            write_sheet_cols(worksheet, col_names_account_postgres)
                    
                            emit_log("Accounts Highlight Function Started", client_id, function_type)
                            highlight_differences(worksheet, rows_account_postgres, rows_account_ebs, failure, col_names_account_postgres, client_id, emit_log)                          
                            emit_log("Accounts Highlight Function Ended", client_id, function_type)
                    except Exception as ex:
                            error_rows.append(
                                {
                                    "Error": str(ex),
                                    "Details": f"Function: Accounts Failure Processing, Failure: {failure}, Error: {str(ex)}"
                                }
                            )
                            continue
            except Exception as ex:
                error_rows.append({  
                    "Error": str(ex),
                    "Details": f"Function: Accounts Failure Processing, Failure: {failure}, Error: {str(ex)}"
                })

            for sheet in workbook:
                auto_size_columns(sheet)

        workbook.close()
        gc.collect()
        if error_rows:
            write_errors_to_excel(sheet_name="Compare Issue", error_rows=error_rows, client_id=client_id, file_names=file_names)
        # saveToPath(excel_filename)
        emit_log("Difference Comapre Ended", client_id, function_type)

        return excel_filename
    except Exception as e:
        emit_log(str(e), client_id, function_type, "error")
        # logger.error(traceback.format_exc())
        # raise Exception(str(e))
    finally:
        cur.close()

def different_row_num(worksheet, ebs_rows, postgres_rows):
    worksheet['A1'] = "Different number of rows:"
    worksheet['A2'] = "ebs Row Count"
    worksheet['B2'] = ebs_rows
    worksheet['A3'] = "postgres Row Count"
    worksheet['B3'] = postgres_rows
    

def write_sheet_cols(worksheet, col_names):
    col_number = 3
    for col in col_names:
        worksheet.cell(row=1, column=col_number, value=col).font = bold_font
        col_number += 1

def highlight_differences(worksheet, rows_postgres, rows_ebs, sheet_name, col_names, client_id, emit_log):

    max_rows = 1048576
    sheet_count = 1
    row_number = 2
    function_type = 'highlight_differences'
    current_sheet = worksheet
    for index, (row_p, row_e) in enumerate(zip(rows_postgres, rows_ebs)):

        if row_number +1 > max_rows:
            sheet_count += 1
            sheet_part = f'{sheet_name}_Part{sheet_count}'
            current_sheet = worksheet.parent.create_sheet(sheet_part)

            write_sheet_cols(current_sheet, col_names)
            row_number = 2
            emit_log(f"Created New Sheet {sheet_part} for {sheet_name} due to row limit exceeded.", client_id, function_type)

        current_sheet.cell(row=row_number, column=1, value=f"{index + 1}").font = bold_font
        current_sheet.cell(row=row_number + 1, column=1, value=f"{index + 1}").font = bold_font
        
        current_sheet.cell(row=row_number, column=2, value="ReplicatedDB")
        current_sheet.cell(row=row_number + 1, column=2, value="BlueSheet")
        
        col_number = 3
        for val_p, val_e in zip(row_p[:-2], row_e[:-2]):
            current_sheet.cell(row=row_number, column=col_number, value=val_p)
            current_sheet.cell(row=row_number+1, column=col_number, value=val_e)
            
            if val_p != val_e:
                current_sheet.cell(row=row_number, column=col_number).fill = yellow_fill
                current_sheet.cell(row=row_number+1, column=col_number).fill = yellow_fill

            col_number += 1

        row_number += 2


def auto_size_columns(worksheet, cols=None):
    if cols is None:
        cols = worksheet.iter_cols()

    for col in cols:
        max_length = 0
        column = col[0].column_letter

        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass  # This will pass if cell.value is None

        adjusted_width = max_length + 2
        worksheet.column_dimensions[column].width = adjusted_width

def saveToPath(filename):
    path = "./" + filename
    tempfilename = "\\" + filename
    destination = r"\\LAIT-4T84CL3\Shared\BluesheetFailures"
    shutil.copyfile(path, destination + tempfilename)
