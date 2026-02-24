import os
import re
from utils.helper import write_errors_to_excel

def RPTBTF_parser(filename, client_id, file_names, emit_log):
    with open(filename, 'r', encoding='utf-8') as file:
        lines = file.readlines()
    function_type = 'RPTBTF_parser'
    emit_log("RPTBTF Parser Started", client_id, function_type)

    data = {}
    header = False
    new_filing = False
    error_rows = []
    for line_number, line in enumerate(lines, start=1):
        try:
            temp = str(line[0:8].strip())
            line = line.rstrip()
            line = line.replace('ÿ', '').replace('\x00', '').replace('\x1a', '')
            # if header and re.match(r"^\d+", line[0:8].strip()):
            temp = temp.lstrip('\x00')
            if header and temp == "8199":
                try:
                    line_arr = line.split()
                    form = line[0:30].strip()
                    filing = line_arr[-1]
                    if filing in data:
                        pass
                    else:
                        data[filing] = {}
                        data[filing]['FORM'] = form
                        data[filing]['TRADES'] = {}
                        new_filing = True

                    header = False 
                except Exception as ex:
                    error_rows.append({
                        "Line Number": line_number,
                        "Error": str(ex),
                        "Content": line.strip()
                    })
                    continue 
            else:
                header = False
            
            if line[0:25] == 'RPTBTF WEDBUSH SECURITIES':
                header = True

            if line[3:4] == '1':
                try:
                    s_bkr = line[7:11].strip()
                    o_bkr = line[13:17].strip()
                    cusip = line[20:29].strip()
                    symbol = line[32:41].strip()
                    trade_date = line[43:50].strip()
                    settle_date = line[50:60].strip()
                    quantity = line[60:75].strip()
                    pre_net_amount = line[75:90].strip()
                    net_amount = pre_net_amount[:-2] + '.' + pre_net_amount[-2:]
                    buy_sell_code = line[90:94].strip()
                    pre_price = line[94:105].strip()
                    price = pre_price[:-6] +'.' + pre_price[-6:]
                    exchange_code = line[105:112].strip()
                    broker_dealer_code = line[112:120].strip()
                    if new_filing:
                        increment = 0
                        new_filing = False
                    else:
                        increment = int(next(reversed(data.get(filing, {}).get('TRADES', {}))).split('-')[-1]) + 1
                    # key = filing[-15:] + '-' + str(increment)
                    if filing[-15:-12] in ['SEC', 'FBS']:
                        key = filing[-15:] + '-' + str(increment)
                    else:
                        key = filing[-13:] + '-' + str(increment)

                    data[filing]['TRADES'][key] = {
                        'S_BKR': s_bkr,
                        'O_BKR': o_bkr,
                        'CUSIP': cusip,
                        'SYMBOL': symbol,
                        'TRADE_DATE': trade_date,
                        'SETTLE_DATE': settle_date,
                        'QUANTITY': quantity,
                        'NET_AMOUNT': net_amount,
                        'BUY_SELL_CODE': buy_sell_code,
                        'PRICE': price,
                        'EXCHANGE_CODE': exchange_code,
                        'BROKER_DEALER_CODE': broker_dealer_code
                    }
                except Exception as ex:
                    error_rows.append({
                        "Line Number": line_number,
                        "Error": str(ex),
                        "Content": line.strip()
                    })
            
            if line[3:4] == '2':
                try:
                    sol = line[7:11].strip()
                    state = line[11:20].strip()
                    zipcode = line[20:30].strip()
                    pre_off_rr = line[30:40].strip().split()
                    if len(pre_off_rr) == 2:
                        off_rr = pre_off_rr[0] + '-' + pre_off_rr[1]
                    else:
                        off_rr = pre_off_rr
                    acct_open = line[40:50].strip()
                    short_name = line[50:65].strip()
                    employer_name = line[65:90].strip()
                    tin_1 = line[90:110].strip()
                    tin_2 = line[110:120].strip()

                    data[filing]['TRADES'][key]['SOL'] = sol
                    data[filing]['TRADES'][key]['STATE'] = state
                    data[filing]['TRADES'][key]['ZIPCODE'] = zipcode
                    data[filing]['TRADES'][key]['OFF_RR'] = off_rr
                    data[filing]['TRADES'][key]['ACCT_OPEN'] = acct_open
                    data[filing]['TRADES'][key]['SHORT_NAME'] = short_name
                    data[filing]['TRADES'][key]['EMPLOYER_NAME'] = employer_name
                    data[filing]['TRADES'][key]['TIN_1'] = tin_1
                    data[filing]['TRADES'][key]['TIN_2'] = tin_2
                except Exception as ex:
                    error_rows.append({
                        "Line Number": line_number,
                        "Error": str(ex),
                        "Content": line.strip()
                    })
                    continue

            if line[3:4] == '3':
                try:
                    tin_one = line[7:16].strip()
                    tin_two = line[16:30].strip()
                    na_lines = line[30:40].strip()
                    name_address_1 = line[40:75].strip()

                    name_address_2 = line[75:105].strip()

                    name_address_2 = line[75:110].strip()

                    data[filing]['TRADES'][key]['TIN_ONE'] = tin_one
                    data[filing]['TRADES'][key]['TIN_TWO'] = tin_two
                    data[filing]['TRADES'][key]['NA_LINES'] = na_lines
                    data[filing]['TRADES'][key]['NAME_ADDRESS_1'] = name_address_1
                    data[filing]['TRADES'][key]['NAME_ADDRESS_2'] = name_address_2
                except Exception as ex:
                    error_rows.append({
                        "Line Number": line_number,
                        "Error": str(ex),
                        "Content": line.strip()
                    })
                    continue

            if line[3:4] == '4':
                try:
                    name_address_3 = line[7:40].strip()
                    name_address_4 = line[40:75].strip()
                    acct_type_id = line[75:80].strip()
                    acct_nbr = line[80:100].strip()
                    
                    data[filing]['TRADES'][key]['NAME_ADDRESS_3'] = name_address_3 
                    data[filing]['TRADES'][key]['NAME_ADDRESS_4'] = name_address_4
                    data[filing]['TRADES'][key]['ACCT_TYPE_ID'] = acct_type_id
                    data[filing]['TRADES'][key]['ACCT_NBR'] = acct_nbr
                except Exception as ex:
                    error_rows.append({
                        "Line Number": line_number,
                        "Error": str(ex),
                        "Content": line.strip()
                    })
                    continue
                
            if line[3:4] == '5':
                try:
                    name_address_5 = line[7:40].strip()
                    name_address_6 = line[40:62].strip()
                    prime_bkr = line[66:90].strip()
                    avp = line[90:95].strip()
                    did = line[95:110].strip()
                    exec_time = line[110:120].strip()

                    data[filing]['TRADES'][key]['NAME_ADDRESS_5'] = name_address_5
                    data[filing]['TRADES'][key]['NAME_ADDRESS_6'] = name_address_6
                    data[filing]['TRADES'][key]['PRIME_BKR'] = prime_bkr
                    data[filing]['TRADES'][key]['AVP'] = avp
                    data[filing]['TRADES'][key]['DID'] = did
                    data[filing]['TRADES'][key]['EXEC_TIME'] = exec_time
                except Exception as ex:
                    error_rows.append({
                        "Line Number": line_number,
                        "Error": str(ex),
                        "Content": line.strip()
                    })
                    continue

            if line[3:4] == '6':
                try:
                    derivative_sym = line[7:20].strip()
                    exp_date = line[31:41].strip()
                    cp = line[42:45].strip()
                    str_price_dollar = line[46:61].strip()
                    str_price_decimal = line[62:85].strip()
                    exch = line[85:100].strip()

                    data[filing]['TRADES'][key]['DERIVATIVE_SYM'] = derivative_sym
                    data[filing]['TRADES'][key]['EXP_DATE'] = exp_date
                    data[filing]['TRADES'][key]['CP'] = cp
                    data[filing]['TRADES'][key]['STR_PRICE_DOLLAR'] = str_price_dollar
                    data[filing]['TRADES'][key]['STR_PRICE_DECIMAL'] = str_price_decimal
                    data[filing]['TRADES'][key]['EXCH'] = exch
                except Exception as ex:
                    error_rows.append({
                        "Line Number": line_number,
                        "Error": str(ex),
                        "Content": line.strip()
                    })
                    continue

            if line[3:4] == '7':
                try:
                    ltid_1 = line[7:20].strip()
                    ltid_2 = line[20:35].strip()
                    ltid_3 = line[35:50].strip()
                    qlf = line[50:55].strip()
                    prmy_pty_id = line[55:70].strip()
                    cntr_pty_id = line[70:90].strip()

                    data[filing]['TRADES'][key]['LTID_1'] = ltid_1
                    data[filing]['TRADES'][key]['LTID_2'] = ltid_2
                    data[filing]['TRADES'][key]['LTID_3'] = ltid_3
                    data[filing]['TRADES'][key]['QLF'] = qlf
                    data[filing]['TRADES'][key]['PRMY_PTY_ID'] = prmy_pty_id
                    data[filing]['TRADES'][key]['CNTR_PTY_ID'] = cntr_pty_id
                    data[filing]['TRADES'][key]['FILENAME'] = os.path.basename(os.path.normpath(filename))
                except Exception as ex:
                    error_rows.append({
                        "Line Number": line_number,
                        "Error": str(ex),
                        "Content": line.strip()
                    })
                    continue

        except Exception as ex:
            error_rows.append({
                "Line Number": line_number,
                "Error": str(ex),
                "Content": line.strip()
            })
    
    if error_rows:
        write_errors_to_excel(sheet_name="Parser Errors", error_rows=error_rows, client_id=client_id, file_names=file_names)
    
    emit_log("RPTBTF Parser Ended", client_id, function_type)
    return data