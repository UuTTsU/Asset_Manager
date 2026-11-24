from datetime import datetime, timezone

from pydantic import BaseModel, Field, ConfigDict


class ProjectRequestSchema(BaseModel):
    name: str = Field(min_length=1, max_length=30)
    description: str = Field(min_length=1, max_length=50)
    agency_id: int= Field()

class ProjectResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int = Field()
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=50)
    created_at: datetime = Field(default=datetime.now(timezone.utc))