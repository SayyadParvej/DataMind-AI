
import statistics
import time
from pathlib import Path

from app.analytics.duckdb_column_detector import (
    classify_parquet_columns,
)
from app.services.chat_analytics import (
    calculate_chat_answer,
    ChatAnalyticsError,
)


BENCHMARK_DIR = Path(__file__).resolve().parents[1] / "storage" / "benchmark"

DATASETS = {
    "100K": BENCHMARK_DIR / "visualization_100000.parquet",
    "1M": BENCHMARK_DIR / "visualization_1000000.parquet",
    "5M": BENCHMARK_DIR / "visualization_5000000.parquet",
}

QUESTIONS = {
    "Total sales": "What is the total sales?",
    "Average sales": "What is the average sales?",
    "Top profitable product": "Which product has the highest profit?",
    "Regional sales comparison": "Compare average sales by region.",
    "Monthly sales trend": "Show monthly sales trends.",
    "Correlation": "Show correlation between numerical columns.",
}

REPEATS = 3


def benchmark_question(question, parquet_path, column_types=None):
    timings = []
    last_result = None

    for _ in range(REPEATS):
        start = time.perf_counter()

        last_result = calculate_chat_answer(
            question,
            parquet_path,
            column_types=column_types,
        )

        timings.append(time.perf_counter() - start)

    return {
        "average": statistics.mean(timings),
        "minimum": min(timings),
        "maximum": max(timings),
        "result": last_result,
    }


def values_match(first, second, tolerance=1e-10):
    if isinstance(first, bool) or isinstance(second, bool):
        return first == second

    if isinstance(first, (int, float)) and isinstance(second, (int, float)):
        return abs(first - second) <= tolerance

    if isinstance(first, dict) and isinstance(second, dict):
        if first.keys() != second.keys():
            return False

        return all(
            values_match(first[key], second[key], tolerance)
            for key in first
        )

    if isinstance(first, list) and isinstance(second, list):
        if len(first) != len(second):
            return False

        return all(
            values_match(a, b, tolerance)
            for a, b in zip(first, second)
        )

    return first == second


def answers_match(uncached_result, cached_result):
    return (
        uncached_result.get("intent")
        == cached_result.get("intent")
        and values_match(
            uncached_result.get("data"),
            cached_result.get("data"),
        )
    )


def main():
    print("\nDATAMIND AI - CACHED VS UNCACHED CHAT BENCHMARK")
    print("=" * 85)
    print(f"Runs per question: {REPEATS}")
    print("Gemini response generation is excluded.")
    print("Classification time is excluded from cached query timings.")
    print("=" * 85)

    for dataset_name, parquet_path in DATASETS.items():

        if not parquet_path.exists():
            print(f"\nDataset missing: {parquet_path}")
            continue

        print(f"\n{'=' * 85}")
        print(f"CHAT BENCHMARK: {dataset_name} ROWS")
        print("=" * 85)

        try:
            print("Preparing cached column classifications...")
            classification_start = time.perf_counter()

            column_types = classify_parquet_columns(parquet_path)

            classification_time = (
                time.perf_counter() - classification_start
            )

            print(
                f"Classification time: {classification_time:.4f}s"
            )

        except Exception as exc:
            print(f"Classification failed: {exc}")
            continue

        print("\nWarming up both execution paths...")

        try:
            for question in QUESTIONS.values():
                calculate_chat_answer(question, parquet_path)
                calculate_chat_answer(
                    question,
                    parquet_path,
                    column_types=column_types,
                )

        except Exception as exc:
            print(f"Warm-up failed: {exc}")
            continue

        print("\nStarting measurements...\n")

        for question_name, question in QUESTIONS.items():

            try:
                uncached = benchmark_question(
                    question,
                    parquet_path,
                )

                cached = benchmark_question(
                    question,
                    parquet_path,
                    column_types=column_types,
                )

                if not answers_match(
                    uncached["result"],
                    cached["result"],
                ):
                    print(f"{question_name:<30} RESULT MISMATCH")
                    continue

                improvement = (
                    (
                        uncached["average"] - cached["average"]
                    )
                    / uncached["average"]
                    * 100
                    if uncached["average"] > 0
                    else 0
                )

                print(f"{question_name}")
                print(
                    f"  Uncached: {uncached['average']:.4f}s | "
                    f"Cached: {cached['average']:.4f}s | "
                    f"Improvement: {improvement:.1f}%"
                )

            except ChatAnalyticsError as exc:
                print(f"{question_name:<30} FAILED: {exc}")

            except Exception as exc:
                print(f"{question_name:<30} ERROR: {exc}")

        print("\n" + "-" * 85)

    print("\nBenchmark completed.")


if __name__ == "__main__":
    main()
