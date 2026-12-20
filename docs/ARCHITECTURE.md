# DataMind AI — System Architecture

## 1. Introduction

DataMind AI is a full-stack automated data analytics platform designed
to integrate data ingestion, exploratory data analysis, visualization,
artificial intelligence, data preparation, and reporting into a
single application.

Version: 1.0.0

The system follows a modular client-server architecture with a
separation between presentation, API routing, analytical processing,
AI integration, and persistent storage.

## 2. Architecture Principles

- Separation of concerns
- Modular analytical services
- Columnar data storage
- SQL-based analytical processing
- Resource-aware execution
- Non-destructive dataset transformations
- Structured AI integration
- Secure workspace access
- Reusable frontend components
- Environment-based configuration

## 3. High-Level System Architecture

```mermaid
flowchart TD
    U[User] --> F[React Frontend]
    F --> A[FastAPI REST API]
    A --> M[Authentication and Request Middleware]
    M --> R[API Route Layer]

    R --> I[Ingestion Services]
    R --> D[DuckDB Analytics]
    R --> Q[Data Quality Engine]
    R --> C[Cleaning Engine]
    R --> T[Transformation Engine]
    R --> V[Visualization Engine]
    R --> G[AI Services]
    R --> P[Reporting Services]

    I --> S[(Parquet and JSON Storage)]
    D --> S
    Q --> D
    C --> D
    T --> D
    V --> D
    G --> D
    G --> AI[Google Gemini API]
    P --> D
    P --> O[(PDF and Excel Reports)]
```

## 4. Technology Architecture

| Layer | Technology | Responsibility |
|---|---|---|
| Presentation | React | User interface |
| Styling | Tailwind CSS | Responsive application design |
| Build system | Vite | Frontend development and production builds |
| Visualization | Plotly.js | Interactive analytical charts |
| HTTP client | Axios | Frontend API communication |
| API framework | FastAPI | REST endpoints and request validation |
| Application server | Uvicorn | ASGI application execution |
| Analytical engine | DuckDB | SQL-based analytical processing |
| Storage format | Apache Parquet | Columnar dataset persistence |
| Data processing | Pandas, NumPy | Supporting data operations |
| AI provider | Google Gemini | Analytical explanations and insights |
| Configuration | Pydantic Settings | Environment configuration |
| PDF reporting | ReportLab | PDF report generation |
| Excel reporting | OpenPyXL | Excel workbook generation |

## 5. Backend Architecture

The backend is organized into six primary application layers.

### 5.1 Application Entry Point

Location:

    backend/app/main.py

Responsibilities:

- FastAPI application initialization
- API router registration
- Middleware registration
- Application lifecycle management
- Exception handler registration
- Health endpoints
- Storage initialization
- Temporary file cleanup

### 5.2 API Layer

Location:

    backend/app/api/routes/

| Module | Responsibility |
|---|---|
| auth.py | Workspace authentication |
| upload.py | Dataset ingestion and management |
| analysis.py | Automated analytical results |
| visualization.py | Chart recommendations and generation |
| insights.py | AI-generated insights |
| chat.py | Natural-language analytical questions |
| quality.py | Dataset quality assessment |
| cleaning.py | Cleaning preview and execution |
| transformations.py | Transformation preview and execution |
| reports.py | Report generation and management |

The API layer coordinates request validation, service execution,
resource protection, and response generation.

### 5.3 Core Infrastructure Layer

Location:

    backend/app/core/

| Module | Responsibility |
|---|---|
| config.py | Environment configuration and validation |
| security.py | Password verification and signed tokens |
| auth_middleware.py | Protected endpoint enforcement |
| request_limits.py | HTTP request body size limits |
| error_handlers.py | Centralized error responses |
| file_security.py | Uploaded file validation |
| storage_security.py | Storage path and identifier validation |
| logging_config.py | Application logging configuration |

### 5.4 Analytics Layer

Location:

    backend/app/analytics/

The primary analytical implementation uses DuckDB to query
Parquet datasets directly.

