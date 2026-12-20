
import re
from typing import Optional


MAX_QUESTION_LENGTH = 500
MAX_TOP_N = 20


class QuestionUnderstandingError(ValueError):
    """Raised when a dataset question cannot be understood safely."""


def normalize_text(value: str) -> str:
    return re.sub(
        r"[^a-z0-9]+",
        " ",
        str(value).lower(),
    ).strip()


def _contains_phrase(text: str, phrase: str) -> bool:
    normalized_phrase = normalize_text(phrase)

    if not normalized_phrase:
        return False

    return bool(
        re.search(
            rf"\b{re.escape(normalized_phrase)}\b",
            text,
        )
    )


def _validate_metadata(
    columns: list,
    column_types: dict,
    row_count: int,
) -> None:
    if not isinstance(columns, list) or not columns:
        raise QuestionUnderstandingError(
            "The dataset has no available columns."
        )

    if any(
        not isinstance(column, str) or not column.strip()
        for column in columns
    ):
        raise QuestionUnderstandingError(
            "The dataset contains invalid column metadata."
        )

    if len(set(columns)) != len(columns):
        raise QuestionUnderstandingError(
            "The dataset contains duplicate column names. "
            "Please correct the column names and upload it again."
        )

    if (
        isinstance(row_count, bool)
        or not isinstance(row_count, int)
        or row_count <= 0
    ):
        raise QuestionUnderstandingError(
            "The dataset is empty or unavailable."
        )

    if not isinstance(column_types, dict):
        raise QuestionUnderstandingError(
            "Dataset column metadata is invalid."
        )

    for category in ("numerical", "datetime", "categorical"):
        values = column_types.get(category, [])

        if not isinstance(values, list):
            raise QuestionUnderstandingError(
                "Dataset column classification is invalid."
            )

        if any(
            not isinstance(column, str)
            or column not in columns
            for column in values
        ):
            raise QuestionUnderstandingError(
                "Dataset column classification contains invalid columns."
            )


def find_column_in_question(
    question: str,
    columns: list,
) -> Optional[str]:

    normalized_question = normalize_text(question)

    matches = []

    for column in columns:
        normalized_column = normalize_text(column)

        if not normalized_column:
            continue

        pattern = rf"\b{re.escape(normalized_column)}\b"

        if re.search(pattern, normalized_question):
            matches.append((len(normalized_column), column))

    if not matches:
        return None

    matches.sort(
        key=lambda item: item[0],
        reverse=True,
    )

    longest_length = matches[0][0]

    best_matches = [
        column
        for length, column in matches
        if length == longest_length
    ]

    if len(best_matches) > 1:
        return None

    return best_matches[0]


def detect_metric(
    question: str,
    numerical_columns: list,
) -> Optional[str]:

    matching_column = find_column_in_question(
        question,
        numerical_columns,
    )

    if matching_column is not None:
        return matching_column

    metric_aliases = {
        "sales": [
            "sales",
            "sale",
            "revenue",
            "turnover",
            "sales amount",
            "sales value",
            "total sales",
        ],
        "profit": [
            "profit",
            "profits",
            "profitable",
            "profitability",
            "net profit",
            "gross profit",
            "earnings",
        ],
        "quantity": [
            "quantity",
            "qty",
            "units",
            "units sold",
            "number of units",
        ],
    }

    normalized_question = normalize_text(question)

    for metric, aliases in metric_aliases.items():

        alias_matched = any(
            _contains_phrase(normalized_question, alias)
            for alias in aliases
        )

        if not alias_matched:
            continue

        candidates = []

        for column in numerical_columns:
            normalized_column = normalize_text(column)

            if (
                normalized_column == metric
                or normalized_column.endswith(" " + metric)
            ):
                candidates.append(column)

        if len(candidates) == 1:
            return candidates[0]

        if len(candidates) > 1:
            return None

    return None


def detect_group_column(
    question: str,
    columns: list,
    column_types: dict,
) -> Optional[str]:

    numerical_columns = set(
        column_types.get("numerical", [])
    )

    non_numerical_columns = [
        column
        for column in columns
        if column not in numerical_columns
    ]

    matching_column = find_column_in_question(
        question,
        non_numerical_columns,
    )

    if matching_column is not None:
        return matching_column

    normalized_question = normalize_text(question)

    group_aliases = {
        "product": [
            "product",
            "products",
            "item",
            "items",
            "product category",
        ],
        "region": [
            "region",
            "regions",
            "area",
            "territory",
            "location",
            "state",
            "city",
        ],
        "date": [
            "date",
            "day",
            "daily",
            "month",
            "monthly",
            "year",
            "yearly",
        ],
    }

    datetime_columns = set(
        column_types.get("datetime", [])
    )

    date_name_hints = [
        "date",
        "time",
        "timestamp",
        "created at",
        "order date",
        "sales date",
        "transaction date",
    ]

    for group_type, aliases in group_aliases.items():

        if not any(
            _contains_phrase(normalized_question, alias)
            for alias in aliases
        ):
            continue

        candidates = []

        for column in columns:
            normalized_column = normalize_text(column)

            if normalized_column == group_type:
                candidates.append(column)

            elif group_type == "date":
                if (
                    column in datetime_columns
                    or any(
                        hint in normalized_column
                        for hint in date_name_hints
                    )
                ):
                    candidates.append(column)

        if len(candidates) == 1:
            return candidates[0]

        if len(candidates) > 1:
            return None

    return None


