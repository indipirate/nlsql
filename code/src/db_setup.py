import sqlite3
import logging
import time
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)

BASE_DIR = Path(__file__).resolve().parent   # folder where db_setup.py lives
DATA_DIR = BASE_DIR / "data"

schema_file = DATA_DIR / "banking_schema_sqlite.sql"
data_file = DATA_DIR / "banking_data.sql"
db_path = BASE_DIR / "bank.db"

def setup_db(db_path,
             schema_file,
             data_file):
    start_time = time.time()

    logging.info(f"Connecting to database: {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Load schema
    if Path(schema_file).exists():
        logging.info(f"Loading schema from {schema_file}...")
        with open(schema_file, "r") as f:
            schema_sql = f.read()
        cursor.executescript("BEGIN TRANSACTION;\n" +schema_sql+ "\nCOMMIT;")
        logging.info("Schema loaded successfully.")
    else:
        logging.warning(f"Schema file not found: {schema_file}")

    # Load data
    if Path(data_file).exists():
        logging.info(f"Loading data from {data_file}...")
        with open(data_file, "r") as f:
            data_sql = f.read()

        logging.info("Starting bulk insert transaction...")
        cursor.executescript("BEGIN TRANSACTION;\n" + data_sql + "\nCOMMIT;")
        logging.info("Data inserted successfully.")
    else:
        logging.warning(f"Data file not found: {data_file}")
    elapsed = time.time() - start_time
    logging.info(f"Database setup complete in {elapsed:.2f} seconds.")
    audit_conn = sqlite3.connect("audit.db")
    audit_cursor =  audit_conn.cursor()
    audit_cursor.execute("""
    CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_query TEXT,
        prompt_sent TEXT,
        sql_generated TEXT,
        timestamp TEXT
    )
    """)
    audit_conn.close()

if __name__ == "__main__":
    setup_db(db_path, schema_file, data_file)
