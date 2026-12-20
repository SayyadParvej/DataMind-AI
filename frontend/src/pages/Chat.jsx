import useChatWorkspace from "../hooks/useChatWorkspace";
import { useEffect, useRef, useState } from "react";
import {
  Bot,
  Send,
  User,
  Database,
  Sparkles,
  ChevronDown,
  ChevronUp,
  LoaderCircle,
  MessageSquare,
  AlertCircle,
  RefreshCw,
  Plus,
} from "lucide-react";


import StateMessage from "../components/StateMessage";

const SUGGESTED_QUESTIONS = [
  "Which product has the highest sales?",
  "Compare sales across regions",
  "What is the total sales?",
  "What is the average profit?",
  "Are there any missing values?",
  "Summarize this dataset",
];

const MAX_QUESTION_LENGTH = 500;

function formatNumber(value) {
  if (value === null || value === undefined) {
    return "—";
  }

  if (typeof value === "number") {
    if (!Number.isFinite(value)) {
      return "—";
    }

    return new Intl.NumberFormat("en-IN", {
      maximumFractionDigits: 2,
    }).format(value);
  }

  if (typeof value === "boolean") {
    return value ? "Yes" : "No";
  }

  if (typeof value === "object") {
    return JSON.stringify(value);
  }

  return String(value);
}

function formatLabel(value) {
  return String(value || "")
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) =>
      letter.toUpperCase()
    );
}

