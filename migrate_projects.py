"""为旧 SQLite 项目表补充字段。运行前请停止 API 服务。"""

import argparse
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from app.database import DATABASE_PATH


def migrate(path: Path) -> Path | None:
    path = path.resolve()
    if not path.is_file():
        raise FileNotFoundError(path)
    with closing(sqlite3.connect(path)) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(projects)")}
        if not {"id", "name", "description"} <= columns:
            raise ValueError("projects 表不存在或基础字段不完整")
        missing = {"budget", "status"} - columns
        if not missing:
            return None
        backup = path.with_name(
            f"{path.name}.{datetime.now():%Y%m%d_%H%M%S}.{uuid4().hex}.bak"
        )
        with backup.open("xb"):
            pass
        with closing(sqlite3.connect(backup)) as destination:
            connection.backup(destination)
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            if "budget" in missing:
                connection.execute(
                    "ALTER TABLE projects ADD COLUMN budget REAL NOT NULL DEFAULT 0"
                )
            if "status" in missing:
                connection.execute(
                    "ALTER TABLE projects ADD COLUMN status TEXT NOT NULL DEFAULT 'active'"
                )
        return backup


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE_PATH)
    args = parser.parse_args()
    backup = migrate(args.database)
    print(f"迁移完成，备份位于 {backup}" if backup else "字段已存在，无需迁移")
