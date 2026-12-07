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

const langchainSuggestions = [
  {
    icon: "×",
    title: "Multiply two numbers",
    prompt: "What is 18 multiplied by 7?",
    tone: "peach",
  },
  {
    icon: "÷",
    title: "Split a bill",
    prompt: "A $24 meal is split evenly among 4 people. How much does each person pay?",
    tone: "mint",
  },
  {
    icon: "↗",
    title: "Continue a sequence",
    prompt: "What are the next two numbers in this sequence: 3, 6, 12, 24?",
    tone: "lavender",
  },
];

const imageSuggestions = [
  {
    icon: "✦",
    title: "Goya y El Bosco",
    prompt: "Create a dramatic original painting inspired by the public-domain works of Francisco Goya and Hieronymus Bosch, blending dark romanticism with surreal allegorical details.",
    tone: "lavender",
  },
  {
    icon: "⌂",
    title: "El Park Güell, Barcelona",
    prompt: "Create a sunlit travel illustration of Park Güell in Barcelona, featuring its colorful mosaics, serpentine benches, and Mediterranean gardens.",
    tone: "peach",
  },
  {
    icon: "☼",
    title: "Ibiza y Mallorca, Islas Baleares",
    prompt: "Create a Mediterranean travel scene inspired by Ibiza and Mallorca, with turquoise coves, limestone coastline, and warm golden light.",
    tone: "mint",
  },
];

const textModels = ["gpt-6-astra", "gpt-6-luna", "gpt-6.1-sol", "gpt-6.1-terra"];
const imageModel = "gpt-image-2";
const imageSizes = ["1024x1024", "1536x1024", "1024x1536"];
const imageQualities = ["low", "medium", "high", "auto"];

