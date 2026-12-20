# DataMind AI — Frontend

The frontend application for DataMind AI, an AI-powered
automated data analytics platform.

It provides an interactive workspace for dataset management,
statistical analysis, data preparation, visualization,
AI-generated insights and report generation.

## Technology Stack

| Technology | Purpose |
|---|---|
| React 19 | User interface |
| Vite 8 | Development and production builds |
| Tailwind CSS 4 | Styling |
| React Router | Client-side navigation |
| Axios | Backend API communication |
| Plotly.js | Interactive visualizations |
| Lucide React | Interface icons |
| Inter | Typography |
| Oxlint | Static code analysis |

## Features

- Workspace authentication
- Centralized dashboard
- CSV and Excel uploads
- Dataset management
- Automated statistical analysis
- Interactive visualizations
- AI-generated insights
- Natural-language data chat
- Data quality assessment
- Data cleaning and transformations
- PDF and Excel report generation
- Dataset-specific workspace caching
- Centralized API error handling
- Responsive navigation

## Project Structure

```text
src/
├── components/
│   ├── auth/
│   ├── branding/
│   ├── dashboard/
│   ├── layout/
│   └── visualizations/
├── hooks/
├── lib/
├── pages/
├── services/
│   ├── api/
│   ├── auth/
│   └── cache/
├── styles/
├── App.jsx
├── index.css
└── main.jsx
```

## Prerequisites

- Node.js 24
- npm 11
- Running DataMind AI backend

## Installation

From the frontend directory, install dependencies.

```bash
npm ci
```

## Environment Configuration

Create a `.env` file using `.env.example` as a template.

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
```

Keep API keys, authentication secrets and workspace
passwords exclusively on the backend.

## Development

Start the development server.

```bash
npm run dev
```

Open http://localhost:5173 in your browser.

## Production Build

```bash
npm run build
```

Production assets are generated in the `dist` directory.

## Preview Production Build

```bash
npm run preview
```

## Code Quality

```bash
npm run lint
```

## Application Routes

| Route | Feature |
|---|---|
| `/` | Dashboard |
| `/upload` | Upload Data |
| `/datasets` | Dataset Library |
| `/analysis` | Statistical Analysis and Visualizations |
| `/insights` | AI Insights |
| `/chat` | Data Chat |
| `/quality` | Data Quality |
| `/cleaning` | Data Cleaning |
| `/transformations` | Data Transformations |
| `/reports` | Report Generation |

## Performance

The frontend uses route-based code splitting, lazy-loaded
visualization components and dataset-specific caching to
reduce initial loading and repeated API requests.

## Documentation

- [Project Overview](../README.md)
- [System Architecture](../docs/ARCHITECTURE.md)
- [API Reference](../docs/API_REFERENCE.md)
- [Performance Benchmarks](../docs/BENCHMARKS.md)
- [Deployment Guide](../docs/DEPLOYMENT.md)