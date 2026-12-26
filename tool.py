"""Local simulation of a model's tool call."""
from pydantic import BaseModel, Field, ValidationError
from risk import analyze


class Query(BaseModel, strict=True, extra="forbid"):
    company: str = Field(pattern=r"^[A-Z][0-9]{3}$")
    period: str = Field(pattern=r"^[0-9]{4}Q[1-4]$")


def call_tool(arguments: dict) -> dict:
    try:
        query = Query.model_validate(arguments)
    except ValidationError as exc:
        errors = exc.errors()
        if len(errors) == 1 and errors[0]["loc"] == ("period",):
            return {"action": "clarify", "question": "要查哪个季度？例如 2026Q2。"}
        return {"action": "invalid_input", "fields": [e["loc"][0] for e in errors]}
    try:
        memo = analyze(query.company, query.period)
    except LookupError:
        return {"action": "not_found"}
    return {"action": "result", "memo": memo.model_dump()}