function createConversationId() {
  return globalThis.crypto?.randomUUID?.() ?? `conversation-${Date.now()}-${Math.random()}`;
}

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
    token: (
      <>
        <path d="M8 3h10a2 2 0 0 1 2 2v10M6 7h10a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2Z" />
        <path d="M8 12h6M8 16h4" />
      </>
    ),
    message: (
      <>
        <path d="M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8v.5Z" />
      </>
    ),
    image: (
      <>
        <rect x="3" y="3" width="18" height="18" rx="2" />
        <circle cx="8.5" cy="8.5" r="1.5" />
        <path d="m21 15-5-5L5 21" />
      </>
    ),
    link: (
      <>
        <path d="M10 13a5 5 0 0 0 7.07 0l3-3A5 5 0 0 0 13 2.93l-1.72 1.71" />
        <path d="M14 11a5 5 0 0 0-7.07 0l-3 3A5 5 0 0 0 11 21.07l1.71-1.71" />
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
  const [chatModel, setChatModel] = useState(textModels[0]);
  const [langchainModel, setLangchainModel] = useState(textModels[0]);
  const [chatTemperature, setChatTemperature] = useState(0.1);
  const [langchainTemperature, setLangchainTemperature] = useState(0.7);
  const [langchainSystem, setLangchainSystem] = useState("You are a calculator that responds with math.");
  const [langchainHuman, setLangchainHuman] = useState("Answer this math question: What is two plus two?");
  const [langchainAi, setLangchainAi] = useState("2+2=4");
  const [maxTokens, setMaxTokens] = useState("");
  const [imageSize, setImageSize] = useState("1024x1024");
  const [imageQuality, setImageQuality] = useState("low");
  const [generatedImages, setGeneratedImages] = useState([]);
  const [streamMode, setStreamMode] = useState(true);
  const [memoryEnabled, setMemoryEnabled] = useState(true);
  const [previousResponseId, setPreviousResponseId] = useState(null);
  const [conversations, setConversations] = useState([]);
  const [activeConversationId, setActiveConversationId] = useState(createConversationId);
  const [requests, setRequests] = useState([]);
  const [pendingRequestId, setPendingRequestId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const conversationRef = useRef(null);
  const inputRef = useRef(null);
  const settingsPanelRef = useRef(null);
  const settingsToggleRef = useRef(null);
  const streamingMessageId = useRef(0);
  const model = mode === "image" ? imageModel : mode === "chat" ? chatModel : langchainModel;
  const temperature = mode === "chat" ? chatTemperature : langchainTemperature;
  const setTemperature =
    mode === "chat" ? setChatTemperature : setLangchainTemperature;
  const currentConversationTitle = requests[0]?.text || "New conversation";
  const activeConversationOutputTokens = requests.reduce(
    (total, request) => total + (request.output_tokens ?? 0),
    0,
  );
  const savedConversationOutputTokens = conversations.reduce(
    (total, conversation) => total + (conversation.output_tokens ?? 0),
    0,
  );
  const previouslySavedActiveOutputTokens =
    conversations.find((conversation) => conversation.id === activeConversationId)?.output_tokens ?? 0;
  const totalConversationOutputTokens =
    savedConversationOutputTokens - previouslySavedActiveOutputTokens + activeConversationOutputTokens;
  const tokenUsagePercent = Math.min((totalConversationOutputTokens / 10000) * 100, 100);
  const formattedOutputTokens = new Intl.NumberFormat().format(totalConversationOutputTokens);

  function getCurrentConversation() {
    return {
      id: activeConversationId,
      title: currentConversationTitle,
      messages,
      requests,
      previousResponseId,
      mode,
      model,
      images: generatedImages,
      output_tokens: requests.reduce((total, request) => total + (request.output_tokens ?? 0), 0),
    };
  }

  function saveCurrentConversation() {
    if (requests.length === 0) return;
    const conversation = getCurrentConversation();
    setConversations((current) => [
      conversation,
      ...current.filter((item) => item.id !== conversation.id),
    ].slice(0, 10));
  }

  useEffect(() => {
    conversationRef.current?.scrollTo({
      top: conversationRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages, isLoading]);

  useEffect(() => {
    if (requests.length === 0) return;
    const outputTokens = requests.reduce(
      (total, request) => total + (request.output_tokens ?? 0),
      0,
    );

    setConversations((current) => {
      const activeConversation = current.find((item) => item.id === activeConversationId);
      if (!activeConversation) return current;
      if (activeConversation.requests === requests && activeConversation.output_tokens === outputTokens) {
        return current;
      }
      return current.map((item) =>
        item.id === activeConversationId
          ? { ...item, requests, output_tokens: outputTokens }
          : item,
      );
    });
  }, [activeConversationId, requests]);

  useEffect(() => {
    if (!settingsOpen) return;

    function closeOnOutsidePointer(event) {
      const clickedInsidePanel = settingsPanelRef.current?.contains(event.target);
      const clickedToggle = settingsToggleRef.current?.contains(event.target);
      if (!clickedInsidePanel && !clickedToggle) {
        setSettingsOpen(false);
      }
    }

    document.addEventListener("pointerdown", closeOnOutsidePointer);
    return () => document.removeEventListener("pointerdown", closeOnOutsidePointer);
  }, [settingsOpen]);

  function clearGeneratedImage() {
    setGeneratedImages([]);
  }

  async function sendImage(prompt) {
    setError("");
    setIsLoading(true);
    try {
      const response = await fetch("/images/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          prompt,
          model: imageModel,
          size: imageSize,
          quality: imageQuality,
        }),
      });

      if (!response.ok) {
        let detail = `Image generation failed (${response.status})`;
        try {
          const body = await response.json();
          if (typeof body.detail === "string") detail = body.detail;
        } catch {
          // Keep the HTTP status as the useful fallback when the body isn't JSON.
        }
        throw new Error(detail);
      }

      const body = await response.json();
      if (typeof body.image_base64 !== "string") {
        throw new Error("The image service returned no image data");
      }
      const image = {
        id: createConversationId(),
        prompt,
        image_url: `data:image/png;base64,${body.image_base64}`,
        output_tokens: body.output_tokens ?? null,
        response_id: body.id ?? null,
      };
      setGeneratedImages((current) => [...current, image]);
      setRequests((current) => [
        ...current,
        {
          id: image.id,
          text: prompt,
          output_tokens: image.output_tokens,
          response_id: image.response_id,
        },
      ]);
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Image generation failed. Please try again.",
      );
    } finally {
      setIsLoading(false);
      inputRef.current?.focus();
    }
  }

  async function sendMessage(text = input) {
    const prompt = text.trim();
    if (!prompt || isLoading || !model) return;

    if (mode === "image") {
      setInput("");
      await sendImage(prompt);
      return;
    }

    const requestId = createConversationId();
    setInput("");
    setError("");
    setMessages((current) => [
      ...current,
      { id: requestId, requestId, role: "user", text: prompt },
    ]);
    setRequests((current) => [
      ...current,
      { id: requestId, text: prompt, output_tokens: null, response_id: null },
    ]);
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
              ...(maxTokens !== "" ? { max_completion_tokens: Number(maxTokens) } : {}),
              ...(memoryEnabled && previousResponseId
                ? { previous_response_id: previousResponseId }
                : {}),
              temperature: Number(temperature),
            }
          : {
              prompt,
              model,
              temperature: Number(temperature),
              system: langchainSystem,
              human: langchainHuman,
              ai: langchainAi,
            }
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
        setMessages((current) => [
          ...current,
          { id: assistantId, requestId, role: "assistant", text: "", outputTokens: null },
        ]);

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let answer = "";
        let outputTokens = null;
        let buffer = "";

        function applyStreamFrame(frame) {
          const eventName = frame.match(/^event: (.+)$/m)?.[1];
          const dataLine = frame.split("\n").find((line) => line.startsWith("data: "));
          if (!eventName || !dataLine) return;

          const data = JSON.parse(dataLine.slice(6));
          if (eventName === "delta") answer += data.text;
          if (eventName === "usage") {
            outputTokens = data.output_tokens;
            setRequests((current) => current.map((request) =>
              request.id === requestId ? { ...request, output_tokens: outputTokens } : request,
            ));
          }
          if (eventName === "response") {
            setPreviousResponseId(data.id);
            setRequests((current) => current.map((request) =>
              request.id === requestId ? { ...request, response_id: data.id } : request,
            ));
          }

          setMessages((current) =>
            current.map((message) =>
              message.id === assistantId
                ? { ...message, text: answer, outputTokens }
                : message,
            ),
          );
        }

        while (true) {
          const { value, done } = await reader.read();
          buffer += decoder.decode(value, { stream: !done });

          let frameBoundary = buffer.indexOf("\n\n");
          while (frameBoundary !== -1) {
            applyStreamFrame(buffer.slice(0, frameBoundary));
            buffer = buffer.slice(frameBoundary + 2);
            frameBoundary = buffer.indexOf("\n\n");
          }

          if (done) {
            if (buffer.trim()) applyStreamFrame(buffer);
            break;
          }
        }
      } else {
        const body = await response.json();
        const answer = mode === "chat" ? body.text : body.answer;
        if (mode === "chat") setPreviousResponseId(body.id ?? null);
        setRequests((current) => current.map((request) =>
          request.id === requestId
            ? { ...request, output_tokens: body.output_tokens ?? null, response_id: body.id ?? null }
            : request,
        ));
        setMessages((current) => [
          ...current,
          { id: `answer-${requestId}`, requestId, role: "assistant", text: answer, outputTokens: body.output_tokens ?? null },
        ]);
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
    saveCurrentConversation();
    clearGeneratedImage();
    setMessages([]);
    setRequests([]);
    setPreviousResponseId(null);
    setActiveConversationId(createConversationId());
    setPendingRequestId(null);
    setError("");
    setInput("");
    setSidebarOpen(false);
    inputRef.current?.focus();
  }

  function changeMode(nextMode) {
    if (nextMode === mode) return;
    saveCurrentConversation();
    setMessages([]);
    setRequests([]);
    setPreviousResponseId(null);
    setActiveConversationId(createConversationId());
    setPendingRequestId(null);
    setInput("");
    setSettingsOpen(false);
    if (mode === "image" || nextMode === "image") {
      clearGeneratedImage();
    }
    setMode(nextMode);
    setError("");
  }

  function openConversation(conversation, requestId = null) {
    if (conversation.id === activeConversationId) return;
    saveCurrentConversation();
    setActiveConversationId(conversation.id);
    setMessages(conversation.messages);
    setRequests(conversation.requests);
    setPreviousResponseId(conversation.previousResponseId);
    setMode(conversation.mode);
    if (conversation.mode === "chat") setChatModel(conversation.model);
    if (conversation.mode === "langchain") setLangchainModel(conversation.model);
    setGeneratedImages(conversation.images ?? []);
    setPendingRequestId(requestId);
    setError("");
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

        <div className="sidebar-history">
          {conversations.length === 0 ? (
            <p className="history-empty">No saved conversations</p>
          ) : (
            conversations.map((conversation) => (
              <button
                className={`history-item ${conversation.id === activeConversationId ? "history-active" : ""}`}
                key={conversation.id}
                onClick={() => openConversation(conversation)}
                aria-pressed={conversation.id === activeConversationId}
                title={conversation.title}
              >
                <Icon
                  name={conversation.mode === "image" ? "image" : conversation.mode === "langchain" ? "link" : "message"}
                  size={16}
                />
                <span className="history-title">{conversation.title}</span>
                {conversation.output_tokens > 0 && (
                  <span className="conversation-tokens" title="Conversation output tokens">
                    <Icon name="token" size={11} />
                    <span>{conversation.output_tokens}</span>
                  </span>
                )}
              </button>
            ))
          )}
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
            <div
              className="token-usage-chart"
              role="img"
              aria-label={`${formattedOutputTokens} of 10,000 output tokens used across conversations`}
              title={`${formattedOutputTokens} of 10,000 output tokens used`}
              style={{ "--token-usage": `${tokenUsagePercent}%` }}
            />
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
                {messages.length > 0 ? currentConversationTitle : "Your space"}
            </span>
            <span className="context-separator">/</span>
            <span className="context-subtitle">New conversation</span>
          </div>
          <div className="topbar-actions">
            <span className="status-dot" />
            <span className="status-text">Ready when you are</span>
          </div>
        </header>

        <section className={`conversation ${messages.length || (mode === "image" && generatedImages.length) ? "has-messages" : ""}`} ref={conversationRef}>
            {mode === "image" && generatedImages.length > 0 ? (
              <div className="generated-image-gallery">
                {generatedImages.map((image, index) => (
                  <div className="generated-image-result" key={image.id}>
                    <img src={image.image_url} alt={image.prompt} />
                    <div className="generated-image-footer">
                      <div className="generated-image-info">
                        <span>{image.prompt}</span>
                      </div>
                      <div className="generated-image-actions">
                        {image.output_tokens != null && (
                          <div className="message-usage generated-image-tokens" title="Output tokens">
                            <Icon name="token" size={12} />
                            <span>{image.output_tokens}</span>
                          </div>
                        )}
                        <a href={image.image_url} download={`aster-generated-image-${index + 1}.png`}>
                          Download image
                        </a>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-eyebrow"><span /> A SPACE TO THINK OUT LOUD</div>
              <h1>
                  {mode === "image" ? (
                    <>Create an<br /><span>image.</span></>
                  ) : (
                    <>A little more<br /><span>curious.</span></>
                  )}
              </h1>
              <p className="welcome-copy">
                  {mode === "image"
                    ? "Turn a visual idea into an original image."
                    : <>Big questions, tiny details, half-formed ideas.<br className="desktop-break" /> Whatever&apos;s on your mind, start here.</>}
              </p>
                {mode === "chat" && (
                  <div className="suggestion-grid">
                    {suggestions.map((suggestion) => (
                      <button
                        className="suggestion-card"
                        key={suggestion.title}
                        onClick={() => sendMessage(suggestion.prompt)}
                        disabled={isLoading || !model}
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
                )}
                {mode === "langchain" && (
                  <div className="suggestion-grid">
                    {langchainSuggestions.map((suggestion) => (
                      <button
                        className="suggestion-card"
                        key={suggestion.title}
                        onClick={() => sendMessage(suggestion.prompt)}
                        disabled={isLoading || !model}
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
                )}
                {mode === "image" && (
                  <div className="suggestion-grid">
                    {imageSuggestions.map((suggestion) => (
                      <button
                        className="suggestion-card"
                        key={suggestion.title}
                        onClick={() => sendMessage(suggestion.prompt)}
                        disabled={isLoading || !model}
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
                )}
            </div>
          ) : (
            <div className="message-list">
              {messages.map((message, index) => (
                <article
                  className={`message message-${message.role}`}
                  key={message.id ?? `${index}-${message.role}`}
                  id={message.role === "user" && message.requestId ? `request-${message.requestId}` : undefined}
                >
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
                    {message.role === "assistant" && message.outputTokens != null && (
                      <div className="message-usage" title="Output tokens">
                        <Icon name="token" size={12} />
                        <span>{message.outputTokens}</span>
                      </div>
                    )}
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
          {mode === "image" && isLoading && (
            <article className="message message-assistant" role="status" aria-label="Aster is creating an image">
              <div className="assistant-avatar"><Icon name="spark" size={17} /></div>
              <div className="message-content">
                <div className="message-author">Aster</div>
                <div className="typing-indicator" aria-hidden="true">
                  <span /><span /><span />
                </div>
              </div>
            </article>
          )}
          {mode === "image" && error && (
            <div className="error-banner image-generation-error" role="alert">
              <span>{error}</span>
              <button onClick={() => setError("")} aria-label="Dismiss error">
                <Icon name="close" size={16} />
              </button>
            </div>
          )}
        </section>

        <footer className="composer-area">
          {settingsOpen && (
            <div className="settings-panel" ref={settingsPanelRef}>
              <div className="settings-heading">
                <div>
                  <strong>Fine-tune your answer</strong>
                  <span>Adjust how Aster responds</span>
                </div>
                {mode === "chat" && (
                  <div className="settings-toggles">
                    <label className="stream-checkbox" title="Show the response as it is generated">
                      <input
                        type="checkbox"
                        checked={streamMode}
                        onChange={(event) => setStreamMode(event.target.checked)}
                      />
                      <span>Stream</span>
                    </label>
                    <label className="stream-checkbox" title="Continue the conversation using previous responses">
                      <input
                        type="checkbox"
                        checked={memoryEnabled}
                        onChange={(event) => setMemoryEnabled(event.target.checked)}
                      />
                      <span>Memory</span>
                    </label>
                  </div>
                )}
              </div>
              <button
                className="icon-button settings-close"
                aria-label="Close settings"
                onClick={() => setSettingsOpen(false)}
              >
                <Icon name="close" size={18} />
              </button>
              <label className="setting-field model-field">
                <span>Model</span>
                <select
                  value={model}
                  onChange={(event) => {
                    if (mode === "chat") setChatModel(event.target.value);
                    if (mode === "langchain") setLangchainModel(event.target.value);
                  }}
                  disabled={mode === "image"}
                >
                  {mode === "image" ? (
                    <option value={imageModel}>{imageModel}</option>
                  ) : (
                    textModels.map((textModel) => (
                      <option key={textModel} value={textModel}>
                        {textModel}
                      </option>
                    ))
                  )}
                </select>
              </label>
              {mode === "image" ? (
                <>
                  <label className="setting-field">
                    <span>Size</span>
                    <select value={imageSize} onChange={(event) => setImageSize(event.target.value)}>
                      {imageSizes.map((size) => <option key={size} value={size}>{size}</option>)}
                    </select>
                  </label>
                  <label className="setting-field">
                    <span>Quality</span>
                    <select value={imageQuality} onChange={(event) => setImageQuality(event.target.value)}>
                      {imageQualities.map((quality) => <option key={quality} value={quality}>{quality}</option>)}
                    </select>
                  </label>
                </>
              ) : (
                <>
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
                      <span>Max completion tokens (optional)</span>
                      <input
                        type="number"
                        min="1"
                        value={maxTokens}
                        placeholder="Enter a number"
                        onChange={(event) => setMaxTokens(event.target.value)}
                      />
                    </label>
                  ) : (
                    <div className="langchain-prompt-row">
                      <label className="setting-field langchain-prompt-field">
                        <span>System</span>
                        <textarea rows={2} value={langchainSystem} onChange={(event) => setLangchainSystem(event.target.value)} />
                      </label>
                      <label className="setting-field langchain-prompt-field">
                        <span>Human example</span>
                        <textarea rows={2} value={langchainHuman} onChange={(event) => setLangchainHuman(event.target.value)} />
                      </label>
                      <label className="setting-field langchain-prompt-field">
                        <span>AI example</span>
                        <textarea rows={2} value={langchainAi} onChange={(event) => setLangchainAi(event.target.value)} />
                      </label>
                    </div>
                  )}
                </>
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
                placeholder={mode === "image" ? "Describe the image you want to create..." : "Ask anything, or just start somewhere..."}
                rows={1}
                aria-label="Message"
              />
              <div className="composer-toolbar">
                <div className="composer-tools">
                  <div className="mode-switch" role="group" aria-label="API mode">
                    <button
                      type="button"
                      className={mode === "chat" ? "mode-active" : ""}
                      onClick={() => changeMode("chat")}
                      aria-pressed={mode === "chat"}
                    >
                      Chat
                    </button>
                    <button
                      type="button"
                      className={mode === "langchain" ? "mode-active" : ""}
                      onClick={() => changeMode("langchain")}
                      aria-pressed={mode === "langchain"}
                    >
                      LangChain
                    </button>
                    <button
                      type="button"
                      className={mode === "image" ? "mode-active" : ""}
                      onClick={() => changeMode("image")}
                      aria-pressed={mode === "image"}
                    >
                      Image
                    </button>
                  </div>
                  <button
                    ref={settingsToggleRef}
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
                    disabled={!input.trim() || isLoading || !model}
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
        </footer>
      </main>
    </div>
  );
}

export default App;
