# DataMind AI — API Reference

Version: 1.0.0

This reference is generated from the FastAPI OpenAPI specification and supplemented with application-specific operational notes.

## Base URL

Local backend:

```text
http://127.0.0.1:8000
```

API prefix: `/api/v1`

Development documentation: `/docs`

Development OpenAPI specification: `/openapi.json`

Interactive API documentation is disabled in production.

## Authentication

Protected endpoints require a bearer token when workspace authentication is enabled.

```http
Authorization: Bearer YOUR_ACCESS_TOKEN
```

Authentication is mandatory in production.

The application uses a single protected workspace rather than individual user accounts.

## Content Types

| Operation | Content type |
|---|---|
| Standard JSON request | application/json |
| Dataset upload | multipart/form-data |
| PDF download | application/pdf |
| Excel download | application/vnd.openxmlformats-officedocument.spreadsheetml.sheet |

## Endpoint Overview

Total documented operations: **24**

| Method | Endpoint | Module |
|---|---|---|
| GET | `/api/v1/auth/status` | Authentication |
| POST | `/api/v1/auth/login` | Authentication |
| GET | `/api/v1/auth/session` | Authentication |
| POST | `/api/v1/datasets/upload` | Dataset Management |
| GET | `/api/v1/datasets` | Dataset Management |
| GET | `/api/v1/datasets/{dataset_id}` | Dataset Management |
| DELETE | `/api/v1/datasets/{dataset_id}` | Dataset Management |
| GET | `/api/v1/datasets/{dataset_id}/analysis` | Automated Analysis |
| GET | `/api/v1/datasets/{dataset_id}/visualizations/recommendations` | Visualizations |
| GET | `/api/v1/datasets/{dataset_id}/visualizations/charts` | Visualizations |
| POST | `/api/v1/datasets/{dataset_id}/insights` | AI Insights |
| POST | `/api/v1/datasets/{dataset_id}/chat` | Data Chat |
| GET | `/api/v1/datasets/{dataset_id}/quality` | Data Quality |
| POST | `/api/v1/datasets/{dataset_id}/cleaning/preview` | Data Cleaning |
| POST | `/api/v1/datasets/{dataset_id}/cleaning/apply` | Data Cleaning |
| POST | `/api/v1/datasets/{dataset_id}/transformations/preview` | Data Transformations |
| POST | `/api/v1/datasets/{dataset_id}/transformations/apply` | Data Transformations |
| POST | `/api/v1/datasets/{dataset_id}/reports` | Reports |
| GET | `/api/v1/datasets/{dataset_id}/reports` | Reports |
| GET | `/api/v1/datasets/{dataset_id}/reports/{report_id}/download` | Reports |
| DELETE | `/api/v1/datasets/{dataset_id}/reports/{report_id}` | Reports |
| GET | `/health/live` | Application and Health |
| GET | `/health` | Application and Health |
| GET | `/` | Application and Health |

## Endpoint Details

### Authentication

#### Authentication Status

`GET /api/v1/auth/status`

**Authentication:** Public

Tell the frontend whether authentication is required.

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |

#### Login

`POST /api/v1/auth/login`

**Authentication:** Public

Authenticate the workspace and issue an access token.

**Request body**

Required: Yes

- Content type: `application/json`
- Schema: `LoginRequest`

```json
{
  "password": "your_workspace_password"
}
```

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

#### Validate Session

`GET /api/v1/auth/session`

**Authentication:** Bearer token when authentication is enabled

Validate the current workspace session.

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |

### Dataset Management

#### Upload Dataset

`POST /api/v1/datasets/upload`

**Authentication:** Bearer token when authentication is enabled

**Request body**

Required: Yes

- Content type: `multipart/form-data`
- Schema: `Body_upload_dataset_api_v1_datasets_upload_post`

