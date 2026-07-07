from typing import Any

from pydantic import BaseModel


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str
    # Tools the agent invoked, with their arguments — full auditability.
    actions: list[dict[str, Any]] = []
    # "llm" when reasoning was done by the model, "deterministic" otherwise.
    mode: str = "deterministic"
