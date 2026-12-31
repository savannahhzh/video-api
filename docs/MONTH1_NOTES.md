# Python 后端首月实战知识总结（Day 11 – Day 20）

> **适用项目**：短视频项目管理后端（`video-api`）  
> **学习定位**：7 年前端转全栈 / AI 应用开发 · 第 1 个月（独立开发规范后端接口）  
> **技术栈**：Python 3.12 + `uv` + FastAPI + Pydantic V2 + SQLite + SQLAlchemy 2.0 ORM + `pytest`

---

## 一、项目演进全景与分层架构

### 1.1 从单文件到工程化的 20 天演进

| 阶段 | 核心升级 | 解决的工程痛点 |
| :--- | :--- | :--- |
| **Day 11–12** | 单文件 `main.py` + Pydantic 校验 | 跑通第一个 REST API，理解请求体/响应体校验 |
| **Day 13** | 拆分四层架构 + `APIRouter` + `Depends` | 告别大泥球单文件，实现职责隔离与依赖注入 |
| **Day 14** | 引入 SQLite + 原生 SQL + `PATCH` 局部更新 | 服务重启不丢数据，掌握防 SQL 注入与动态更新 |
| **Day 15** | 新增 `videos` 表（外键 + JOIN + 事务） | 掌握一对多/多对多表关系、多表联查统计、事务原子回滚 |
| **Day 16–17** | 升级 SQLAlchemy 2.0 ORM + `yield get_db()` | 用 Python 类映射表，告别大量手写 SQL，打通请求级 `Session` |
| **Day 18–19** | 全局 `AppError` + 分页筛选 + 11 条端到端测试 | 统一错误响应、补齐企业级 CRUD、实现全自动零污染测试 |

### 1.2 当前仓库目录与「前端 → 后端」思维映射

```text
.
├── app/
│   ├── main.py                      # 应用入口：lifespan、全局异常处理、挂载路由
│   ├── database.py                  # SQLAlchemy 引擎、SQLite 外键监听、SessionLocal、get_db()
│   ├── dependencies.py              # 依赖注入组装中心（Depends 依赖树）
│   ├── exceptions.py                # 领域业务异常体系（AppError / 404 / 409 / 400）
│   ├── models/                      # SQLAlchemy ORM 表模型（面向数据库）
│   │   ├── project.py               #   Project 表模型（一对多主表）
│   │   └── video.py                 #   Video 表模型（外键子表）
│   ├── schemas/                     # Pydantic V2 契约模型（面向 HTTP JSON）
│   │   ├── project.py               #   ProjectCreate / Update / Response / ListResponse / Stat
│   │   └── video.py                 #   VideoCreate / Update / Response / WithProjectResponse
│   ├── repositories/                # 数据访问层（只负责 ORM/DB 读写）
│   │   ├── project_repository.py    #   项目 CRUD、分页筛选、多表统计、原子预算转账
│   │   └── video_repository.py      #   视频 CRUD、联查项目名
│   ├── services/                    # 业务逻辑层（只写业务规则，抛领域异常，不碰 HTTP）
│   │   ├── project_service.py
│   │   └── video_service.py
│   └── routers/                     # 路由层（薄薄的 HTTP 适配器，零 try/except）
│       ├── projects.py
│       └── videos.py
├── tests/
│   └── test_api.py                  # 11 条 pytest 端到端自动化测试（dependency_overrides）
└── docs/
    └── MONTH1_NOTES.md              # 本文档
```

| 后端分层 | 前端等价心智模型 | 负责什么 | 禁止做什么 |
| :--- | :--- | :--- | :--- |
| **Router (`routers/`)** | 页面路由 / 事件分发 | 接路径/查询/Body 参数、调 Service、声明状态码与 `response_model` | 写复杂业务校验、直接操作 `Session` |
| **Schema (`schemas/`)** | TypeScript `interface` + `Zod` | 校验入参、清洗数据、序列化出参并过滤敏感字段 | 定义数据库表结构或外键 |
| **Service (`services/`)** | 业务 Hook / Store Action | 编排业务规则（重名检查、跨表校验）、抛出 `AppError` | 导入 `fastapi.HTTPException`、直接拼 SQL |
| **Repository (`repositories/`)** | `src/api/` 数据访问层 | 封装 SQLAlchemy 查询、写入、分页、事务控制 | 做业务权限判断或返回 HTTP 响应 |
| **Model (`models/`)** | Prisma / TypeORM Schema | 映射数据库表结构、列约束、外键与 `relationship` | 直接充当接口入参/出参模型 |
| **`Depends` (`dependencies.py`)** | React Context / Vue `provide` / NestJS DI | 请求级自动组装、复用缓存、自动释放资源 | 把所有实例硬编码在函数内部 `new` |

