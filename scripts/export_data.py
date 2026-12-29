import psycopg2
import csv
from pathlib import Path
from getpass import getpass

# Project directories
ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql"
DATA_DIR = ROOT / "data"

DATA_DIR.mkdir(exist_ok=True)

# Connect to PostgreSQL
conn = psycopg2.connect(
    dbname="csc343h-ranacha1",
    user="ranacha1",
    password=""
)

cursor = conn.cursor()

# Map SQL queries to their output files
queries = {
    "q1.sql": "club_performance.csv",
    "q2.sql": "player_performance.csv",
    "q3.sql": "seasonal_performance.csv"
}

try:
    for sql_file, csv_file in queries.items():

        # Read the SQL file
        query = (SQL_DIR / sql_file).read_text(encoding="utf-8")

        # Execute the SQL
        cursor.execute(query)

        # Retrieve query results
        rows = cursor.fetchall()

        # Retrieve column names
        columns = [desc[0] for desc in cursor.description]

        # Write results to CSV
        with open(DATA_DIR / csv_file, "w",
                  newline="", encoding="utf-8") as file:

            writer = csv.writer(file)

            writer.writerow(columns)
            writer.writerows(rows)

        print(f"Exported {len(rows)} rows to {csv_file}")

finally:
    conn.rollback()
    cursor.close()
    conn.close()