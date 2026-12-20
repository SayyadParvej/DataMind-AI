import time
from pathlib import Path

import duckdb

from app.visualization.duckdb_chart_selector import (
    generate_parquet_chart_recommendations,
)

from app.visualization.duckdb_chart_builder import (
    build_parquet_chart_config,
)


BACKEND_DIR = Path(__file__).resolve().parents[1]
BENCHMARK_DIR = BACKEND_DIR / "storage" / "benchmark"
BENCHMARK_DIR.mkdir(parents=True, exist_ok=True)

ROW_COUNTS = [
    100_000,
    1_000_000,
    5_000_000,
]


def create_benchmark_dataset(row_count: int) -> Path:
    """Generate a synthetic sales dataset directly into Parquet."""

    parquet_path = BENCHMARK_DIR / f"visualization_{row_count}.parquet"

    connection = duckdb.connect(":memory:")

    try:
        output_path = str(parquet_path).replace("'", "''")

        query = f"""
            COPY (
                SELECT
                    CAST(
                        DATE '2024-01-01'
                        + CAST(i % 365 AS INTEGER)
                        AS TIMESTAMP
                    ) AS Date,

                    ROUND(
                        100 + (i % 10000) * 1.25 + (i % 17),
                        2
                    ) AS Sales,

                    ROUND(
                        20 + (i % 1000) * 0.15,
                        2
                    ) AS Profit,

                    CAST(1 + (i % 20) AS INTEGER) AS Quantity,

                    CASE
                        WHEN i % 3 = 0 THEN 'Laptop'
                        WHEN i % 3 = 1 THEN 'Mobile'
                        ELSE 'Tablet'
                    END AS Product,

                    CASE
                        WHEN i % 4 = 0 THEN 'North'
                        WHEN i % 4 = 1 THEN 'South'
                        WHEN i % 4 = 2 THEN 'East'
                        ELSE 'West'
                    END AS Region

                FROM range({row_count}) AS dataset(i)
            )
            TO '{output_path}'
            (FORMAT PARQUET)
        """

        connection.execute(query)

        return parquet_path

    finally:
        connection.close()


def benchmark_dataset(row_count: int):
    print("\n" + "=" * 65)
    print(f"VISUALIZATION BENCHMARK: {row_count:,} ROWS")
    print("=" * 65)

    start = time.perf_counter()

    parquet_path = create_benchmark_dataset(row_count)

    dataset_time = time.perf_counter() - start

    print(f"Parquet creation: {dataset_time:.3f} seconds")

    # Benchmark recommendations
    start = time.perf_counter()

    recommendations = generate_parquet_chart_recommendations(
        parquet_path
    )

    recommendation_time = time.perf_counter() - start

    print(
        f"Recommendation generation: "
        f"{recommendation_time:.3f} seconds"
    )

    print(f"Total recommendations: {len(recommendations)}")

    # Benchmark chart generation
    start = time.perf_counter()

    generated = 0
    failed = 0

    for recommendation in recommendations:
        try:
            build_parquet_chart_config(
                parquet_path,
                recommendation,
            )
            generated += 1

        except Exception as exc:
            failed += 1

            print(
                f"FAILED: {recommendation['title']} - {exc}"
            )

    chart_time = time.perf_counter() - start

    print(f"Chart generation: {chart_time:.3f} seconds")
    print(f"Successfully generated: {generated}")
    print(f"Failed charts: {failed}")

    print("-" * 65)

    return {
        "rows": row_count,
        "dataset_creation": dataset_time,
        "recommendations": recommendation_time,
        "chart_generation": chart_time,
        "generated": generated,
        "failed": failed,
    }


def main():
    print("\nDATAMIND AI - DUCKDB VISUALIZATION BENCHMARK")
    print("=" * 65)

    results = []

    for row_count in ROW_COUNTS:
        results.append(benchmark_dataset(row_count))

    print("\n\nFINAL BENCHMARK SUMMARY")
    print("=" * 90)

    print(
        f"{'Rows':<15}"
        f"{'Creation':<15}"
        f"{'Recommendations':<20}"
        f"{'Charts':<15}"
        f"{'Generated':<12}"
        f"{'Failed':<10}"
    )

    print("-" * 90)

    for result in results:
        print(
            f"{result['rows']:<15,}"
            f"{result['dataset_creation']:<15.3f}"
            f"{result['recommendations']:<20.3f}"
            f"{result['chart_generation']:<15.3f}"
            f"{result['generated']:<12}"
            f"{result['failed']:<10}"
        )

    print("\nBENCHMARK COMPLETED")


if __name__ == "__main__":
    main()
