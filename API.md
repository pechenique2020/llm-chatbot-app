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
| `max_completion_tokens` | integer | No | `5` | Greater than or equal to 1 |
| `temperature` | number | No | `1.0` | Between 0.0 and 2.0 |

```json
{
  "prompt": "Explain ports and adapters.",
  "model": "gpt-6-luna",
  "max_completion_tokens": 50,
  "temperature": 0.7
}
```

### Successful Response

Content type: `text/plain`

```text
Ports and adapters separate an application's core from external technologies.
```

### Validation Error

Invalid fields return HTTP `422 Unprocessable Entity` with FastAPI/Pydantic validation details.

### Provider Configuration Error

Missing `LITELLM_API_KEY` or `LITELLM_BASE_URL`, or a provider request failure, returns HTTP `503 Service Unavailable`.

## LangChain Question

`POST /langchain`

Accepts a non-empty `question` and returns a JSON object with the original question and the LangChain-generated answer. It uses `gpt-4.1-mini` with temperature `0.7`, and the same LiteLLM environment configuration as `/chat`.

### Request

```json
{
  "question": "Explain ports and adapters."
}
```

### Successful Response

```json
{
  "question": "Explain ports and adapters.",
  "answer": "Ports and adapters separate an application's core from external technologies."
}
```

Missing provider configuration or a provider request failure returns HTTP `503 Service Unavailable`.

## Example

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"prompt":"Write two words about Python.","model":"gpt-4o-mini","max_completion_tokens":5,"temperature":2}'
```
