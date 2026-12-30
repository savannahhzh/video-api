"""第 11 天参考答案。请先独立尝试，再和自己的 main.py 比较。"""

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="短视频项目管理")

# 进程内存中的练习数据，服务重启后会清空。
projects = []


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/projects")
def list_projects():
    return projects


class ProjectCreate(BaseModel):
    name: str


@app.post("/projects", status_code=201)
def create_project(data: ProjectCreate):
    # 这里只演示单进程、按顺序创建的场景，不处理删除和并发写入。
    project = {"id": len(projects) + 1, "name": data.name}
    projects.append(project)
    return project
