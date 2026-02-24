DB_CONFIG = {
    "prod": {
        "database": "Bluesheets",
        "host": "prod-dbserver1.postgres.database.azure.com",
        "port": 5432,
        "user": "app_financialApps_prd",
        "password": "2MtcD82d8Bcdzt!12"
    },
    "uat": {
        "database": "Bluesheets",
        "host": "uat5-postgredbserver.postgres.database.azure.com",
        "port": 5432,
        "user": "app_financialApps_UAT",
        "password": "G42qs!%dsEGeff1ZT1a"
    }
}
STATIC_LOOKUP_PATH = r"\\AZPTCODNDMv\NDM$\Download"
input_files_path =  r"\\azgldbbatchjobsa.file.core.windows.net\azshares\Regulatory Operations\Blue Sheets\P3 Validation"

output_file_path = r"\\azgldbbatchjobsa.file.core.windows.net\azshares\Regulatory Operations\Blue Sheets\P3 Validation UAT Testing of New System\File Run Results\Output Files"
error_file_path = r"\\azgldbbatchjobsa.file.core.windows.net\azshares\Regulatory Operations\Blue Sheets\P3 Validation UAT Testing of New System\File Run Results\Error Files"
log_file_path = r"\\azgldbbatchjobsa.file.core.windows.net\azshares\Regulatory Operations\Blue Sheets\P3 Validation UAT Testing of New System\File Run Results\Log Files"