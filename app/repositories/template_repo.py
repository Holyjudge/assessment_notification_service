from uuid import UUID
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.template import Template


class TemplateRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, template: Template) -> Template:
        self.db.add(template)
        await self.db.flush()
        await self.db.refresh(template)
        return template

    async def get_by_id(self, template_id: UUID) -> Optional[Template]:
        result = await self.db.execute(
            select(Template).where(Template.id == template_id)
        )
        return result.scalar_one_or_none()

    async def get_by_name(self, name: str) -> Optional[Template]:
        result = await self.db.execute(
            select(Template).where(Template.name == name, Template.is_active == True)
        )
        return result.scalar_one_or_none()

    async def list_all(self) -> List[Template]:
        result = await self.db.execute(
            select(Template).where(Template.is_active == True)
        )
        return result.scalars().all()

    async def update(self, template_id: UUID, **kwargs) -> Optional[Template]:
        template = await self.get_by_id(template_id)
        if not template:
            return None
        for key, value in kwargs.items():
            if value is not None:
                setattr(template, key, value)
        await self.db.flush()
        await self.db.refresh(template)
        return template