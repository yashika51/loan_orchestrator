from fastapi import APIRouter, HTTPException, Query, status
from typing import Dict, Any

from ..schemas import LoanApplication, LoanApplicationCreate
from ..repositories.sql import SqlRepo

router = APIRouter(prefix="/applications", tags=["applications"])
r = SqlRepo()


@router.post("", response_model=LoanApplication)
def create_application(payload: LoanApplicationCreate):
    """
    Create Application
    """
    return r.create_application(payload)


@router.get("")
def list_applications(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> Dict[str, Any]:
    """
    List Applications
    """
    items, total = r.list_applications(limit=limit, offset=offset)
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/{application_id}", response_model=LoanApplication)
def get_application(application_id: str):
    """
    Get application by id.
    """
    app = r.get_application(application_id)
    if not app:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")
    return app


@router.delete("/{application_id}")
def delete_application(application_id: str):
    """
    Delete an application by id.
    Returns 404 if not found.
    """
    deleted = r.delete_application(application_id)
    if not deleted:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")
    return {"deleted": True, "id": application_id}
