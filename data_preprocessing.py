
from sqlalchemy import create_engine, text

# Connect to PostgreSQL
engine = create_engine(
    "postgresql+psycopg:///cricket_analytics"
)


def inspect_dataset():

    with engine.connect() as conn:

        # Get total number of records
        result = conn.execute(text("""
            SELECT COUNT(*)
            FROM cleaned_deliveries
        """))

        total_records = result.scalar()

        print("Total records:", total_records)

        # Get column names and data types
        result = conn.execute(text("""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = 'cleaned_deliveries'
            ORDER BY ordinal_position
        """))

        print("\nDataset Columns:")

        for row in result:
            print(row.column_name, "-", row.data_type)


if __name__ == "__main__":
    inspect_dataset()
