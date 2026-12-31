from app.repositories.video_repository import VideoRepository
from app.repositories.project_repository import ProjectRepository
from app.schemas.video import VideoCreate, VideoUpdate
from app.exceptions import NotFoundError

class VideoService:
    def __init__(self, repository: VideoRepository, project_repository: ProjectRepository):
        self.repository = repository
        self.project_repository = project_repository

    def create_video(self, data: VideoCreate):
        # 先校验所属项目是否存在，不存在直接抛 404（比等数据库外键报错更清晰）
        if self.project_repository.get_by_id(data.project_id) is None:
            raise NotFoundError(f"所属项目不存在: project_id={data.project_id}")
        return self.repository.create(data.model_dump())

    def get_videos_with_project(self):
        return self.repository.get_all_with_project()

    def update_video(self, video_id, data: VideoUpdate):
        video = self.repository.update(video_id, data.model_dump(exclude_unset=True))
        if video is None:
            raise NotFoundError("视频不存在")
        return video

    def delete_video(self, video_id):
        if not self.repository.delete_by_id(video_id):
            raise NotFoundError("视频不存在")


    def increment_video_views(self, video_id):
        video = self.repository.increment_video_views(video_id)
        if video is None:
            raise NotFoundError("视频不存在")
        return video