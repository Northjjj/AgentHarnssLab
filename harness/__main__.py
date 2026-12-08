import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from .demo import INSTRUCTIONS, TASK, TASK_ID, DemoWorkspace
from .loop import run
from .models import OpenAIModel, ScriptedModel


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Agent Harness Lab demo")
    parser.add_argument("--model", help="OpenAI model ID. Defaults to scripted mode.")
    parser.add_argument("--max-steps", type=int, default=8)
    parser.add_argument("--trace", type=Path)
    args = parser.parse_args()
    if args.max_steps < 1:
        parser.error("--max-steps must be positive")
    model = ScriptedModel()
    if args.model:
        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            parser.error("--model requires OPENAI_API_KEY")
        model = OpenAIModel(args.model, key)

    trace = {
        "schema_version": 1,
        "task": {"id": TASK_ID, "prompt": TASK},
        "config": {
            "provider": "openai" if args.model else "scripted",
            "model": args.model or "scripted",
            "max_steps": args.max_steps,
            "context": "full_history",
            "environment": "demo_workspace",
            "instructions": INSTRUCTIONS,
        },
    }
    with TemporaryDirectory(prefix="agent-harness-") as directory:
        workspace = DemoWorkspace(Path(directory))
        trace.update(run(model, workspace.execute, INSTRUCTIONS, TASK, args.max_steps))
        trace["evaluation"] = workspace.evaluate()

    passed = trace["evaluation"]["passed"] and trace["stop_reason"] == "finished"
    trace["passed"] = passed
    path = args.trace or Path("runs") / f"{uuid4().hex}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(trace, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{'PASS' if passed else 'FAIL'} ({trace['stop_reason']})")
    print(f"Trace: {path}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
