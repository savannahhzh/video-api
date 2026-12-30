# 负责定义项目管理接口
from fastapi import APIRouter, Depends, HTTPException,Query

from app.dependencies import get_project_service
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate, ProjectStatResponse, BudgetTransferRequest, ProjectListResponse
from app.services.project_service import ProjectService

from app.dependencies import get_project_repository
from app.repositories.project_repository import ProjectRepository

from app.schemas.video import VideoResponse

from typing import Literal

'''
- APIRouter()：创建一个路由对象。
- prefix：给当前路由下的接口统一添加前缀。
- tags：Swagger接口文档的分类名称。
'''
router = APIRouter(
  prefix="/projects",
  tags=["项目管理"]
)


'''
实际过程如下：
1. FastAPI 收到 HTTP 请求。
2. 发现接口依赖 get_project_repository()。
3. 发现它又依赖 get_db()。
4. 执行 get_db()，创建 Session。
5. 将 Session 注入 Repository。
6. Repository 执行 SQL 查询。
7. 查询结果返回给 Service 和 Router。
8. HTTP 响应完成。
9. FastAPI 执行 get_db() 中的 finally。
10. Session 关闭。
'''

@router.get("", response_model=ProjectListResponse)
def list_projects(
  keyword: str= "",
  status: Literal["active", "archived"] | None = None,
  page: int = Query(default=1, ge=1),
  page_size: int = Query(default=10,ge=1,le=50),
  service: ProjectService = Depends(get_project_service)
):
  return service.get_projects(
    keyword,
    status=status,
    page=page,
    page_size=page_size,
  ) #Router只需要调用Service提供的方法。


@router.post(
  "",
  response_model=ProjectResponse,
  status_code=201
)
def create_project(
  data: ProjectCreate,
  service: ProjectService = Depends(get_project_service)
):
  return service.create_project(data)


@router.get("/stats", response_model=list[ProjectStatResponse])
def get_project_stats(service: ProjectService = Depends(get_project_service)):
  return service.get_project_stats()



@router.post("/transfer-budget")
def transfer_budget(
    data: BudgetTransferRequest,
    service: ProjectService = Depends(get_project_service),
):
  return service.transfer_budget(
      data.from_project_id,
      data.to_project_id,
      data.amount,
  )


@router.get(
  "/{project_id}",
  response_model=ProjectResponse
)
def get_project(
  project_id: int,
  service: ProjectService = Depends(get_project_service)
):
  return service.get_project(project_id)

@router.delete(
  "/{project_id}",
  response_model=dict[str, str]
)
def delete_project(
  project_id: int,
  service: ProjectService = Depends(get_project_service)
):
  service.delete_project(project_id)
  return {"message": "删除成功"}


@router.patch(
  '/{project_id}',
  response_model=ProjectResponse
)
def patch_project(
  project_id: int, 
  data: ProjectUpdate,
  service: ProjectService = Depends(get_project_service)
):
  return service.update_project(project_id,data)



@router.get('/{project_id}/videos', response_model=list[VideoResponse])
def get_project_videos(
  project_id: int,
  service: ProjectService = Depends(get_project_service)
):
  return service.get_project_videos(project_id)
