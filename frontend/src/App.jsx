import AuthGuard from "./components/auth/AuthGuard";

import {
  Component,
  lazy,
  Suspense,
  useEffect,
  useState,
} from "react";

import {
  BrowserRouter,
  Routes,
  Route,
  useLocation,
  Navigate,
} from "react-router-dom";

import Sidebar from "./components/layout/sidebar";
import Header from "./components/layout/Header";
import StateMessage from "./components/StateMessage";

// Core page loaded during application startup.
import Dashboard from "./pages/Dashboard";

// Route-level lazy loading.
const UploadPage = lazy(
  () => import("./pages/Upload")
);

const AnalysisPage = lazy(
  () => import("./pages/Analysis")
);

const InsightsPage = lazy(
  () => import("./pages/Insights")
);

const DatasetsPage = lazy(
  () => import("./pages/Datasets")
);

const ChatPage = lazy(
  () => import("./pages/Chat")
);

const QualityPage = lazy(
  () => import("./pages/Quality")
);

const CleaningPage = lazy(
  () => import("./pages/Cleaning")
);

const TransformationsPage = lazy(
  () => import("./pages/Transformations")
);

const ReportsPage = lazy(
  () => import("./pages/Reports")
);

// Dataset synchronization constants.
const DATASET_ID_KEY =
  "datamind_dataset_id";

const DATASET_FILENAME_KEY =
  "datamind_filename";

const DATASET_CHANGED_EVENT =
  "datamind:dataset-changed";

// Retrieve the currently selected dataset.
function getStoredDataset() {
  const datasetId =
    localStorage.getItem(DATASET_ID_KEY) || "";

  const filename = datasetId
    ? localStorage.getItem(
        DATASET_FILENAME_KEY
      ) || ""
    : "";

  return {
    datasetId,
    filename,
  };
}

// Shared fallback displayed while
// a lazy-loaded page is being downloaded.
function PageLoading() {
  return (
    <StateMessage
      type="loading"
      title="Loading workspace"
      message="Please wait while we prepare this page."
    />
  );
}

// Prevent page loading or rendering errors
// from crashing the entire application.
class PageErrorBoundary extends Component {
  constructor(props) {
    super(props);

    this.state = {
      resetKey: props.resetKey,
      hasError: false,
    };
  }

  static getDerivedStateFromError() {
    return {
      hasError: true,
    };
  }

  componentDidCatch(error, errorInfo) {
    console.error(
      "DataMind AI page error:",
      error,
      errorInfo
    );
  }

  static getDerivedStateFromProps(
    { resetKey },
    state
  ) {
    if (resetKey === state.resetKey) {
      return null;
    }

    return {
      resetKey,
      hasError: false,
    };
  }

  render() {
    if (this.state.hasError) {
      return (
        <StateMessage
          type="error"
          title="Unable to load this page"
          message="An unexpected application error occurred. Reload the application to try again."
          actionLabel="Reload application"
          onRetry={() =>
            window.location.reload()
          }
        />
      );
    }

    return this.props.children;
  }
}

