"""Domains — the subject fields a concept can be filed under. → D9"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession, require_role
from app.models.concept import Domain
from app.models.enums import Role
from app.schemas.concept import DomainCreate, DomainRead
from app.services import concepts as concept_service

router = APIRouter(prefix="/domains", tags=["domains"])


@router.get("", response_model=list[DomainRead], summary="List domains")
def list_domains(db: DbSession, _user: CurrentUser) -> list[DomainRead]:
    return concept_service.list_domains(db)


@router.post(
    "",
    response_model=DomainRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a domain",
    dependencies=[Depends(require_role(Role.EDITOR))],
)
def create_domain(request: DomainCreate, db: DbSession) -> DomainRead:
    try:
        return concept_service.create_domain(db, request.name)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A domain with this name already exists",
        ) from None


CanEdit = Depends(require_role(Role.EDITOR))


def _load(db: DbSession, domain_id: uuid.UUID) -> Domain:
    domain = db.get(Domain, domain_id)
    if domain is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No such domain")
    return domain


@router.patch(
    "/{domain_id}",
    response_model=DomainRead,
    summary="Rename a domain",
    dependencies=[CanEdit],
)
def rename_domain(domain_id: uuid.UUID, request: DomainCreate, db: DbSession) -> DomainRead:
    domain = _load(db, domain_id)
    try:
        return concept_service.rename_domain(db, domain, request.name)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A domain with this name already exists",
        ) from None


@router.delete(
    "/{domain_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a domain no concept uses",
    dependencies=[CanEdit],
)
def delete_domain(domain_id: uuid.UUID, db: DbSession) -> None:
    domain = _load(db, domain_id)
    try:
        concept_service.delete_domain(db, domain)
    except concept_service.DomainInUse as refused:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"{refused.concepts} {'concept is' if refused.concepts == 1 else 'concepts are'} "
                "filed under this domain; remove it from them first"
            ),
        ) from None
