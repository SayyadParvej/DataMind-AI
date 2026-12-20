# DataMind AI — Performance Benchmarks

Version: 1.0.0

## 1. Overview

DataMind AI uses DuckDB and Apache Parquet to support efficient
analytical processing of structured datasets.

This document presents selected performance measurements collected
during local application development.

The benchmark objectives were to evaluate:

- Analytical processing performance
- Visualization generation performance
- Large dataset processing capabilities
- Natural-language analytical query execution
- Cache effectiveness
- Resource-aware analytical execution

## 2. Benchmark Environment

| Component | Specification |
|---|---|
| Laptop | Samsung Galaxy Book 4 |
| Processor | Intel Core i5 |
| RAM | 16 GB |
| Storage | 512 GB SSD |
| Graphics | Intel Iris Xe |
| Operating system | Windows |
| Python | 3.12.10 |
| Analytical engine | DuckDB |
| Dataset storage | Apache Parquet |
| Execution environment | Local development |

The analytical engine runs on the CPU and does not require
a dedicated GPU.

## 3. Analytical Resource Configuration

| Parameter | Local configuration |
|---|---:|
| DuckDB memory limit | 2 GB |
| DuckDB threads | 4 |
| Concurrent analytical queries | 2 |
| Concurrent uploads | 2 |
| Query slot timeout | 30 seconds |
| DuckDB temporary storage limit | 1 GB |
| Maximum CSV rows | 5,000,000 |
| Maximum dataset columns | 200 |
| Maximum chart data points | 5,000 |
| Maximum chart recommendations | 12 |

These settings describe the local development configuration.

Some resource protection mechanisms were introduced after the
original benchmarks were collected. Consequently, the table
should not be interpreted as an exact historical configuration
snapshot for every measurement.

## 4. Automated Analysis Benchmarks

The automated analysis engine performs operations including:

- Dataset profiling
- Column classification
- Descriptive statistics
- Numerical and categorical distributions
- Correlation analysis
- Outlier detection
- Datetime analysis
- Business metric calculation

### Observed Results

| Dataset size | Analysis execution time |
|---:|---:|
| 100,000 rows | 0.766 seconds |
| 1,000,000 rows | 2.085 seconds |

Increasing the dataset size from 100,000 to 1,000,000 rows
increased the observed execution time by approximately 2.72 times.

This represents a tenfold increase in dataset rows for the
selected benchmark workload.

The results should not be interpreted as a universal complexity
guarantee because analytical performance also depends on column
count, data types, cardinality, and query complexity.

## 5. Visualization Benchmarks

The visualization engine generates chart recommendations and
executes analytical queries to produce chart-ready data.

### Observed Results

| Dataset size | Recommendations | Chart generation |
|---:|---:|---:|
| 100,000 rows | 0.308 s | 1.185 s |
| 1,000,000 rows | 0.348 s | 0.981 s |
| 5,000,000 rows | 1.016 s | 1.459 s |

### Combined Recorded Stage Times

| Dataset size | Recommendations + generation |
|---:|---:|
| 100,000 rows | 1.493 s |
| 1,000,000 rows | 1.329 s |
| 5,000,000 rows | 2.475 s |

The combined values are calculated by adding the recorded
recommendation and chart generation stage durations.

They are not independently measured end-to-end browser
response times.

Chart generation supports:

- Bar charts
- Line charts
- Histograms
- Scatter plots
- Box plots
- Correlation heatmaps

The visualization engine limits chart data points to avoid
sending unnecessarily large datasets to the browser.

The recorded results demonstrate successful visualization
processing for the selected five-million-row benchmark dataset.

The lower chart generation time at one million rows compared
with 100,000 rows may reflect execution variability, caching,
dataset characteristics, or other environmental factors.

The available measurements do not establish the exact cause.

## 6. Data Chat Benchmarks

The data chat engine translates supported natural-language
questions into controlled analytical operations.

DuckDB performs the analytical computation, while Gemini
provides natural-language explanations where applicable.

The following measurements were collected using a
100,000-row dataset.

| Analytical operation | Uncached | Cached | Speedup |
|---|---:|---:|---:|
| Total aggregation | 0.1698 s | 0.0324 s | 5.24x |
| Average aggregation | 0.1585 s | 0.0342 s | 4.63x |
| Top values | 0.1797 s | 0.0449 s | 4.00x |
| Regional aggregation | 0.1993 s | 0.0398 s | 5.01x |
| Monthly trend | 0.1726 s | 0.0459 s | 3.76x |

### Average Recorded Execution Time

| Execution mode | Mean duration |
|---|---:|
| Uncached | 0.17598 seconds |
| Cached | 0.03944 seconds |

### Cache Performance Improvement

- Average uncached execution: approximately 176 ms
- Average cached execution: approximately 39 ms
- Average latency reduction: approximately 77.6%
- Speedup based on mean durations: approximately 4.46x

These results represent the recorded analytical benchmark
operations.

They should not be interpreted as guaranteed end-to-end
AI chat response times, which may additionally include
network latency and Gemini response generation.

## 7. Performance Optimization Techniques

### 7.1 Columnar Storage

Uploaded datasets are converted into Apache Parquet format.

Benefits include:

