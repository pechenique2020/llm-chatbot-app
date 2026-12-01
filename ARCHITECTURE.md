# Architecture

This application uses hexagonal architecture, also known as Ports and Adapters. The domain and application flow do not import FastAPI or the OpenAI SDK.

## Structure

```text
HTTP request
    |
    v
FastAPI HTTP adapter
    |
    v
    +-------------------------+
    |                         |
    v                         v
Chat use cases        ListAvailableModels
    |                         |
    v                         v
LLMGateway port       ModelCatalog port
    |                         |
    v                         v
LLM adapters            OpenAI adapter
    ^
    |
StreamingLLMGateway port
```

## Layers

### Domain

`domain/model/chat.py` contains framework-independent `ChatRequest` and `ChatResponse` data.

### Application

`application/ask_chatbot.py` implements the chat use case. It accepts an `LLMGateway` port and has no knowledge of HTTP or OpenAI.

### Ports

`domain/ports/llm_gateway.py` defines the contract required by the chat application: accepting a `ChatRequest` and producing text. Its `StreamingLLMGateway` contract streams text deltas. `domain/ports/model_catalog.py` defines the model-listing contract.

### Adapters

- `adapters/api/http_api.py` translates `/chat`, `/chat/stream`, and `/langchain` requests into domain requests, serves `/models`, and formats each endpoint's response.
- `adapters/llm_client/openai_llm.py` implements the LLM, streaming, and model-catalog ports with `AsyncOpenAI`.
- `adapters/llm_client/langchain_llm.py` implements the same port with LangChain's `ChatPromptTemplate` and `ChatOpenAI`.

## Dependency Direction

Outer adapters depend on ports and domain/application types. The domain and application layers do not depend on adapters. This permits replacing FastAPI or OpenAI, or injecting a fake gateway in tests, without changing the use case.

## Request Flow

1. FastAPI validates the POST body.
2. The HTTP adapter creates a `ChatRequest`.
3. `AskChatbot` invokes `LLMGateway.complete()`.
4. The selected LLM adapter generates a response through its provider client.
5. The use case wraps the returned text in `ChatResponse`.
6. FastAPI returns the response as plain text for `/chat` or as a question-and-answer JSON object for `/langchain`.

The `/models` flow invokes `ListAvailableModels`, which uses the injected `ModelCatalog` port; the OpenAI adapter calls the provider's model-list API and returns sorted identifiers.

The `/chat/stream` flow invokes `StreamChatbot`, which forwards text deltas from the `StreamingLLMGateway` port to the HTTP response as they arrive.
