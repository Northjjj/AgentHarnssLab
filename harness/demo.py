import ast
from pathlib import Path

TASK_ID = "mean-empty-list"
TASK = (
    "Fix average.py so mean([]) returns 0. Preserve the arithmetic mean "
    "for non-empty lists. Run the checks before finishing."
)
SOURCE = "def mean(values):\n    return sum(values) / len(values)\n"
INSTRUCTIONS = """Return one JSON object for one action each turn.
{"action":"read","path":"average.py"}
{"action":"patch","path":"average.py","old":"exact source text","new":"replacement text"}
{"action":"test"}
{"action":"finish"}
A patch replaces exactly one occurrence. The demo accepts a small Python
function mean(values) using if, return, numeric constants, sum, len, and
division. Use the observations to decide your next action."""


class DemoWorkspace:
    def __init__(self, directory: Path):
        self.file = directory / "average.py"
        self.file.write_text(SOURCE, encoding="utf-8")

    def execute(self, action: dict) -> dict:
        name = action.get("action")
        if name == "test":
            return self.evaluate(cases=(([], 0),))
        if name not in ("read", "patch"):
            return {"error": "Unknown action"}
        if action.get("path") != self.file.name:
            return {"error": "Only average.py is available"}
        source = self.file.read_text(encoding="utf-8")
        if name == "read":
            return {"source": source}
        old, new = action.get("old"), action.get("new")
        if not isinstance(old, str) or not old or not isinstance(new, str):
            return {"error": "A patch requires non-empty old text and string new text"}
        if source.count(old) != 1:
            return {"error": "Old text must match exactly once"}
        updated = source.replace(old, new, 1)
        if len(updated) > 2048:
            return {"error": "The demo source must fit in 2048 characters"}
        self.file.write_text(updated, encoding="utf-8")
        return {"updated": self.file.name}

    def evaluate(self, cases=(([], 0), ([2, 4, 9], 5), ([-2, 3], 0.5))) -> dict:
        try:
            function = load_mean(self.file.read_text(encoding="utf-8"))
        except (SyntaxError, ValueError):
            return {"passed": False, "checks": [], "error": "Invalid demo function"}
        checks = []
        for values, expected in cases:
            try:
                actual = function(values)
                passed = type(actual) in (int, float) and actual == expected
                check = {"input": values, "expected": expected, "passed": passed}
            except (ArithmeticError, TypeError) as error:
                check = {"input": values, "expected": expected, "passed": False,
                         "error": type(error).__name__}
            checks.append(check)
        return {"passed": all(check["passed"] for check in checks), "checks": checks}


def load_mean(source: str):
    # The demo evaluates a restricted function over trusted numeric lists.
    # Validate the syntax before executing code supplied by a model.
    tree = ast.parse(source)
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        raise ValueError("Expected one function")
    function = tree.body[0]
    if (function.name != "mean" or function.decorator_list or function.returns
            or getattr(function, "type_params", [])
            or ast.dump(function.args) != ast.dump(ast.parse("def f(values): pass").body[0].args)):
        raise ValueError("Expected mean(values)")
    allowed = (
        ast.Module, ast.FunctionDef, ast.arguments, ast.arg, ast.Return,
        ast.If, ast.IfExp, ast.UnaryOp, ast.Not, ast.USub, ast.UAdd,
        ast.BinOp, ast.Div, ast.Compare,
        ast.Eq, ast.NotEq, ast.Constant, ast.Name, ast.Load, ast.Call,
    )
    for node in ast.walk(tree):
        if not isinstance(node, allowed):
            raise ValueError("Unsupported syntax")
        if isinstance(node, ast.Constant) and type(node.value) not in (int, float):
            raise ValueError("Expected a numeric constant")
        if isinstance(node, ast.Name) and node.id not in ("values", "sum", "len"):
            raise ValueError("Unknown name")
        if isinstance(node, ast.Call) and (
            not isinstance(node.func, ast.Name) or node.func.id not in ("sum", "len")
            or node.keywords or len(node.args) != 1
            or not isinstance(node.args[0], ast.Name) or node.args[0].id != "values"
        ):
            raise ValueError("Only sum(values) and len(values) are supported")
    namespace = {"__builtins__": {}, "sum": sum, "len": len}
    exec(compile(tree, "average.py", "exec"), namespace)
    return namespace["mean"]
