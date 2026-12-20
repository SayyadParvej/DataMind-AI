# DataMind AI — Deployment Guide

## 1. Deployment Architecture

DataMind AI consists of two independently deployable services.

| Component | Technology |
|---|---|
| Frontend | React, Vite, Tailwind CSS |
| Backend | FastAPI, Uvicorn |
| Analytics Engine | DuckDB |
| Persistent Storage | Parquet and JSON |
| AI Integration | Google Gemini |
| PDF Reports | ReportLab |
| Excel Reports | OpenPyXL |

## 2. Runtime Requirements

| Requirement | Version |
|---|---|
| Python | 3.12 |
| Node.js | 24 |
| npm | 11 |
| Backend Workers | 1 |

The backend requires writable persistent storage.

## 3. Backend Configuration

### Installation

Set the backend root directory to `backend`.

Install production dependencies.

```bash
python -m pip install -r requirements.txt -c constraints.txt
python -m pip check
```

### Environment Variables

Use `.env.production.example` as the configuration template.

Configure the following variables through the hosting platform.

```dotenv
APP_ENV=production

CORS_ORIGINS=["https://your-frontend-domain.com"]

AUTH_ENABLED=true
AUTH_TOKEN_EXPIRY_HOURS=8

GEMINI_MODEL=gemini-3.1-flash-lite

DUCKDB_MEMORY_LIMIT=512MB
DUCKDB_THREADS=2
DUCKDB_MAX_CONCURRENT_QUERIES=1

MAX_CONCURRENT_UPLOADS=1

MAX_CSV_ROWS=5000000
MAX_DATASET_COLUMNS=200

MAX_CHART_POINTS=5000
MAX_CHART_RECOMMENDATIONS=12
```

Replace the frontend domain with the actual deployed origin.

Configure the following secrets separately.

| Variable | Requirement |
|---|---|
| GEMINI_API_KEY | Valid Gemini API key |
| WORKSPACE_PASSWORD | Random password of 16–256 characters |
| AUTH_SECRET_KEY | Independent random signing key of at least 64 characters |

Never commit production credentials to version control.

### Start Command

```bash
bash start.sh
```

Alternatively, start Uvicorn directly.

```bash
python -m uvicorn app.main:app \
  --host 0.0.0.0 \
  --port "${PORT:-8000}" \
  --workers 1
```

Use a single backend instance because dataset locking and
concurrency management operate within the application process.

## 4. Frontend Configuration

Set the frontend root directory to `frontend`.

Configure the production API address before building.

```dotenv
VITE_API_BASE_URL=https://your-backend-domain.com/api/v1
```

Replace the example domain with the deployed backend domain.

### Install Dependencies

```bash
npm ci
```

### Production Build

```bash
npm run build
```

### Hosting Configuration

| Setting | Value |
|---|---|
| Root Directory | frontend |
| Build Command | npm run build |
| Output Directory | dist |

Configure single-page application routing so that unmatched
page routes resolve to `/index.html`.

Rebuild the frontend whenever the API address changes.

Never place backend credentials in frontend environment variables.

## 5. Persistent Storage

The backend uses the following directories.

| Directory | Purpose |
|---|---|
| storage/datasets | Dataset files and metadata |
| storage/reports | Generated PDF and Excel reports |
| storage/temp | Temporary processing files |
| logs | Application logs |

Mount persistent storage at `backend/storage`.

Temporary storage may be cleared during application startup.

Maintain backups of datasets, metadata and generated reports.

Hosting environments with temporary filesystems may lose
uploaded datasets during restarts or redeployments.

## 6. Health Monitoring

### Liveness Check

```http
GET /health/live
```

Expected HTTP status code is `200`.

### Readiness Check

```http
GET /health
```

The readiness endpoint checks the following components.

- API availability
- DuckDB connectivity
- Persistent storage accessibility

| HTTP Status | Meaning |
|---|---|
| 200 | Application ready |
| 503 | Application degraded or temporarily busy |

## 7. Production Security Checklist

- [ ] Production environment enabled
- [ ] Workspace authentication enabled
- [ ] Strong workspace password configured
- [ ] Independent signing key configured
- [ ] Gemini API key stored securely
- [ ] HTTPS enabled
- [ ] Explicit CORS origin configured
- [ ] API documentation disabled in production
- [ ] Persistent storage configured
- [ ] Storage capacity limits configured
- [ ] Runtime directories excluded from Git

## 8. Post-Deployment Verification

- [ ] Backend liveness check passes
- [ ] Backend readiness check passes
- [ ] Unauthenticated dataset access returns HTTP 401
- [ ] Workspace login succeeds
- [ ] CSV upload succeeds
- [ ] Excel upload succeeds
- [ ] Dataset library loads
- [ ] Statistical analysis works
- [ ] Interactive visualizations render
- [ ] AI insights generate successfully
- [ ] Data Chat responds successfully
- [ ] Data quality analysis works
- [ ] Data cleaning preview and apply work
- [ ] Data transformations preview and apply work
- [ ] PDF and Excel reports download successfully
- [ ] Browser refresh preserves navigation
- [ ] Uploaded datasets survive backend restarts
- [ ] Logout prevents further workspace access

## 9. Resource Considerations

Application processing capacity depends on the hosting
environment's available memory, CPU, disk space, request
size limits and execution timeouts.

The configured application limits do not guarantee equivalent
capacity on every hosting platform.

Test deployments using the included sample dataset before
processing larger datasets.

For zero-cost hosting, confirm persistent storage availability
and AI service usage limits before deployment.

## 10. Deployment Limitations

- Single-workspace authentication
- Single backend instance
- Filesystem-based persistent storage
- Hosting-dependent processing capacity
- External AI service availability
- No independent multi-user dataset isolation

## 11. Rollback Procedure

1. Preserve the persistent storage volume.
2. Record the failing application version.
3. Restore the previous stable backend version.
4. Restore the corresponding frontend version.
5. Verify backend readiness.
6. Verify authentication and dataset accessibility.
7. Resume normal operation after verification.