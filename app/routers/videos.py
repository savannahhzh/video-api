from fastapi import APIRouter, Depends

from app.dependencies import get_video_service
from app.schemas.video import VideoCreate, VideoResponse, VideoWithProjectResponse, VideoUpdate
from app.services.video_service import VideoService


router = APIRouter(prefix="/videos", tags=["视频管理"])


@router.get("", response_model=list[VideoWithProjectResponse])
def list_videos(service: VideoService = Depends(get_video_service)):
    return service.get_videos_with_project()


@router.post("", response_model=VideoResponse, status_code=201)
def create_video(
    data: VideoCreate,
    service: VideoService = Depends(get_video_service),
):
    return service.create_video(data)


@router.patch("/{video_id}", response_model=VideoResponse)
def patch_video(
    video_id: int,
    data: VideoUpdate,
    service: VideoService = Depends(get_video_service)
):
    return service.update_video(video_id, data)


@router.delete("/{video_id}", response_model=dict[str, str])
def delete_video(
    video_id: int,
    service: VideoService = Depends(get_video_service)
):
    service.delete_video(video_id)
    return {
        "message": "删除成功"
    }


@router.post("/{video_id}/view", response_model=VideoResponse)
def increment_video_views(
    video_id: int,  
    service: VideoService = Depends(get_video_service)
):
    return service.increment_video_views(video_id)
