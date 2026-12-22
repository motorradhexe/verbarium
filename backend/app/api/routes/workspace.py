"""The workspace: its name and content languages. → D8, D14

Everyone signed in reads them — the term list has a column per language.
Only an Admin changes them.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import CurrentUser, DbSession, require_admin
from app.schemas.workspace import LanguagesUpdate, WorkspaceRead, WorkspaceUpdate
from app.services import workspace as workspace_service

router = APIRouter(prefix="/workspace", tags=["workspace"])


def _read(db: DbSession) -> WorkspaceRead:
    current = workspace_service.settings(db)
    return WorkspaceRead.model_validate(
        {
            "name": current.name if current else "",
            "languages": workspace_service.list_languages(db),
        },
        from_attributes=True,
    )


@router.get("", response_model=WorkspaceRead, summary="Workspace name and content languages")
def read_workspace(db: DbSession, _user: CurrentUser) -> WorkspaceRead:
    return _read(db)


@router.patch(
    "",
    response_model=WorkspaceRead,
    summary="Rename the workspace",
    dependencies=[Depends(require_admin)],
)
def update_workspace(request: WorkspaceUpdate, db: DbSession) -> WorkspaceRead:
    workspace_service.rename(db, request.name)
    return _read(db)


@router.put(
    "/languages",
    response_model=WorkspaceRead,
    summary="Set the content languages and their order",
    dependencies=[Depends(require_admin)],
)
def replace_languages(request: LanguagesUpdate, db: DbSession) -> WorkspaceRead:
    try:
        workspace_service.replace_languages(db, request.languages)
    except workspace_service.LanguageInUse as refused:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Language {refused.code} is used by {refused.entries} "
                f"{'entry' if refused.entries == 1 else 'entries'} and cannot be removed"
            ),
        ) from None
    return _read(db)
