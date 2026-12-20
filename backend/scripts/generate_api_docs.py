import json
from pathlib import Path

from app.main import app


BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent
DOCS_DIR = PROJECT_DIR / "docs"

DOCS_DIR.mkdir(parents=True, exist_ok=True)

HTTP_METHODS = {
    "get",
    "post",
    "put",
    "patch",
    "delete",
}

PUBLIC_ENDPOINTS = {
    ("GET", "/"),
    ("GET", "/health"),
    ("GET", "/health/live"),
    ("GET", "/api/v1/auth/status"),
    ("POST", "/api/v1/auth/login"),
}

SCHEMA_EXAMPLES = {
    "LoginRequest": {
        "password": "your_workspace_password",
    },
    "ChatRequest": {
        "question": "What is the total sales?",
    },
    "CleaningRequest": {
        "remove_duplicates": True,
        "remove_missing_rows": False,
        "missing_values": [
            {
                "column": "Sales",
                "strategy": "median",
            }
        ],
        "outlier_rules": [
            {
                "column": "Profit",
                "action": "cap",
                "method": "iqr",
                "multiplier": 1.5,
            }
        ],
    },
    "TransformationRequest": {
        "type_conversions": [
            {
                "column": "Sales",
                "target_type": "double",
            }
        ],
        "text_transformations": [
            {
                "column": "Product",
                "operations": [
                    "trim",
                    "uppercase",
                ],
            }
        ],
        "date_extractions": [
            {
                "source_column": "Date",
                "new_column": "Year",
                "part": "year",
            }
        ],
        "derived_columns": [
            {
                "new_column": "MarginRatio",
                "operation": "divide",
                "columns": [
                    "Profit",
                    "Sales",
                ],
            }
        ],
    },
    "ReportGenerationRequest": {
        "format": "pdf",
        "include_ai_insights": True,
        "include_recommendations": True,
        "include_data_quality": True,
        "include_statistics": True,
        "include_business_metrics": True,
    },
}


def escape_table(value):
    """Escape Markdown table content."""

    return (
        str(value)
        .replace("|", "\\|")
        .replace("\n", " ")
    )


def describe_type(schema):
    """Convert an OpenAPI schema into a readable type."""

    if "$ref" in schema:
        return schema["$ref"].split("/")[-1]

    if "anyOf" in schema:
        return " / ".join(
            describe_type(item)
            for item in schema["anyOf"]
        )

    if "oneOf" in schema:
        return " / ".join(
            describe_type(item)
            for item in schema["oneOf"]
        )

    if "allOf" in schema:
        return " + ".join(
            describe_type(item)
            for item in schema["allOf"]
        )

    schema_type = schema.get("type", "any")

    if schema_type == "array":
        item_type = describe_type(
            schema.get("items", {})
        )

        return f"array of {item_type}"

    if isinstance(schema_type, list):
        return " / ".join(schema_type)

    return schema_type


def describe_constraints(schema):
    """Extract field constraints and allowed values."""

    constraints = []

    if "enum" in schema:
        values = ", ".join(
            str(value)
            for value in schema["enum"]
        )

        constraints.append(
            f"Allowed: {values}"
        )

    if "const" in schema:
        constraints.append(
            f"Fixed value: {schema['const']}"
        )

    constraint_labels = {
        "minLength": "Minimum length",
        "maxLength": "Maximum length",
        "minimum": "Minimum",
        "maximum": "Maximum",
        "minItems": "Minimum items",
        "maxItems": "Maximum items",
        "pattern": "Pattern",
        "format": "Format",
    }

    for key, label in constraint_labels.items():

        if key in schema:
            constraints.append(
                f"{label}: {schema[key]}"
            )

    if "items" in schema:

        item_constraints = describe_constraints(
            schema["items"]
        )

        if item_constraints != "-":
            constraints.append(
                f"Items: {item_constraints}"
            )

    for key in ("anyOf", "oneOf"):

        for item in schema.get(key, []):

            item_constraints = describe_constraints(item)

            if item_constraints != "-":
                constraints.append(
                    f"{describe_type(item)}: "
                    f"{item_constraints}"
                )

    if "description" in schema:
        constraints.append(
            schema["description"]
        )

    return "; ".join(constraints) or "-"


