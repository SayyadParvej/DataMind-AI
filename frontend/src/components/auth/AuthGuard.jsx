import { useEffect, useState } from "react";

import {
  AlertCircle,
  LoaderCircle,
  RefreshCw,
} from "lucide-react";

import BrandLogo from "../branding/BrandLogo";

import Login from "../../pages/Login";

import {
  initializeAuthentication,
} from "../../services/api/auth";

import {
  AUTH_CHANGED_EVENT,
  getSession,
  checkSessionExpiry,
} from "../../services/auth/session";


const INITIAL_STATE = {
  loading: true,
  authEnabled: null,
  authenticated: false,
  error: "",
};


export default function AuthGuard({ children }) {
  const [state, setState] =
    useState(INITIAL_STATE);

  const [retryKey, setRetryKey] =
    useState(0);


  // Check backend authentication configuration
  // and restore an existing session.
  useEffect(() => {
    let active = true;

    async function initialize() {
      try {
        const result =
          await initializeAuthentication();

        if (!active) return;

        setState({
          loading: false,
          authEnabled: result.authEnabled,
          authenticated:
            result.authenticated &&
            (
              !result.authEnabled ||
              Boolean(getSession())
            ),
          error: "",
        });

      } catch (error) {
        if (!active) return;

        setState({
          loading: false,
          authEnabled: null,
          authenticated: false,
          error:
            error.userMessage ||
            error.message ||
            "Unable to initialize the workspace.",
        });
      }
    }

    initialize();

    return () => {
      active = false;
    };
  }, [retryKey]);


  // Respond to login, logout and token expiry.
  useEffect(() => {
    function handleAuthChange() {
      const session = getSession();

      setState((previous) => {
        if (
          previous.loading ||
          previous.authEnabled !== true
        ) {
          return previous;
        }

        return {
          ...previous,
          authenticated: Boolean(session),
        };
      });
    }

    window.addEventListener(
      AUTH_CHANGED_EVENT,
      handleAuthChange
    );

    function handleWindowFocus() {
      if (state.authEnabled === true) {
        checkSessionExpiry();
        handleAuthChange();
      }
    }

    function handleVisibilityChange() {
      if (document.visibilityState === "visible") {
        handleWindowFocus();
      }
    }

    window.addEventListener(
      "focus",
      handleWindowFocus
    );

    document.addEventListener(
      "visibilitychange",
      handleVisibilityChange
    );

    return () => {
      window.removeEventListener(
        AUTH_CHANGED_EVENT,
        handleAuthChange
      );

      window.removeEventListener(
        "focus",
        handleWindowFocus
      );

      document.removeEventListener(
        "visibilitychange",
        handleVisibilityChange
      );
    };
  }, [state.authEnabled]);


  function handleAuthenticated() {
    setState((previous) => ({
      ...previous,
      authenticated: Boolean(getSession()),
      error: "",
    }));
  }


  // Authentication initialization screen.
  if (state.loading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[var(--dm-background)] px-4">

        <div
          role="status"
          className="flex flex-col items-center gap-5"
        >
          <BrandLogo
            size={44}
            showText={true}
          />

          <div className="flex items-center gap-2 text-sm text-[var(--dm-text-secondary)]">
            <LoaderCircle
              size={18}
              className="animate-spin text-[var(--dm-brand)]"
            />

            Initializing workspace...
          </div>
        </div>

      </main>
    );
  }


  // Fail closed when backend authentication
  // configuration cannot be verified.
  if (state.error) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[var(--dm-background)] px-4">

        <div className="w-full max-w-[440px]">

          <div className="mb-8 flex justify-center">
            <BrandLogo
              size={44}
              showText={true}
            />
          </div>

          <section
            role="alert"
            className="rounded-xl border border-[var(--dm-border)] bg-white p-8 shadow-[var(--dm-shadow-sm)]"
          >
            <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-lg bg-amber-50 text-amber-600">
              <AlertCircle size={24} />
            </div>

            <h1 className="text-xl font-semibold text-[var(--dm-text-primary)]">
              Workspace unavailable
            </h1>

            <p className="mt-3 text-sm leading-6 text-[var(--dm-text-secondary)]">
              {state.error}
            </p>

            <button
              type="button"
              onClick={() => {
                setState(INITIAL_STATE);

                setRetryKey(
                  (previous) => previous + 1
                );
              }}
              className="mt-6 flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-[#172B4D] text-sm font-medium text-white transition hover:bg-[#233F66]"
            >
              <RefreshCw size={16} />

              Try again
            </button>

          </section>

        </div>

      </main>
    );
  }


  // Require authentication when enabled.
  if (
    state.authEnabled &&
    !state.authenticated
  ) {
    return (
      <Login
        onAuthenticated={handleAuthenticated}
      />
    );
  }


  // Mount the workspace only after authorization.
  return children;
}