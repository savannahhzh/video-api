from pydantic import BaseModel, ConfigDict, Field

class VideoCreate(BaseModel):
  project_id: int = Field(ge=1)
  title: str = Field(min_length=1, max_length=100)
  duration_sec: int = Field(default=0, ge=0)
  views: int = Field(default=0, ge=0)

class VideoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    title: str
    duration_sec: int
    views: int


class VideoWithProjectResponse(VideoResponse):
    project_name: str

# PATCH 模型所有字段都应该是可选的（默认 None）
class VideoUpdate(BaseModel):
  title: str = Field(default=None, min_length=1, max_length=100)
  duration_sec: int = Field(default=None, ge=0)
  views: int = Field(default=None, ge=0)
  

  