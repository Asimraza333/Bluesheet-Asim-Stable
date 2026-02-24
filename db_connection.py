import pyodbc
import psycopg2
from environment_variables import *

if IS_PRODUCTION:
    connection_string = f"""
        DRIVER={{{DRIVER_NAME}}};
        SERVER={SERVER_NAME};
        DATABASE={DATABASE_NAME};
        Trust_Connection=yes;
    """
else:
    connection_string = f"""
        DRIVER={{{DRIVER_NAME}}};
        SERVER={SERVER_NAME};
        DATABASE={DATABASE_NAME};
        UID={USER_NAME};  
        PWD={PASSWORD};
        Trust_Connection=yes;
    """

def get_db_connection():
    return psycopg2.connect(
        database=POSTGRES_DATABASE,
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
        host=POSTRGES_HOST,
        port=POSTRGES_PORT
    )
