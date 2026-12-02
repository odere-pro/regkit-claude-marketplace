"""Audit line: closed fields, codes only."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

Code = Annotated[str, StringConstraints(pattern=r"^[A-Z0-9_-]{0,32}$")]


class AuditEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Code
