"""Terminology check request and response shapes. → D21"""

import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.services.check import Reason


class CheckRequest(BaseModel):
    text: str = Field(max_length=100_000)
    language: str = Field(min_length=2, max_length=2)


class FindingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    #: Position in the text, counted in Unicode characters, end exclusive.
    start: int
    end: int
    text: str
    reason: Reason
    designation: str
    usage_note: str | None
    replacement: str | None
    concept_id: uuid.UUID
    allowed_elsewhere: bool


class CheckResult(BaseModel):
    findings: list[FindingRead]