| Module | Responsibility |
|---|---|
| duckdb_analyzer.py | Analytical workflow orchestration |
| duckdb_column_detector.py | Analytical column classification |
| duckdb_statistics.py | Descriptive statistics |
| duckdb_correlation.py | Correlation analysis |
| duckdb_distributions.py | Numerical and categorical distributions |
| duckdb_outliers.py | IQR-based outlier detection |
| duckdb_datetime.py | Datetime analysis |
| duckdb_business_metrics.py | Business-oriented metrics |
| duckdb_data_quality.py | Data quality assessment |
| duckdb_cleaning.py | Data cleaning operations |
| duckdb_transformations.py | Dataset transformation operations |

Earlier Pandas-based analytical modules are retained in the
repository for compatibility with existing development code.

### 5.5 Service Layer

Location:

    backend/app/services/

The service layer provides reusable functionality for ingestion,
storage, AI integration, reporting, and analytical coordination.

Major services include:

- Dataset storage and metadata management
- DuckDB connection and resource management
- Dataset profiling
- Excel ingestion
- Bounded CSV writing
- Storage capacity management
- Storage lifecycle management
- Gemini API communication
- Insight generation and validation
- Natural-language intent processing
- Chat analytics and response generation
- PDF and Excel report generation
- Report storage and retrieval

### 5.6 Schema Layer

Location:

    backend/app/schemas/

Pydantic schemas define structured request models for cleaning,
transformations, and report generation.

Validation helps prevent malformed operation configurations from
reaching the analytical execution layer.

## 6. Dataset Ingestion Pipeline

```mermaid
flowchart TD
    A[CSV or XLSX Upload] --> B[Request Size Validation]
    B --> C[Authentication]
    C --> D[Temporary File Storage]
    D --> E[File Security Validation]
    E --> F{File Format}
    F -->|CSV| G[DuckDB CSV Reader]
    F -->|XLSX| H[OpenPyXL Streaming Reader]
    H --> I[Bounded Temporary CSV]
    I --> G
    G --> J[Dataset Limit Validation]
    J --> K[Parquet Conversion]
    K --> L[Dataset Metadata]
    L --> M[Profiling and Preview]
    M --> N[Dataset Available]
```

### CSV Ingestion

CSV files are processed using DuckDB and converted into Parquet.

The ingestion workflow includes:

- File size validation
- Encoding handling
- Column count validation
- Row count validation
- Empty dataset detection
- Storage capacity checks
- Dataset metadata generation

### Excel Ingestion

Excel files are processed using OpenPyXL in read-only mode.

The active worksheet is converted into a bounded temporary CSV
before ingestion through the DuckDB pipeline.

Temporary files are removed after processing where possible.

## 7. Storage Architecture

The application uses filesystem-based storage rather than a
separate database server for dataset persistence.

Runtime storage structure:

    backend/storage/
        datasets/
            dataset-id.parquet
            dataset-id.json
        reports/
            dataset-id/
                report files and metadata
        temp/
            uploads/
            xlsx/
            duckdb/

### Dataset Storage

Each dataset is assigned a unique identifier.

Dataset contents are stored in Parquet format, while JSON metadata
contains information such as:

- Dataset identifier
- Original filename
- Row count
- Column count
- Column names
- Creation timestamp
- Cached profiling information, where available

### Why Parquet?

Parquet provides:

- Column-oriented storage
- Compression
- Efficient analytical column access
- Reduced unnecessary data loading
- Compatibility with DuckDB
- Suitability for analytical workloads

### Why DuckDB?

DuckDB is an embedded analytical database engine that supports
SQL queries directly against Parquet files.

It avoids the need to deploy a separate database server for the
current analytical architecture.

## 8. Analytical Processing Architecture

```mermaid
flowchart LR
    A[(Parquet Dataset)] --> B[DuckDB]
    B --> C[Column Classification]
    C --> D[Statistics]
    C --> E[Distributions]
    C --> F[Correlations]
    C --> G[Outliers]
    C --> H[Datetime Analysis]
    C --> I[Business Metrics]
    D --> J[Structured Analysis]
    E --> J
    F --> J
    G --> J
    H --> J
    I --> J
```

