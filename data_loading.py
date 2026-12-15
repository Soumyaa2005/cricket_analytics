
import csv
import time
from pathlib import Path

from sqlalchemy import create_engine, MetaData, Table, insert


# CSV file location
CSV_FILE = Path(__file__).with_name("ball_by_ball.csv")

# Database connection
engine = create_engine(
    "postgresql+psycopg:///cricket_analytics"
)

BATCH_SIZE = 5000

start = time.time()
total_records = 0


with engine.begin() as conn:

    # Create a separate demonstration table
    conn.exec_driver_sql("""
        CREATE TABLE IF NOT EXISTS demo_sqlalchemy
        (LIKE raw_deliveries INCLUDING ALL)
    """)

    conn.exec_driver_sql("TRUNCATE TABLE demo_sqlalchemy")

    metadata = MetaData()

    target_table = Table(
        "demo_sqlalchemy",
        metadata,
        autoload_with=conn
    )

    insert_statement = insert(target_table)

    with open(CSV_FILE, "r", encoding="utf-8", newline="") as file:

        reader = csv.DictReader(file)
        batch = []

        for row in reader:

            row = {
                key: value if value != "" else None
                for key, value in row.items()
            }

            batch.append(row)

            if len(batch) == BATCH_SIZE:
                conn.execute(insert_statement, batch)

                total_records += len(batch)
                batch.clear()

        if batch:
            conn.execute(insert_statement, batch)
            total_records += len(batch)


elapsed = time.time() - start

print("Data loading completed!")
print("Total records loaded:", total_records)
print("Time taken:", round(elapsed, 2), "seconds")

engine.dispose()

