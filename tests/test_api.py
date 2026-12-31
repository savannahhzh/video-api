import importlib

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, enable_sqlite_foreign_keys, get_db

main = importlib.import_module("app.main")


@pytest.fixture
def client(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    engine = create_engine(
        f"sqlite:///{path.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    enable_sqlite_foreign_keys(engine)
    Base.metadata.create_all(engine)

    sessions = sessionmaker(bind=engine, expire_on_commit=False)

    def test_db():
        with sessions() as db:
            yield db

    monkeypatch.setattr(main, "initialize_database", lambda: None)

    main.app.dependency_overrides[get_db] = test_db
    try:
        with TestClient(main.app) as test_client:
            yield test_client
    finally:
        main.app.dependency_overrides.clear()
        engine.dispose()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_and_get_project(client):
    response = client.post(
        "/projects",
        json={"name": "宝宝日记", "budget": 100},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "宝宝日记"
    assert data["budget"] == 100
    assert data["status"] == "active"

    detail = client.get(f"/projects/{data['id']}")
    assert detail.status_code == 200
    assert detail.json()["name"] == "宝宝日记"


def test_get_missing_project_returns_404_with_app_error(client):
    response = client.get("/projects/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "项目不存在", "code": "NOT_FOUND"}


def test_duplicate_project_returns_409_with_app_error(client):
    first = client.post("/projects", json={"name": "宝宝日记", "budget": 100})
    assert first.status_code == 201

    second = client.post("/projects", json={"name": "宝宝日记", "budget": 200})
    assert second.status_code == 409
    assert second.json()["code"] == "CONFLICT"

    result = client.get("/projects")
    assert result.status_code == 200
    assert result.json()["total"] == 1
    assert len(result.json()["items"]) == 1


def test_invalid_budget(client):
    response = client.post("/projects", json={"name": "测试项目", "budget": -10})
    assert response.status_code == 422


def test_update_project_partial(client):
    project_id = client.post(
        "/projects",
        json={"name": "宝宝日记", "description": "原始描述", "budget": 100},
    ).json()["id"]

    result = client.patch(f"/projects/{project_id}", json={"budget": 200})
    assert result.status_code == 200
    assert result.json()["budget"] == 200
    assert result.json()["description"] == "原始描述"

    missing = client.patch("/projects/999", json={"budget": 300})
    assert missing.status_code == 404
    assert missing.json()["code"] == "NOT_FOUND"


def test_list_projects_filter_status_and_pagination(client):
    p1 = client.post("/projects", json={"name": "项目1", "budget": 10}).json()["id"]
    p2 = client.post("/projects", json={"name": "项目2", "budget": 20}).json()["id"]
    p3 = client.post("/projects", json={"name": "项目3", "budget": 30}).json()["id"]

    # 归档项目 2
    assert client.patch(f"/projects/{p2}", json={"status": "archived"}).status_code == 200

    active = client.get("/projects", params={"status": "active", "page": 1, "page_size": 1})
    assert active.status_code == 200
    body = active.json()
    assert body["total"] == 2
    assert body["page"] == 1
    assert body["page_size"] == 1
    assert [item["id"] for item in body["items"]] == [p1]

    active_page2 = client.get("/projects", params={"status": "active", "page": 2, "page_size": 1})
    assert [item["id"] for item in active_page2.json()["items"]] == [p3]


def test_create_video_for_missing_project_returns_404(client):
    response = client.post("/videos", json={"project_id": 999, "title": "孤儿视频"})
    assert response.status_code == 404
    assert response.json()["code"] == "NOT_FOUND"


def test_video_crud_and_join_list(client):
    project_id = client.post("/projects", json={"name": "成长日记", "budget": 50}).json()["id"]

    created = client.post(
        "/videos",
        json={"project_id": project_id, "title": "第一次翻身", "duration_sec": 45, "views": 100},
    )
    assert created.status_code == 201
    video_id = created.json()["id"]

    # GET /videos 返回带 project_name 的联查结果
    listed = client.get("/videos")
    assert listed.status_code == 200
    assert listed.json()[0]["project_name"] == "成长日记"

    # PATCH /videos/{id} 局部更新 views，不影响 title 与 duration_sec
    patched = client.patch(f"/videos/{video_id}", json={"views": 888})
    assert patched.status_code == 200
    assert patched.json()["title"] == "第一次翻身"
    assert patched.json()["duration_sec"] == 45
    assert patched.json()["views"] == 888

    # DELETE /videos/{id} 成功，重复删除返回 404
    assert client.delete(f"/videos/{video_id}").status_code == 200
    again = client.delete(f"/videos/{video_id}")
    assert again.status_code == 404
    assert again.json()["code"] == "NOT_FOUND"


def test_project_stats_and_cascade_delete(client):
    p1 = client.post("/projects", json={"name": "有视频项目", "budget": 100}).json()["id"]
    p2 = client.post("/projects", json={"name": "零视频项目", "budget": 50}).json()["id"]

    client.post("/videos", json={"project_id": p1, "title": "第1集", "views": 500})
    client.post("/videos", json={"project_id": p1, "title": "第2集", "views": 300})

    stats = client.get("/projects/stats").json()
    stats_by_id = {item["id"]: item for item in stats}
    assert stats_by_id[p1]["video_count"] == 2
    assert stats_by_id[p1]["total_views"] == 800
    assert stats_by_id[p2]["video_count"] == 0
    assert stats_by_id[p2]["total_views"] == 0

    # 删项目 1 -> 级联删除底下 2 条视频
    assert client.delete(f"/projects/{p1}").status_code == 200
    assert client.get("/videos").json() == []


def test_transfer_budget_success_and_rollback(client):
    p1 = client.post("/projects", json={"name": "项目A", "budget": 100}).json()["id"]
    p2 = client.post("/projects", json={"name": "项目B", "budget": 50}).json()["id"]

    failed = client.post(
        "/projects/transfer-budget",
        json={"from_project_id": p1, "to_project_id": 999, "amount": 40},
    )
    assert failed.status_code == 400
    assert failed.json()["code"] == "BAD_REQUEST"
    assert client.get(f"/projects/{p1}").json()["budget"] == 100

    ok = client.post(
        "/projects/transfer-budget",
        json={"from_project_id": p1, "to_project_id": p2, "amount": 40},
    )
    assert ok.status_code == 200
    assert ok.json()["from_project"]["budget"] == 60
    assert ok.json()["to_project"]["budget"] == 90



def test_increment_video_views(client):
    project_id = client.post("/projects", json={"name": "成长日记test", "budget": 50}).json()["id"]
    video_id = client.post(
        "/videos",
        json={"project_id": project_id, "title": "第一次翻身", "duration_sec": 45, "views": 0},
    ).json()["id"]
    
    first = client.post(f"/videos/{video_id}/view")
    assert first.status_code == 200
    assert first.json()["views"] == 1

    second = client.post(f"/videos/{video_id}/view")
    assert second.status_code == 200
    assert second.json()["views"] == 2

    missing = client.post("/videos/999/view")
    assert missing.status_code == 404
    assert missing.json()["code"] == "NOT_FOUND"