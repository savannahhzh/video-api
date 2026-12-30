import math
from typing import Any

from sqlalchemy import func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.video import Video


class ProjectRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_name(self, name: str) -> Project | None:
        statement = select(Project).where(Project.name == name)
        return self.db.scalar(statement)

    def get_all(
            self, 
            keyword: str = "", 
            status: str | None = None, 
            page: int = 1, 
            page_size: int = 10
        ) -> tuple[list[Project], int]:
        # 1. 先构造公共的筛选条件（不要在这里加 limit/offset，否则下面算 total 会算错）
        base_statement = select(Project)
        
        if keyword.strip():
            search = f"%{keyword.strip()}%"
            base_statement = base_statement.where(
                or_(
                    Project.name.like(search), 
                    Project.description.like(search),
                )
            )

        if status is not None:
            base_statement = base_statement.where(Project.status == status)
        
         # 2. 基于同样的筛选条件，统计总条数 total
        count_statement = select(func.count()).select_from(base_statement.subquery())
        total = self.db.scalar(count_statement) or 0

        # 3. 拼上排序与分页，查出当前页数据
        offset = (page - 1) * page_size
        items_statement = (
            base_statement
            .order_by(Project.id.asc())
            .limit(page_size)
            .offset(offset)
        )
        items = list(self.db.scalars(items_statement).all())

        return items, total

    def get_by_id(self, project_id: int) -> Project | None:
        return self.db.get(Project, project_id)

    def create(self, data: dict[str, Any]) -> Project:
        project = Project(**data)
        try:
            self.db.add(project)
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError("项目名称已经存在或项目数据不符合约束") from exc
        except Exception:
            self.db.rollback()
            raise
        self.db.refresh(project)
        return project

    def update(self, project_id: int, data: dict[str, Any]) -> Project | None:
        project = self.get_by_id(project_id)
        if project is None:
            return None
        try:
            for field, value in data.items():
                if field == "description" or (field in {"budget", "status"}  and value is not None):
                    setattr(project, field, value)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        self.db.refresh(project)
        return project

    def delete_by_id(self, project_id: int) -> bool:
        project = self.get_by_id(project_id)
        if project is None:
            return False
        try:
            self.db.delete(project)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return True

    def get_stats(self) -> list[dict[str, Any]]:
        statement = (
            select(
                Project.id,
                Project.name,
                Project.budget,
                func.count(Video.id).label("video_count"),
                func.coalesce(func.sum(Video.views), 0).label("total_views"),
            )
            .outerjoin(Video, Project.id == Video.project_id)
            .group_by(Project.id, Project.name, Project.budget)
            .order_by(Project.id)
        )
        return [dict(row) for row in self.db.execute(statement).mappings()]

    def transfer_budget(self, from_id: int, to_id: int, amount: float) -> dict[str, Any]:
        if from_id == to_id:
            raise ValueError("转出和转入项目不能相同")
        if not math.isfinite(amount) or amount <= 0:
            raise ValueError("转移金额必须是有限正数")
        try:
            # 条件更新避免并发请求同时扣减超出余额。
            debit = self.db.execute(
                update(Project)
                .where(Project.id == from_id, Project.budget >= amount)
                .values(budget=Project.budget - amount)
            )
            if debit.rowcount == 0:
                if self.get_by_id(from_id) is None:
                    raise ValueError(f"转出项目不存在：id={from_id}")
                raise ValueError("转出项目预算不足")
            credit = self.db.execute(
                update(Project)
                .where(Project.id == to_id)
                .values(budget=Project.budget + amount)
            )
            if credit.rowcount == 0:
                raise ValueError(f"转入项目不存在：id={to_id}")
            source = self.get_by_id(from_id)
            target = self.get_by_id(to_id)
            result = {
                # 保留旧接口的 from_project 键。
                "from_project": {"id": source.id, "name": source.name, "budget": source.budget},
                "to_project": {"id": target.id, "name": target.name, "budget": target.budget},
                "transferred_amount": amount,
            }
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return result
