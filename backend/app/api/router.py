"""Central API router.

Feature routers (terms, concepts, review queue, ...) get registered here as
they land.
"""

from fastapi import APIRouter

from app.api.routes import auth, check, concepts, domains, exchange, setup, terms, users, workspace

api_router = APIRouter()
api_router.include_router(setup.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(domains.router)
api_router.include_router(concepts.router)
api_router.include_router(terms.router)
api_router.include_router(workspace.router)
api_router.include_router(check.router)
api_router.include_router(exchange.router)
