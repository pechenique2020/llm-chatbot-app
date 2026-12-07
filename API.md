# HTTP API

## Health

`GET /health`

Returns:

```json
{"status":"ok"}
```

## Available Models

`GET /models`

Returns the model identifiers available from the configured LLM provider, sorted alphabetically.
The response excludes `gpt-image-2`, `gpt-realtime-1.5`, and `text-embedding-3-small`.

### Successful Response

```json
{
  "models": ["gpt-4.1-mini", "gpt-4o-mini"]
}
```

Missing provider configuration or a provider request failure returns HTTP `503 Service Unavailable`.

## Chat Completion

`POST /chat`

Content type: `application/json`

### Request

| Field | Type | Required | Default | Constraints |
|---|---|---:|---|---|
| `prompt` | string | Yes | - | Must not be empty |
| `model` | string | No | `gpt-6-luna` | Must not be empty |
| `max_completion_tokens` | integer | No | None (enter a number) | Greater than or equal to 1 when provided |
| `temperature` | number | No | `1.0` | Between 0.0 and 2.0 |
| `previous_response_id` | string | No | None | ID returned by the previous Chat response |

```json
{
  "prompt": "Explain ports and adapters.",
  "model": "gpt-6-luna",
  "max_completion_tokens": 50,
  "temperature": 0.7,
  "previous_response_id": "resp_previous"
}
```

### Successful Response

Content type: `application/json`

```json
{
  "text": "Ports and adapters separate an application's core from external technologies.",
  "output_tokens": 42,
  "id": "resp_current"
}
```

### Validation Error

Invalid fields return HTTP `422 Unprocessable Entity` with FastAPI/Pydantic validation details.

### Provider Configuration Error

Missing `LITELLM_API_KEY` or `LITELLM_BASE_URL`, or a provider request failure, returns HTTP `503 Service Unavailable`.

## Streaming Chat Completion

`POST /chat/stream`

Accepts the same JSON request and parameters as `POST /chat`, and returns server-sent events as `text/event-stream`. `delta` events contain text fragments; concatenate them to reconstruct the answer. A final `usage` event contains the generated output token count in `output_tokens`, and a `response` event contains the ID to send as `previous_response_id` on the next Chat request.

```text
event: delta
data: {"text": "Ports and adapters "}

event: usage
data: {"output_tokens": 42}

event: response
data: {"id": "resp_current"}
```

Provider/configuration errors detected before the first text delta return HTTP `503 Service Unavailable`. If a provider fails after streaming has started, the connection is interrupted and the client should preserve any text already received and report the stream failure.

## LangChain Question

`POST /langchain`

Accepts a non-empty `prompt` and returns a JSON object with the original prompt and the LangChain-generated answer. It uses `gpt-4.1-mini` with temperature `0.7`, and the same LiteLLM environment configuration as `/chat`. The `system`, `human`, and `ai` fields customize the example messages preceding the fixed backend question template.

### Request

```json
{
  "prompt": "Explain ports and adapters.",
  "system": "You are a calculator that responds with math.",
  "human": "Answer this math question: What is two plus two?",
  "ai": "2+2=4"
}
```

### Successful Response

```json
{
  "question": "Explain ports and adapters.",
  "answer": "Ports and adapters separate an application's core from external technologies.",
  "output_tokens": 42
}
```

Missing provider configuration or a provider request failure returns HTTP `503 Service Unavailable`.

## Image Generation

`POST /images/generate`

Generates an image with `gpt-image-2` and returns its provider ID, output-token usage, and base64-encoded PNG.

### Request

| Field | Type | Required | Default | Constraints |
|---|---|---:|---|---|
| `prompt` | string | Yes | - | Must not be empty |
| `model` | string | No | `gpt-image-2` | Only `gpt-image-2` is supported |
| `size` | string | No | `1024x1024` | `1024x1024`, `1536x1024`, or `1024x1536` |
| `quality` | string | No | `low` | `low`, `medium`, `high`, or `auto` |

### Example

```json
{
  "prompt": "A clean, friendly flat illustration of a chicken coop sensor dashboard, blue and green palette, no text",
  "model": "gpt-image-2",
  "size": "1024x1024",
  "quality": "low"
}
```

### Successful Response

```json
{
  "id": "img_current",
  "output_tokens": 314,
  "image_base64": "iVBORw0KGgo..."
}
```

Missing provider configuration or a provider request failure returns HTTP `503 Service Unavailable`.

## Example

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"prompt":"Write two words about Python.","model":"gpt-4o-mini","max_completion_tokens":5,"temperature":2}'
```
