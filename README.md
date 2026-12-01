# LLM Chatbot App

A FastAPI application that sends a text prompt to an OpenAI chat model and returns the model output as plain text. The implementation follows hexagonal architecture (Ports and Adapters), keeping HTTP and OpenAI concerns outside the application and domain layers.

## Requirements

- Python 3.14+
- An OpenAI API key
- `uv`

## Setup

```bash
export LITELLM_API_KEY="your-api-key"
export LITELLM_BASE_URL="https://your-litellm-proxy.example/v1"
uv sync
```

For a persistent shell configuration, copy `.env.example` to `.env` and set `LITELLM_API_KEY` and `LITELLM_BASE_URL`. The application loads `.env` from the current working directory; variables already set in the process environment take precedence.

## Run

```bash
uv run uvicorn main:app --reload
```

Open the interactive API documentation at http://127.0.0.1:8000/docs.

Alternative project command:

```bash
uv run llm-chatbot-app
```

## Send a Prompt

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Explain hexagonal architecture in one sentence.",
    "model": "gpt-6-luna",
    "max_completion_tokens": 50,
    "temperature": 0.7
  }'
```

The endpoint returns `text/plain`, not a JSON object.

## Test

```bash
uv run pytest
```

## Frontend

Start the API with `uv run uvicorn main:app --reload`, then start the React UI:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL shown in the terminal. The development server proxies `/chat` and `/langchain` to
`http://127.0.0.1:8000` by default. If the API uses a different address, copy
`frontend/.env.example` to `frontend/.env` and set `VITE_API_PROXY_TARGET` to
the API origin.

## Documentation

- [Architecture](ARCHITECTURE.md)
- [HTTP API](API.md)
