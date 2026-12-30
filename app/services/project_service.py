'''
Service是什么？
Repository负责数据读写。

但很多业务并不只是简单地保存数据。

例如，创建项目时可能需要：
1. 判断项目名称是否重复。
2. 判断用户是否有创建权限。
3. 检查预算是否超过限制。
4. 创建项目。
5. 记录操作日志。
这些属于业务逻辑，应该放在Service层。

'''
from app.exceptions import BadRequestError, ConflictError, NotFoundError
from app.repositories.project_repository import ProjectRepository
from app.repositories.sqlite_video_repository import SQLiteVideoRepository
from app.schemas.project import ProjectCreate, ProjectUpdate

class ProjectService:
  '''
    repository = ProjectRepository()
    service = ProjectService(repository)
    这段代码做了什么？
    1. 创建一个Repository对象。
    2. 将Repository对象传给Service。
    3. Service通过Repository操作数据。
    这种将一个对象需要的依赖从外部传入的方式，就叫依赖注入。
    一个类不一定要自己创建所需对象，也可以由外部创建好，再传递给它
  '''
  def __init__(self, repository: ProjectRepository, video_repository: SQLiteVideoRepository):
    self.repository = repository
    self.video_repository = video_repository
  '''
  不使用依赖注入
  class ProjectService:
    def __init__(self):
        self.repository = ProjectRepository()
        
  每次创建Service时，它自己创建Repository。
  这种方式有什么问题？
  - Service和Repository绑定得比较紧。
  - 不方便替换Repository实现。
  - 不方便进行单元测试。
  - 对象的创建和使用混在一起。

  '''

  def get_projects(
    self,
    keyword: str = "",
    status: str | None = None,
    page: int = 1,
    page_size: int = 10,
  ):
    items,total = self.repository.get_all(
       keyword=keyword,
      status=status,
      page=page,
      page_size=page_size,
    )
    return  {
      "items": items,
      "total": total,
      "page": page,
      "page_size": page_size,
    }


  def get_project(self, project_id: int):
    project = self.repository.get_by_id(project_id)
    if project is None:
      raise NotFoundError("项目不存在")
    return project


  def create_project(self, data: ProjectCreate):
    # Repository 从数据存储中查询项目
    existing_project = self.repository.get_by_name(data.name)
    if existing_project is not None:
      raise ConflictError("项目名称已经存在")
    try:
      return self.repository.create(data.model_dump())
    except ValueError as exc:
      raise ConflictError(str(exc)) from exc
    

  def delete_project(self, project_id: int):
    deleted = self.repository.delete_by_id(project_id)
    if not deleted:
      raise NotFoundError("项目不存在")


  def get_project_stats(self):
    return self.repository.get_stats()


  def update_project(self, project_id: int, data: ProjectUpdate):
    # exclude_unset=True 只导出前端本次「真正传了」的字段，没传的不出现！
    project = self.repository.update(project_id, data.model_dump(exclude_unset=True))
    if project is None:
      raise NotFoundError("项目不存在")
    return project

  def transfer_budget(self, from_id: int, to_id: int, amount: float):
    if from_id == to_id:
      raise ValueError("转出和转入项目不能相同")
    try:
      return self.repository.transfer_budget(from_id, to_id, amount)
    except ValueError as exc:
      raise BadRequestError(str(exc)) from exc


  def get_project_videos(self, project_id: int):
    project = self.repository.get_by_id(project_id)
    if project is None:
      raise NotFoundError("项目不存在")
    return self.video_repository.get_by_project_id(project_id)