def get_authentication(method, path):
    """Describe authentication enforced by middleware."""

    if (method, path) in PUBLIC_ENDPOINTS:
        return "Public"

    if (
        method == "GET"
        and path == "/api/v1/auth/session"
    ):
        return "Bearer token when authentication is enabled"

    return "Bearer token when authentication is enabled"


def get_endpoint_group(path):
    """Group endpoints into documentation sections."""

    if path.startswith("/api/v1/auth"):
        return "Authentication"

    if "/visualizations" in path:
        return "Visualizations"

    if "/analysis" in path:
        return "Automated Analysis"

    if "/insights" in path:
        return "AI Insights"

    if "/chat" in path:
        return "Data Chat"

    if "/quality" in path:
        return "Data Quality"

    if "/cleaning" in path:
        return "Data Cleaning"

    if "/transformations" in path:
        return "Data Transformations"

    if "/reports" in path:
        return "Reports"

    if path.startswith("/api/v1/datasets"):
        return "Dataset Management"

    return "Application and Health"


def append_json_example(lines, value):

    lines.extend([
        "```json",
        json.dumps(
            value,
            indent=2,
            ensure_ascii=False,
        ),
        "```",
        "",
    ])


def append_parameters(lines, parameters):

    if not parameters:
        return

    lines.extend([
        "**Parameters**",
        "",
        "| Name | Location | Required | Type | Constraints |",
        "|---|---|---|---|---|",
    ])

    for parameter in parameters:

        schema = parameter.get("schema", {})

        values = [
            parameter.get("name", "-"),
            parameter.get("in", "-"),
            "Yes" if parameter.get("required") else "No",
            describe_type(schema),
            describe_constraints(schema),
        ]

        lines.append(
            "| "
            + " | ".join(
                escape_table(value)
                for value in values
            )
            + " |"
        )

    lines.append("")


def append_request_body(lines, request_body):

    if not request_body:
        return

    lines.extend([
        "**Request body**",
        "",
        "Required: "
        + (
            "Yes"
            if request_body.get("required")
            else "No"
        ),
        "",
    ])

    for content_type, content in (
        request_body.get("content", {}).items()
    ):

        schema = content.get("schema", {})

        lines.extend([
            f"- Content type: `{content_type}`",
            f"- Schema: `{describe_type(schema)}`",
            "",
        ])

        schema_name = (
            schema.get("$ref", "")
            .split("/")[-1]
        )

        if schema_name in SCHEMA_EXAMPLES:

            append_json_example(
                lines,
                SCHEMA_EXAMPLES[schema_name],
            )

        if content_type == "multipart/form-data":

            lines.extend([
                "Example upload:",
                "",
                "```bash",
                'curl -X POST '
                '"http://127.0.0.1:8000/api/v1/datasets/upload" '
                '\\',
                '  -H "Authorization: Bearer YOUR_TOKEN" \\',
                '  -F "file=@sample_data/sales.csv"',
                "```",
                "",
            ])


def append_responses(lines, responses, path):

    lines.extend([
        "**OpenAPI response declarations**",
        "",
        "| Status | Description |",
        "|---|---|",
    ])

    for status, response in responses.items():

        description = response.get(
            "description",
            "-",
        )

        lines.append(
            f"| {status} | "
            f"{escape_table(description)} |"
        )

    lines.append("")

    if path.endswith("/download"):

        lines.extend([
            "The runtime response is a downloadable "
            "PDF or Excel file.",
            "",
        ])


