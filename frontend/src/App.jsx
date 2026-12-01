import { useEffect, useRef, useState } from "react";

const suggestions = [
  {
    icon: "✳",
    title: "Make the complex simple",
    prompt: "Explain how APIs work using a simple everyday analogy.",
    tone: "peach",
  },
  {
    icon: "⌘",
    title: "Get unstuck",
    prompt: "I feel stuck on a problem. Help me break it into smaller steps.",
    tone: "lavender",
  },
  {
    icon: "↗",
    title: "Find a fresh angle",
    prompt: "Give me three unexpected ideas for a small creative project.",
    tone: "mint",
  },
];

function Icon({ name, size = 20 }) {
  const paths = {
    plus: <path d="M12 5v14M5 12h14" />,
    send: <path d="m22 2-7 20-4-9-9-4 20-7ZM22 2 11 13" />,
    tune: (
      <>
        <path d="M4 21v-7m0-4V3m8 18v-9m0-4V3m8 18v-5m0-4V3" />
        <path d="M2 14h4m4-6h4m4 8h4" />
      </>
    ),
    spark: (
      <>
        <path d="m12 3 1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2L12 3Z" />
        <path d="m19 14 1.2 2.8L23 18l-2.8 1.2L19 22l-1.2-2.8L15 18l2.8-1.2L19 14Z" />
      </>
    ),
    chevron: <path d="m7 10 5 5 5-5" />,
    menu: <path d="M4 6h16M4 12h16M4 18h16" />,
    close: <path d="m18 6-12 12M6 6l12 12" />,
    message: (
      <>
        <path d="M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8v.5Z" />
      </>
    ),
  };

  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {paths[name]}
    </svg>
  );
}

