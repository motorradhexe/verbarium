"""CSV import request and response shapes. → D11"""

import uuid

from pydantic import BaseModel, Field

from app.services.csv_import import ErrorCode, Problem, TargetStatus


class CsvImportRequest(BaseModel):
    #: The file's text. JSON rather than an upload, so the client decides on
    #: the encoding — a file saved by Excel is often not UTF-8.
    content: str = Field(max_length=10_000_000)
    #: One field per column, null to ignore it. Left out, the headers decide.
    mapping: list[str | None] | None = None
    #: For rows and columns that do not name a language.
    default_language: str | None = Field(default=None, min_length=2, max_length=2)
    target_status: TargetStatus = TargetStatus.PROPOSED
    skip_duplicates: bool = True
    #: Import the rest if some concepts have errors.
    skip_invalid: bool = False
    #: Report what would happen, write nothing.
    dry_run: bool = True


class ColumnRead(BaseModel):
    header: str
    target: str | None
    samples: list[str]


class RowErrorRead(BaseModel):
    row: int
    code: ErrorCode
    value: str
    column: str | None
    detail: str


class DuplicateRead(BaseModel):
    row: int
    language_code: str
    term: str
    concept_id: uuid.UUID | None


class CsvImportResult(BaseModel):
    #: False for a dry run.
    imported: bool
    problem: Problem | None
    columns: list[ColumnRead]
    concepts: int
    entries: int
    #: Queued for review instead of approved, for lack of a definition. → D5
    held_back: int
    new_domains: list[str]
    #: The first ones; the counts are complete.
    errors: list[RowErrorRead]
    error_count: int
    duplicates: list[DuplicateRead]
    duplicate_count: int
