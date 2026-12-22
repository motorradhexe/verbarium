"""Workspace settings and content languages. → D8, D14"""

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.setup import LanguageChoice


class LanguageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    name: str
    position: int


class WorkspaceRead(BaseModel):
    name: str
    #: In term-list column order.
    languages: list[LanguageRead]


class WorkspaceUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class LanguagesUpdate(BaseModel):
    """The complete, ordered list of content languages.

    Languages not in the list are removed — unless entries use them, which
    the service refuses. Sending the whole list keeps adding, removing, and
    reordering one operation with one outcome.
    """

    languages: list[LanguageChoice] = Field(min_length=1)

    @field_validator("languages")
    @classmethod
    def _no_duplicates(cls, value: list[LanguageChoice]) -> list[LanguageChoice]:
        codes = [choice.code for choice in value]
        if len(codes) != len(set(codes)):
            raise ValueError("each language may appear only once")
        return value
