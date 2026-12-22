"""Import and export. → D10, D11"""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession, require_role
from app.api.presenters import may_see_notes
from app.api.routes.concepts import Filters
from app.models.enums import Role
from app.schemas.exchange import (
    ColumnRead,
    CsvImportRequest,
    CsvImportResult,
    DuplicateRead,
    RowErrorRead,
)
from app.services import csv_export, csv_import

router = APIRouter(tags=["import and export"])

#: How many errors and duplicates a response lists.
MAX_LISTED = 100


@router.get(
    "/export/csv",
    summary="Approved entries as CSV",
    response_class=Response,
    responses={200: {"content": {"text/csv": {}}}},
)
def export_csv(
    db: DbSession,
    user: CurrentUser,
    filters: Filters,
    layout: Annotated[
        csv_export.Layout,
        Query(description="One row per concept, or one per designation with every field"),
    ] = csv_export.Layout.CONCEPTS,
    delimiter: csv_export.Delimiter = csv_export.Delimiter.COMMA,
) -> Response:
    """Takes the filters of the term list. Whatever they say, only approved
    entries are exported, and retired concepts only with
    `lifecycle=deprecated`. → D7, D10"""
    content = csv_export.export_csv(
        db, filters, layout, delimiter, with_notes=may_see_notes(user)
    )
    return Response(
        # The byte order mark is what makes Excel read the file as UTF-8.
        content=content.encode("utf-8-sig"),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="verbarium-{date.today()}.csv"',
            "Cache-Control": "no-store",
        },
    )


@router.post(
    "/import/csv",
    response_model=CsvImportResult,
    summary="Add concepts from a CSV file",
    dependencies=[Depends(require_role(Role.EDITOR))],
)
def import_csv(request: CsvImportRequest, db: DbSession, user: CurrentUser) -> CsvImportResult:
    """A dry run unless told otherwise. Adds concepts, never changes any."""
    if request.target_status is csv_import.TargetStatus.APPROVED and not user.role.can_act_as(
        Role.APPROVER
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Importing as approved requires the approver role or higher",
        )

    def refuse(detail: str) -> HTTPException:
        return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)

    try:
        plan = csv_import.plan_import(
            db,
            request.content,
            mapping=request.mapping,
            default_language=request.default_language and request.default_language.lower(),
            target_status=request.target_status,
            skip_duplicates=request.skip_duplicates,
        )
    except csv_import.InvalidMapping as invalid:
        raise refuse(str(invalid)) from None

    if not request.dry_run:
        if plan.problem:
            raise refuse(f"The file cannot be imported: {plan.problem}")
        if plan.errors and not request.skip_invalid:
            raise refuse(
                f"{len(plan.errors)} errors, nothing was imported. "
                "A dry run lists them; skip_invalid imports the rest."
            )
        try:
            csv_import.run_import(db, plan, request.target_status, user)
        except IntegrityError:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The workspace changed during the import; nothing was imported. Try again.",
            ) from None

    return CsvImportResult(
        imported=not request.dry_run,
        problem=plan.problem,
        columns=[
            ColumnRead(
                header=column.header,
                target=str(column.target) if column.target else None,
                samples=column.samples,
            )
            for column in plan.columns
        ],
        concepts=len(plan.concepts),
        entries=plan.entry_count,
        held_back=plan.held_back,
        new_domains=plan.new_domains,
        errors=[
            RowErrorRead(
                row=error.row,
                code=error.code,
                value=error.value,
                column=error.column,
                detail=error.detail,
            )
            for error in plan.errors[:MAX_LISTED]
        ],
        error_count=len(plan.errors),
        duplicates=[
            DuplicateRead(
                row=item.row,
                language_code=item.language_code,
                term=item.term,
                concept_id=item.concept_id,
            )
            for item in plan.duplicates[:MAX_LISTED]
        ],
        duplicate_count=len(plan.duplicates),
    )
