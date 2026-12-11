"""Ordinary Python functions, exposed through an explicit allowlist."""
from decimal import Decimal, InvalidOperation
import re

CATALOG = [
    {"title": "Python foundations", "hours": 12, "tags": "python programming basics"},
    {"title": "React foundations", "hours": 10, "tags": "react javascript frontend ui"},
    {"title": "Building tool-using agents", "hours": 8, "tags": "agent agents agentic ai tools python"},
]

TOOLS = [
    {"type": "function", "name": "search_courses",
     "description": "Search the small local course catalog by topic; returns course hours.",
     "parameters": {"type": "object", "properties": {"query": {"type": "string"}},
                    "required": ["query"], "additionalProperties": False}, "strict": True},
    {"type": "function", "name": "calculate",
     "description": "Add, subtract, multiply, or divide two numbers. Use for study-time arithmetic.",
     "parameters": {"type": "object", "properties": {
         "a": {"type": "number"}, "b": {"type": "number"},
         "operation": {"type": "string", "enum": ["add", "subtract", "multiply", "divide"]}},
         "required": ["a", "b", "operation"], "additionalProperties": False}, "strict": True},
]


def execute_tool(name, arguments):
    """Validate even model-generated arguments. Never evaluate generated code."""
    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be an object")
    if name == "search_courses":
        if set(arguments) != {"query"} or not isinstance(arguments["query"], str):
            raise ValueError("Expected a query string")
        query = arguments["query"].strip()
        if not query or len(query) > 200:
            raise ValueError("Query must be 1–200 characters")
        words = set(re.findall(r"\w+", query.lower()))
        return {"courses": [c for c in CATALOG if words & set(re.findall(r"\w+", (c["title"] + " " + c["tags"]).lower()))]}
    if name == "calculate":
        if set(arguments) != {"a", "b", "operation"}:
            raise ValueError("Expected a, b, and operation")
        values = [arguments["a"], arguments["b"]]
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in values):
            raise ValueError("Operands must be numbers")
        try:
            a, b = map(lambda v: Decimal(str(v)), values)
            if any(not v.is_finite() or abs(v) > Decimal("1e12") for v in (a, b)):
                raise ValueError("Use finite numbers up to 1e12")
            operation = arguments["operation"]
            if operation == "add": result = a + b
            elif operation == "subtract": result = a - b
            elif operation == "multiply": result = a * b
            elif operation == "divide" and b != 0: result = a / b
            else: raise ValueError("Unsupported operation or division by zero")
            return {"result": str(result)}
        except InvalidOperation as exc:
            raise ValueError("Invalid number") from exc
    raise ValueError("Unknown tool")
