import psycopg2
import Uploads.Upload as Upload
import Queries.Compare as Compare
import Queries.Find_Differences as Find_Differences
from server import emit_log
import uuid

def main():
    file_names = {}
    function_type = "Debugging"
    client_id = uuid.uuid4()
    file_names[client_id] = "debug_failure_process_missed_rows.xlsx"
    conn = psycopg2.connect(host='uat1-postgredbserver.postgres.database.azure.com',
                        port='5432',
                        database='Bluesheets',
                        user='app_financialApps_UAT',
                        password='G42qs!%dsEGeff1ZT1a')

     
    filenameB10= Upload.RPTB10_Upload(conn,'\\\\10.152.3.14\\testapp\\RPTB10_09162024_1_11P6.txt', emit_log, client_id, function_type, file_names)
   
    filenameBTF= Upload.RPTBTF_Upload(conn,'\\\\10.152.3.14\\testapp\\RPTBTF_09162024_1_48250P6.txt', emit_log, client_id, function_type, file_names)
     
    failurescusip = Compare.comparecusip(conn,filenameB10,filenameBTF, client_id, function_type, emit_log, file_names)
    print(failurescusip)
      
    failuresoption = Compare.compareoption(conn,filenameB10,filenameBTF, client_id, function_type, emit_log, file_names)
    print(failuresoption)
     
    failuresaccount = Compare.compareaccount(conn,filenameB10,filenameBTF, client_id, function_type, emit_log, file_names)
    print(failuresaccount)
     
    # failuresaccount                                                                           
    Find_Differences.find_differences(conn, failurescusip, failuresoption, failuresaccount, filenameB10, client_id, function_type, emit_log, file_names)
    
    conn.close()

if __name__ == "__main__":
    main()