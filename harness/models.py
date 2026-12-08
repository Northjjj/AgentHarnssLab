import json
from urllib.error import HTTPError, URLError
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


class OpenAIModel:
    def __init__(self, model: str, api_key: str):
        self.model = model
        self.api_key = api_key

    def act(self, messages: list[dict[str, str]]) -> dict:
        payload = json.dumps({
            "model": self.model,
            "messages": messages,
            "response_format": {"type": "json_object"},
        }).encode()
        request = Request(
            "https://api.openai.com/v1/chat/completions",
            data=payload,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=30) as response:
                body = json.load(response)
            action = json.loads(body["choices"][0]["message"]["content"])
            if not isinstance(action, dict):
                raise ValueError("Expected an action object")
            return action
        except HTTPError as error:
            raise RuntimeError(f"OpenAI returned HTTP {error.code}") from error
        except (URLError, TimeoutError) as error:
            raise RuntimeError("Could not reach OpenAI") from error
        except (ValueError, TypeError, KeyError, IndexError) as error:
            raise RuntimeError("OpenAI returned an invalid action response") from error