- Column-oriented data access
- Data compression
- Efficient analytical scans
- Reduced unnecessary column loading
- Compatibility with DuckDB analytical execution

### 7.2 Embedded Analytical Processing

DuckDB executes analytical SQL directly against Parquet files.

This avoids requiring a separate database server for the
current application architecture.

### 7.3 Controlled Chart Data Volume

The visualization engine limits the number of chart data
points and recommendations.

This reduces unnecessary response payload sizes and
browser rendering workloads.

### 7.4 Analytical Caching

The application uses caching mechanisms to reduce repeated
analytical computation and repeated API requests.

Frontend cache mechanisms include:

- Dataset-specific cache keys
- Cache expiration
- Bounded cache entries
- In-flight request deduplication
- Dataset-specific cache invalidation
- Workspace state preservation during navigation

### 7.5 Streaming Excel Ingestion

Excel ingestion uses OpenPyXL in read-only mode.

Worksheet data is converted into a bounded temporary CSV
before processing through the DuckDB ingestion pipeline.

This reduces the need to load complete Excel workbooks
into memory.

### 7.6 Resource-Aware Execution

Resource protection mechanisms include:

- DuckDB memory configuration
- Controlled analytical thread count
- Bounded concurrency semaphores
- Dataset-level locking
- Query slot timeouts
- Temporary storage limits
- Storage capacity checks
- Bounded intermediate CSV writing

These mechanisms reduce resource exhaustion risks but do not
guarantee that the application cannot exceed host resources.

### 7.7 Frontend Loading Optimization

Frontend performance mechanisms include:

- Lazy-loaded application pages
- Lazy-loaded chart components
- Configured Plotly module
- Production Vite builds
- Workspace state preservation
- API response caching

### 7.8 Structured AI Input

AI insight generation uses compact analytical summaries
instead of sending complete raw datasets to Gemini.

This limits the amount of analytical information submitted
to the external AI service.

## 8. Dataset Processing Limits

| Resource | Application limit |
|---|---:|
| CSV upload size | 500 MiB |
| Excel upload size | 50 MiB |
| CSV dataset rows | 5,000,000 |
| Excel dataset rows | 100,000 |
| Dataset columns | 200 |
| Chart data points | 5,000 |
| Chart recommendations | 12 |

These limits are application-level configuration and
validation constraints.

They do not guarantee that every dataset within the limits
can be processed successfully on every deployment environment.

Wide datasets, high-cardinality columns, expensive analytical
operations, and limited storage can increase resource usage.

## 9. Benchmark Reproduction

The repository contains the following benchmark scripts:

    backend/
        benchmarks/benchmark_analysis.py
        benchmarks/benchmark_chat.py
        benchmarks/benchmark_visualizations.py

Before running benchmarks:

1. Configure the backend environment.
2. Activate the Python virtual environment.
3. Install the required dependencies.
4. Review the dataset inputs and parameters used by each script.
5. Ensure sufficient memory and storage are available.

From the backend directory, the scripts can be invoked using:

    python -m benchmarks.benchmark_visualizations
    python -m benchmarks.benchmark_analysis
    python -m benchmarks.benchmark_chat

Additional dataset preparation or script configuration may
be required depending on the benchmark implementation.

The included sample sales dataset is intended for functional
demonstration rather than large-scale performance measurement.

## 10. Production Performance Considerations

Production performance depends on:

- Available CPU resources
- Available process memory
- Disk capacity and throughput
- Temporary storage availability
- Dataset width and complexity
- Concurrent workload
- External AI service latency
- Network performance
- Hosting provider restrictions

The production environment template uses more conservative
resource settings than the local development environment.

Local benchmark results must not be treated as verified
performance results for a free cloud hosting environment.

## 11. Benchmark Limitations

The reported measurements have the following limitations:

- Measurements were collected during local development.
- Results represent selected observed benchmark executions.
- Repeated-run statistical distributions are not documented.
- P95 and P99 latency measurements are not available.
- Peak process memory usage is not documented.
- Multi-user load testing is not documented.
- Cloud deployment performance is not verified.
- External AI response latency is not included as a separate
  measured benchmark.
- The final production configuration has not been benchmarked
  under cloud hosting resource limits.
- Results are not independent third-party measurements.

The benchmark results should therefore be used as evidence
of observed local processing capability rather than formal
service-level guarantees.

## 12. Performance Summary

| Metric | Observed result |
|---|---|
| Analysis of 100,000 rows | 0.766 seconds |
| Analysis of 1,000,000 rows | 2.085 seconds |
| Chart recommendations for 5 million rows | 1.016 seconds |
| Chart generation for 5 million rows | 1.459 seconds |
| Average uncached chat analytical operation | 176 ms |
| Average cached chat analytical operation | 39 ms |
| Average analytical cache latency reduction | 77.6% |
| Analytical cache speedup | 4.46x |

## 13. Conclusion

The recorded local benchmarks demonstrate the ability of
DataMind AI to process large structured datasets using
DuckDB and Apache Parquet.

Columnar storage, controlled analytical execution, bounded
chart data, and caching contribute to an efficient analytical
workflow.

Further production benchmarking would be required to establish
reliable performance targets for a specific cloud environment.

---

DataMind AI v1.0.0
Performance and Benchmark Documentation
