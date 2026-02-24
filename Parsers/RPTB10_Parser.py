import os
import re
from utils.helper import write_errors_to_excel
import time
def RPTB10_parser(filename, client_id, file_names, emit_log):
    try:
        with open(filename, 'r') as file:
            lines = file.readlines()
    except:
        return None
    
    function_type = 'RPTB10_parser'
    emit_log("RPTB10 Upload parser started", client_id, function_type)

    # logger.debug("RPTB10 Upload parser started")
    data = {}
    data['ID'] = {}
    x = 1
    check_next_line = False
    error_rows = []
    for line_number, line in enumerate(lines, start=1):
        try:
            print(line)
            line = line[6:]
            print(line)
            # time.sleep()

            page = None
            if "FOR:" in line:
                try:
                    start_line = line.split("FOR:")[1].split()
                    req_for = start_line[0]
                    page = start_line[2]
                except Exception as ex:
                    error_rows.append({
                        "Line Number": line_number,
                        "Error": str(ex),
                        "Content": line.strip()
                    })
                    continue
        
            if check_next_line:
                try:
                    user_id = line[0:10].strip()
                    cusip = line[10:30].strip()

                    if not cusip and line[30:41].strip():
                        data['ID'][case_number]['TYPE'] = 'Option'
                        cusip = line[30:41].strip()

                    short_desc = line[41:61].strip()
                    end_date = line[61:71].strip()
                    recs_ext = line[71:91].strip()
                    transmit = line[91:101].strip()
                    status = line[101:121].strip()

                    data['ID'][case_number]['USER_ID'] = user_id
                    data['ID'][case_number]['CUSIP']  = cusip
                    data['ID'][case_number]['SHORT_DESC'] = short_desc
                    data['ID'][case_number]['END_DATE'] = end_date
                    data['ID'][case_number]['RECS_EXT'] = recs_ext
                    data['ID'][case_number]['TRANSMIT'] = transmit
                    data['ID'][case_number]['STATUS'] = status
                    data['ID'][case_number]['ADD_CUSIP'] = {}
                    data['ID'][case_number]['FILENAME'] = os.path.basename(os.path.normpath(filename))
                
                except Exception as ex:
                    error_rows.append({
                        "Line Number": line_number,
                        "Error": str(ex),
                        "Content": line.strip()
                    })
                finally:
                    check_next_line = False

            if re.match(r"^\d+", line[2:10].strip()):
                try:
                    firm_nbr = line[0:10].strip()
                    case_number = line[10:30].strip()
                    und_cusip = line[30:41].strip()
                    account = line[41:56].strip()
                    beg_date = line[56:71].strip()
                    req_date = line[71:86].strip()
                    prmy_pty_id = line[86:101].strip()
                    org_exch = line[101:111].strip()
                    req_via_ltid = line[111:131].strip()

                    if case_number in data['ID']:
                        case_number= case_number + "_" + str(x)
                        x += 1

                    data['ID'][case_number] = {}
                    data['ID'][case_number]['FIRM_NBR'] = firm_nbr
                    data['ID'][case_number]['ACCOUNT'] = account
                    data['ID'][case_number]['BEG_DATE'] = beg_date
                    data['ID'][case_number]['REQ_DATE'] = req_date
                    data['ID'][case_number]['PRMY_PTY_ID'] = prmy_pty_id
                    data['ID'][case_number]['ORG_EXCH'] = org_exch
                    data['ID'][case_number]['REQ_VIA_LTID'] = req_via_ltid
                    data['ID'][case_number]['REQ_FOR'] = req_for
                    data['ID'][case_number]['PAGE'] = page

                    if account == '':
                        data['ID'][case_number]['TYPE'] = 'Cusip'
                    else:
                        data['ID'][case_number]['TYPE'] = 'Account'

                    check_next_line = True
                except Exception as ex:
                    error_rows.append({
                        "Line Number": line_number,
                        "Error": str(ex),
                        "Content": line.strip()
                    })
                    check_next_line = False

            if len(line.split()) == 4:
                try:
                    data['ID'][case_number]['TYPE'] = 'Option'

                    line_arr = line.split()
                    add_cusip = line_arr[0]
                    letter_id = line_arr[1]
                    num_id = line_arr[2]
                    sub_amount = line_arr[3]

                    data['ID'][case_number]['ADD_CUSIP'][add_cusip] = {}
                    data['ID'][case_number]['ADD_CUSIP'][add_cusip]['LETTER_ID'] = letter_id
                    data['ID'][case_number]['ADD_CUSIP'][add_cusip]['NUM_ID'] = num_id
                    data['ID'][case_number]['ADD_CUSIP'][add_cusip]['SUB_AMOUNT'] = sub_amount
                    data['ID'][case_number]['ADD_CUSIP'][add_cusip]['CASE_NUMBER'] = case_number
                except Exception as ex:
                    emit_log("Missing ADD_CUSIP", client_id, function_type, log_type="error")
                    error_rows.append({
                        "Line Number": line_number,
                        "Error": "Error: Due To Missing Case Number.",
                        "Content": f"{line.strip()}, {str(ex)}"
                    })
        
        except Exception as ex:
            error_rows.append({
                "Line Number": line_number,
                "Error": str(ex),
                "Content": line.strip()
            })
    if error_rows:
        write_errors_to_excel(sheet_name="Parser Errors", error_rows=error_rows, client_id=client_id, file_names=file_names)

    emit_log("RPTB10 Upload parser started", client_id, function_type)
    return data