Example upload:

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/datasets/upload" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@sample_data/sales.csv"
```

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

#### Get All Datasets

`GET /api/v1/datasets`

**Authentication:** Bearer token when authentication is enabled

List all uploaded datasets.

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |

#### Get Dataset Details

`GET /api/v1/datasets/{dataset_id}`

**Authentication:** Bearer token when authentication is enabled

Get metadata and profile without loading the full dataset.

**Parameters**

| Name | Location | Required | Type | Constraints |
|---|---|---|---|---|
| dataset_id | path | Yes | string | - |

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

#### Remove Dataset

`DELETE /api/v1/datasets/{dataset_id}`

**Authentication:** Bearer token when authentication is enabled

Delete a dataset and its metadata.

**Parameters**

| Name | Location | Required | Type | Constraints |
|---|---|---|---|---|
| dataset_id | path | Yes | string | - |

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

### Automated Analysis

#### Get Dataset Analysis

`GET /api/v1/datasets/{dataset_id}/analysis`

**Authentication:** Bearer token when authentication is enabled

Analyze a stored dataset using DuckDB and cached metadata.

**Parameters**

| Name | Location | Required | Type | Constraints |
|---|---|---|---|---|
| dataset_id | path | Yes | string | - |

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

### Visualizations

#### Get Visualization Recommendations

`GET /api/v1/datasets/{dataset_id}/visualizations/recommendations`

**Authentication:** Bearer token when authentication is enabled

Generate chart recommendations using cached classifications.

**Parameters**

| Name | Location | Required | Type | Constraints |
|---|---|---|---|---|
| dataset_id | path | Yes | string | - |

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

#### Get Generated Charts

`GET /api/v1/datasets/{dataset_id}/visualizations/charts`

**Authentication:** Bearer token when authentication is enabled

Return cached charts or generate and cache them.

**Parameters**

| Name | Location | Required | Type | Constraints |
|---|---|---|---|---|
| dataset_id | path | Yes | string | - |

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

### AI Insights

#### Generate Insights

`POST /api/v1/datasets/{dataset_id}/insights`

**Authentication:** Bearer token when authentication is enabled

Generate AI-powered insights without loading the full dataset.

**Parameters**

| Name | Location | Required | Type | Constraints |
|---|---|---|---|---|
| dataset_id | path | Yes | string | - |

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

### Data Chat

#### Chat With Dataset

`POST /api/v1/datasets/{dataset_id}/chat`

**Authentication:** Bearer token when authentication is enabled

Answer dataset questions using DuckDB and Gemini.

**Parameters**

| Name | Location | Required | Type | Constraints |
|---|---|---|---|---|
| dataset_id | path | Yes | string | - |

**Request body**

Required: Yes

- Content type: `application/json`
- Schema: `ChatRequest`

```json
{
  "question": "What is the total sales?"
}
```

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

### Data Quality

#### Get Dataset Quality

`GET /api/v1/datasets/{dataset_id}/quality`

**Authentication:** Bearer token when authentication is enabled

Generate a data quality report for a stored dataset.

**Parameters**

| Name | Location | Required | Type | Constraints |
|---|---|---|---|---|
| dataset_id | path | Yes | string | - |

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

### Data Cleaning

#### Preview Dataset Cleaning

`POST /api/v1/datasets/{dataset_id}/cleaning/preview`

**Authentication:** Bearer token when authentication is enabled

Preview cleaning operations without changing the dataset.

**Parameters**

| Name | Location | Required | Type | Constraints |
|---|---|---|---|---|
| dataset_id | path | Yes | string | - |

**Request body**

Required: Yes

- Content type: `application/json`
- Schema: `CleaningRequest`

```json
{
  "remove_duplicates": true,
  "remove_missing_rows": false,
  "missing_values": [
    {
      "column": "Sales",
      "strategy": "median"
    }
  ],
  "outlier_rules": [
    {
      "column": "Profit",
      "action": "cap",
      "method": "iqr",
      "multiplier": 1.5
    }
  ]
}
```

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

#### Apply Dataset Cleaning

`POST /api/v1/datasets/{dataset_id}/cleaning/apply`

**Authentication:** Bearer token when authentication is enabled

Create a separate dataset containing cleaned data.

**Parameters**

| Name | Location | Required | Type | Constraints |
|---|---|---|---|---|
| dataset_id | path | Yes | string | - |

**Request body**

Required: Yes

- Content type: `application/json`
- Schema: `CleaningRequest`

```json
{
  "remove_duplicates": true,
  "remove_missing_rows": false,
  "missing_values": [
    {
      "column": "Sales",
      "strategy": "median"
    }
  ],
  "outlier_rules": [
    {
      "column": "Profit",
      "action": "cap",
      "method": "iqr",
      "multiplier": 1.5
    }
  ]
}
```

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

### Data Transformations

#### Preview Transformations

`POST /api/v1/datasets/{dataset_id}/transformations/preview`

**Authentication:** Bearer token when authentication is enabled

**Parameters**

| Name | Location | Required | Type | Constraints |
|---|---|---|---|---|
| dataset_id | path | Yes | string | - |

**Request body**

Required: Yes

- Content type: `application/json`
- Schema: `TransformationRequest`

```json
{
  "type_conversions": [
    {
      "column": "Sales",
      "target_type": "double"
    }
  ],
  "text_transformations": [
    {
      "column": "Product",
      "operations": [
        "trim",
        "uppercase"
      ]
    }
  ],
  "date_extractions": [
    {
      "source_column": "Date",
      "new_column": "Year",
      "part": "year"
    }
  ],
  "derived_columns": [
    {
      "new_column": "MarginRatio",
      "operation": "divide",
      "columns": [
        "Profit",
        "Sales"
      ]
    }
  ]
}
```

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

#### Apply Transformations

`POST /api/v1/datasets/{dataset_id}/transformations/apply`

**Authentication:** Bearer token when authentication is enabled

**Parameters**

| Name | Location | Required | Type | Constraints |
|---|---|---|---|---|
| dataset_id | path | Yes | string | - |

**Request body**

Required: Yes

- Content type: `application/json`
- Schema: `TransformationRequest`

```json
{
  "type_conversions": [
    {
      "column": "Sales",
      "target_type": "double"
    }
  ],
  "text_transformations": [
    {
      "column": "Product",
      "operations": [
        "trim",
        "uppercase"
      ]
    }
  ],
  "date_extractions": [
    {
      "source_column": "Date",
      "new_column": "Year",
      "part": "year"
    }
  ],
  "derived_columns": [
    {
      "new_column": "MarginRatio",
      "operation": "divide",
      "columns": [
        "Profit",
        "Sales"
      ]
    }
  ]
}
```

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

### Reports

#### Generate Report

`POST /api/v1/datasets/{dataset_id}/reports`

**Authentication:** Bearer token when authentication is enabled

Generate and store a PDF or Excel analysis report.

**Parameters**

| Name | Location | Required | Type | Constraints |
|---|---|---|---|---|
| dataset_id | path | Yes | string | - |

**Request body**

Required: Yes

- Content type: `application/json`
- Schema: `ReportGenerationRequest`

```json
{
  "format": "pdf",
  "include_ai_insights": true,
  "include_recommendations": true,
  "include_data_quality": true,
  "include_statistics": true,
  "include_business_metrics": true
}
```

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

#### Get Report History

`GET /api/v1/datasets/{dataset_id}/reports`

**Authentication:** Bearer token when authentication is enabled

Return report history for a dataset.

**Parameters**

| Name | Location | Required | Type | Constraints |
|---|---|---|---|---|
| dataset_id | path | Yes | string | - |

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

#### Download Report

`GET /api/v1/datasets/{dataset_id}/reports/{report_id}/download`

**Authentication:** Bearer token when authentication is enabled

Download a previously generated report.

**Parameters**

| Name | Location | Required | Type | Constraints |
|---|---|---|---|---|
| dataset_id | path | Yes | string | - |
| report_id | path | Yes | string | - |

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

The runtime response is a downloadable PDF or Excel file.

#### Delete Report

`DELETE /api/v1/datasets/{dataset_id}/reports/{report_id}`

**Authentication:** Bearer token when authentication is enabled

Delete a generated report.

**Parameters**

| Name | Location | Required | Type | Constraints |
|---|---|---|---|---|
| dataset_id | path | Yes | string | - |
| report_id | path | Yes | string | - |

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |
| 422 | Validation Error |

### Application and Health

#### Liveness Check

`GET /health/live`

**Authentication:** Public

Confirm that the application process is running.

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |

#### Health Check

`GET /health`

**Authentication:** Public

Check API, DuckDB, and persistent storage availability.

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |

#### Home

`GET /`

**Authentication:** Public

**OpenAPI response declarations**

| Status | Description |
|---|---|
| 200 | Successful Response |

## Request and Response Schemas

The following field definitions are extracted from the application's OpenAPI components.

Request examples are illustrative and require matching dataset column names.

### Body_upload_dataset_api_v1_datasets_upload_post

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| file | string | Yes | - | - |

### ChatRequest

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| question | string | Yes | - | Minimum length: 1; Maximum length: 500; Question about the uploaded dataset. |

**Example**

```json
{
  "question": "What is the total sales?"
}
```

### CleaningRequest

Validated cleaning operations for a dataset.

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| remove_duplicates | boolean | No | false | - |
| remove_missing_rows | boolean | No | false | - |
| missing_values | array of MissingValueRule | No | - | Maximum items: 200 |
| outlier_rules | array of OutlierRule | No | - | Maximum items: 200 |

Additional properties are not allowed.

**Example**

```json
{
  "remove_duplicates": true,
  "remove_missing_rows": false,
  "missing_values": [
    {
      "column": "Sales",
      "strategy": "median"
    }
  ],
  "outlier_rules": [
    {
      "column": "Profit",
      "action": "cap",
      "method": "iqr",
      "multiplier": 1.5
    }
  ]
}
```

### DateExtractionRule

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| source_column | string | Yes | - | Minimum length: 1; Maximum length: 256 |
| new_column | string | Yes | - | Minimum length: 1; Maximum length: 256 |
| part | string | Yes | - | Allowed: year, quarter, month, month_name, day, day_name |

Additional properties are not allowed.

### DerivedColumnRule

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| new_column | string | Yes | - | Minimum length: 1; Maximum length: 256 |
| operation | string | Yes | - | Allowed: add, subtract, multiply, divide, concat, constant |
| columns | array of string | No | - | Maximum items: 10 |
| value | string / integer / number / boolean / null | No | - | - |
| separator | string | No | "" | Maximum length: 100 |

Additional properties are not allowed.

### HTTPValidationError

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| detail | array of ValidationError | No | - | - |

### LoginRequest

Workspace login credentials.

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| password | string | Yes | - | Minimum length: 1; Maximum length: 256 |

Additional properties are not allowed.

**Example**

```json
{
  "password": "your_workspace_password"
}
```

### MissingValueRule

Configuration for handling missing values in one column.

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| column | string | Yes | - | Minimum length: 1; Maximum length: 256 |
| strategy | string | Yes | - | Allowed: mean, median, mode, constant |
| value | string / integer / number / boolean / null | No | - | - |

Additional properties are not allowed.

### OutlierRule

Configuration for handling numerical outliers.

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| column | string | Yes | - | Minimum length: 1; Maximum length: 256 |
| action | string | Yes | - | Allowed: remove, cap |
| method | string | No | "iqr" | Fixed value: iqr |
| multiplier | number | No | 1.5 | Minimum: 0.1; Maximum: 5.0 |

Additional properties are not allowed.

### RenameColumnRule

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| old_name | string | Yes | - | Minimum length: 1; Maximum length: 256 |
| new_name | string | Yes | - | Minimum length: 1; Maximum length: 256 |

Additional properties are not allowed.

### ReportGenerationRequest

Configuration for generating a dataset report.

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| format | string | No | "pdf" | Allowed: pdf, xlsx |
| include_ai_insights | boolean | No | true | - |
| include_recommendations | boolean | No | true | - |
| include_data_quality | boolean | No | true | - |
| include_statistics | boolean | No | true | - |
| include_business_metrics | boolean | No | true | - |

Additional properties are not allowed.

**Example**

```json
{
  "format": "pdf",
  "include_ai_insights": true,
  "include_recommendations": true,
  "include_data_quality": true,
  "include_statistics": true,
  "include_business_metrics": true
}
```

### TextTransformationRule

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| column | string | Yes | - | Minimum length: 1; Maximum length: 256 |
| operations | array of string | Yes | - | Minimum items: 1; Maximum items: 6; Items: Allowed: trim, lowercase, uppercase, collapse_whitespace, remove_extra_spaces, null_if_empty |

Additional properties are not allowed.

### TransformationRequest

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| type_conversions | array of TypeConversionRule | No | - | Maximum items: 200 |
| text_transformations | array of TextTransformationRule | No | - | Maximum items: 200 |
| date_extractions | array of DateExtractionRule | No | - | Maximum items: 200 |
| rename_columns | array of RenameColumnRule | No | - | Maximum items: 200 |
| drop_columns | array of string | No | - | Maximum items: 200 |
| column_order | array of string | No | - | Maximum items: 200 |
| derived_columns | array of DerivedColumnRule | No | - | Maximum items: 200 |

Additional properties are not allowed.

**Example**

```json
{
  "type_conversions": [
    {
      "column": "Sales",
      "target_type": "double"
    }
  ],
  "text_transformations": [
    {
      "column": "Product",
      "operations": [
        "trim",
        "uppercase"
      ]
    }
  ],
  "date_extractions": [
    {
      "source_column": "Date",
      "new_column": "Year",
      "part": "year"
    }
  ],
  "derived_columns": [
    {
      "new_column": "MarginRatio",
      "operation": "divide",
      "columns": [
        "Profit",
        "Sales"
      ]
    }
  ]
}
```

### TypeConversionRule

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| column | string | Yes | - | Minimum length: 1; Maximum length: 256 |
| target_type | string | Yes | - | Allowed: integer, bigint, double, varchar, boolean, date, timestamp |
| date_format | string / null | No | - | string: Maximum length: 100 |

Additional properties are not allowed.

### ValidationError

| Field | Type | Required | Default | Constraints |
|---|---|---|---|---|
| loc | array of string / integer | Yes | - | - |
| msg | string | Yes | - | - |
| type | string | Yes | - | - |
| input | any | No | - | - |
| ctx | object | No | - | - |

## Runtime Error Handling

The application includes custom middleware and exception handlers. Some runtime responses are not declared in the generated OpenAPI schema.

| Status | Meaning |
|---|---|
| 400 | Invalid request or unsupported operation |
| 401 | Authentication required or invalid credentials |
| 403 | Access denied |
| 404 | Dataset, report, or resource not found |
| 413 | Request or dataset limit exceeded |
| 422 | Request validation failed |
| 429 | Rate limit exceeded |
| 500 | Internal server error |
| 502 | Upstream AI service error |
| 503 | Service or processing capacity unavailable |
| 504 | Upstream request timeout |
| 507 | Storage capacity exceeded |

Example centralized error response:

```json
{
  "success": false,
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "Dataset not found.",
    "retryable": false,
    "request_id": "example-request-id"
  },
  "detail": "Dataset not found.",
  "request_id": "example-request-id"
}
```

Error response fields may differ for middleware, request validation, and capacity-related handlers.

Clients should check the HTTP status and inspect the available error fields.

## Response Headers

| Header | Purpose |
|---|---|
| X-Request-ID | Request correlation and troubleshooting |
| Retry-After | Suggested waiting period for applicable capacity or rate-limit errors |
| Cache-Control | Controls caching of protected responses |
| WWW-Authenticate | Authentication challenge where applicable |

## Dataset Limits

| Resource | Configured maximum |
|---|---:|
| CSV file size | 500 MiB |
| Excel file size | 50 MiB |
| CSV rows | 5,000,000 |
| Excel rows | 100,000 |
| Dataset columns | 200 |
| Chart data points | 5,000 |
| Chart recommendations | 12 |

Actual processing capacity depends on deployment resources and dataset complexity.

## Operational Notes

- Cleaning and transformation apply operations create separate datasets.
- Dataset and report identifiers must reference valid stored resources.
- AI operations depend on Gemini API availability.
- Clients should avoid automatically retrying dataset or report creation requests.
- Production uses a single backend worker.
- The generated specification does not fully describe every successful response payload.
- Custom runtime validation may impose additional constraints beyond the OpenAPI schema.

## Regenerating This Reference

From the backend directory:

```bash
python -m scripts.generate_api_docs
```

The generator updates both the Markdown reference and the machine-readable OpenAPI specification.

---

DataMind AI v1.0.0 — API Reference