function AppLayout() {
  const location = useLocation();

  const [sidebarPath, setSidebarPath] =
    useState(null);

  const isSidebarOpen =
    sidebarPath === location.pathname;

  const [activeDataset, setActiveDataset] =
    useState(getStoredDataset);

  const [datasetRevision, setDatasetRevision] =
    useState(0);

  const activeDatasetId =
    activeDataset.datasetId;

  // Synchronize dataset selection across
  // all application pages.
  useEffect(() => {
    function syncDataset() {
      const storedDataset =
        getStoredDataset();

      setActiveDataset((previous) => {
        if (
          previous.datasetId ===
            storedDataset.datasetId &&
          previous.filename ===
            storedDataset.filename
        ) {
          return previous;
        }

        return storedDataset;
      });

      // Refresh the Header dataset list
      // even if the active ID is unchanged.
      setDatasetRevision(
        (previous) => previous + 1
      );
    }

    function handleStorageChange(event) {
      if (
        event.key === DATASET_ID_KEY ||
        event.key === DATASET_FILENAME_KEY ||
        event.key === null
      ) {
        syncDataset();
      }
    }

    window.addEventListener(
      DATASET_CHANGED_EVENT,
      syncDataset
    );

    window.addEventListener(
      "storage",
      handleStorageChange
    );

    return () => {
      window.removeEventListener(
        DATASET_CHANGED_EVENT,
        syncDataset
      );

      window.removeEventListener(
        "storage",
        handleStorageChange
      );
    };
  }, []);

  // Clear stale navigation state after route changes.
  if (
    sidebarPath !== null &&
    sidebarPath !== location.pathname
  ) {
    setSidebarPath(null);
  }

  // Close mobile navigation using Escape.
  useEffect(() => {
    if (!isSidebarOpen) return;

    function handleKeyDown(event) {
      if (event.key === "Escape") {
        setSidebarPath(null);
      }
    }

    window.addEventListener(
      "keydown",
      handleKeyDown
    );

    return () => {
      window.removeEventListener(
        "keydown",
        handleKeyDown
      );
    };
  }, [isSidebarOpen]);

  // Update the globally selected dataset.
  function handleDatasetChange(
    datasetId,
    filename
  ) {
    const normalizedId =
      String(datasetId || "");

    const normalizedFilename =
      String(filename || "");

    if (normalizedId) {
      localStorage.setItem(
        DATASET_ID_KEY,
        normalizedId
      );

      if (normalizedFilename) {
        localStorage.setItem(
          DATASET_FILENAME_KEY,
          normalizedFilename
        );
      } else {
        localStorage.removeItem(
          DATASET_FILENAME_KEY
        );
      }
    } else {
      localStorage.removeItem(
        DATASET_ID_KEY
      );

      localStorage.removeItem(
        DATASET_FILENAME_KEY
      );
    }

    window.dispatchEvent(
      new Event(DATASET_CHANGED_EVENT)
    );
  }

  // Only dataset-dependent pages remount
  // when the active dataset changes.
  const datasetPageKey =
    activeDatasetId || "no-dataset";

  // Reset page error state when navigating
  // or selecting another dataset.
  const pageResetKey =
    `${location.pathname}:${datasetPageKey}`;

  return (
    <div className="min-h-screen bg-[var(--dm-background)]">

      {/* Application Sidebar */}
      <Sidebar
        isOpen={isSidebarOpen}
        onClose={() =>
          setSidebarPath(null)
        }
      />

      {/* Main Workspace */}
      <div className="min-h-screen min-w-0 md:ml-[248px]">

        {/* Global Header */}
        <Header
          onMenuClick={() =>
            setSidebarPath(location.pathname)
          }
          activeDatasetId={activeDatasetId}
          activeDatasetFilename={
            activeDataset.filename
          }
          datasetRevision={datasetRevision}
          onDatasetChange={
            handleDatasetChange
          }
        />

        {/* Application Content */}
        <main
          id="main-content"
          className="mx-auto w-full min-w-0 max-w-[1600px] p-4 sm:p-6 lg:p-8"
        >
          <PageErrorBoundary
            resetKey={pageResetKey}
          >
            <Suspense
              fallback={<PageLoading />}
            >
              <Routes>

                {/* Dashboard */}
                <Route
                  path="/"
                  element={
                    <Dashboard
                      key={datasetPageKey}
                    />
                  }
                />

                {/* Persistent Upload Page */}
                <Route
                  path="/upload"
                  element={<UploadPage />}
                />

                {/* Persistent Dataset Library */}
                <Route
                  path="/datasets"
                  element={<DatasetsPage />}
                />

                {/* Dataset Analysis */}
                <Route
                  path="/analysis"
                  element={
                    <AnalysisPage
                      key={datasetPageKey}
                    />
                  }
                />

                {/* Data Quality */}
                <Route
                  path="/quality"
                  element={
                    <QualityPage
                      key={datasetPageKey}
                    />
                  }
                />

                {/* Data Cleaning */}
                <Route
                  path="/cleaning"
                  element={
                    <CleaningPage
                      key={datasetPageKey}
                    />
                  }
                />

                {/* Data Transformations */}
                <Route
                  path="/transformations"
                  element={
                    <TransformationsPage
                      key={datasetPageKey}
                    />
                  }
                />

                {/* Report Generation */}
                <Route
                  path="/reports"
                  element={
                    <ReportsPage
                      key={datasetPageKey}
                    />
                  }
                />

                {/* AI Insights */}
                <Route
                  path="/insights"
                  element={
                    <InsightsPage
                      key={datasetPageKey}
                    />
                  }
                />

                {/* Natural Language Chat */}
                <Route
                  path="/chat"
                  element={
                    <ChatPage
                      key={datasetPageKey}
                    />
                  }
                />

                {/* Unknown Route Fallback */}
                <Route
                  path="*"
                  element={
                    <Navigate
                      to="/"
                      replace
                    />
                  }
                />

              </Routes>
            </Suspense>
          </PageErrorBoundary>
        </main>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthGuard>
        <AppLayout />
      </AuthGuard>
    </BrowserRouter>
  );
}