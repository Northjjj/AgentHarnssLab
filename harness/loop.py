import json
from collections.abc import Callable
from typing import Protocol


class Model(Protocol):
    def act(self, messages: list[dict[str, str]]) -> dict: ...


def full_history(history: list[dict[str, str]]) -> list[dict[str, str]]:
    return history.copy()


def run(
    model: Model,
    execute: Callable[[dict], dict],
    instructions: str,
    task: str,
    max_steps: int,
    context=full_history,
) -> dict:
    history = [
        {"role": "system", "content": instructions},
        {"role": "user", "content": task},
    ]
    steps = []
    result = {"stop_reason": "step_limit", "steps": steps}
    for number in range(1, max_steps + 1):
        step = {"number": number}
        steps.append(step)
        try:
            action = model.act(context(history))
            step["action"] = action
            if action.get("action") == "finish":
                result["stop_reason"] = "finished"
                break
            observation = execute(action)
        except (RuntimeError, OSError) as error:
            result.update(stop_reason="error", error=str(error))
            break
        step["observation"] = observation
        history.extend([
            {"role": "assistant", "content": json.dumps(action)},
            {"role": "user", "content": "Tool observation: " + json.dumps(observation)},
        ])
    return result