---

## 二、FastAPI 路由与一次请求的完整生命周期

### 2.1 应用启动与挂载（`app/main.py`）

- **`lifespan` 生命周期**：使用 `@asynccontextmanager` 定义启动初始化（`initialize_database()` 自动建表并校验列完整性），替代旧版已废弃的 `@app.on_event("startup")`。
- **代码顺序铁律**：`@app.exception_handler(AppError)`、`app.include_router(...)` 必须写在 `app = FastAPI(...)` **之后**（Python 装饰器在定义时立即执行，写在前面会报 `NameError: name 'app' is not defined`）。
- **静态路由 vs 动态路由顺序（`app/routers/projects.py`）**：
  - `/projects/stats` 和 `/projects/transfer-budget` **必须写在 `/projects/{project_id}` 前面**！
  - 否则请求 `/projects/stats` 会先命中 `/{project_id}`，尝试把 `"stats"` 转成 `int` 而触发 `422`。

### 2.2 一次 `POST /projects` 请求的完整执行链路

```text
客户端 JSON: {"name": "  宝宝成长日记  ", "budget": 100}
   │
   ▼ 1. APIRouter 匹配 (app/routers/projects.py -> create_project)
   ▼ 2. Pydantic 校验 (app/schemas/project.py -> ProjectCreate)
        clean_name(mode="before") 自动 strip 空格；校验不通过直接 422
   ▼ 3. FastAPI 解析 Depends 树 (app/dependencies.py)
        get_db() 创建 Session
          ├── 注入 ProjectRepository(db)
          └── 注入 VideoRepository(db)    ← 同请求复用同一个 Session！
        组装 ProjectService(repo, video_repo)
   ▼ 4. Service 业务规则 (app/services/project_service.py)
        检查重名 -> 若存在则 raise ConflictError("项目名称已经存在")
   ▼ 5. Repository 落盘 (app/repositories/project_repository.py)
        db.add(project) -> db.commit() -> db.refresh(project)
   ▼ 6. 响应与清理
        ProjectResponse(from_attributes=True) 序列化 ORM 对象为 JSON
        响应返回后，get_db() 的 finally 自动执行 db.close()
```

---

## 三、Pydantic V2 数据契约与校验（`app/schemas/`）

### 3.1 为什么按场景拆模型（Create / Update / Response / ListResponse）？

以 `app/schemas/project.py` 为例：
- **`ProjectCreate`**：只接收客户端应提交的字段（`name`、`description`、`budget`），**绝不包含 `id` 或内部字段**。
  - 数值校验：`budget: float = Field(default=0.0, ge=0, allow_inf_nan=False)`（防止 `NaN`/`Infinity` 破坏 JSON 与运算）。
  - 字段清洗：`@field_validator("name", mode="before")` 在长度校验之前先 `strip()`，确保 `"   "` 被拦截返回 `422`。
- **`ProjectResponse`**：
  - 必须加上 **`model_config = ConfigDict(from_attributes=True)`**，才能让 FastAPI 直接序列化 SQLAlchemy ORM 对象（读取 `obj.id` 而不是 `obj["id"]`）。
  - 充当**出参白名单**：只暴露 `id / name / description / budget / status`，天然防止数据库内部字段泄露。
- **`ProjectListResponse`**：统一分页包装结构 `{items, total, page, page_size}`。

### 3.2 `PATCH` 局部更新黄金法则