function App() {
  const [mode, setMode] = useState("chat");
  const [chatModel, setChatModel] = useState("");
  const [langchainModel, setLangchainModel] = useState("");
  const [availableModels, setAvailableModels] = useState([]);
  const [modelsLoading, setModelsLoading] = useState(true);
  const [modelsError, setModelsError] = useState("");
  const [chatTemperature, setChatTemperature] = useState(1);
  const [langchainTemperature, setLangchainTemperature] = useState(0.7);
  const [maxTokens, setMaxTokens] = useState(1000);
  const [streamMode, setStreamMode] = useState(false);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const conversationRef = useRef(null);
  const inputRef = useRef(null);
  const streamingMessageId = useRef(0);
  const model = mode === "chat" ? chatModel : langchainModel;
  const setModel = mode === "chat" ? setChatModel : setLangchainModel;
  const temperature = mode === "chat" ? chatTemperature : langchainTemperature;
  const setTemperature =
    mode === "chat" ? setChatTemperature : setLangchainTemperature;

  useEffect(() => {
    let active = true;

    async function loadModels() {
      try {
        const response = await fetch("/models");
        if (!response.ok) {
          throw new Error(`Could not load models (${response.status})`);
        }

        const body = await response.json();
        if (!Array.isArray(body.models) || !body.models.every((item) => typeof item === "string")) {
          throw new Error("The model list response is invalid");
        }

        if (active) {
          setAvailableModels(body.models);
          if (body.models.length > 0) {
            setChatModel((current) => body.models.includes(current) ? current : body.models[0]);
            setLangchainModel((current) => body.models.includes(current) ? current : body.models[0]);
          } else {
            setModelsError("The provider returned no available models.");
          }
        }
      } catch (requestError) {
        if (active) {
          setModelsError(
            requestError instanceof Error
              ? requestError.message
              : "Could not load available models.",
          );
        }
      } finally {
        if (active) setModelsLoading(false);
      }
    }

    loadModels();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    conversationRef.current?.scrollTo({
      top: conversationRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages, isLoading]);

  async function sendMessage(text = input) {
    const prompt = text.trim();
    if (!prompt || isLoading || modelsLoading || !model) return;

    setInput("");
    setError("");
    setMessages((current) => [...current, { role: "user", text: prompt }]);
    setIsLoading(true);
    const shouldStream = mode === "chat" && streamMode;

    try {
      const endpoint =
        mode === "chat"
          ? shouldStream ? "/chat/stream" : "/chat"
          : "/langchain";
      const payload =
        mode === "chat"
          ? {
              prompt,
              model,
              max_completion_tokens: Number(maxTokens),
              temperature: Number(temperature),
            }
          : { prompt: prompt, model, temperature: Number(temperature) }
      const response = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        let detail = `Request failed (${response.status})`;
        try {
          const body = await response.json();
          if (typeof body.detail === "string") detail = body.detail;
        } catch {
          // Keep the HTTP status as the useful fallback when the body isn't JSON.
        }
        throw new Error(detail);
      }

      if (shouldStream) {
        if (!response.body) throw new Error("The streaming response body is unavailable");

        const assistantId = `stream-${streamingMessageId.current++}`;
        setMessages((current) => [...current, { id: assistantId, role: "assistant", text: "" }]);

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let answer = "";

        while (true) {
          const { value, done } = await reader.read();
          answer += decoder.decode(value, { stream: !done });
          if (value?.length || done) {
            setMessages((current) =>
              current.map((message) =>
                message.id === assistantId ? { ...message, text: answer } : message,
              ),
            );
          }
          if (done) break;
        }
      } else {
        const answer =
          mode === "chat"
            ? await response.text()
            : (await response.json()).answer;
        setMessages((current) => [...current, { role: "assistant", text: answer }]);
      }
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Something went wrong. Please try again.",
      );
    } finally {
      setIsLoading(false);
      inputRef.current?.focus();
    }
  }

  function startNewChat() {
    setMessages([]);
    setError("");
    setInput("");
    setSidebarOpen(false);
    inputRef.current?.focus();
  }

  function handleSubmit(event) {
    event.preventDefault();
    sendMessage();
  }

  return (
    <div className="app-shell">
      {sidebarOpen && (
        <button
          className="sidebar-backdrop"
          aria-label="Close navigation"
          onClick={() => setSidebarOpen(false)}
        />
      )}
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <a className="brand" href="/" aria-label="Aster home">
          <span className="brand-mark"><Icon name="spark" size={22} /></span>
          <span>aster<span className="brand-period">.</span></span>
        </a>

        <button className="new-chat-button" onClick={startNewChat}>
          <Icon name="plus" size={18} />
          <span>New conversation</span>
          <kbd>⌘ K</kbd>
        </button>

        <div className="sidebar-label">YOUR SPACE</div>
        <div className="history-item">
          <Icon name="message" size={17} />
          <span>{messages[0]?.text || "A little more curious"}</span>
        </div>

        <div className="sidebar-bottom">
          <div className="sidebar-note">
            <span className="note-spark">✳</span>
            <p>A good question can take you anywhere.</p>
          </div>
          <div className="profile">
            <div className="avatar">Y</div>
            <div className="profile-copy">
              <strong>Your space</strong>
              <span>Here for the curious</span>
            </div>
            <button
              className="icon-button profile-menu"
              aria-label="Open profile menu"
              title="Profile"
            >
              ···
            </button>
          </div>
        </div>
      </aside>

      <main className="main-panel">
        <header className="topbar">
          <button
            className="icon-button mobile-menu"
            aria-label="Open navigation"
            onClick={() => setSidebarOpen(true)}
          >
            <Icon name="menu" />
          </button>
          <div className="topbar-context">
            <span className="context-title">
              {messages.length > 0 ? "A little more curious" : "Your space"}
            </span>
            <span className="context-separator">/</span>
            <span className="context-subtitle">New conversation</span>
          </div>
          <div className="topbar-actions">
            <span className="status-dot" />
            <span className="status-text">Ready when you are</span>
          </div>
        </header>

        <section className={`conversation ${messages.length ? "has-messages" : ""}`} ref={conversationRef}>
          {messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-eyebrow"><span /> A SPACE TO THINK OUT LOUD</div>
              <h1>
                A little more
                <br />
                <span>curious.</span>
              </h1>
              <p className="welcome-copy">
                Big questions, tiny details, half-formed ideas.
                <br className="desktop-break" /> Whatever&apos;s on your mind, start here.
              </p>
              <div className="suggestion-grid">
                {suggestions.map((suggestion) => (
                  <button
                    className="suggestion-card"
                    key={suggestion.title}
                    onClick={() => sendMessage(suggestion.prompt)}
                    disabled={isLoading || modelsLoading || !model}
                  >
                    <span className={`suggestion-icon ${suggestion.tone}`}>
                      {suggestion.icon}
                    </span>
                    <span className="suggestion-title">{suggestion.title}</span>
                    <span className="suggestion-prompt">{suggestion.prompt}</span>
                    <span className="suggestion-arrow">↗</span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="message-list">
              {messages.map((message, index) => (
                <article className={`message message-${message.role}`} key={message.id ?? `${index}-${message.role}`}>
                  {message.role === "assistant" ? (
                    <div className="assistant-avatar"><Icon name="spark" size={17} /></div>
                  ) : (
                    <div className="user-avatar">Y</div>
                  )}
                  <div className="message-content">
                    <div className="message-author">
                      {message.role === "assistant" ? "Aster" : "You"}
                    </div>
                    <div className="message-text">{message.text}</div>
                  </div>
                </article>
              ))}
              {isLoading && (
                <article className="message message-assistant">
                  <div className="assistant-avatar"><Icon name="spark" size={17} /></div>
                  <div className="message-content">
                    <div className="message-author">Aster</div>
                    <div className="typing-indicator" aria-label="Aster is thinking">
                      <span /><span /><span />
                    </div>
                  </div>
                </article>
              )}
              {error && (
                <div className="error-banner" role="alert">
                  <span>{error}</span>
                  <button onClick={() => setError("")} aria-label="Dismiss error">
                    <Icon name="close" size={16} />
                  </button>
                </div>
              )}
            </div>
          )}
        </section>

        <footer className="composer-area">
          {settingsOpen && (
            <div className="settings-panel">
              <div className="settings-heading">
                <div>
                  <strong>Fine-tune your answer</strong>
                  <span>Adjust how Aster responds</span>
                </div>
                {mode === "chat" && (
                  <button
                    className={`stream-toggle ${streamMode ? "stream-active" : ""}`}
                    type="button"
                    onClick={() => setStreamMode(!streamMode)}
                    aria-pressed={streamMode}
                    title="Show the response as it is generated"
                  >
                    Stream
                  </button>
                )}
                <button
                  className="icon-button"
                  aria-label="Close settings"
                  onClick={() => setSettingsOpen(false)}
                >
                  <Icon name="close" size={18} />
                </button>
              </div>
              <label className="setting-field model-field">
                <span>Model</span>
                <select
                  value={model}
                  onChange={(event) => setModel(event.target.value)}
                  disabled={modelsLoading || availableModels.length === 0}
                >
                  {modelsLoading ? (
                    <option value="">Loading models...</option>
                  ) : availableModels.length === 0 ? (
                    <option value="">No models available</option>
                  ) : (
                    availableModels.map((availableModel) => (
                      <option key={availableModel} value={availableModel}>
                        {availableModel}
                      </option>
                    ))
                  )}
                </select>
              </label>
              <label className="setting-field">
                <span>Temperature <b>{Number(temperature).toFixed(1)}</b></span>
                <input
                  type="range"
                  min="0"
                  max="2"
                  step="0.1"
                  value={temperature}
                  onChange={(event) => setTemperature(event.target.value)}
                />
              </label>
              {mode === "chat" ? (
                <label className="setting-field">
                  <span>Max completion tokens</span>
                  <input
                    type="number"
                    min="1"
                    value={maxTokens}
                    onChange={(event) => setMaxTokens(event.target.value)}
                  />
                </label>
              ) : (
                <p className="setting-hint">
                  Token limit isn&apos;t available for the LangChain endpoint.
                </p>
              )}
            </div>
          )}
          <div className="composer">
            <form onSubmit={handleSubmit}>
              <textarea
                ref={inputRef}
                value={input}
                onChange={(event) => setInput(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && !event.shiftKey) {
                    event.preventDefault();
                    handleSubmit(event);
                  }
                }}
                placeholder="Ask anything, or just start somewhere..."
                rows={1}
                aria-label="Message"
              />
              <div className="composer-toolbar">
                <div className="composer-tools">
                  <div className="mode-switch" role="group" aria-label="API mode">
                    <button
                      type="button"
                      className={mode === "chat" ? "mode-active" : ""}
                      onClick={() => setMode("chat")}
                      aria-pressed={mode === "chat"}
                    >
                      Chat
                    </button>
                    <button
                      type="button"
                      className={mode === "langchain" ? "mode-active" : ""}
                      onClick={() => setMode("langchain")}
                      aria-pressed={mode === "langchain"}
                    >
                      LangChain
                    </button>
                  </div>
                  <button
                    className={`settings-toggle ${settingsOpen ? "settings-active" : ""}`}
                    type="button"
                    onClick={() => setSettingsOpen(!settingsOpen)}
                    aria-expanded={settingsOpen}
                  >
                    <Icon name="tune" size={16} />
                    <span>Parameters</span>
                  </button>
                </div>
                <div className="composer-submit">
                  <span className="enter-hint">↵ to send</span>
                  <button
                    className="send-button"
                    type="submit"
                    aria-label="Send message"
                    disabled={!input.trim() || isLoading || modelsLoading || !model}
                  >
                    <Icon name="send" size={17} />
                  </button>
                </div>
              </div>
            </form>
          </div>
          <p className="disclaimer">
            Aster can make mistakes. Trust your judgment, especially with important things.
          </p>
          {modelsError && <p className="model-load-error" role="alert">{modelsError}</p>}
        </footer>
      </main>
    </div>
  );
}

export default App;
