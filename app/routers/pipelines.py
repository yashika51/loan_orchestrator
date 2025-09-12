from fastapi import APIRouter, HTTPException, Query, status
from typing import Dict, Any

from ..schemas import PipelineCreate, Pipeline
from ..services.validation import PipelineValidator
from ..repositories.sql import SqlRepo


router = APIRouter(prefix="/pipelines", tags=["pipelines"])

r = SqlRepo()


@router.post("", response_model=Pipeline, status_code=status.HTTP_201_CREATED)
def create_pipeline(payload: PipelineCreate):
    PipelineValidator.validate_pipeline(payload)
    try:
        return r.create_pipeline(payload)
    except ValueError as e:
        raise HTTPException(status.HTTP_409_CONFLICT, detail={"message": str(e)})


@router.put("/{pipeline_id}", response_model=Pipeline)
def update_pipeline(pipeline_id: str, payload: PipelineCreate):
    PipelineValidator.validate_pipeline(payload)
    try:
        updated = r.update_pipeline(pipeline_id, payload)
    except ValueError as e:
        raise HTTPException(status.HTTP_409_CONFLICT, detail={"message": str(e)})
    if not updated:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pipeline not found")
    return updated


@router.get("")
def list_pipelines(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> Dict[str, Any]:
    """
    List pipelines with pagination.
    """
    items, total = r.list_pipelines(limit=limit, offset=offset)
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/{pipeline_id}", response_model=Pipeline)
def get_pipeline(pipeline_id: str):
    """
    Fetch a single pipeline by id.
    """
    p = r.get_pipeline(pipeline_id)
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pipeline not found")
    return p


@router.put("/{pipeline_id}", response_model=Pipeline)
def update_pipeline(pipeline_id: str, payload: PipelineCreate):
    """
    Update a pipeline by id. Returns 404 if not found. 409 if renaming to an existing name.
    """
    try:
        updated = r.update_pipeline(pipeline_id, payload)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"message": str(e)},
        )
    if not updated:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pipeline not found")
    return updated


@router.delete("/{pipeline_id}")
def delete_pipeline(pipeline_id: str):
    """
    Delete a pipeline by id.
    Returns 404 if not found.
    """
    deleted = r.delete_pipeline(pipeline_id)
    if not deleted:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pipeline not found")
    return {"deleted": True, "id": pipeline_id}
