
from fastapi import Depends
from sqlalchemy.orm import Session

from app.database import DATABASE_PATH, get_db
from app.repositories.project_repository import ProjectRepository
from app.repositories.video_repository import VideoRepository
from app.services.project_service import ProjectService

from app.repositories.video_repository import VideoRepository
from app.services.video_service import VideoService


# def get_project_repository(
#     db: Session = Depends(get_db)
# ) -> ProjectRepository:
#     return ProjectRepository(db)


# def get_video_repository(
#    db: Session = Depends(get_db)
# ) -> VideoRepository:
#     return VideoRepository(db)


# def get_project_service(
#     repository: ProjectRepository = Depends(get_project_repository),
#     video_repository: VideoRepository = Depends(get_video_repository)
# ) -> ProjectService:
#     return ProjectService(repository, video_repository)


# def get_video_service(
#     repository: VideoRepository = Depends(get_video_repository),
#     project_repository: ProjectRepository = Depends(get_project_repository)
# ):
#     return VideoService(repository, project_repository)


# 简化
def get_project_service(db: Session = Depends(get_db)) -> ProjectService:
    return ProjectService(ProjectRepository(db), VideoRepository(db))


def get_video_service(db: Session = Depends(get_db)) -> VideoService:
    return VideoService(VideoRepository(db), ProjectRepository(db))