function CalculationTable({ rows }) {
  if (!Array.isArray(rows) || !rows.length) {
    return (
      <p className="text-xs text-slate-500">
        No calculation records available.
      </p>
    );
  }

  const normalizedRows = rows.map((item) => {
    if (
      item &&
      typeof item === "object" &&
      !Array.isArray(item)
    ) {
      return item;
    }

    return { value: item };
  });

  const columns = [
    ...new Set(
      normalizedRows.flatMap((item) =>
        Object.keys(item)
      )
    ),
  ];

  if (!columns.length) return null;

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-slate-200 text-left text-xs text-slate-500">
            {columns.map((column) => (
              <th
                key={column}
                className="whitespace-nowrap px-3 py-2 font-medium"
              >
                {formatLabel(column)}
              </th>
            ))}
          </tr>
        </thead>

        <tbody>
          {normalizedRows.map((item, index) => (
            <tr
              key={index}
              className="border-b border-slate-100 last:border-0"
            >
              {columns.map((column) => (
                <td
                  key={column}
                  className="break-words px-3 py-2 text-slate-700"
                >
                  {formatNumber(item[column])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CalculationDetails({ calculation }) {
  const [expanded, setExpanded] =
    useState(false);

  if (
    !calculation ||
    typeof calculation !== "object"
  ) {
    return null;
  }

  const calculationData =
    calculation.data &&
    typeof calculation.data === "object"
      ? calculation.data
      : {};

  const scalarValues = Object.entries(
    calculationData
  ).filter(
    ([, value]) =>
      value === null ||
      typeof value !== "object"
  );

  const tableValues = Object.entries(
    calculationData
  ).filter(([, value]) =>
    Array.isArray(value)
  );

  const objectValues = Object.entries(
    calculationData
  ).filter(
    ([, value]) =>
      value &&
      typeof value === "object" &&
      !Array.isArray(value)
  );

  return (
    <div className="mt-4 overflow-hidden rounded-lg border border-slate-200 bg-white">
      <button
        type="button"
        aria-expanded={expanded}
        onClick={() =>
          setExpanded((previous) => !previous)
        }
        className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left text-sm font-medium text-slate-700 transition hover:bg-slate-50"
      >
        <span>Calculation details</span>

        {expanded ? (
          <ChevronUp size={16} />
        ) : (
          <ChevronDown size={16} />
        )}
      </button>

      {expanded && (
        <div className="space-y-5 border-t border-slate-200 p-4">

          {/* Calculation metadata */}
          <div className="grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
            <div>
              <p className="text-xs text-slate-500">
                Intent
              </p>

              <p className="mt-1 break-words font-medium text-slate-800">
                {formatLabel(
                  calculation.intent
                ) || "Not applicable"}
              </p>
            </div>

            <div>
              <p className="text-xs text-slate-500">
                Metric
              </p>

              <p className="mt-1 break-words font-medium text-slate-800">
                {calculation.metric_column ||
                  "Not applicable"}
              </p>
            </div>

            <div>
              <p className="text-xs text-slate-500">
                Grouped by
              </p>

              <p className="mt-1 break-words font-medium text-slate-800">
                {calculation.group_column ||
                  "Not applicable"}
              </p>
            </div>
          </div>

          {/* Scalar calculation results */}
          {scalarValues.length > 0 && (
            <div>
              <p className="mb-3 text-xs font-semibold uppercase tracking-wide text-slate-500">
                Calculated results
              </p>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                {scalarValues.map(
                  ([key, value]) => (
                    <div
                      key={key}
                      className="rounded-lg border border-slate-100 bg-slate-50 p-3"
                    >
                      <p className="text-xs text-slate-500">
                        {formatLabel(key)}
                      </p>

                      <p className="mt-1 break-words text-sm font-semibold text-slate-800">
                        {formatNumber(value)}
                      </p>
                    </div>
                  )
                )}
              </div>
            </div>
          )}

          {/* Tabular calculation results */}
          {tableValues.map(([key, rows]) => (
            <div key={key}>
              <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                {formatLabel(key)}
              </p>

              <CalculationTable rows={rows} />
            </div>
          ))}

          {/* Nested calculation results */}
          {objectValues.map(([key, value]) => (
            <div key={key}>
              <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                {formatLabel(key)}
              </p>

              <div className="divide-y divide-slate-100 rounded-lg border border-slate-200">
                {Object.entries(value).map(
                  ([name, result]) => (
                    <div
                      key={name}
                      className="flex flex-wrap items-start justify-between gap-3 px-3 py-2 text-sm"
                    >
                      <span className="text-slate-500">
                        {formatLabel(name)}
                      </span>

                      <span className="min-w-0 break-all font-medium text-slate-800">
                        {formatNumber(result)}
                      </span>
                    </div>
                  )
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function ChatMessage({ message }) {
  const isUser = message.role === "user";

  return (
    <div
      className={`flex min-w-0 gap-2 sm:gap-3 ${
        isUser
          ? "justify-end"
          : "justify-start"
      }`}
    >
      {!isUser && (
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600">
          <Bot size={19} />
        </div>
      )}

      <div
        className={`min-w-0 max-w-[85%] rounded-xl px-4 py-3 ${
          isUser
            ? "bg-[var(--dm-brand)] text-white"
            : "border border-slate-200 bg-white text-slate-700"
        }`}
      >
        <div className="mb-2 flex items-center gap-2 text-xs font-medium opacity-75">
          {isUser ? (
            <User size={13} />
          ) : (
            <Sparkles size={13} />
          )}

          {isUser ? "You" : "DataMind AI"}
        </div>

        <p className="whitespace-pre-wrap break-words text-sm leading-6">
          {message.content}
        </p>

        {!isUser && message.calculation && (
          <CalculationDetails
            calculation={message.calculation}
          />
        )}
      </div>

      {isUser && (
        <div className="hidden h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-600 sm:flex">
          <User size={18} />
        </div>
      )}
    </div>
  );
}

function ChatWelcome({ onSelect, disabled }) {
  return (
    <div className="flex min-h-full flex-col items-center justify-center py-8 text-center">
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-600">
        <MessageSquare size={25} />
      </div>

      <h2 className="text-lg font-semibold text-slate-800">
        Ask your data anything
      </h2>

      <p className="mt-2 max-w-md text-sm leading-6 text-slate-500">
        Explore sales, compare categories, identify
        patterns, and understand your dataset through
        conversation.
      </p>

      <div className="mt-7 grid w-full max-w-2xl gap-2 sm:grid-cols-2">
        {SUGGESTED_QUESTIONS.map((item) => (
          <button
            key={item}
            type="button"
            disabled={disabled}
            onClick={() => onSelect(item)}
            className="rounded-lg border border-slate-200 bg-white px-4 py-3 text-left text-sm text-slate-600 transition-colors hover:border-[var(--dm-brand)] hover:bg-[var(--dm-surface-muted)] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {item}
          </button>
        ))}
      </div>

      <p className="mt-5 max-w-md text-xs leading-5 text-slate-400">
        Suggested questions are examples. Available
        calculations depend on the columns in your
        selected dataset.
      </p>
    </div>
  );
}

function ChatLoading() {
  return (
    <div
      role="status"
      className="flex items-start gap-3"
    >
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600">
        <Bot size={18} />
      </div>

      <div className="rounded-xl border border-slate-200 bg-white px-4 py-3">
        <div className="flex items-center gap-2 text-sm font-medium text-slate-700">
          <LoaderCircle
            size={16}
            className="animate-spin text-[var(--dm-brand)]"
          />

          Analyzing your question...
        </div>

        <p className="mt-2 text-xs leading-5 text-slate-500">
          Calculating dataset results and preparing
          your response.
        </p>
      </div>
    </div>
  );
}

function ChatError({
  message,
  onRetry,
  onDismiss,
  loading,
}) {
  if (!message) return null;

  return (
    <div
      role="alert"
      className="mx-3 mb-3 rounded-lg border border-red-200 bg-red-50 p-3 sm:mx-5"
    >
      <div className="flex items-start gap-2 text-sm text-red-700">
        <AlertCircle
          size={17}
          className="mt-0.5 shrink-0"
        />

        <span className="min-w-0 break-words">
          {message}
        </span>
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        {onRetry && (
          <button
            type="button"
            onClick={onRetry}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-md border border-red-200 bg-white px-3 py-1.5 text-xs font-medium text-red-700 transition hover:bg-red-100 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <RefreshCw
              size={13}
              className={
                loading ? "animate-spin" : ""
              }
            />

            Retry question
          </button>
        )}

        <button
          type="button"
          onClick={onDismiss}
          disabled={loading}
          className="rounded-md px-3 py-1.5 text-xs font-medium text-red-600 transition hover:bg-red-100 disabled:opacity-50"
        >
          Dismiss
        </button>
      </div>
    </div>
  );
}

export default function ChatPage() {
  const datasetId =
    localStorage.getItem(
      "datamind_dataset_id"
    ) || "";

  const filename =
    localStorage.getItem(
      "datamind_filename"
    ) || "";

  const {
    question,
    setQuestion,
    messages,
    loading,
    error,
    failedQuestion,
    handleSend,
    handleRetry,
    handleNewChat: resetConversation,
    handleDismissError,
  } = useChatWorkspace(datasetId);

  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "end",
    });
  }, [messages, loading, error]);

  function handleNewChat() {
    if (resetConversation()) {
      inputRef.current?.focus();
    }
  }

  // No active dataset.
  if (!datasetId) {
    return (
      <StateMessage
        type="empty"
        title="No dataset selected"
        message="Upload or select a dataset before asking questions using Data Chat."
      />
    );
  }

  return (
    <div className="mx-auto flex h-[calc(100dvh-112px)] min-h-[480px] max-w-6xl flex-col">

      {/* Page Header */}
      <div className="mb-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-semibold text-[var(--dm-text-primary)]">
              Data Chat
            </h1>

            <span className="rounded-md border border-slate-200 bg-white px-2 py-1 text-xs font-medium text-slate-500">
              AI Analyst
            </span>
          </div>

          <p className="mt-1 text-sm text-[var(--dm-text-secondary)]">
            Ask questions and explore your dataset
            using natural language.
          </p>
        </div>

        <button
          type="button"
          onClick={handleNewChat}
          disabled={
            loading ||
            (!messages.length &&
              !question &&
              !error)
          }
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Plus size={16} />

          New conversation
        </button>
      </div>

      {/* Active Dataset */}
      <div className="mb-4 flex items-center gap-3 rounded-lg border border-slate-200 bg-white px-4 py-3">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-[var(--dm-brand-subtle)] text-[var(--dm-brand)]">
          <Database size={18} />
        </div>

        <div className="min-w-0 flex-1">
          <p className="text-xs text-slate-500">
            Active dataset
          </p>

          <p
            title={filename}
            className="truncate text-sm font-medium text-slate-800"
          >
            {filename || "Selected dataset"}
          </p>
        </div>

        <span className="shrink-0 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700">
          Selected
        </span>
      </div>

      {/* Chat Container */}
      <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-xl border border-slate-200 bg-slate-50">

        {/* Conversation Messages */}
        <div
          role="log"
          aria-label="Data Chat conversation"
          aria-live="polite"
          className="min-h-0 flex-1 space-y-6 overflow-y-auto overscroll-contain p-3 sm:p-5"
        >
          {messages.length === 0 ? (
            <ChatWelcome
              onSelect={handleSend}
              disabled={loading}
            />
          ) : (
            messages.map((message) => (
              <ChatMessage
                key={message.id}
                message={message}
              />
            ))
          )}

          {/* Response Generation */}
          {loading && <ChatLoading />}

          <div ref={messagesEndRef} />
        </div>

        {/* Request Error */}
        {error && (
          <ChatError
            message={error}
            onRetry={
              failedQuestion
                ? handleRetry
                : undefined
            }
            onDismiss={handleDismissError}
            loading={loading}
          />
        )}

        {/* Chat Composer */}
        <div className="border-t border-slate-200 bg-white p-3 sm:p-4">
          <form
            onSubmit={(event) => {
              event.preventDefault();

              handleSend();
            }}
            className="flex items-end gap-2 sm:gap-3"
          >
            <textarea
              ref={inputRef}
              value={question}
              aria-label="Ask a question about your dataset"
              onChange={(event) =>
                setQuestion(event.target.value)
              }
              onKeyDown={(event) => {
                if (
                  event.key === "Enter" &&
                  !event.shiftKey &&
                  !event.nativeEvent.isComposing
                ) {
                  event.preventDefault();

                  handleSend();
                }
              }}
              placeholder="Ask a question about your dataset..."
              disabled={loading}
              rows={1}
              maxLength={MAX_QUESTION_LENGTH}
              className="max-h-32 min-h-11 min-w-0 flex-1 resize-y rounded-lg border border-slate-200 bg-white px-3 py-3 text-sm text-slate-700 outline-none transition placeholder:text-slate-400 focus:border-[var(--dm-brand)] focus:ring-2 focus:ring-[var(--dm-brand-subtle)] disabled:cursor-not-allowed disabled:bg-slate-50 sm:px-4"
            />

            <button
              type="submit"
              aria-label="Send question"
              disabled={
                !question.trim() || loading
              }
              className="flex h-11 shrink-0 items-center justify-center gap-2 rounded-lg bg-[var(--dm-brand)] px-4 text-sm font-medium text-white transition hover:bg-[var(--dm-brand-hover)] disabled:cursor-not-allowed disabled:opacity-50"
            >
              {loading ? (
                <LoaderCircle
                  size={16}
                  className="animate-spin"
                />
              ) : (
                <Send size={16} />
              )}

              <span className="hidden sm:inline">
                Send
              </span>
            </button>
          </form>

          {/* Composer Footer */}
          <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs leading-5 text-slate-400">
              Enter to send. Shift + Enter for a
              new line.
            </p>

            <span
              className={`text-xs ${
                question.length >=
                MAX_QUESTION_LENGTH
                  ? "text-amber-600"
                  : "text-slate-400"
              }`}
            >
              {question.length}/
              {MAX_QUESTION_LENGTH}
            </span>
          </div>

          <p className="mt-1 text-xs leading-5 text-slate-400">
            DataMind AI uses calculated dataset
            results to generate answers. Review
            important findings before making
            business decisions.
          </p>
        </div>
      </div>
    </div>
  );
}