Analytical column classifications include:

- Numerical
- Categorical
- Datetime
- Boolean
- Identifier
- High-cardinality

The classification results help determine suitable statistical
operations and chart recommendations.

Numerical analysis includes descriptive statistics, quartiles,
dispersion measures, and outlier detection.

Correlation analysis includes Pearson and Spearman correlations.

Categorical analysis includes frequency distributions and
category-level summaries.

## 9. Visualization Architecture

Location:

    backend/app/visualization/

Primary modules:

- duckdb_chart_selector.py
- duckdb_chart_builder.py

Visualization workflow:

1. Retrieve dataset metadata and column classifications.
2. Identify suitable chart types.
3. Generate chart recommendations.
4. Execute analytical queries for chart data.
5. Limit chart data size.
6. Return structured visualization results.
7. Render interactive charts using Plotly.js.

Supported chart types:

- Bar
- Line
- Histogram
- Scatter
- Box
- Heatmap

The frontend uses a configured Plotly module and lazy-loaded
visualization components to manage bundle loading.

## 10. Artificial Intelligence Architecture

### 10.1 AI Insight Generation

```mermaid
flowchart TD
    A[Dataset] --> B[DuckDB Analysis]
    B --> C[Structured Analytical Summary]
    C --> D[Gemini API]
    D --> E[Structured AI Response]
    E --> F[Response Validation]
    F --> G[Insight Quality Guard]
    G --> H[Frontend Insights]
```

The analytical engine calculates statistical results before
sending a compact summary to Gemini.

The language model is responsible for interpreting analytical
results rather than performing the primary numerical calculations.

Insight response sections include:

- Executive summary
- Key insights
- Recommendations
- Data quality notes

Quality guardrails aim to reduce unsupported numerical claims,
incorrect interpretations, and causal claims based only on
correlation.

These guardrails do not guarantee that every generated insight
is factually correct.

### 10.2 Natural-Language Data Chat

```mermaid
flowchart TD
    A[User Question] --> B[Intent Understanding]
    B --> C[Column and Operation Identification]
    C --> D[Controlled Analytical Execution]
    D --> E[DuckDB Result]
    E --> F[Gemini Response Generation]
    F --> G[Analytical Answer]
```

Primary modules:

- chat_understanding.py
- chat_analytics.py
- chat_response_service.py

Supported analytical operations include:

- Dataset summaries
- Row counts
- Missing-value counts
- Duplicate counts
- Sum and average
- Median
- Minimum and maximum
- Top and bottom values
- Grouped aggregations
- Time-based trends
- Correlation analysis

The chat system uses defined analytical intents rather than
executing unrestricted user-generated SQL.

## 11. Data Quality Architecture

The data quality engine evaluates dataset completeness,
consistency, uniqueness, and statistical characteristics.

Dataset-level metrics include:

- Total rows
- Total columns
- Total cells
- Missing values
- Empty strings
- NaN values
- Duplicate rows
- Data completeness percentage
- Columns containing outliers

Column-level metrics include:

- Data type
- Analytical classification
- Non-null count
- Missing count and percentage
- Unique values
- Empty strings
- NaN values
- Constant column detection

Outlier detection uses the interquartile range method.

## 12. Data Cleaning Architecture

The cleaning engine supports a preview-and-apply workflow.

```mermaid
flowchart TD
    A[Original Dataset] --> B[Cleaning Configuration]
    B --> C[Request Validation]
    C --> D[DuckDB Cleaning Operations]
    D --> E[Preview Results]
    E --> F{Apply Changes}
    F -->|Yes| G[New Parquet Dataset]
    F -->|No| H[Original Dataset Retained]
    G --> I[New Dataset Metadata]
```

Cleaning capabilities include:

- Duplicate removal
- Missing-value treatment
- Mean, median, and mode imputation
- Constant-value imputation
- Missing-row removal
- Outlier removal
- Outlier capping

Cleaning operations create a new dataset instead of overwriting
the original dataset.

