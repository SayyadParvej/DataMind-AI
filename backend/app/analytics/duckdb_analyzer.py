
from pathlib import Path

from app.services.dataset_store import get_or_create_dataset_profile

from app.analytics.duckdb_column_detector import classify_parquet_columns
from app.analytics.duckdb_statistics import analyze_parquet_numerical_columns
from app.analytics.duckdb_outliers import detect_parquet_outliers
from app.analytics.duckdb_correlation import analyze_parquet_correlations
from app.analytics.duckdb_distributions import analyze_parquet_distributions
from app.analytics.duckdb_datetime import analyze_parquet_datetime_columns
from app.analytics.duckdb_business_metrics import analyze_parquet_business_metrics


def generate_duckdb_findings(
    column_types: dict,
    profile: dict,
    outliers: dict,
    correlations: dict,
) -> list:
    """Generate findings using DuckDB analysis results."""

    findings = []

    for column in profile.get("columns", []):
        missing_count = column.get("missing_count", 0)
        missing_percentage = column.get("missing_percentage", 0)

        if missing_count > 0:
            findings.append({
                "type": "data_quality",
                "severity": (
                    "high" if missing_percentage >= 30 else "medium"
                ),
                "message": (
                    f"{column['column_name']} contains "
                    f"{missing_count} missing values "
                    f"({missing_percentage:.2f}%)."
                ),
            })

    for column, result in outliers.items():
        if result["outlier_count"] > 0:
            findings.append({
                "type": "outlier",
                "severity": "medium",
                "message": (
                    f"{column} contains "
                    f"{result['outlier_count']} potential outliers."
                ),
            })

    for relationship in correlations.get("strong_relationships", []):
        findings.append({
            "type": "correlation",
            "severity": "info",
            "message": (
                f"{relationship['column_1']} and "
                f"{relationship['column_2']} show a "
                f"{relationship['relationship']} correlation "
                f"(Pearson: {relationship['pearson']:.2f})."
            ),
        })

    for column in column_types.get("high_cardinality", []):
        findings.append({
            "type": "column_quality",
            "severity": "info",
            "message": (
                f"{column} has high cardinality and may require "
                "special visualization handling."
            ),
        })

    return findings


def analyze_parquet_dataset(
    parquet_path: str | Path,
    column_types: dict | None = None,
    dataset_id: str | None = None,
) -> dict:
    """
    Analyze a Parquet dataset directly with DuckDB.

    Reuses cached column classifications and dataset profiles
    whenever they are available.
    """

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError(
            "Dataset Parquet file was not found."
        )

    # 1. Dataset profiling
    if dataset_id is not None:
        profile = get_or_create_dataset_profile(
            dataset_id,
            parquet_path,
        )
    else:
        from app.services.duckdb_profiling import (
            profile_parquet_dataset,
        )

        profile = profile_parquet_dataset(parquet_path)

    overview = profile["overview"]

    if overview["total_rows"] == 0:
        raise ValueError("Cannot analyze an empty dataset.")

    # 2. Column classification
    if column_types is None:
        column_types = classify_parquet_columns(parquet_path)

    if not isinstance(column_types, dict):
        raise ValueError("Dataset column classifications are invalid.")

    required_categories = (
        "numerical",
        "categorical",
        "datetime",
        "boolean",
        "identifier",
        "high_cardinality",
    )

    for category in required_categories:
        if not isinstance(column_types.get(category), list):
            raise ValueError(
                f"Dataset column classification is missing: {category}."
            )

    numerical_columns = column_types["numerical"]
    categorical_columns = column_types["categorical"]
    datetime_columns = column_types["datetime"]
    boolean_columns = column_types["boolean"]

    # 3. Numerical statistics
    statistics = analyze_parquet_numerical_columns(
        parquet_path,
        numerical_columns,
    )

    # 4. Outlier detection
    outliers = detect_parquet_outliers(
        parquet_path,
        numerical_columns,
    )

    # 5. Correlations
    correlations = analyze_parquet_correlations(
        parquet_path,
        numerical_columns,
    )

    # 6. Distributions
    distributions = analyze_parquet_distributions(
        parquet_path,
        numerical_columns,
        categorical_columns + boolean_columns,
    )

    # 7. Datetime analysis
    datetime_analysis = analyze_parquet_datetime_columns(
        parquet_path,
        datetime_columns,
    )

    # 8. Business metrics
    business_metrics = analyze_parquet_business_metrics(
        parquet_path,
        column_types,
    )

    # 9. Findings
    findings = generate_duckdb_findings(
        column_types,
        profile,
        outliers,
        correlations,
    )

    return {
        "dataset_summary": {
            "total_rows": int(overview["total_rows"]),
            "total_columns": int(overview["total_columns"]),
            "duplicate_rows": int(overview["duplicate_rows"]),
            "missing_values": int(
                overview["total_missing_values"]
            ),
        },
        "column_types": column_types,
        "statistics": statistics,
        "outliers": outliers,
        "correlations": correlations,
        "distributions": distributions,
        "datetime_analysis": datetime_analysis,
        "business_metrics": business_metrics,
        "findings": findings,
    }