对比 `app/schemas/project.py`（`ProjectUpdate`）与 `app/schemas/video.py`（`VideoUpdate`）：
1. **Schema 层**：所有可更新字段必须设为**可选且默认 `None`**（例如 `title: str | None = Field(default=None, min_length=1, max_length=100)`），否则前端只改单个字段时会报 `422`。
2. **Service 层**：必须使用 **`data.model_dump(exclude_unset=True)`**！
   - 前端传 `{"budget": 200}` → 只导出 `{"budget": 200}`，不会把没传的 `description` 覆盖成 `None`！
   - 前端显式传 `{"description": null}` → 保留在字典里，允许正常清空可选描述。

---

## 四、依赖注入 `Depends` 与 `Session` 生命周期（`app/dependencies.py` & `app/database.py`）

### 4.1 `yield` 依赖管理数据库连接

`app/database.py` 中的 `get_db()` 是 FastAPI 最核心的资源管理范式：

```python
def get_db():
    db = SessionLocal()   # 请求进入前申请连接
    try:
        yield db          # 注入给当前请求的 Repository 使用
    finally:
        db.close()        # 无论正常返回还是抛异常，响应结束后必然关闭连接
```

### 4.2 依赖嵌套与同请求缓存（`use_cache=True`）

看 `app/dependencies.py`：
- `get_project_service` 同时依赖 `get_project_repository` 和 `get_video_repository`；
- `get_video_service` 也同时依赖 `get_video_repository` 和 `get_project_repository`；
- 两个 Repository 底层都依赖 `Depends(get_db)`。

**核心机制**：FastAPI 默认在**同一次 HTTP 请求**中开启依赖缓存（`use_cache=True`），因此整个请求只会调用一次 `get_db()`，所有 Repository 共享同一个数据库 `Session`（保证跨仓储操作落在同一会话/事务中），请求结束后统一关闭。

---

## 五、统一全局异常处理体系（`app/exceptions.py` & `app/main.py`）

### 5.1 领域异常分层

```text
AppError (基类：message, status_code, code)
 ├── NotFoundError   -> 404, code="NOT_FOUND"
 ├── ConflictError   -> 409, code="CONFLICT"
 └── BadRequestError -> 400, code="BAD_REQUEST"
```

### 5.2 为什么这套设计让代码极其干净？

- 在 `app/main.py` 统一注册 `@app.exception_handler(AppError)`，自动输出前端友好的稳定结构：
  ```json
  {
    "detail": "项目不存在",
    "code": "NOT_FOUND"
  }
  ```
- **Service 层**只管按业务语义 `raise NotFoundError(...)` / `ConflictError(...)` / `BadRequestError(...)`（零 FastAPI 耦合，以后被 CLI / 定时任务 / AI Agent Tool 调用照样复用）。
- **Router 层**彻底消灭满屏重复的 `try / except ValueError` 和 `if x is None: raise HTTPException(404)`，每个路由函数只剩 2–5 行！

---

## 六、SQL、SQLite、表关系与事务核心要点

### 6.1 必背 SQL 语法与避坑点

| 场景 | 正确写法 / 原则 | 高频避坑 |
| :--- | :--- | :--- |
| 建表主键与约束 | `INTEGER PRIMARY KEY AUTOINCREMENT`、`NOT NULL`、`UNIQUE` | 删记录后不复用旧 ID |
| SQLite 外键开关 | 每个连接必须执行 `PRAGMA foreign_keys=ON` | SQLite 默认关闭外键，不开则 `FOREIGN KEY` 和 `CASCADE` 均失效 |
| 判空查询 | `WHERE description IS NULL` | 绝不能写 `= NULL` |
| 模糊搜索 | `WHERE name LIKE '%宝宝%'` | 参数化传 `(f"%{keyword}%",)` |
| 防 SQL 注入 | 永远用 `?` 占位符，绝不用 f-string 拼值 | 单参数元组必加逗号 `(id,)`，否则字符串 `("宝宝")` 会被拆成 2 个字符报错 |
| 修改与删除 | `UPDATE 表 SET ... WHERE ...` / `DELETE FROM 表 WHERE ...` | `SET` 在 `WHERE` 之前；永远先检查 `WHERE` 防全表误操作 |
| `LEFT JOIN` 统计 | `COUNT(v.id)` + `COALESCE(SUM(v.views), 0)` | 绝不能写 `COUNT(*)`（会把 0 记录行错算成 1） |
| 分组后再筛选 | `GROUP BY p.id, p.name HAVING COUNT(v.id) >= 2` | 执行顺序：`FROM/JOIN` → `WHERE` → `GROUP BY` → `HAVING` → `SELECT` → `ORDER BY` → `LIMIT` |

