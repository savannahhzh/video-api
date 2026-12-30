# 负责管理接口的数据结构

from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Any, Literal

# 请求模型
class ProjectCreate(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=50
    )
    description:str| None = Field(
        default=None,
        max_length=200
    )
    budget: float = Field(default=0.0, ge=0, allow_inf_nan=False)

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip()
        return value


# 响应模型
class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
  
    id: int
    name: str
    description: str | None = None
    budget: float
    status: str

#
class ProjectUpdate(BaseModel):
    description: str | None = Field(default=None, max_length=200)
    budget: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    status: Literal["active", "archived"] | None = None

class ProjectStatResponse(BaseModel):
    id: int
    name: str
    budget: float
    video_count: int
    total_views: int


class BudgetTransferRequest(BaseModel):
    from_project_id: int = Field(ge=1)
    to_project_id: int = Field(ge=1)
    amount: float = Field(gt=0, allow_inf_nan=False)


# 分页模型
class ProjectListResponse(BaseModel):
    items: list[ProjectResponse]
    total: int
    page: int
    page_size: int