## 13. Data Transformation Architecture

The transformation engine supports structured operations for
preparing datasets for further analysis.

Capabilities include:

- Data type conversion
- Text normalization
- Date component extraction
- Column renaming
- Column removal
- Column reordering
- Derived column creation
- Arithmetic operations
- Text concatenation
- Constant column creation

The transformation workflow validates the requested operations,
generates a preview, and persists a new dataset when applied.

The original dataset remains unchanged.

## 14. Reporting Architecture

```mermaid
flowchart TD
    A[Selected Dataset] --> B[Analytical Results]
    A --> C[Data Quality Results]
    A --> D[Optional AI Insights]
    B --> E[Report Generation]
    C --> E
    D --> E
    E --> F[ReportLab]
    E --> G[OpenPyXL]
    F --> H[PDF Report]
    G --> I[Excel Workbook]
    H --> J[Report Storage]
    I --> J
    J --> K[Download and History]
```

PDF reports provide formatted analytical summaries, statistics,
charts, and selected insights.

Excel reports provide structured worksheets and editable charts
for further analysis.

Generated reports are stored with metadata and can be accessed
through report management functionality.

## 15. Frontend Architecture

Location:

    frontend/src/

The frontend follows a component-based React architecture.

    src/
        components/
        hooks/
        lib/
        pages/
        services/
        styles/

### Presentation Layer

The application includes the following pages:

| Page | Responsibility |
|---|---|
| Dashboard | Workspace and dataset overview |
| Upload | Dataset upload |
| Datasets | Dataset management |
| Analysis | Statistical analysis and visualization |
| Insights | AI-generated insights |
| Chat | Natural-language analytical interaction |
| Quality | Data quality assessment |
| Cleaning | Data cleaning configuration |
| Transformations | Dataset transformation configuration |
| Reports | Report generation and management |
| Login | Workspace authentication |

### API Communication

Location:

    frontend/src/services/api/

Axios provides communication with backend REST endpoints.

The API layer manages:

- Authentication headers
- Request timeouts
- Error normalization
- Request identifiers
- Capacity-related responses
- Stale-session response handling

### Workspace State

Location:

    frontend/src/services/cache/

Workspace state and API response caching are managed through:

- workspaceCache.js
- workspaceState.js

The caching architecture supports:

- Dataset-specific cache keys
- Cache expiration
- Bounded cache entries
- In-flight request deduplication
- Manual refresh
- Dataset-specific invalidation
- Session-related cache clearing

Workspace state is maintained in memory and is not intended to
provide permanent persistence across browser reloads.

## 16. Authentication Architecture

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant B as Backend

    U->>F: Enter workspace password
    F->>B: Authentication request
    B->>B: Verify password
    B-->>F: Signed expiring access token
    F->>F: Store session
    F->>B: API request with bearer token
    B->>B: Validate token
    B-->>F: Protected API response
