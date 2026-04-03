import re
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.template_repo import TemplateRepository
from app.models.template import Template
from app.schemas.template import TemplateCreate, TemplateUpdate
from app.utils.logger import get_logger

logger = get_logger(__name__)


def render_template(body: str, variables: Optional[Dict[str, Any]]) -> str:
    if not variables:
        return body
    for key, value in variables.items():
        body = body.replace("{{" + key + "}}", str(value))
    return body


class TemplateService:
    def __init__(self, db: AsyncSession):
        self.repo = TemplateRepository(db)

    async def create_template(self, data: TemplateCreate) -> Template:
        existing = await self.repo.get_by_name(data.name)
        if existing:
            raise ValueError(f"Template with name '{data.name}' already exists")
        template = Template(
            name=data.name,
            subject=data.subject,
            body=data.body,
            channel=data.channel,
        )
        return await self.repo.create(template)

    async def get_template_by_name(self, name: str) -> Optional[Template]:
        return await self.repo.get_by_name(name)

    async def list_templates(self):
        return await self.repo.list_all()

    async def update_template(self, template_id, data: TemplateUpdate):
        return await self.repo.update(template_id, **data.dict(exclude_none=True))

    async def render(self, template_name: str, variables: Optional[Dict[str, Any]]) -> tuple[Optional[str], str]:
        template = await self.repo.get_by_name(template_name)
        if not template:
            raise ValueError(f"Template '{template_name}' not found or inactive")
        subject = render_template(template.subject or "", variables)
        body = render_template(template.body, variables)
        return subject, body