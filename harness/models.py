import json
from time import perf_counter
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from .demo import SOURCE


class ScriptedModel:
    def __init__(self):
        self.actions = iter([
            {"action": "read", "path": "average.py"},
            {"action": "test"},
            {"action": "patch", "path": "average.py", "old": SOURCE,
             "new": SOURCE.replace("    return", "    if not values:\n        return 0\n    return")},
            {"action": "test"},
            {"action": "finish"},
        ])

    def act(self, messages: list[dict[str, str]]) -> dict:
        return next(self.actions)


MODEL_BASE_URLS = {
    "openai": "https://api.openai.com/v1",
    "ollama": "http://localhost:11434/v1",
}
TOKEN_FIELDS = ("prompt_tokens", "completion_tokens", "total_tokens")


class OpenAICompatibleModel:
    def __init__(
        self, model: str, *, base_url: str, provider: str, api_key: str | None = None
    ):
        self.model = model
        self.provider = provider
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.api_key = api_key
        self.calls = []

    def act(self, messages: list[dict[str, str]]) -> dict:
        payload = {
            "model": self.model,
            "messages": messages,
            "response_format": {"type": "json_object"},
        }
        if self.provider == "ollama":
            payload["reasoning_effort"] = "none"
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = Request(self.url, data=json.dumps(payload).encode(), headers=headers)
        call = {"number": len(self.calls) + 1, "status": "error"}
        call.update(dict.fromkeys(TOKEN_FIELDS))
        self.calls.append(call)
        started = perf_counter()
        try:
            with urlopen(request, timeout=120 if self.provider == "ollama" else 30) as response:
                body = json.load(response)
            usage = body.get("usage") if isinstance(body, dict) else None
            if isinstance(usage, dict):
                for field in TOKEN_FIELDS:
                    count = usage.get(field)
                    if type(count) is int and count >= 0:
                        call[field] = count
                if call["total_tokens"] is None and all(
                    call[field] is not None for field in TOKEN_FIELDS[:2]
                ):
                    call["total_tokens"] = call["prompt_tokens"] + call["completion_tokens"]
            action = json.loads(body["choices"][0]["message"]["content"])
            if not isinstance(action, dict):
                raise ValueError("Expected an action object")
            call["status"] = "ok"
            return action
        except HTTPError as error:
            raise RuntimeError(f"{self.provider} returned HTTP {error.code}") from error
        except OSError as error:
            raise RuntimeError(f"Could not reach {self.provider}") from error
        except (ValueError, TypeError, KeyError, IndexError) as error:
            raise RuntimeError(f"{self.provider} returned an invalid action response") from error
        finally:
            call["elapsed_seconds"] = perf_counter() - started

    def metrics(self) -> dict:
        totals = {}
        for field in TOKEN_FIELDS:
            counts = [call[field] for call in self.calls if call[field] is not None]
            totals[field] = sum(counts) if len(counts) == len(self.calls) else None
        return {
            "call_count": len(self.calls),
            "elapsed_seconds": sum(call["elapsed_seconds"] for call in self.calls),
            **totals,
            "calls": self.calls,
        }
