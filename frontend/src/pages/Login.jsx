import { useEffect, useRef, useState } from "react";

import {
  AlertCircle,
  ArrowRight,
  Eye,
  EyeOff,
  LoaderCircle,
  LockKeyhole,
  ShieldCheck,
} from "lucide-react";

import BrandLogo from "../components/branding/BrandLogo";

import {
  loginWorkspace,
} from "../services/api/auth";


export default function Login({ onAuthenticated }) {
  const [password, setPassword] = useState("");

  const [showPassword, setShowPassword] =
    useState(false);

  const [loading, setLoading] = useState(false);

  const [error, setError] = useState("");

  const [retryUntil, setRetryUntil] = useState(0);

  const [remainingSeconds, setRemainingSeconds] =
    useState(0);

  const requestInProgress = useRef(false);

  const passwordRef = useRef(null);


  useEffect(() => {
    document.title = "Sign in | DataMind AI";
  }, []);


  // Update the rate-limit countdown.
  useEffect(() => {
    if (!retryUntil) return;

    function updateCountdown() {
      const remaining = Math.max(
        0,
        Math.ceil(
          (retryUntil - Date.now()) / 1000
        )
      );

      setRemainingSeconds(remaining);

      if (remaining === 0) {
        setRetryUntil(0);
      }
    }

    updateCountdown();

    const timer = window.setInterval(
      updateCountdown,
      1000
    );

    return () => {
      window.clearInterval(timer);
    };
  }, [retryUntil]);


  async function handleSubmit(event) {
    event.preventDefault();

    if (
      requestInProgress.current ||
      retryUntil > Date.now()
    ) {
      return;
    }

    if (!password) {
      setError(
        "Please enter your workspace password."
      );

      passwordRef.current?.focus();

      return;
    }

    requestInProgress.current = true;

    setLoading(true);
    setError("");

    try {
      const session = await loginWorkspace(password);

      setPassword("");
      setShowPassword(false);

      onAuthenticated?.(session);

    } catch (err) {
      const status = err.response?.status;

      if (status === 429) {
        const retryAfter = Math.max(
          1,
          Number(err.retryAfter) || 60
        );

        setRetryUntil(
          Date.now() + retryAfter * 1000
        );

        setRemainingSeconds(
          Math.ceil(retryAfter)
        );

        setError(
          "Too many login attempts. Please wait before trying again."
        );

      } else if (status === 401) {
        setError(
          "Incorrect workspace password. Please try again."
        );

      } else {
        setError(
          err.userMessage ||
          err.message ||
          "Unable to access the workspace."
        );
      }

      setPassword("");
      setShowPassword(false);

    } finally {
      requestInProgress.current = false;
      setLoading(false);
    }
  }


  const rateLimited =
    remainingSeconds > 0;

  const submitDisabled =
    loading ||
    rateLimited ||
    !password;


  return (
    <main className="flex min-h-screen items-center justify-center bg-[var(--dm-background)] px-4 py-12">

      <div className="w-full max-w-[440px]">

        {/* Application branding */}
        <div className="mb-8 flex justify-center">
          <BrandLogo
            size={44}
            showText={true}
          />
        </div>

        {/* Login card */}
        <section
          aria-labelledby="login-title"
          className="rounded-xl border border-[var(--dm-border)] bg-white p-6 shadow-[var(--dm-shadow-sm)] sm:p-8"
        >

          {/* Security icon */}
          <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-lg bg-[#EAF1F8] text-[var(--dm-brand)]">
            <LockKeyhole
              size={23}
              strokeWidth={1.8}
              aria-hidden="true"
            />
          </div>

          {/* Heading */}
          <h1
            id="login-title"
            className="text-2xl font-semibold tracking-tight text-[var(--dm-text-primary)]"
          >
            Welcome to your workspace
          </h1>

          <p className="mt-2 text-sm leading-6 text-[var(--dm-text-secondary)]">
            Enter your workspace password to securely
            access DataMind AI.
          </p>

          {/* Login form */}
          <form
            onSubmit={handleSubmit}
            className="mt-7 space-y-5"
          >

            <div>
              <label
                htmlFor="workspace-password"
                className="mb-2 block text-sm font-medium text-[var(--dm-text-primary)]"
              >
                Workspace password
              </label>

              <div className="relative">

                <LockKeyhole
                  size={16}
                  aria-hidden="true"
                  className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-[var(--dm-text-muted)]"
                />

                <input
                  ref={passwordRef}
                  id="workspace-password"
                  name="password"
                  type={
                    showPassword
                      ? "text"
                      : "password"
                  }
                  value={password}
                  onChange={(event) => {
                    setPassword(event.target.value);

                    if (!rateLimited) {
                      setError("");
                    }
                  }}
                  autoComplete="current-password"
                  placeholder="Enter your password"
                  maxLength={256}
                  required
                  disabled={loading || rateLimited}
                  aria-invalid={Boolean(error)}
                  aria-describedby={
                    error ? "login-error" : undefined
                  }
                  className="h-11 w-full rounded-lg border border-[var(--dm-border)] bg-white pl-10 pr-11 text-sm text-[var(--dm-text-primary)] outline-none transition focus:border-[var(--dm-brand)] focus:ring-2 focus:ring-[#315E91]/10 disabled:bg-slate-50 disabled:opacity-70"
                />

                {/* Password visibility toggle */}
                <button
                  type="button"
                  onClick={() =>
                    setShowPassword(
                      (previous) => !previous
                    )
                  }
                  disabled={loading}
                  aria-label={
                    showPassword
                      ? "Hide password"
                      : "Show password"
                  }
                  aria-pressed={showPassword}
                  className="absolute right-2 top-1/2 flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-md text-[var(--dm-text-muted)] transition hover:bg-slate-100 hover:text-[var(--dm-text-primary)]"
                >
                  {showPassword ? (
                    <EyeOff size={17} />
                  ) : (
                    <Eye size={17} />
                  )}
                </button>

              </div>
            </div>

            {/* Authentication error */}
            {error && (
              <div
                id="login-error"
                role="alert"
                className="flex items-start gap-2.5 rounded-lg border border-red-200 bg-red-50 p-3 text-sm leading-5 text-red-700"
              >
                <AlertCircle
                  size={17}
                  className="mt-0.5 shrink-0"
                  aria-hidden="true"
                />

                <span>{error}</span>
              </div>
            )}

            {/* Submit button */}
            <button
              type="submit"
              disabled={submitDisabled}
              aria-busy={loading}
              className="flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-[#172B4D] px-4 text-sm font-medium text-white transition hover:bg-[#233F66] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#315E91] focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? (
                <>
                  <LoaderCircle
                    size={17}
                    className="animate-spin"
                  />
                  Authenticating...
                </>
              ) : rateLimited ? (
                <>
                  Try again in {remainingSeconds}s
                </>
              ) : (
                <>
                  Access workspace

                  <ArrowRight size={16} />
                </>
              )}
            </button>

            <a
              data-datamind-demo="sales"
              href={`${import.meta.env.BASE_URL}demo.html`}
              className="mt-4 flex w-full items-center justify-center rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold hover:bg-slate-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2"
              style={{ color: "#245584" }}
            >
              Try demo
              <span aria-hidden="true" className="ml-2">→</span>
            </a>
          </form>

          {/* Security information */}
          <div className="mt-6 border-t border-[var(--dm-border)] pt-5">
            <div className="flex items-center justify-center gap-2 text-xs text-[var(--dm-text-secondary)]">
              <ShieldCheck
                size={15}
                aria-hidden="true"
              />

              Protected analytics workspace
            </div>
          </div>

        </section>

        {/* Footer */}
        <p className="mt-6 text-center text-xs text-[var(--dm-text-muted)]">
          DataMind AI · Version 1.0.0
        </p>

      </div>

    </main>
  );
}