def append_schema(lines, name, schema):

    lines.extend([
        f"### {name}",
        "",
    ])

    description = schema.get("description")

    if description:
        lines.extend([
            description,
            "",
        ])

    required = set(
        schema.get("required", [])
    )

    properties = schema.get("properties", {})

    if not properties:

        lines.extend([
            f"Type: `{describe_type(schema)}`",
            "",
        ])

        return

    lines.extend([
        "| Field | Type | Required | Default | Constraints |",
        "|---|---|---|---|---|",
    ])

    for field_name, field_schema in properties.items():

        default = "-"

        if "default" in field_schema:

            default = json.dumps(
                field_schema["default"],
                ensure_ascii=False,
            )

        values = [
            field_name,
            describe_type(field_schema),
            "Yes" if field_name in required else "No",
            default,
            describe_constraints(field_schema),
        ]

        lines.append(
            "| "
            + " | ".join(
                escape_table(value)
                for value in values
            )
            + " |"
        )

    lines.append("")

    if schema.get("additionalProperties") is False:

        lines.extend([
            "Additional properties are not allowed.",
            "",
        ])

    if name in SCHEMA_EXAMPLES:

        lines.extend([
            "**Example**",
            "",
        ])

        append_json_example(
            lines,
            SCHEMA_EXAMPLES[name],
        )