### 6.2 三大表关系速记

- **一对一（1 : 1）**：任意一方放外键 + `UNIQUE`。
- **一对多（1 : N，最常用）**：**外键永远放在「多」的那张表里**（如 `videos.project_id -> projects.id`）。
- **多对多（N : M）**：**必须拆出第 3 张中间关联表**（如 `video_tags(video_id, tag_id)` + 联合主键 `PRIMARY KEY (video_id, tag_id)` + 两个外键）。

### 6.3 数据库事务（ACID）

- **A（原子性）**：多条写操作要么全部 `commit()`，要么任意一步出错全部 `rollback()`。
- **C（一致性）**：事务前后业务约束守恒（如转账前后总预算之和不变、余额不为负）。
- **I（隔离性）**：并发事务互不干扰。
- **D（持久性）**：提交后数据落盘，重启不丢失。

---

## 七、SQLAlchemy 2.0 ORM 核心实战（对应本仓库代码）

### 7.1 SQLite 外键事件监听（`app/database.py`）

通过抽离公共函数 `enable_sqlite_foreign_keys(target_engine)`，用 `@event.listens_for(target_engine, "connect")` 让生产库和测试库的所有连接自动开启 `PRAGMA foreign_keys=ON`。

### 7.2 现代 2.0 模型定义与双向关联（`app/models/`）

- 使用 `DeclarativeBase` + `Mapped[T]` + `mapped_column(...)`，类型检查与 IDE 提示完美。
- 使用 `from __future__ import annotations` + `if TYPE_CHECKING:` 优雅解决 `project.py` 与 `video.py` 互相引用导致的循环导入问题。
- 一对多双向导航：
  - `Project.videos = relationship(back_populates="project", cascade="all, delete-orphan")`
  - `Video.project = relationship(back_populates="videos")`
- 在 `app/models/__init__.py` 统一导入所有模型，确保 `Base.metadata.create_all(bind=engine)` 不会漏建表。

### 7.3 本仓库最值得复用的 3 段企业级 ORM 模式

1. **筛选 + 计数 + 分页共用查询条件（`ProjectRepository.get_all`）**：
   - 先构造不含 `limit/offset` 的 `base_statement`（拼接 `keyword` 的 `or_(like)` 和 `status == ...`）；
   - 通过 `select(func.count()).select_from(base_statement.subquery())` 精准统计 `total`；
   - 再在 `base_statement` 上链式拼接 `.order_by().limit().offset()` 查出当前页 `items`。
2. **多表左连接聚合统计（`ProjectRepository.get_stats`）**：
   - `select(Project.id, ..., func.count(Video.id).label("video_count"), func.coalesce(func.sum(Video.views), 0).label("total_views")).outerjoin(Video, ...).group_by(...)`
   - 使用 `.mappings()` 直接输出字典风格结果。
3. **原子条件更新防并发超扣（`ProjectRepository.transfer_budget`）**：
   - 用 `update(Project).where(Project.id == from_id, Project.budget >= amount).values(budget=Project.budget - amount)` 在单条 SQL 内完成“判余额 + 扣款”，比先 `SELECT` 再 `if` 判断更能防止并发超扣；
   - 若转入项目 `credit.rowcount == 0`，抛出异常进入 `except` 统一 `self.db.rollback()`，自动撤销扣款！

### 7.4 ORM 头号性能陷阱：N+1 查询

- **现象**：查出 N 个 `Project` 后在 `for` 循环中访问 `p.videos`，默认懒加载会偷偷触发 `1 + N` 条 SQL。
- **解法**：查询时加上 `.options(selectinload(Project.videos))`，合并为仅 **2 条 SQL**（第 2 条用 `WHERE project_id IN (...)` 批量拉取）。

---

