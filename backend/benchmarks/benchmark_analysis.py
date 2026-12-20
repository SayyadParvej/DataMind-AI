import time
from pathlib import Path

from app.analytics.duckdb_analyzer import analyze_parquet_dataset


BACKEND_DIR = Path(__file__).resolve().parents[1]
BENCHMARK_DIR = BACKEND_DIR / "storage" / "benchmark"

ROW_COUNTS = [
    100_000,
    1_000_000,
    5_000_000,
]


def benchmark_analysis(row_count: int):
    parquet_path = (
        BENCHMARK_DIR / f"visualization_{row_count}.parquet"
    )

    if not parquet_path.exists():
        print(f"\nDataset not found: {parquet_path}")
        return None

    print("\n" + "=" * 65)
    print(f"ANALYSIS BENCHMARK: {row_count:,} ROWS")
    print("=" * 65)

    start = time.perf_counter()

    try:
        result = analyze_parquet_dataset(parquet_path)

        elapsed = time.perf_counter() - start

        summary = result.get("dataset_summary", {})
        column_types = result.get("column_types", {})

        print(f"Total analysis time: {elapsed:.3f} seconds")
        print(f"Rows analyzed: {summary.get('total_rows', 'N/A')}")
        print(
            f"Columns analyzed: "
            f"{summary.get('total_columns', 'N/A')}"
        )
        print(
            f"Numerical columns: "
            f"{len(column_types.get('numerical', []))}"
        )
        print(
            f"Categorical columns: "
            f"{len(column_types.get('categorical', []))}"
        )
        print(
            f"Datetime columns: "
            f"{len(column_types.get('datetime', []))}"
        )
        print(
            f"Outlier results: "
            f"{len(result.get('outliers', {}))}"
        )
        print(
            f"Findings generated: "
            f"{len(result.get('findings', []))}"
        )

        print("Analysis status: SUCCESS")

        return {
            "rows": row_count,
            "time": elapsed,
            "status": "SUCCESS",
        }

    except Exception as exc:
        elapsed = time.perf_counter() - start

        print(f"Analysis failed: {exc}")
        print(f"Time before failure: {elapsed:.3f} seconds")

        return {
            "rows": row_count,
            "time": elapsed,
            "status": "FAILED",
        }


def main():
    print("\nDATAMIND AI - DUCKDB ANALYSIS BENCHMARK")
    print("=" * 65)

    results = []

    for row_count in ROW_COUNTS:
        result = benchmark_analysis(row_count)

        if result is not None:
            results.append(result)

    print("\n\nFINAL ANALYSIS BENCHMARK SUMMARY")
    print("=" * 65)

    print(
        f"{'Rows':<18}"
        f"{'Analysis Time':<20}"
        f"{'Status':<15}"
    )

    print("-" * 65)

    for result in results:
        print(
            f"{result['rows']:<18,}"
            f"{result['time']:<20.3f}"
            f"{result['status']:<15}"
        )

    print("\nBENCHMARK COMPLETED")


if __name__ == "__main__":
    main()