def generate_documentation():

    specification = app.openapi()

    info = specification.get("info", {})

    groups = {}

    endpoint_count = 0

    for path, methods in (
        specification.get("paths", {}).items()
    ):

        for method, operation in methods.items():

            if method.lower() not in HTTP_METHODS:
                continue

            group = get_endpoint_group(path)

            groups.setdefault(group, []).append(
                (
                    method.upper(),
                    path,
                    operation,
                )
            )

            endpoint_count += 1

    lines = [
        "# DataMind AI — API Reference",
        "",
        f"Version: {info.get('version', '1.0.0')}",
        "",
        "This reference is generated from the FastAPI "
        "OpenAPI specification and supplemented with "
        "application-specific operational notes.",
        "",
        "## Base URL",
        "",
        "Local backend:",
        "",
        "```text",
        "http://127.0.0.1:8000",
        "```",
        "",
        "API prefix: `/api/v1`",
        "",
        "Development documentation: `/docs`",
        "",
        "Development OpenAPI specification: `/openapi.json`",
        "",
        "Interactive API documentation is disabled "
        "in production.",
        "",
        "## Authentication",
        "",
        "Protected endpoints require a bearer token "
        "when workspace authentication is enabled.",
        "",
        "```http",
        "Authorization: Bearer YOUR_ACCESS_TOKEN",
        "```",
        "",
        "Authentication is mandatory in production.",
        "",
        "The application uses a single protected workspace "
        "rather than individual user accounts.",
        "",
        "## Content Types",
        "",
        "| Operation | Content type |",
        "|---|---|",
        "| Standard JSON request | application/json |",
        "| Dataset upload | multipart/form-data |",
        "| PDF download | application/pdf |",
        "| Excel download | application/vnd.openxmlformats-officedocument.spreadsheetml.sheet |",
        "",
        "## Endpoint Overview",
        "",
        f"Total documented operations: **{endpoint_count}**",
        "",
        "| Method | Endpoint | Module |",
        "|---|---|---|",
    ]

    for group, endpoints in groups.items():

        for method, path, operation in endpoints:

            lines.append(
                f"| {method} | `{path}` | {group} |"
            )

    lines.extend([
        "",
        "## Endpoint Details",
        "",
    ])

    for group, endpoints in groups.items():

        lines.extend([
            f"### {group}",
            "",
        ])

        for method, path, operation in endpoints:

            summary = operation.get(
                "summary",
                f"{method} {path}",
            )

            lines.extend([
                f"#### {summary}",
                "",
                f"`{method} {path}`",
                "",
                "**Authentication:** "
                + get_authentication(method, path),
                "",
            ])

            description = operation.get("description")

            if description:

                lines.extend([
                    description,
                    "",
                ])

            append_parameters(
                lines,
                operation.get("parameters", []),
            )

            append_request_body(
                lines,
                operation.get("requestBody", {}),
            )

            append_responses(
                lines,
                operation.get("responses", {}),
                path,
            )

    lines.extend([
        "## Request and Response Schemas",
        "",
        "The following field definitions are extracted "
        "from the application's OpenAPI components.",
        "",
        "Request examples are illustrative and require "
        "matching dataset column names.",
        "",
    ])

    schemas = specification.get(
        "components", {}
    ).get("schemas", {})

    for name, schema in sorted(schemas.items()):

        append_schema(
            lines,
            name,
            schema,
        )

    lines.extend([
        "## Runtime Error Handling",
        "",
        "The application includes custom middleware and "
        "exception handlers. Some runtime responses are "
        "not declared in the generated OpenAPI schema.",
        "",
        "| Status | Meaning |",
        "|---|---|",
        "| 400 | Invalid request or unsupported operation |",
        "| 401 | Authentication required or invalid credentials |",
        "| 403 | Access denied |",
        "| 404 | Dataset, report, or resource not found |",
        "| 413 | Request or dataset limit exceeded |",
        "| 422 | Request validation failed |",
        "| 429 | Rate limit exceeded |",
        "| 500 | Internal server error |",
        "| 502 | Upstream AI service error |",
        "| 503 | Service or processing capacity unavailable |",
        "| 504 | Upstream request timeout |",
        "| 507 | Storage capacity exceeded |",
        "",
        "Example centralized error response:",
        "",
    ])

    append_json_example(
        lines,
        {
            "success": False,
            "error": {
                "code": "RESOURCE_NOT_FOUND",
                "message": "Dataset not found.",
                "retryable": False,
                "request_id": "example-request-id",
            },
            "detail": "Dataset not found.",
            "request_id": "example-request-id",
        },
    )

    lines.extend([
        "Error response fields may differ for middleware, "
        "request validation, and capacity-related handlers.",
        "",
        "Clients should check the HTTP status and inspect "
        "the available error fields.",
        "",
        "## Response Headers",
        "",
        "| Header | Purpose |",
        "|---|---|",
        "| X-Request-ID | Request correlation and troubleshooting |",
        "| Retry-After | Suggested waiting period for applicable capacity or rate-limit errors |",
        "| Cache-Control | Controls caching of protected responses |",
        "| WWW-Authenticate | Authentication challenge where applicable |",
        "",
        "## Dataset Limits",
        "",
        "| Resource | Configured maximum |",
        "|---|---:|",
        "| CSV file size | 500 MiB |",
        "| Excel file size | 50 MiB |",
        "| CSV rows | 5,000,000 |",
        "| Excel rows | 100,000 |",
        "| Dataset columns | 200 |",
        "| Chart data points | 5,000 |",
        "| Chart recommendations | 12 |",
        "",
        "Actual processing capacity depends on deployment "
        "resources and dataset complexity.",
        "",
        "## Operational Notes",
        "",
        "- Cleaning and transformation apply operations "
        "create separate datasets.",
        "- Dataset and report identifiers must reference "
        "valid stored resources.",
        "- AI operations depend on Gemini API availability.",
        "- Clients should avoid automatically retrying "
        "dataset or report creation requests.",
        "- Production uses a single backend worker.",
        "- The generated specification does not fully "
        "describe every successful response payload.",
        "- Custom runtime validation may impose additional "
        "constraints beyond the OpenAPI schema.",
        "",
        "## Regenerating This Reference",
        "",
        "From the backend directory:",
        "",
        "```bash",
        "python -m scripts.generate_api_docs",
        "```",
        "",
        "The generator updates both the Markdown reference "
        "and the machine-readable OpenAPI specification.",
        "",
        "---",
        "",
        "DataMind AI v1.0.0 — API Reference",
        "",
    ])

    markdown_path = DOCS_DIR / "API_REFERENCE.md"

    markdown_path.write_text(
        "\n".join(lines),
        encoding="utf-8",
    )

    openapi_path = DOCS_DIR / "openapi.json"

    openapi_path.write_text(
        json.dumps(
            specification,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("=" * 55)
    print("DataMind AI API documentation generated")
    print("=" * 55)
    print(f"API operations: {endpoint_count}")
    print(f"API groups: {len(groups)}")
    print(f"Component schemas: {len(schemas)}")
    print(f"Markdown reference: {markdown_path}")
    print(f"OpenAPI specification: {openapi_path}")
    print("=" * 55)


if __name__ == "__main__":
    generate_documentation()