def understand_question(
    question: str,
    columns: list,
    column_types: dict,
    row_count: int,
) -> dict:
    """Understand a dataset question using validated Parquet metadata."""

    if not isinstance(question, str):
        raise QuestionUnderstandingError(
            "Please enter a valid question."
        )

    question = question.strip()

    if not question:
        raise QuestionUnderstandingError(
            "Please enter a valid question."
        )

    if len(question) > MAX_QUESTION_LENGTH:
        raise QuestionUnderstandingError(
            "Question must not exceed 500 characters."
        )

    _validate_metadata(
        columns,
        column_types,
        row_count,
    )

    normalized_question = normalize_text(question)
    words = normalized_question.split()

    numerical_columns = column_types.get("numerical", [])

    metric_column = detect_metric(
        question,
        numerical_columns,
    )

    group_column = detect_group_column(
        question,
        columns,
        column_types,
    )

    result = {
        "question": question,
        "intent": "unsupported",
        "metric_column": metric_column,
        "group_column": group_column,
        "top_n": 5,
        "aggregation": "sum",
        "time_granularity": "daily",
    }

    # Detect ranking size.
    number_match = re.search(
        r"\b(?:top|bottom)\s+(\d+)\b",
        normalized_question,
    )

    if number_match:
        requested_top_n = int(number_match.group(1))

        if requested_top_n < 1 or requested_top_n > MAX_TOP_N:
            raise QuestionUnderstandingError(
                "Ranking size must be between 1 and 20."
            )

        result["top_n"] = requested_top_n

    # Detect aggregation.
    if any(
        word in words
        for word in ["average", "mean", "avg"]
    ):
        result["aggregation"] = "mean"

    # Detect time granularity.
    if any(
        word in words
        for word in ["monthly", "month"]
    ):
        result["time_granularity"] = "monthly"

    elif any(
        word in words
        for word in ["yearly", "year", "annually"]
    ):
        result["time_granularity"] = "yearly"

    # Priority 1: Dataset quality questions.
    if any(
        phrase in normalized_question
        for phrase in [
            "missing values",
            "missing data",
            "null values",
            "empty values",
            "missing records",
        ]
    ):
        result["intent"] = "missing_values"

    elif any(
        phrase in normalized_question
        for phrase in [
            "duplicate rows",
            "duplicate records",
            "duplicates",
        ]
    ):
        result["intent"] = "duplicates"

    # Priority 2: Correlation.
    elif (
        "correlation" in normalized_question
        or "relationship between" in normalized_question
    ):
        result["intent"] = "correlation"

    # Priority 3: Dataset overview.
    elif any(
        phrase in normalized_question
        for phrase in [
            "summarize",
            "summary",
            "describe dataset",
            "overview",
            "dataset information",
            "tell me about this dataset",
        ]
    ):
        result["intent"] = "summary"

    # Priority 4: Row count.
    elif any(
        phrase in normalized_question
        for phrase in [
            "how many rows",
            "number of rows",
            "record count",
            "row count",
        ]
    ):
        result["intent"] = "row_count"

    # Priority 5: Rankings.
    elif any(
        word in words
        for word in ["top", "highest", "best", "most"]
    ):
        if not metric_column or not group_column:
            raise QuestionUnderstandingError(
                "For rankings, specify a numerical metric "
                "and a category, such as 'top 5 products by sales'."
            )

        result["intent"] = "top_n"

    elif any(
        word in words
        for word in ["bottom", "lowest", "worst", "least"]
    ):
        if not metric_column or not group_column:
            raise QuestionUnderstandingError(
                "For rankings, specify a numerical metric "
                "and a category, such as 'bottom 5 products by sales'."
            )

        result["intent"] = "bottom_n"

    # Priority 6: Explicit time trends.
    elif (
        any(
            word in words
            for word in ["trend", "trends"]
        )
        or any(
            phrase in normalized_question
            for phrase in [
                "over time",
                "by month",
                "by year",
                "by day",
                "across months",
                "across years",
            ]
        )
    ):
        if not metric_column:
            raise QuestionUnderstandingError(
                "Please specify a numerical metric for the trend."
            )

        result["intent"] = "trend"

    # Priority 7: Grouped calculations.
    elif group_column is not None and metric_column is not None:

        grouping_words = [
            "compare",
            "comparison",
            "by",
            "across",
            "group",
            "per",
            "each",
        ]

        if any(word in words for word in grouping_words):
            result["intent"] = "group_by"

    # Priority 8: Single-column calculations.
    elif metric_column is not None:

        if any(
            word in words
            for word in ["median"]
        ):
            result["intent"] = "median"

        elif any(
            word in words
            for word in ["maximum", "max"]
        ):
            result["intent"] = "maximum"

        elif any(
            word in words
            for word in ["minimum", "min"]
        ):
            result["intent"] = "minimum"

        elif result["aggregation"] == "mean":
            result["intent"] = "average"

        elif any(
            word in words
            for word in ["total", "sum", "overall"]
        ):
            result["intent"] = "sum"

    return result