## 八、自动化接口测试最佳实践（`tests/test_api.py`）

本仓库已建立标准的 **11 条端到端测试套件**，核心工程设计：
1. **彻底隔离生产库**：使用 `pytest` 内置 `tmp_path` 为每个测试用例创建独立的临时 `test.db`，测试结束后自动销毁。
2. **依赖覆盖（`dependency_overrides`）**：通过 `main.app.dependency_overrides[get_db] = test_db` 一处覆盖，即可让 `ProjectRepository` 和 `VideoRepository` 同时切到测试数据库（用完务必在 `finally` 中 `clear()` 和 `engine.dispose()`）。
3. **拦截启动副作用**：用 `monkeypatch.setattr(main, "initialize_database", lambda: None)` 避免 `TestClient` 触发正式库初始化。
4. **当前覆盖范围**：健康检查、项目增查改删、404/409/400 全局错误码、状态筛选与分页、视频完整 CRUD 与联查、不存在项目创建视频拦 404、`LEFT JOIN` 统计（含 0 视频项目）、预算转账成功与失败回滚、删项目级联删视频。

---

## 九、本月实战踩坑备忘录（真实排错沉淀）

| # | 踩过的坑 / 报错现象 | 根因与记住的解决方案 |
| :--- | :--- | :--- |
| 1 | `NameError: name 'Any' is not defined` | 使用类型注解 `Any` 别忘 `from typing import Any` |
| 2 | 重复写两个 `@app.get("/projects")` | FastAPI 按注册顺序匹配，后者被前者完全遮挡 |
| 3 | `ProjectCreate` 里写了 `id` 和 `internal_note` | 入参/出参模型必须解耦，否则客户端创建 422 且泄露内部字段 |
| 4 | `SELECT * FROM projects WHERE id=2 SET ...` | 修改数据是 `UPDATE 表 SET ... WHERE ...`，`SET` 在 `WHERE` 之前 |
| 5 | `PATCH` 没传的字段把原数据清空或报 `NOT NULL` | `Update` 模型字段全设可选 `None`，Service 层用 `model_dump(exclude_unset=True)` |
| 6 | Python 里 `if not videos:` 把空列表判成 `404` | **JS 中 `Boolean([])` 为 `true`，但 Python 中 `bool([])` 为 `False`**，判空必须用 `is None` |
| 7 | `@app.exception_handler` 报 `NameError: app` | 装饰器定义时即求值，必须写在 `app = FastAPI(...)` 之后 |
| 8 | `@router.delete("/{video_id}", dict[str, str])` 报错 | `response_model` 必须作为关键字参数传入：`response_model=dict[str, str]` |
| 9 | `VideoService` 加了第 2 个参数但接口 500 | 修改 Service `__init__` 后，务必同步更新 `app/dependencies.py` 的注入函数 |
| 10 | 路由删了 `if is None: 404` 但 Service 仍返回 `None` | 路由瘦身的前提是 Service 已改为 `raise NotFoundError(...)` |

---

## 十、常用开发命令速查

```bash
# 安装 / 同步依赖
uv sync

# 启动本地开发服务（自动热重载，文档地址 http://127.0.0.1:8000/docs）
uv run uvicorn app.main:app --reload

# 运行全部自动化测试（预期：11 passed）
uv run python -m pytest -v

# 仅运行指定关键词的测试
uv run python -m pytest -v -k "transfer_budget"
```

---

## 十一、下一阶段衔接（第 2 个月预热）

第 1 个月你已经搭建好一套非常干净的后端底座。第 2 个月将直接在此仓库上持续叠加：
1. **用户与 JWT 权限认证**：新增 `users` 表、密码哈希、登录签发 JWT、`Depends(get_current_user)` 保护写接口。
2. **Redis 缓存与限流**：给 `GET /projects/stats` 加缓存与失效策略、给写接口加限流。
3. **Python 异步编程（`asyncio` / `httpx`）**：结合前端 `async/await` 经验，避免外部网络调用阻塞事件循环。
4. **大模型 API 实战**：接入 LLM API，为 `video-api` 打造第一个 AI 功能——**短视频脚本 / 标题智能生成**。
