"""Workspace settings and content languages. → D8, D14"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.languages import language_name
from app.models.term import TermEntry
from app.models.workspace import SINGLETON_ID, Language, WorkspaceSettings
from app.schemas.setup import LanguageChoice


class LanguageInUse(Exception):
    """A language cannot be removed while entries are written in it."""

    def __init__(self, code: str, entries: int) -> None:
        super().__init__(code, entries)
        self.code = code
        self.entries = entries


def settings(db: Session) -> WorkspaceSettings | None:
    return db.get(WorkspaceSettings, SINGLETON_ID)


def list_languages(db: Session) -> list[Language]:
    return list(db.scalars(select(Language).order_by(Language.position, Language.code)))


def rename(db: Session, name: str) -> WorkspaceSettings:
    current = settings(db)
    if current is None:
        current = WorkspaceSettings(name=name.strip())
        db.add(current)
    else:
        current.name = name.strip()
    db.commit()
    return current


def replace_languages(db: Session, choices: list[LanguageChoice]) -> list[Language]:
    """Make the configured languages exactly `choices`, in that order.

    Checks every removal before changing anything, so a refused request
    leaves the configuration as it was.
    """
    existing = {language.code: language for language in list_languages(db)}
    wanted = [choice.code for choice in choices]

    for code in existing.keys() - set(wanted):
        in_use = db.scalar(
            select(func.count()).select_from(TermEntry).where(TermEntry.language_code == code)
        )
        if in_use:
            raise LanguageInUse(code, in_use)

    for code in existing.keys() - set(wanted):
        db.delete(existing[code])

    for position, choice in enumerate(choices):
        language = existing.get(choice.code)
        if language is None:
            db.add(
                Language(
                    code=choice.code,
                    name=choice.name or language_name(choice.code),
                    position=position,
                )
            )
        else:
            language.position = position
            if choice.name:
                language.name = choice.name

    db.commit()
    return list_languages(db)
