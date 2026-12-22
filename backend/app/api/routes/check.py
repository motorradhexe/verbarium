"""The terminology check. → D21"""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.models.workspace import Language
from app.schemas.check import CheckRequest, CheckResult, FindingRead
from app.services import check as check_service

router = APIRouter(prefix="/check", tags=["check"])


@router.post("", response_model=CheckResult, summary="Find wording to replace in a text")
def check_text(request: CheckRequest, db: DbSession, _user: CurrentUser) -> CheckResult:
    """Reports forbidden and deprecated designations and retired concepts.

    Compares with approved entries only. The text is neither stored nor
    logged.
    """
    if db.get(Language, request.language.lower()) is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"{request.language} is not a configured content language",
        )
    findings = check_service.check_text(db, request.text, request.language)
    return CheckResult(findings=[FindingRead.model_validate(finding) for finding in findings])
