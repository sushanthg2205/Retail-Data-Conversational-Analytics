
import csv
import re
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]

SQL_FILE = ROOT / "athena" / "queries" / "retail_analytics.sql"
OUTPUT_DIR = ROOT / "data" / "analytics"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_queries():

    sql_text = SQL_FILE.read_text(encoding="utf-8")

    # Remove SQL comments.
    sql_text = re.sub(
        r"--.*?$",
        "",
        sql_text,
        flags=re.MULTILINE
    )

    # Split the SQL file into individual queries.
    queries = [
        query.strip()
        for query in sql_text.split(";")
        if query.strip()
    ]

    return queries


def main():

    print("=" * 65)
    print("RETAIL BUSINESS SQL ANALYTICS")
    print("=" * 65)

    if not SQL_FILE.exists():
        raise FileNotFoundError(
            f"SQL file not found: {SQL_FILE}"
        )

    queries = load_queries()

    print(f"\nTotal SQL queries: {len(queries)}")

    connection = duckdb.connect(database=":memory:")

    successful = 0
    failed = 0

    try:

        for index, query in enumerate(queries, start=1):

            print("\n" + "=" * 65)
            print(f"QUERY {index}")
            print("=" * 65)

            try:

                result = connection.execute(query)

                dataframe = result.fetchdf()

                output_file = (
                    OUTPUT_DIR /
                    f"query_{index:02d}_results.csv"
                )

                dataframe.to_csv(
                    output_file,
                    index=False,
                    quoting=csv.QUOTE_MINIMAL
                )

                print(f"Rows returned: {len(dataframe)}")
                print(f"Columns: {list(dataframe.columns)}")
                print("\nSample results:")

                if dataframe.empty:
                    print("No records returned.")
                else:
                    print(
                        dataframe.head(5).to_string(
                            index=False
                        )
                    )

                print(f"\nCSV saved: {output_file}")

                successful += 1

            except (RuntimeError, ValueError, OSError) as error:

                print(f"QUERY FAILED: {error}")
                failed += 1

    finally:

        connection.close()

    print("\n" + "=" * 65)
    print("ANALYTICS EXECUTION SUMMARY")
    print("=" * 65)

    print(f"Total queries: {len(queries)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")

    print(f"\nResults directory: {OUTPUT_DIR}")

    if failed > 0:
        raise SystemExit(1)

    print("\nALL ANALYTICS QUERIES EXECUTED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
