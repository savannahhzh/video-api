

知识点	
APIRouter   路由层：接收HTTP请求、返回HTTP响应
Service	    业务层：处理业务规则，组织业务流程
Repository	数据访问层：负责数据查询、保存、修改
Schema	    模型层：负责管理接口的数据结构
Depends	    实现依赖注入	
HTTPException	处理HTTP异常


假设用户创建一个视频项目：
1、router  收到创建项目的请求
2、schema   检查项目名称、预算等数据
3、Service  判断项目创建是否符合业务规则
4、Repository  将项目保存起来
5、Router 把创建结果返回客户端

# SQLite
**SQLite** 是一个嵌入式数据库引擎，特点是：
- 不需要单独启动数据库服务
- 整个数据库通常就是一个 `.db` 文件
- 适合本地开发、小工具、移动端、单机应用
- 支持标准 SQL



# ORM
（Object Relational Mapping，对象关系映射）就是让我们通过 Python 对象操作数据库。
ORM 并不是取代 SQL，而是帮我们用对象的方式组织和执行 SQL.

1. Engine：数据库引擎
负责管理应用与数据库之间的连接，是 SQLAlchemy 访问数据库的基础设施。
管理数据库连接池，负责提供数据库链接。
多个 Session 可以通过同一个 Engine 使用数据库连接。

2. Model：数据模型
用 Python 类定义数据库表结构，描述有哪些字段、字段类型和约束。

3. Session：数据库会话
负责组织数据库操作、跟踪对象变化，并管理事务的提交与回滚。
管理ORM对象、组织数据库操作，并负责事务管理。

先不要把它们混在一起：
- Engine 解决的是：怎么连接数据库？
- Model 解决的是：数据库表长什么样？
- Session 解决的是：怎么执行数据库操作并管理事务？

4. 为什么 SessionLocal 是工厂，而不是直接创建好的 Session？
不同请求、不同业务任务应该拥有各自独立的session。
如果我们创建一个全局 Session，让所有请求共用，会产生状态混乱、事务相互影响、并发安全等问题。


5. Project(Base) 中 Base 有什么作用？
Base 是 SQLAlchemy 声明式模型的基类。继承Base之后，SQLAlchemy就能识别Project是一个ORM模型。并将它注册到 Base 的元数据中。

6. Schema 和 Model 为什么分开？
Schema：API 数据结构
Model：数据库数据结构

7. Base.metadata.create_all() 做什么？
它会根据已经注册到 Base 的模型创建不存在的表。
如果表已经存在，它不会自动修改表结构。

没有写入数据库。只是把对象加入待提交队列，不代表数据持久化
数据库操作失败，不回滚的话，后续操作继续失败。rollback可以将当前未成功的事务撤销，恢复session的事务状态

## 项目模块使用 SQLAlchemy
**SQLAlchemy** 是 Python 的 ORM 框架，用来简化数据库操作。它可以连接 SQLite、MySQL、PostgreSQL 等多种数据库。


项目和视频共用仓库根目录的 `videos.db`。原有视频 Repository 继续使用 sqlite3。
启动时会创建缺失的表。已有表需要先补齐字段。

停止 API 服务后运行以下命令。迁移脚本会先创建带时间戳的备份，再为项目表补充缺失的
`budget` 和 `status` 字段。已有字段和数据会保留，重复运行会跳过已完成的迁移。

```powershell
uv run python migrate_projects.py
uv run uvicorn app.main:app --reload
```

全新数据库可直接启动服务。已有数据库的迁移也可通过
`uv run python migrate_projects.py --database 路径` 指定文件。
不要对已有数据库运行 `drop_all()`。

项目统计通过 `GET /projects/stats` 获取。预算划拨沿用
`POST /videos/transfer-budget`，请求字段为 `from_project_id`、
`to_project_id` 和 `amount`。扣款和入款在同一事务内完成。
返回值保留旧接口的 `from_project` 字段名。

运行测试

```powershell
uv run pytest
```

测试使用独立的临时数据库。