```

Authentication features include:

- Shared workspace password
- HMAC-signed access tokens
- Token expiration
- Login rate limiting
- Protected API endpoints
- Frontend route protection
- Session expiration handling
- Workspace cache clearing on logout

Authentication is mandatory in production.

The current system is a single-workspace architecture.
It does not provide individual user accounts, role-based access
control, server-side token revocation, or multi-tenant isolation.

## 17. Resource Management

The application implements resource controls to reduce excessive
CPU, memory, storage, and external API consumption.

Default local development configuration:

| Resource | Configuration |
|---|---:|
| DuckDB memory limit | 2 GB |
| DuckDB threads | 4 |
| Concurrent analytical queries | 2 |
| Concurrent uploads | 2 |
| DuckDB temporary directory limit | 1 GB |
| Gemini request timeout | 60 seconds |
| Concurrent Gemini requests | 2 |
| Workspace storage quota | 10 GB |
| Minimum free disk space | 2 GB |

Resource management mechanisms include:

- Bounded concurrency semaphores
- Dataset-level locking
- Query slot timeouts
- Temporary storage management
- Storage capacity checks
- Bounded intermediate CSV writing
- AI request concurrency controls
- Request body size limits

DuckDB memory settings do not represent a strict limit on the
total application process memory.

Storage capacity checks reduce the risk of excessive storage
consumption but are not a transactional quota reservation system.

## 18. Security Architecture

Security controls are implemented across multiple application layers.

### Request Security

- Workspace authentication
- Signed access token validation
- Restricted CORS origins
- Request body size limits
- Login rate limiting
- Security-related response headers

### File Security

- CSV content validation
- Excel archive validation
- Archive expansion limits
- Unsupported archive content rejection
- Dataset identifier validation
- Storage path containment checks
- Symbolic link and junction checks

### Application Security

- Structured request validation
- Controlled analytical operations
- Centralized exception handling
- Environment-based secret configuration
- Sensitive configuration exclusion from Git
- Dependency vulnerability auditing

### Reporting Security

- Validated report identifiers
- Report format validation
- Safe download filenames
- Spreadsheet formula-injection mitigation

These controls provide application-level protections but do not
constitute an independent security certification or penetration test.

## 19. Error Handling and Observability

The backend includes centralized error handling and structured
logging.

Observability features include:

- Request identifiers
- HTTP request logging
- Request duration logging
- Rotating application logs
- Application liveness endpoint
- Backend dependency health checks
- Storage availability checks
- Structured capacity-related error responses

Health endpoints:

    GET /health
    GET /health/live

The frontend provides loading states, error messages, and
capacity-related feedback to users.

## 20. Deployment Architecture

```mermaid
flowchart TD
    A[User Browser] --> B[Static Frontend Hosting]
    A -->|HTTPS API Requests| C[FastAPI Backend Hosting]
    C --> D[Single Uvicorn Worker]
    D --> E[DuckDB Analytics]
    D --> F[(Dataset and Report Storage)]
    D --> G[Google Gemini API]
```

The frontend is designed to be deployed as a static Vite build.

The backend is designed to run as a single Uvicorn worker.

A single worker is required for the current deployment model
because dataset locks, resource semaphores, and login rate
limiting are process-local.

Multiple backend replicas would require additional shared
coordination and storage mechanisms.

Production deployment requires:

- HTTPS connectivity
- Configured frontend CORS origins
- Workspace authentication credentials
- Gemini API credentials
- Suitable CPU and memory resources
- Appropriate storage capacity
- Persistent storage if datasets must survive restarts

The final hosting provider and cloud resource limits have not
yet been established.

## 21. Architectural Trade-offs

| Decision | Benefit | Trade-off |
|---|---|---|
| DuckDB instead of a database server | Simple analytical infrastructure | Embedded execution shares application resources |
| Parquet storage | Efficient analytical reads | Not designed for transactional row updates |
| Filesystem persistence | Simple deployment and management | Requires persistent storage for durable cloud datasets |
| Single backend worker | Consistent process-local resource coordination | Limited horizontal scalability |
| Shared workspace authentication | Lightweight access protection | No individual user isolation |
| Structured AI summaries | Reduced AI input size | Summaries may omit relevant context |
| Controlled chat intents | Predictable analytical execution | Limited question coverage |
| Non-destructive transformations | Preserves original datasets | Additional storage consumption |
| Frontend in-memory caching | Faster workspace navigation | Cached state is lost on reload |

## 22. Current Limitations

- No multi-tenant architecture.
- No distributed task queue.
- No shared distributed cache.
- No individual user account management.
- No server-side token revocation.
- Filesystem-based persistence.
- Dependence on external Gemini API availability.
- Resource-dependent large dataset processing.
- Cloud deployment performance remains unverified.
- Linux production execution remains unverified.

## 23. Conclusion

DataMind AI combines an embedded analytical engine, columnar
storage, structured AI integration, and a modern web interface
to provide an integrated data analytics workflow.

The architecture prioritizes modularity, analytical efficiency,
controlled resource consumption, and practical deployment for
a single protected workspace.

Future scalability would require shared coordination mechanisms,
durable external storage, and stronger user isolation.

---

DataMind AI v1.0.0
System Architecture Documentation
