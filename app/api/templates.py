from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.database import get_db
from app.schemas.template import TemplateCreate, TemplateUpdate, TemplateResponse
from app.services.template_service import TemplateService
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/templates", tags=["Templates"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=TemplateResponse)
async def create_template(payload: TemplateCreate, db: AsyncSession = Depends(get_db)):
    service = TemplateService(db)
    try:
        return await service.create_template(payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("", response_model=list[TemplateResponse])
async def list_templates(db: AsyncSession = Depends(get_db)):
    service = TemplateService(db)
    return await service.list_templates()


@router.patch("/{template_id}", response_model=TemplateResponse)
async def update_template(
    template_id: UUID,
    payload: TemplateUpdate,
    db: AsyncSession = Depends(get_db),
):
    service = TemplateService(db)
    template = await service.update_template(template_id, payload)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return template