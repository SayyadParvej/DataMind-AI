
import { useEffect, useState } from "react";
import { checkBackendHealth } from "../services/api/health";

export default function BackendStatus() {
  const [status, setStatus] = useState("checking");
  const [details, setDetails] = useState("");

  useEffect(() => {
    async function verifyConnection() {
      const result = await checkBackendHealth();

      if (result.connected) {
        setStatus("connected");
        setDetails(result.data.message || result.data.status);
      } else {
        setStatus("disconnected");
        setDetails(result.error);
      }
    }

    verifyConnection();
  }, []);

  return (
    <div className="mb-6 rounded-lg border border-[var(--dm-border)] bg-white px-4 py-3">
      <div className="flex items-center gap-2">
        <span
          className={`h-2.5 w-2.5 rounded-full ${
            status === "connected"
              ? "bg-emerald-600"
              : status === "disconnected"
                ? "bg-red-600"
                : "bg-amber-500"
          }`}
        />

        <p className="text-sm font-medium text-[var(--dm-text-primary)]">
          Backend:{" "}
          {status === "checking"
            ? "Checking connection..."
            : status === "connected"
              ? "Connected"
              : "Disconnected"}
        </p>
      </div>

      {details && (
        <p className="mt-1 text-xs text-[var(--dm-text-secondary)]">
          {details}
        </p>
      )}
    </div>
  );
}
