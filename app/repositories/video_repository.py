from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.video import Video


class VideoRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, video_id: int) -> Video | None:
        return self.db.get(Video, video_id)

    def get_by_project_id(self, project_id: int) -> list[Video]:
        stmt = (
            select(Video)
            .where(Video.project_id == project_id)
            .order_by(Video.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def get_all_with_project(self) -> list[dict[str, Any]]:
        stmt = (
            select(
                Video.id,
                Video.project_id,
                Video.title,
                Video.duration_sec,
                Video.views,
                Project.name.label("project_name"),
            )
            .join(Project, Video.project_id == Project.id)
            .order_by(Video.id.asc())
        )
        return [dict(row) for row in self.db.execute(stmt).mappings().all()]

    def create(self, data: dict[str, Any]) -> Video:
        video = Video(**data)
        try:
            self.db.add(video)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        self.db.refresh(video)
        return video

    def update(self, video_id: int, data: dict[str, Any]) -> Video | None:
        video = self.get_by_id(video_id)
        if video is None:
            return None
        try:
            for field in ("title", "duration_sec", "views"):
                if field in data and data[field] is not None:
                    setattr(video, field, data[field])
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        self.db.refresh(video)
        return video

    def delete_by_id(self, video_id: int) -> bool:
        video = self.get_by_id(video_id)
        if video is None:
            return False
        try:
            self.db.delete(video)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return True


    def increment_video_views(self, video_id) -> Video | None:
        try:
            stmt = (
                update(Video)
                .where(Video.id == video_id)
                .values(views = Video.views + 1)
            )
            result = self.db.execute(stmt)

            if result.rowcount == 0:
                self.db.rollback()
                return None
            
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        
        return self.get_by_id(video_id)