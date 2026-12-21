# DataMind AI

### AI-Powered Automated Data Analyst

DataMind AI is a full-stack data analytics platform that transforms raw
CSV and Excel datasets into statistical analysis, interactive visualizations,
AI-generated insights, actionable recommendations, and professional reports.

The platform combines DuckDB-powered analytical processing with Google
Gemini AI to simplify exploratory data analysis and business intelligence
through an integrated web-based workspace.

![Version](https://img.shields.io/badge/version-1.0.0-blue)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![React](https://img.shields.io/badge/React-Frontend-61DAFB)
![DuckDB](https://img.shields.io/badge/DuckDB-Analytics-FFC107)

---

## Explore the sales demo

[![Live Demo](https://img.shields.io/badge/Live_Demo-Explore_DataMind_AI-245584?style=for-the-badge&logo=githubpages&logoColor=white)](https://sayyadparvej.github.io/DataMind-AI/)

**[Launch the interactive dashboard](https://sayyadparvej.github.io/DataMind-AI/)**

Explore DataMind AI directly in your browser using 25 simulated sales transactions.

- Filter sales and profit by region.
- Explore interactive monthly trends and product performance.
- Identify duplicate transactions and preview their removal.
- Review automatically calculated business insights.
- Download sample data and save dashboard reports as PDF.

No installation, login or API key is required.

The public demo runs entirely in the browser using sample data.
The full application includes additional functionality such as dataset
uploads, Gemini-powered insights, natural language queries, data cleaning,
transformations and PDF/Excel report generation.

To run the standalone demo locally, open `frontend/public/demo.html`
in a browser or select **Try demo** on the workspace login page.

## Overview

Traditional data analysis often requires multiple tools for data preparation,
statistical analysis, visualization, interpretation, and reporting.

DataMind AI integrates these workflows into a single application, allowing
users to upload datasets, explore their structure, identify patterns,
improve data quality, generate insights, and export analytical reports.

## Key Features

| Module | Capabilities |
|---|---|
| Dashboard | Dataset overview, analytical summaries, and workspace navigation |
| Dataset Management | CSV and Excel upload, profiling, preview, search, and deletion |
| Automated Analysis | Descriptive statistics, distributions, correlations, outliers, and business metrics |
| Visualization | Automatic chart recommendations and interactive Plotly charts |
| AI Insights | Executive summaries, analytical observations, and recommendations |
| Data Chat | Natural-language questions with computed analytical answers |
| Data Quality | Missing values, duplicates, completeness, constant columns, and outlier detection |
| Data Cleaning | Missing-value treatment, duplicate removal, and outlier handling |
| Transformations | Type conversion, text processing, date extraction, derived columns, and column management |
| Reports | Downloadable PDF and Excel analytical reports |
| Authentication | Password-protected workspace with expiring access tokens |

## Application Screenshots

### Dashboard

The centralized workspace provides an overview of uploaded
datasets, analytics and available operations.

![DataMind AI Dashboard](docs/screenshots/dashboard.png)

### Dataset Management

| Upload Data | Dataset Library |
|---|---|
| ![Upload Data](docs/screenshots/upload.png) | ![Dataset Library](docs/screenshots/datasets.png) |

### Analytics Workspace

| Statistical Analysis | Interactive Visualizations |
|---|---|
| ![Statistical Analysis](docs/screenshots/analysis.png) | ![Interactive Visualizations](docs/screenshots/visualizations.png) |

### AI-Powered Analytics

| AI Insights | Natural Language Data Chat |
|---|---|
| ![AI Insights](docs/screenshots/insights.png) | ![Data Chat](docs/screenshots/chat.png) |

### Data Preparation

| Data Quality | Data Cleaning |
|---|---|
| ![Data Quality](docs/screenshots/quality.png) | ![Data Cleaning](docs/screenshots/cleaning.png) |

### Transformations and Reporting

| Data Transformations | Report Generation |
|---|---|
| ![Data Transformations](docs/screenshots/transformations.png) | ![Report Generation](docs/screenshots/reports.png) |

### Workspace Authentication

![Workspace Authentication](docs/screenshots/login.png)

---

## Technology Stack

### Backend

- Python 3.12
- FastAPI
- Uvicorn
- DuckDB
- Apache Parquet
- Pandas
- NumPy
- Pydantic

### Frontend

- React
- Vite
- Tailwind CSS
- React Router
- Axios
- Plotly.js
- Lucide React

### Artificial Intelligence

- Google Gemini API
- Structured analytical summaries
- Natural-language intent processing
- AI-generated analytical explanations
- Insight validation and quality guardrails

### Reporting

- ReportLab
- OpenPyXL
- PDF reports
- Excel workbooks with editable charts

## System Architecture

```mermaid
flowchart TD
    A[React Frontend] --> B[FastAPI REST API]
    B --> C[Authentication and Resource Management]
    C --> D[Dataset Ingestion]
    C --> E[Analytics Engine]
    C --> F[Cleaning and Transformations]
    C --> G[AI Insights and Data Chat]
    C --> H[Report Generation]

    D --> I[(Parquet Storage)]
    E --> J[DuckDB]
    F --> J
    J --> I
    G --> E
    G --> K[Google Gemini API]
    H --> E
    H --> L[PDF and Excel Reports]
```

## Data Processing Workflow

1. Upload a CSV or Excel dataset.
2. Validate the uploaded file and dataset structure.
3. Convert the dataset into Parquet format.
4. Profile columns and detect analytical data types.
5. Execute analytical queries using DuckDB.
6. Generate statistics and interactive visualizations.
7. Generate AI-powered insights from analytical summaries.
8. Clean or transform the dataset when required.
9. Export analytical results as PDF or Excel reports.

Cleaning and transformation operations create new datasets, preserving
the original uploaded dataset.

## Dataset Support

| Specification | Configured Limit |
|---|---:|
| CSV file size | 500 MB |
| Excel file size | 50 MB |
| CSV rows | 5,000,000 |
| Excel rows | 100,000 |
| Dataset columns | 200 |
| Chart data points | 5,000 |
| Chart recommendations | 12 |

These are application-level limits. Actual processing capacity depends on
available memory, CPU, storage, dataset complexity, and deployment resources.

## Analytics Capabilities

- Descriptive statistical analysis
- Numerical and categorical distributions
- Pearson and Spearman correlations
- Interquartile range-based outlier detection
- Datetime analysis
- Missing-value analysis
- Duplicate detection
- Business metric calculation
- Grouped aggregations
- Time-series trends
- Top and bottom value analysis

## Supported Visualizations

- Bar charts
- Line charts
- Histograms
- Scatter plots
- Box plots
- Correlation heatmaps

Chart recommendations are generated according to dataset structure and
detected column types.

## AI-Powered Analysis

DataMind AI uses Google Gemini to generate analytical explanations and
business-oriented insights.

Numerical calculations are performed by the analytical engine rather
than relying on the language model to calculate results.

The insight generation workflow uses structured analytical summaries
instead of sending complete raw datasets to the AI provider.

These summaries may contain column names, category values, statistical
results, and business metrics. Users should avoid uploading sensitive
information unless its processing is appropriate for their use case.

AI-generated insights should be reviewed before being used for
important business decisions.

## Project Structure

```text
DataMind-AI/
├── backend/
│   ├── app/
│   │   ├── analytics/
│   │   ├── api/
│   │   │   └── routes/
│   │   ├── core/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── visualization/
│   │   └── main.py
│   ├── tests/
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── constraints.txt
│   ├── .env.example
│   ├── .env.production.example
│   ├── start.bat
│   └── start.sh
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── lib/
│   │   ├── pages/
│   │   ├── services/
│   │   └── styles/
│   ├── package.json
│   ├── package-lock.json
│   ├── .env.example
│   └── .env.production.example
├── docs/
├── sample_data/
│   └── sales.csv
├── .gitignore
└── README.md
```

## Local Installation

### Prerequisites

- Python 3.12
- Node.js 24
- npm 11
- Git
- Google Gemini API key for AI-powered features

### 1. Obtain the project

Clone the repository after it has been published to GitHub, or open
the existing DataMind-AI project directory.

### 2. Backend setup

Open a terminal in the project directory.

```powershell
cd backend

py -3.12 -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt -c constraints.txt
```

Create the local environment configuration:

```powershell
Copy-Item .env.example .env
```

Open `.env` and configure the Gemini API key:

```env
GEMINI_API_KEY=your_actual_api_key
```

Keep authentication disabled for local-only development, or configure
unique workspace credentials before enabling it.

Start the backend:

```powershell
python -m uvicorn app.main:app --reload
```

Alternatively, use:

```powershell
.\start.bat
```

Backend URL:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### 3. Frontend setup

Open a separate terminal in the project directory.

```powershell
cd frontend

npm ci

Copy-Item .env.example .env

npm run dev
```

Frontend URL:

```text
http://localhost:5173
```

### 4. Explore the application

Upload the included `sample_data/sales.csv` dataset to explore
analysis, visualizations, data quality, AI insights, data chat,
cleaning, transformations, and report generation.

## Environment Configuration

| Variable | Purpose |
|---|---|
| APP_ENV | Development or production environment |
| CORS_ORIGINS | Allowed frontend origins |
| GEMINI_API_KEY | Google Gemini API credentials |
| GEMINI_MODEL | Configured Gemini model |
| AUTH_ENABLED | Enable workspace authentication |
| WORKSPACE_PASSWORD | Workspace access password |
| AUTH_SECRET_KEY | Access token signing secret |
| DUCKDB_MEMORY_LIMIT | DuckDB memory configuration |
| DUCKDB_THREADS | Analytical processing threads |
| DUCKDB_MAX_CONCURRENT_QUERIES | Concurrent analytical query limit |
| MAX_CONCURRENT_UPLOADS | Concurrent upload limit |
| MAX_STORAGE_MB | Workspace storage quota |
| VITE_API_BASE_URL | Frontend backend API URL |

Complete configuration examples are available in the backend and
frontend environment templates.

Never commit actual `.env` files or private credentials.

## API

The backend exposes REST endpoints under:

```text
/api/v1
```

API modules include:

- Authentication
- Dataset management
- Statistical analysis
- Visualizations
- AI insights
- Data chat
- Data quality
- Data cleaning
- Data transformations
- Report generation and management

Health endpoints:

```text
GET /health
GET /health/live
```

Interactive API documentation is available in development mode.

## Performance

DataMind AI uses DuckDB to execute analytical queries directly
against Parquet datasets.

Selected local benchmark results:

| Operation | Dataset Size | Approximate Time |
|---|---:|---:|
| Automated analysis | 100,000 rows | 0.77 seconds |
| Automated analysis | 1,000,000 rows | 2.09 seconds |
| Chart recommendations | 5,000,000 rows | 1.02 seconds |
| Chart generation | 5,000,000 rows | 1.46 seconds |

Benchmark environment:

- Intel Core i5 processor
- 16 GB RAM
- Windows
- Local execution

These are observed development benchmarks, not guaranteed
performance targets or cloud deployment results.

## Security and Reliability

DataMind AI includes:

- Password-protected workspace access
- Expiring signed authentication tokens
- Login rate limiting
- Restricted CORS configuration
- Request body size limits
- CSV and Excel file validation
- Storage path validation
- Storage capacity checks
- DuckDB concurrency controls
- Gemini request timeouts and concurrency limits
- Centralized error handling
- Request identifiers and application logging
- Temporary file cleanup
- Frontend session and cache management

The current release is designed for a single protected workspace.
It does not provide multi-tenant data isolation.

## Development

Install backend development dependencies:

```powershell
cd backend

python -m pip install -r requirements-dev.txt -c constraints.txt
```

Check Python dependency consistency:

```powershell
python -m pip check
```

Audit installed Python dependencies:

```powershell
python -m pip_audit
```

Build the frontend:

```powershell
cd frontend

npm run build
```

Audit frontend dependencies:

```powershell
npm audit
```

## Production Configuration

Production environment templates and startup scripts are included.

The backend is configured to run with one Uvicorn worker because
dataset locking and concurrency coordination are process-local.

The production frontend can be generated using:

```bash
npm ci
npm run build
```

The backend Linux startup command is:

```bash
bash start.sh
```

Production deployment requires valid credentials, HTTPS frontend
origins, appropriate resource limits, and suitable storage.

## Current Limitations

- Single-workspace architecture rather than multi-tenant SaaS.
- Local filesystem-based dataset and report storage.
- AI features depend on Gemini API availability and usage limits.
- Natural-language chat supports defined analytical intents.
- Large dataset performance depends on available resources.
- Production Linux execution and cloud capacity require verification.

## Project Status

Version 1.0.0

The source code, documentation and benchmarks are public.
The [interactive sales demo](https://sayyadparvej.github.io/DataMind-AI/)
runs entirely in your browser with 25 simulated transactions.

Run the full application locally to upload your own datasets,
generate reports and use Gemini-powered insights with your API key.

---

DataMind AI — From raw data to actionable insights.
