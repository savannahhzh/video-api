
from pathlib import Path

from sqlalchemy import create_engine, inspect, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_PATH = Path(__file__).resolve().parent.parent / "videos.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH.as_posix()}"


engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)
def enable_sqlite_foreign_keys(target_engine):
    @event.listens_for(target_engine, "connect")
    def set_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
            cursor.close()


enable_sqlite_foreign_keys(engine)



class Base(DeclarativeBase):
    pass

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)


def initialize_database():
    # 导入模型，确保表已注册。已有表的字段由迁移脚本处理。
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    columns = {column["name"] for column in inspect(engine).get_columns("projects")}
    if not {"id", "name", "description", "budget", "status"} <= columns:
        raise RuntimeError("项目表结构尚未更新，请先运行 python migrate_projects.py")

def get_db():
    # 第一步：创建 Session
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
