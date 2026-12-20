import useWorkspaceState, {
  useWorkspaceRequest,
} from "./useWorkspaceState";

import {
  beginWorkspaceRequest,
  endWorkspaceRequest,
  isWorkspaceRequestCurrent,
  isWorkspaceRequestPending,
} from "../services/cache/workspaceState";

import {
  sendChatMessage,
} from "../services/api/chat";

const REQUEST_KEY = "chat.send";

const MAX_QUESTION_LENGTH = 500;

function createMessageId() {
  return (
    globalThis.crypto?.randomUUID?.() ||
    `${Date.now()}-${Math.random()
      .toString(36)
      .slice(2)}`
  );
}

export default function useChatWorkspace(
  datasetId
) {
  const [question, setQuestion] =
    useWorkspaceState(
      datasetId,
      "chat.question",
      ""
    );

  const [messages, setMessages] =
    useWorkspaceState(
      datasetId,
      "chat.messages",
      []
    );

  const [error, setError] =
    useWorkspaceState(
      datasetId,
      "chat.error",
      ""
    );

  const [failedQuestion, setFailedQuestion] =
    useWorkspaceState(
      datasetId,
      "chat.failedQuestion",
      ""
    );

  const loading = useWorkspaceRequest(
    datasetId,
    REQUEST_KEY
  );

  async function executeQuestion(
    currentQuestion,
    appendUserMessage = true
  ) {
    const normalizedQuestion = String(
      currentQuestion || ""
    ).trim();

    if (!normalizedQuestion) return;

    if (!datasetId) {
      setError(
        "Please upload or select a dataset before starting a conversation."
      );

      return;
    }

    if (
      normalizedQuestion.length >
      MAX_QUESTION_LENGTH
    ) {
      setError(
        `Questions must not exceed ${MAX_QUESTION_LENGTH} characters.`
      );

      return;
    }

    const token = beginWorkspaceRequest(
      datasetId,
      REQUEST_KEY
    );

    if (!token) return;

    const isCurrent = () =>
      isWorkspaceRequestCurrent(
        datasetId,
        REQUEST_KEY,
        token
      );

    try {
      setError("");
      setFailedQuestion("");

      if (appendUserMessage) {
        setQuestion("");

        setMessages((previous) => [
          ...previous,
          {
            id: createMessageId(),
            role: "user",
            content: normalizedQuestion,
          },
        ]);
      }

      const response = await sendChatMessage(
        datasetId,
        normalizedQuestion
      );

      if (!isCurrent()) return;

      if (
        response?.success === false ||
        typeof response?.answer !== "string" ||
        !response.answer.trim()
      ) {
        throw new Error(
          "The server returned an invalid or empty answer. Please try again."
        );
      }

      setMessages((previous) => [
        ...previous,
        {
          id: createMessageId(),
          role: "assistant",
          content: response.answer,
          calculation:
            response.calculation || null,
        },
      ]);
    } catch (err) {
      if (isCurrent()) {
        setFailedQuestion(normalizedQuestion);

        setError(
          err.userMessage ||
            err.message ||
            "Unable to process your question. Please try again."
        );
      }
    } finally {
      endWorkspaceRequest(
        datasetId,
        REQUEST_KEY,
        token
      );
    }
  }

  async function handleSend(customQuestion) {
    const currentQuestion =
      typeof customQuestion === "string"
        ? customQuestion
        : question;

    await executeQuestion(
      currentQuestion,
      true
    );
  }

  async function handleRetry() {
    if (!failedQuestion) return;

    await executeQuestion(
      failedQuestion,
      false
    );
  }

  function handleNewChat() {
    if (
      isWorkspaceRequestPending(
        datasetId,
        REQUEST_KEY
      )
    ) {
      return false;
    }

    setMessages([]);
    setQuestion("");
    setError("");
    setFailedQuestion("");

    return true;
  }

  function handleDismissError() {
    setError("");
    setFailedQuestion("");
  }

  return {
    question,
    setQuestion,
    messages,
    loading,
    error,
    failedQuestion,
    handleSend,
    handleRetry,
    handleNewChat,
    handleDismissError,
  };
}